#!/usr/bin/env python3
"""
detector_node.py
----------------
Core inference node. Loads a TensorRT engine, subscribes to camera frames,
runs YOLOv5n at ~25-30 FPS on Jetson Nano (FP16), and publishes a
StopSignDetection message per frame.

Topics:
  subscribe:  /csi_cam/image_raw                 (sensor_msgs/Image)
  publish:    /stop_sign/detection               (StopSignDetection)
  publish:    /stop_sign/image_annotated         (sensor_msgs/Image) - optional, for debug
"""

import os
import time
from collections import deque

import cv2
import numpy as np
import rospy
from sensor_msgs.msg import Image

import pycuda.driver as cuda
import pycuda.autoinit       # noqa: F401  (side-effect: initialises CUDA context)
import tensorrt as trt

from stop_sign_detector.msg import StopSignDetection


TRT_LOGGER = trt.Logger(trt.Logger.WARNING)


# ----------------------- sensor_msgs/Image <-> numpy -----------------------
# Avoids cv_bridge on ROS Melodic (which is Python-2-only by default).

def imgmsg_to_bgr_array(msg):
    """Decode bgr8 / rgb8 Image messages into a HWC uint8 BGR ndarray."""
    arr = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
    if msg.encoding == "rgb8":
        arr = arr[:, :, ::-1]                 # to BGR
    elif msg.encoding != "bgr8":
        raise ValueError(f"Unsupported encoding: {msg.encoding}")
    return arr.copy()                          # writable copy


def bgr_array_to_imgmsg(frame, header):
    out = Image()
    out.header = header
    out.height, out.width = frame.shape[:2]
    out.encoding = "bgr8"
    out.is_bigendian = 0
    out.step = out.width * 3
    out.data = frame.tobytes()
    return out


# ----------------------------- TensorRT helpers -----------------------------

class TrtYolo:
    """Minimal TensorRT runtime for a YOLOv5 .engine with static 1x3xHxW input."""

    def __init__(self, engine_path, input_size):
        self.input_size = input_size  # int, e.g. 416

        with open(engine_path, "rb") as f, trt.Runtime(TRT_LOGGER) as runtime:
            self.engine = runtime.deserialize_cuda_engine(f.read())
        self.context = self.engine.create_execution_context()
        self.stream  = cuda.Stream()

        # Allocate host + device buffers for every binding
        self.bindings  = []
        self.host_mem  = {}
        self.dev_mem   = {}
        self.binding_names = []

        for binding in self.engine:
            shape   = self.engine.get_binding_shape(binding)
            dtype   = trt.nptype(self.engine.get_binding_dtype(binding))
            size    = int(np.prod(shape))
            host    = cuda.pagelocked_empty(size, dtype)
            device  = cuda.mem_alloc(host.nbytes)
            self.bindings.append(int(device))
            self.host_mem[binding] = host
            self.dev_mem[binding]  = device
            self.binding_names.append(binding)
            rospy.loginfo(f"  binding '{binding}'  shape={tuple(shape)}  dtype={dtype.__name__}")

        # Identify input/output by index (YOLOv5 export has 1 input, 1 output)
        self.input_name  = self.binding_names[0]
        self.output_name = self.binding_names[-1]
        self.output_shape = tuple(self.engine.get_binding_shape(self.output_name))

    def infer(self, np_input):
        """np_input: float32 array shaped (1, 3, H, W). Returns the raw output array."""
        np.copyto(self.host_mem[self.input_name], np_input.ravel())
        cuda.memcpy_htod_async(self.dev_mem[self.input_name],
                               self.host_mem[self.input_name], self.stream)
        self.context.execute_async_v2(bindings=self.bindings, stream_handle=self.stream.handle)
        cuda.memcpy_dtoh_async(self.host_mem[self.output_name],
                               self.dev_mem[self.output_name], self.stream)
        self.stream.synchronize()
        return self.host_mem[self.output_name].reshape(self.output_shape)


# ------------------------- Pre / post processing ----------------------------

def letterbox(img, new_size, color=(114, 114, 114)):
    """
    Resize keeping aspect ratio and pad to new_size x new_size.
    Returns (padded_img, scale, pad_w, pad_h) so detections can be mapped back.
    """
    h, w = img.shape[:2]
    r = min(new_size / h, new_size / w)
    nh, nw = int(round(h * r)), int(round(w * r))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    pad_w = (new_size - nw) // 2
    pad_h = (new_size - nh) // 2
    padded = cv2.copyMakeBorder(
        resized, pad_h, new_size - nh - pad_h, pad_w, new_size - nw - pad_w,
        cv2.BORDER_CONSTANT, value=color,
    )
    return padded, r, pad_w, pad_h


def preprocess(bgr_img, size):
    """BGR HWC uint8 -> NCHW float32 normalised, plus letterbox params."""
    padded, r, pw, ph = letterbox(bgr_img, size)
    rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
    chw = rgb.transpose(2, 0, 1).astype(np.float32) / 255.0
    return np.ascontiguousarray(chw[None]), r, pw, ph


def xywh_to_xyxy(boxes):
    out = boxes.copy()
    out[:, 0] = boxes[:, 0] - boxes[:, 2] / 2
    out[:, 1] = boxes[:, 1] - boxes[:, 3] / 2
    out[:, 2] = boxes[:, 0] + boxes[:, 2] / 2
    out[:, 3] = boxes[:, 1] + boxes[:, 3] / 2
    return out


def nms(boxes_xyxy, scores, iou_thr):
    """Vanilla NMS in numpy. boxes_xyxy: (N,4), scores: (N,). Returns indices to keep."""
    x1, y1, x2, y2 = boxes_xyxy.T
    areas = (x2 - x1) * (y2 - y1)
    order = scores.argsort()[::-1]
    keep = []
    while order.size > 0:
        i = order[0]
        keep.append(i)
        if order.size == 1:
            break
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.maximum(0, xx2 - xx1) * np.maximum(0, yy2 - yy1)
        iou = inter / (areas[i] + areas[order[1:]] - inter + 1e-9)
        order = order[1:][iou < iou_thr]
    return keep


def postprocess(raw, conf_thr, iou_thr, target_class_id, input_size, scale, pad_w, pad_h):
    """
    raw: (1, N, 5+nc) tensor from YOLOv5. Returns list of (conf, x1, y1, x2, y2)
    in ORIGINAL image coordinates, filtered to target_class_id.
    """
    pred = raw[0]                          # (N, 5+nc)
    obj_conf = pred[:, 4]
    cls_conf = pred[:, 5:]                 # (N, nc)
    nc = cls_conf.shape[1]

    # If model is single-class (nc=1), target_class_id must be 0
    if nc == 1:
        target_class_id = 0

    cls_id = cls_conf.argmax(axis=1)
    cls_score = cls_conf[np.arange(len(cls_conf)), cls_id]
    score = obj_conf * cls_score

    mask = (score > conf_thr) & (cls_id == target_class_id)
    if not mask.any():
        return []

    boxes_xywh = pred[mask, :4]
    boxes_xyxy = xywh_to_xyxy(boxes_xywh)
    scores = score[mask]

    keep = nms(boxes_xyxy, scores, iou_thr)
    if not keep:
        return []

    boxes_xyxy = boxes_xyxy[keep]
    scores = scores[keep]

    # Undo letterbox -> original image coords
    boxes_xyxy[:, [0, 2]] -= pad_w
    boxes_xyxy[:, [1, 3]] -= pad_h
    boxes_xyxy /= scale

    return [(float(scores[i]), *boxes_xyxy[i].tolist()) for i in range(len(scores))]


# ------------------------------- ROS node -----------------------------------

class DetectorNode:
    def __init__(self):
        rospy.init_node("detector_node", anonymous=False)

        engine_path     = rospy.get_param("~engine_path")
        self.input_size = rospy.get_param("~input_size", 416)
        self.conf_thr   = rospy.get_param("~conf_threshold", 0.40)
        self.iou_thr    = rospy.get_param("~iou_threshold", 0.45)
        # Use 11 (COCO stop sign) for pretrained-only path, 0 for custom-trained
        self.target_cls = rospy.get_param("~stop_sign_class_id", 11)
        self.publish_dbg = rospy.get_param("~publish_annotated", True)
        in_topic  = rospy.get_param("~image_topic", "/csi_cam/image_raw")
        out_topic = rospy.get_param("~detection_topic", "/stop_sign/detection")
        dbg_topic = rospy.get_param("~annotated_topic", "/stop_sign/image_annotated")

        if not os.path.isfile(engine_path):
            rospy.logfatal(f"Engine file not found: {engine_path}")
            raise SystemExit(1)

        rospy.loginfo(f"Loading TensorRT engine: {engine_path}")
        self.trt = TrtYolo(engine_path, self.input_size)
        rospy.loginfo(f"Engine output shape: {self.trt.output_shape}")
        rospy.loginfo(f"Target class id: {self.target_cls}  conf>{self.conf_thr}  iou>{self.iou_thr}")

        self.det_pub = rospy.Publisher(out_topic, StopSignDetection, queue_size=1)
        self.dbg_pub = rospy.Publisher(dbg_topic, Image, queue_size=1) if self.publish_dbg else None

        # Warm-up: first inference compiles kernels, so do it before subscribing
        rospy.loginfo("Warming up ...")
        dummy = np.zeros((1, 3, self.input_size, self.input_size), dtype=np.float32)
        for _ in range(3):
            self.trt.infer(dummy)
        rospy.loginfo("Warm-up done")

        self.latency_window = deque(maxlen=30)
        self.last_log = time.time()

        rospy.Subscriber(in_topic, Image, self.cb_image, queue_size=1, buff_size=2**24)
        rospy.loginfo(f"Subscribed to {in_topic}, publishing to {out_topic}")

    def cb_image(self, img_msg):
        try:
            frame = imgmsg_to_bgr_array(img_msg)
        except Exception as e:
            rospy.logwarn(f"image decode failed: {e}")
            return

        h, w = frame.shape[:2]

        t0 = time.time()
        inp, scale, pad_w, pad_h = preprocess(frame, self.input_size)
        raw = self.trt.infer(inp)
        dets = postprocess(raw, self.conf_thr, self.iou_thr, self.target_cls,
                           self.input_size, scale, pad_w, pad_h)
        elapsed_ms = (time.time() - t0) * 1000.0
        self.latency_window.append(elapsed_ms)

        msg = StopSignDetection()
        msg.header = img_msg.header
        msg.inference_ms = elapsed_ms

        if dets:
            # Take the highest-confidence detection
            dets.sort(key=lambda d: d[0], reverse=True)
            conf, x1, y1, x2, y2 = dets[0]
            x1 = max(0, min(w - 1, x1))
            y1 = max(0, min(h - 1, y1))
            x2 = max(0, min(w - 1, x2))
            y2 = max(0, min(h - 1, y2))
            bw, bh = x2 - x1, y2 - y1
            msg.detected = True
            msg.confidence = conf
            msg.bbox_x = x1
            msg.bbox_y = y1
            msg.bbox_w = bw
            msg.bbox_h = bh
            msg.bbox_area_ratio = (bw * bh) / float(w * h)
        else:
            msg.detected = False
            msg.confidence = 0.0
            msg.bbox_x = -1; msg.bbox_y = -1
            msg.bbox_w = 0;  msg.bbox_h = 0
            msg.bbox_area_ratio = 0.0

        self.det_pub.publish(msg)

        # Optional annotated debug stream
        if self.dbg_pub is not None and self.dbg_pub.get_num_connections() > 0:
            if msg.detected:
                cv2.rectangle(frame,
                              (int(msg.bbox_x), int(msg.bbox_y)),
                              (int(msg.bbox_x + msg.bbox_w), int(msg.bbox_y + msg.bbox_h)),
                              (0, 0, 255), 2)
                cv2.putText(frame, f"STOP {msg.confidence:.2f}",
                            (int(msg.bbox_x), max(15, int(msg.bbox_y) - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            self.dbg_pub.publish(bgr_array_to_imgmsg(frame, img_msg.header))

        # Periodic FPS log
        if time.time() - self.last_log > 2.0:
            avg = sum(self.latency_window) / len(self.latency_window)
            fps = 1000.0 / avg if avg > 0 else 0
            rospy.loginfo(f"avg inference {avg:.1f} ms  ({fps:.1f} FPS)  "
                          f"last det={'YES conf=%.2f' % msg.confidence if msg.detected else 'no'}")
            self.last_log = time.time()


if __name__ == "__main__":
    try:
        DetectorNode()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
