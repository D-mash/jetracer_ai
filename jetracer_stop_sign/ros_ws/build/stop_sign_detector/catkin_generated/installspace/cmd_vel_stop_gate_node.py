#!/usr/bin/env python3
"""
cmd_vel_stop_gate_node.py
-------------------------
Passes line-follow / teleop Twist commands through to the chassis unless a
stop sign has been confirmed. During the stop-hold window it forces /cmd_vel
to zero, then enters a cooldown period before allowing another stop trigger.

This is the right integration point when:
  - one node already computes steering/speed (for example Waveshare line_follow)
  - stop-sign detection should only override motion, not replace steering logic
"""

import time

import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import String

from stop_sign_detector.msg import StopSignDetection


class CmdVelStopGateNode:
    def __init__(self):
        rospy.init_node("cmd_vel_stop_gate_node", anonymous=False)

        self.area_thr = rospy.get_param("~bbox_area_ratio_threshold", 0.03)
        self.conf_thr = rospy.get_param("~confidence_threshold", 0.50)
        self.req_consec = rospy.get_param("~consecutive_frames_required", 3)
        self.stop_hold_s = rospy.get_param("~stop_hold_seconds", 3.0)
        self.cooldown_s = rospy.get_param("~cooldown_seconds", 5.0)
        self.command_timeout = rospy.get_param("~command_timeout", 0.5)

        self.det_topic = rospy.get_param("~detection_topic", "/stop_sign/detection")
        self.cmd_in_topic = rospy.get_param("~cmd_in_topic", "/line_follow/cmd_vel")
        self.cmd_out_topic = rospy.get_param("~cmd_out_topic", "/cmd_vel")
        self.state_topic = rospy.get_param("~state_topic", "/stop_sign/state")

        self.state = "DRIVING"  # DRIVING | STOPPED | COOLDOWN
        self.consec_hits = 0
        self.stopped_at = 0.0
        self.cooldown_until = 0.0

        self.last_cmd = Twist()
        self.last_cmd_at = 0.0

        self.cmd_pub = rospy.Publisher(self.cmd_out_topic, Twist, queue_size=1)
        self.state_pub = rospy.Publisher(self.state_topic, String, queue_size=1, latch=True)

        rospy.Subscriber(self.det_topic, StopSignDetection, self.cb_detection, queue_size=1)
        rospy.Subscriber(self.cmd_in_topic, Twist, self.cb_cmd, queue_size=1)
        rospy.Timer(rospy.Duration(0.05), self.tick)

        self._publish_state()
        rospy.loginfo(
            "Stop gate ready. cmd_in=%s cmd_out=%s area_thr=%.3f conf_thr=%.2f",
            self.cmd_in_topic,
            self.cmd_out_topic,
            self.area_thr,
            self.conf_thr,
        )

    def _publish_state(self):
        self.state_pub.publish(String(data=self.state))

    def _publish_zero(self):
        self.cmd_pub.publish(Twist())

    def _publish_input_or_zero(self):
        if self.last_cmd_at == 0.0:
            self._publish_zero()
            return

        now = time.time()
        if now - self.last_cmd_at > self.command_timeout:
            self._publish_zero()
            return

        self.cmd_pub.publish(self.last_cmd)

    def _enter_stopped(self):
        self.state = "STOPPED"
        self.stopped_at = time.time()
        self.consec_hits = 0
        self._publish_state()
        self._publish_zero()
        rospy.logwarn("STOP SIGN CONFIRMED - gating cmd_vel to zero")

    def cb_cmd(self, msg):
        self.last_cmd = msg
        self.last_cmd_at = time.time()

    def cb_detection(self, msg):
        is_hit = (
            msg.detected
            and msg.confidence >= self.conf_thr
            and msg.bbox_area_ratio >= self.area_thr
        )

        if self.state == "DRIVING":
            if is_hit:
                self.consec_hits += 1
                if self.consec_hits >= self.req_consec:
                    self._enter_stopped()
            else:
                self.consec_hits = 0

    def tick(self, _evt):
        now = time.time()

        if self.state == "DRIVING":
            self._publish_input_or_zero()
            return

        if self.state == "STOPPED":
            self._publish_zero()
            if now - self.stopped_at >= self.stop_hold_s:
                self.state = "COOLDOWN"
                self.cooldown_until = now + self.cooldown_s
                self._publish_state()
                rospy.loginfo("Stop hold complete - entering COOLDOWN")
            return

        if self.state == "COOLDOWN":
            self._publish_input_or_zero()
            if now >= self.cooldown_until:
                self.state = "DRIVING"
                self.consec_hits = 0
                self._publish_state()
                rospy.loginfo("Cooldown ended - resuming DRIVING")


if __name__ == "__main__":
    try:
        CmdVelStopGateNode()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
