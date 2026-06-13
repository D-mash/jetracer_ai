#!/usr/bin/env python3
"""
camera_node.py
--------------
Publishes frames from the JetRacer's CSI camera (IMX219) onto /csi_cam/image_raw
as sensor_msgs/Image. Uses the GStreamer 'nvarguscamerasrc' pipeline so capture
runs on the ISP, not the CPU.

Avoids cv_bridge on purpose: ROS Melodic ships cv_bridge built against Python 2
and rebuilding it for Python 3 is fiddly. Direct numpy <-> sensor_msgs/Image
conversion is a few lines and removes a whole class of setup pain.

Tunable params (set via rosparam in launch file):
  ~sensor_id  : 0 (default) or 1 if you have two CSI cameras
  ~width      : capture width  (1280 default at sensor)
  ~height     : capture height (720  default at sensor)
  ~fps        : capture frame rate
  ~flip       : flip-method 0..7 (2 = 180deg rotate, common JetRacer mounting)
  ~pub_width  : downscale before publishing (640 default - saves bandwidth)
  ~pub_height : 480 default
"""

import sys
import cv2
import rospy
from sensor_msgs.msg import Image


def cv2_to_imgmsg_bgr8(frame, stamp, frame_id="csi_cam"):
    """Pack a BGR HWC uint8 ndarray into a sensor_msgs/Image with encoding=bgr8."""
    msg = Image()
    msg.header.stamp = stamp
    msg.header.frame_id = frame_id
    msg.height = frame.shape[0]
    msg.width  = frame.shape[1]
    msg.encoding = "bgr8"
    msg.is_bigendian = 0
    msg.step = frame.shape[1] * 3                # 3 bytes per pixel
    msg.data = frame.tobytes()
    return msg


def gstreamer_pipeline(sensor_id, capture_w, capture_h, fps, flip, out_w, out_h):
    """
    nvarguscamerasrc pipeline: capture -> ISP -> nvvidconv (resize) -> appsink.
    All heavy lifting runs on hardware blocks, not the CPU.
    """
    return (
        f"nvarguscamerasrc sensor-id={sensor_id} ! "
        f"video/x-raw(memory:NVMM), width={capture_w}, height={capture_h}, "
        f"format=NV12, framerate={fps}/1 ! "
        f"nvvidconv flip-method={flip} ! "
        f"video/x-raw, width={out_w}, height={out_h}, format=BGRx ! "
        f"videoconvert ! video/x-raw, format=BGR ! appsink drop=true max-buffers=1"
    )


class CameraNode:
    def __init__(self):
        rospy.init_node("camera_node", anonymous=False)

        self.sensor_id  = rospy.get_param("~sensor_id", 0)
        self.cap_w      = rospy.get_param("~width",  1280)
        self.cap_h      = rospy.get_param("~height", 720)
        self.fps        = rospy.get_param("~fps",    30)
        self.flip       = rospy.get_param("~flip",   2)
        self.pub_w      = rospy.get_param("~pub_width",  640)
        self.pub_h      = rospy.get_param("~pub_height", 480)
        topic           = rospy.get_param("~topic", "/csi_cam/image_raw")

        pipeline = gstreamer_pipeline(self.sensor_id, self.cap_w, self.cap_h,
                                      self.fps, self.flip, self.pub_w, self.pub_h)
        rospy.loginfo(f"Opening GStreamer pipeline:\n{pipeline}")

        self.cap = cv2.VideoCapture(pipeline, cv2.CAP_GSTREAMER)
        if not self.cap.isOpened():
            rospy.logerr(
                "Failed to open CSI camera. Common causes:\n"
                "  - wrong sensor_id (try 1)\n"
                "  - cable seated upside down\n"
                "  - another process is already holding the camera\n"
                "Try at OS level first: nvgstcapture-1.0"
            )
            sys.exit(1)

        self.pub  = rospy.Publisher(topic, Image, queue_size=1)
        self.rate = rospy.Rate(self.fps)
        rospy.loginfo(f"Publishing {self.pub_w}x{self.pub_h} @ {self.fps} FPS on {topic}")

    def spin(self):
        while not rospy.is_shutdown():
            ok, frame = self.cap.read()
            if not ok:
                rospy.logwarn_throttle(5, "Camera read failed - retrying")
                continue
            self.pub.publish(cv2_to_imgmsg_bgr8(frame, rospy.Time.now()))
            self.rate.sleep()

        self.cap.release()


if __name__ == "__main__":
    try:
        CameraNode().spin()
    except rospy.ROSInterruptException:
        pass
