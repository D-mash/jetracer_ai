#!/usr/bin/env python3
"""
detector_node_onnx.py
---------------------
ROS detector node that runs a YOLOv5 ONNX model with OpenCV DNN instead of
TensorRT. This is slower than the TensorRT engine path, but it is useful when:

- the TensorRT engine build keeps failing on Jetson Nano
- you want to validate the exported ONNX model directly
- you want a second detector path without touching the TensorRT flow
"""

import os
import time
from collections import deque

import cv2
import numpy as np
import rospy
from sensor_msgs.msg import Image

from stop_sign_detector.msg import StopSignDetection

try:
    import onnxruntime as ort
except ImportError:
    ort = None


def require_opencv_dnn():
    if hasattr(cv2, "dnn"):
        return
    raise RuntimeError(
        "This Python OpenCV build does not include cv2.dnn, so the ONNX detector "
        "cannot start. Install/use an OpenCV build with DNN enabled and make sure "
        "it is the cv2 module that Python 3 loads on the Jetson."
    )


def require_onnxruntime():
    if ort is not None:
        return
    raise RuntimeError(
        "onnxruntime is not installed, so the ORT ONNX backend cannot run. "
        "On Jetson Nano with Python 3.6, try: python3 -m pip install onnxruntime==1.8.1"
    )


def imgmsg_to_bgr_array(msg):
    """Decode bgr8 / rgb8 Image messages into a HWC uint8 BGR ndarray."""
    arr = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
    if msg.encoding == "rgb8":
        arr = arr[:, :, ::-1]
    elif msg.encoding != "bgr8":
        raise ValueError(f"Unsupported encoding: {msg.encoding}")
    return arr.copy()


def bgr_array_to_imgmsg(frame, header):
    out = Image()
    out.header = header
    out.height, out.width = frame.shape[:2]
    out.encoding = "bgr8"
    out.is_bigendian = 0
    out.step = out.width * 3
    out.data = frame.tobytes()
    return out


def letterbox(img, new_size, color=(114, 114, 114)):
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


def postprocess(raw, conf_thr, iou_thr, target_class_id, scale, pad_w, pad_h):
    pred = raw[0]
    obj_conf = pred[:, 4]
    cls_conf = pred[:, 5:]
    nc = cls_conf.shape[1]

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

    boxes_xyxy[:, [0, 2]] -= pad_w
    boxes_xyxy[:, [1, 3]] -= pad_h
    boxes_xyxy /= scale

    return [(float(scores[i]), *boxes_xyxy[i].tolist()) for i in range(len(scores))]


class CvDnnYolo:
    runtime_name = "opencv"

    def __init__(self, onnx_path, input_size, backend, target):
        self.input_size = input_size
        require_opencv_dnn()
        self.net = cv2.dnn.readNetFromONNX(onnx_path)
        self.output_shape = None

        if backend == "cuda":
            if not hasattr(cv2.dnn, "DNN_BACKEND_CUDA"):
                raise RuntimeError("OpenCV DNN CUDA backend is not available in this build")
            self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
            if target == "cuda_fp16" and hasattr(cv2.dnn, "DNN_TARGET_CUDA_FP16"):
                self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA_FP16)
            else:
                self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
        else:
            self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

    def infer(self, np_input):
        self.net.setInput(np_input)
        out = self.net.forward()
        out = np.asarray(out)
        if out.ndim == 2:
            out = out[None]
        if out.ndim != 3:
            raise RuntimeError(f"Unexpected ONNX output shape: {out.shape}")
        self.output_shape = out.shape
        return out


class OrtYolo:
    runtime_name = "onnxruntime"

    def __init__(self, onnx_path, input_size):
        self.input_size = input_size
        require_onnxruntime()
        self.session = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.output_shape = None

    def infer(self, np_input):
        outputs = self.session.run(None, {self.input_name: np_input})
        out = np.asarray(outputs[0])
        if out.ndim == 2:
            out = out[None]
        if out.ndim != 3:
            raise RuntimeError(f"Unexpected ONNX output shape: {out.shape}")
        self.output_shape = out.shape
        return out


def load_onnx_model(onnx_path, input_size, runtime, backend, target):
    if runtime == "opencv":
        return CvDnnYolo(onnx_path, input_size, backend, target)
    if runtime == "ort":
        return OrtYolo(onnx_path, input_size)

    if hasattr(cv2, "dnn"):
        return CvDnnYolo(onnx_path, input_size, backend, target)
    if ort is not None:
        return OrtYolo(onnx_path, input_size)

    raise RuntimeError(
        "No usable ONNX runtime is available. This OpenCV build has no cv2.dnn and "
        "onnxruntime is not installed."
    )


class DetectorNodeOnnx:
    def __init__(self):
        rospy.init_node("detector_node_onnx", anonymous=False)

        onnx_path = rospy.get_param("~onnx_path", "")
        self.input_size = rospy.get_param("~input_size", 416)
        self.conf_thr = rospy.get_param("~conf_threshold", 0.40)
        self.iou_thr = rospy.get_param("~iou_threshold", 0.45)
        self.target_cls = rospy.get_param("~stop_sign_class_id", 11)
        self.publish_dbg = rospy.get_param("~publish_annotated", True)
        self.runtime = rospy.get_param("~onnx_runtime", "auto")
        self.backend = rospy.get_param("~onnx_backend", "cpu")
        self.target = rospy.get_param("~onnx_target", "cpu")
        in_topic = rospy.get_param("~image_topic", "/csi_cam/image_raw")
        out_topic = rospy.get_param("~detection_topic", "/stop_sign/detection")
        dbg_topic = rospy.get_param("~annotated_topic", "/stop_sign/image_annotated")

        if not onnx_path or not os.path.isfile(onnx_path):
            rospy.logfatal(f"ONNX file not found: {onnx_path}")
            raise SystemExit(1)

        rospy.loginfo(f"Loading ONNX model: {onnx_path}")
        self.onnx = load_onnx_model(onnx_path, self.input_size, self.runtime, self.backend, self.target)
        rospy.loginfo(f"ONNX runtime={self.onnx.runtime_name}")
        if self.onnx.runtime_name == "opencv":
            rospy.loginfo(f"OpenCV DNN backend={self.backend} target={self.target}")
        else:
            rospy.loginfo("ONNX Runtime provider=CPUExecutionProvider")

        self.det_pub = rospy.Publisher(out_topic, StopSignDetection, queue_size=1)
        self.dbg_pub = rospy.Publisher(dbg_topic, Image, queue_size=1) if self.publish_dbg else None

        rospy.loginfo("Warming up ...")
        dummy = np.zeros((1, 3, self.input_size, self.input_size), dtype=np.float32)
        for _ in range(2):
            self.onnx.infer(dummy)
        rospy.loginfo(f"Warm-up done. Output shape: {self.onnx.output_shape}")
        rospy.loginfo(f"Target class id: {self.target_cls}  conf>{self.conf_thr}  iou>{self.iou_thr}")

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
        raw = self.onnx.infer(inp)
        dets = postprocess(raw, self.conf_thr, self.iou_thr, self.target_cls, scale, pad_w, pad_h)
        elapsed_ms = (time.time() - t0) * 1000.0
        self.latency_window.append(elapsed_ms)

        msg = StopSignDetection()
        msg.header = img_msg.header
        msg.inference_ms = elapsed_ms

        if dets:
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
            msg.bbox_x = -1
            msg.bbox_y = -1
            msg.bbox_w = 0
            msg.bbox_h = 0
            msg.bbox_area_ratio = 0.0

        self.det_pub.publish(msg)

        if self.dbg_pub is not None and self.dbg_pub.get_num_connections() > 0:
            if msg.detected:
                cv2.rectangle(
                    frame,
                    (int(msg.bbox_x), int(msg.bbox_y)),
                    (int(msg.bbox_x + msg.bbox_w), int(msg.bbox_y + msg.bbox_h)),
                    (0, 0, 255),
                    2,
                )
                cv2.putText(
                    frame,
                    f"STOP {msg.confidence:.2f}",
                    (int(msg.bbox_x), max(15, int(msg.bbox_y) - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2,
                )
            self.dbg_pub.publish(bgr_array_to_imgmsg(frame, img_msg.header))

        if time.time() - self.last_log > 2.0:
            avg = sum(self.latency_window) / len(self.latency_window)
            fps = 1000.0 / avg if avg > 0 else 0
            rospy.loginfo(
                f"avg ONNX inference {avg:.1f} ms  ({fps:.1f} FPS)  "
                f"last det={'YES conf=%.2f' % msg.confidence if msg.detected else 'no'}"
            )
            self.last_log = time.time()


if __name__ == "__main__":
    try:
        DetectorNodeOnnx()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
