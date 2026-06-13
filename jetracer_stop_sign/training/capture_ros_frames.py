#!/usr/bin/env python3
"""
capture_ros_frames.py
---------------------
Save images from a ROS Image topic for scene-data collection.

Typical use on the Jetson:
  source /opt/ros/melodic/setup.bash
  source ~/jetrace_ai/jetracer_stop_sign/ros_ws/devel/setup.bash
  python3 capture_ros_frames.py \
    --topic /csi_cam/image_raw \
    --out ./camera_frames/session_01 \
    --every-n 8 \
    --max-images 250

Notes:
  - Move the JetRacer, sign distance, angle, and lighting while capturing.
  - Capture both positive frames (sign visible) and negative frames (no sign).
  - Label the saved images later with CVAT, labelImg, or another YOLO-capable tool.
"""

import argparse
import time
from pathlib import Path

import cv2
import numpy as np
import rospy
from sensor_msgs.msg import Image


def decode_image(msg):
    if msg.encoding in ("rgb8", "bgr8"):
        arr = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
        if msg.encoding == "rgb8":
            arr = arr[:, :, ::-1]
        return arr.copy()
    if msg.encoding == "mono8":
        arr = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width)
        return cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    raise ValueError(f"Unsupported encoding: {msg.encoding}")


class FrameCollector:
    def __init__(self, args):
        self.args = args
        self.out_dir = Path(args.out)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.frame_index = 0
        self.saved_count = 0
        self.start_time = time.time()

        rospy.Subscriber(args.topic, Image, self.cb_image, queue_size=1, buff_size=2**24)
        rospy.loginfo(
            "Saving frames from %s to %s every %d frame(s), max %d image(s)",
            args.topic,
            str(self.out_dir),
            args.every_n,
            args.max_images,
        )

    def build_filename(self):
        stamp = int(time.time() * 1000)
        ext = self.args.ext.lower()
        return self.out_dir / f"{self.args.prefix}_{self.saved_count:05d}_{stamp}.{ext}"

    def save_image(self, frame):
        path = self.build_filename()
        if self.args.ext.lower() in ("jpg", "jpeg"):
            cv2.imwrite(str(path), frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.args.jpeg_quality])
        else:
            cv2.imwrite(str(path), frame)
        self.saved_count += 1
        elapsed = time.time() - self.start_time
        rospy.loginfo("saved %d/%d: %s  (%.1fs)", self.saved_count, self.args.max_images, path.name, elapsed)
        if self.saved_count >= self.args.max_images:
            rospy.loginfo("Reached max-images=%d, stopping.", self.args.max_images)
            rospy.signal_shutdown("capture complete")

    def cb_image(self, msg):
        self.frame_index += 1
        if self.frame_index <= self.args.skip_first:
            return
        if (self.frame_index - self.args.skip_first - 1) % self.args.every_n != 0:
            return
        try:
            frame = decode_image(msg)
        except Exception as exc:
            rospy.logwarn("image decode failed: %s", exc)
            return
        self.save_image(frame)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="/csi_cam/image_raw")
    ap.add_argument("--out", default="camera_frames/session_01")
    ap.add_argument("--every-n", type=int, default=8, help="save one image every N incoming frames")
    ap.add_argument("--max-images", type=int, default=250)
    ap.add_argument("--skip-first", type=int, default=10, help="ignore warmup frames before sampling")
    ap.add_argument("--prefix", default="frame")
    ap.add_argument("--ext", choices=("jpg", "jpeg", "png"), default="jpg")
    ap.add_argument("--jpeg-quality", type=int, default=95)
    args = ap.parse_args()

    if args.every_n < 1:
        raise SystemExit("--every-n must be >= 1")
    if args.max_images < 1:
        raise SystemExit("--max-images must be >= 1")

    rospy.init_node("capture_ros_frames", anonymous=False)
    FrameCollector(args)
    rospy.spin()


if __name__ == "__main__":
    main()
