#!/usr/bin/env python3
"""
controller_node.py
------------------
Bridges detection results to JetRacer motor commands. Implements:

  1. Debouncing: requires N consecutive frames with a confident detection
     before issuing a stop, preventing single-frame false positives from
     causing a hard brake.
  2. Distance gating: uses bbox_area_ratio as a cheap proxy for proximity.
     We only stop when the sign occupies > threshold of the frame, i.e.
     when it is close enough to actually matter.
  3. Stop hold + cooldown: once stopped, we hold for a configurable time,
     then release - mirroring how a real driver behaves at a stop sign.

Topics:
  subscribe:  /stop_sign/detection      (StopSignDetection)
  publish:    /jetracer/cmd_vel         (geometry_msgs/Twist)
  publish:    /stop_sign/state          (std_msgs/String)  -- DRIVING / STOPPING / STOPPED

The actual motor write happens via the JetRacer Python API if installed
(jetracer.NvidiaRacecar). If not, the node still publishes /cmd_vel so
you can debug the logic without the hardware attached.
"""

import time
import rospy
from std_msgs.msg import String
from geometry_msgs.msg import Twist

from stop_sign_detector.msg import StopSignDetection


# Try to import the JetRacer hardware driver. Optional - useful for dry-run.
try:
    from jetracer.nvidia_racecar import NvidiaRacecar
    HAVE_HW = True
except Exception:
    NvidiaRacecar = None
    HAVE_HW = False


class ControllerNode:
    def __init__(self):
        rospy.init_node("controller_node", anonymous=False)

        # Tunables (set in config/controller.yaml -> loaded via launch file)
        self.area_thr      = rospy.get_param("~bbox_area_ratio_threshold", 0.03)
        self.conf_thr      = rospy.get_param("~confidence_threshold",      0.50)
        self.req_consec    = rospy.get_param("~consecutive_frames_required", 3)
        self.stop_hold_s   = rospy.get_param("~stop_hold_seconds",         3.0)
        self.cooldown_s    = rospy.get_param("~cooldown_seconds",          5.0)
        self.cruise_throt  = rospy.get_param("~cruise_throttle",           0.18)
        self.brake_throt   = rospy.get_param("~brake_throttle",            0.0)
        self.use_hw        = rospy.get_param("~use_hardware",              True)
        det_topic = rospy.get_param("~detection_topic", "/stop_sign/detection")
        cmd_topic = rospy.get_param("~cmd_vel_topic",   "/jetracer/cmd_vel")
        state_topic = rospy.get_param("~state_topic",   "/stop_sign/state")

        # State machine
        self.state = "DRIVING"               # DRIVING | STOPPED | COOLDOWN
        self.consec_hits = 0
        self.stopped_at  = 0.0
        self.cooldown_until = 0.0

        # Publishers
        self.cmd_pub   = rospy.Publisher(cmd_topic,   Twist,  queue_size=1)
        self.state_pub = rospy.Publisher(state_topic, String, queue_size=1, latch=True)

        # JetRacer hardware (optional)
        self.car = None
        if self.use_hw and HAVE_HW:
            try:
                self.car = NvidiaRacecar()
                self.car.throttle = 0.0
                self.car.steering = 0.0
                rospy.loginfo("JetRacer hardware initialised")
            except Exception as e:
                rospy.logwarn(f"Could not init JetRacer hardware: {e} - running in dry-run mode")
                self.car = None
        else:
            rospy.logwarn("JetRacer driver unavailable - running in dry-run mode "
                          "(commands published to /cmd_vel only)")

        rospy.Subscriber(det_topic, StopSignDetection, self.cb_detection, queue_size=1)
        rospy.on_shutdown(self.shutdown)
        rospy.loginfo(f"Controller ready. area_thr={self.area_thr}  "
                      f"conf_thr={self.conf_thr}  consec={self.req_consec}")
        self._publish_state()

        # Periodic timer drives cruising + state transitions even when no detection arrives
        rospy.Timer(rospy.Duration(0.05), self.tick)   # 20 Hz

    # ------------------------------------------------------------------ utils

    def _publish_twist(self, linear_x=0.0, angular_z=0.0):
        twist = Twist()
        twist.linear.x = float(linear_x)
        twist.angular.z = float(angular_z)
        self.cmd_pub.publish(twist)
        return twist

    def _set_throttle(self, value):
        self._publish_twist(value, 0.0)
        if self.car is not None:
            try:
                self.car.throttle = float(value)
            except Exception as e:
                rospy.logwarn_throttle(5, f"Failed to write throttle: {e}")

    def _publish_state(self):
        self.state_pub.publish(String(data=self.state))

    # --------------------------------------------------------------- callbacks

    def cb_detection(self, msg):
        # Treat a hit as: confident + close enough
        is_hit = (msg.detected
                  and msg.confidence >= self.conf_thr
                  and msg.bbox_area_ratio >= self.area_thr)

        if self.state == "DRIVING":
            if is_hit:
                self.consec_hits += 1
                if self.consec_hits >= self.req_consec:
                    rospy.logwarn(f"STOP SIGN CONFIRMED (conf={msg.confidence:.2f} "
                                  f"area={msg.bbox_area_ratio:.3f}) - braking")
                    self._enter_stopped()
            else:
                self.consec_hits = 0

    def tick(self, _evt):
        now = time.time()
        if self.state == "DRIVING":
            self._set_throttle(self.cruise_throt)
        elif self.state == "STOPPED":
            self._set_throttle(self.brake_throt)
            if now - self.stopped_at >= self.stop_hold_s:
                rospy.loginfo("Stop hold complete - entering COOLDOWN")
                self.state = "COOLDOWN"
                self.cooldown_until = now + self.cooldown_s
                self._publish_state()
        elif self.state == "COOLDOWN":
            # Resume cruise but don't react to the same sign again immediately
            self._set_throttle(self.cruise_throt)
            if now >= self.cooldown_until:
                rospy.loginfo("Cooldown ended - resuming DRIVING")
                self.state = "DRIVING"
                self.consec_hits = 0
                self._publish_state()

    def _enter_stopped(self):
        self.state = "STOPPED"
        self.stopped_at = time.time()
        self.consec_hits = 0
        self._set_throttle(self.brake_throt)
        self._publish_state()

    def shutdown(self):
        rospy.loginfo("Controller shutdown: publishing zero command")
        try:
            for _ in range(5):
                self._publish_twist(0.0, 0.0)
                if self.car is not None:
                    self.car.throttle = 0.0
                    self.car.steering = 0.0
                time.sleep(0.05)
        except Exception as e:
            rospy.logwarn(f"Controller shutdown stop failed: {e}")


if __name__ == "__main__":
    try:
        ControllerNode()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
