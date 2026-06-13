#!/usr/bin/env python3
"""
test_onnx.py
------------
Standalone ONNX detector test without ROS.

Examples:
  python3 test_onnx.py --onnx gtsrb_stop_320.onnx --image /path/to/test.jpg --img 320 --class-id 0 --show
  python3 test_onnx.py --onnx gtsrb_stop_320.onnx --video /path/to/test.mp4 --img 320 --class-id 0 --show
  python3 test_onnx.py --onnx gtsrb_stop_320.onnx --camera 0 --img 320 --class-id 0 --show
  python3 test_onnx.py --onnx gtsrb_stop_320.onnx --source 'nvarguscamerasrc sensor-id=0 ! video/x-raw(memory:NVMM), width=1280, height=720, format=NV12, framerate=30/1 ! nvvidconv flip-method=0 ! video/x-raw, format=BGRx ! videoconvert ! video/x-raw, format=BGR ! appsink' --img 320 --class-id 0 --show
"""

import argparse
import os
import time

import cv2
import numpy as np

try:
    import onnxruntime as ort
except ImportError:
    ort = None

try:
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
except Exception:
    Gst = None


def require_opencv_dnn():
    if hasattr(cv2, "dnn"):
        return
    raise RuntimeError(
        "This Python OpenCV build does not include cv2.dnn, so ONNX inference "
        "cannot run with this script.\n"
        "Check the active OpenCV with:\n"
        "  python3 - <<'PY'\n"
        "  import cv2\n"
        "  print(cv2.__file__)\n"
        "  print(cv2.__version__)\n"
        "  print(hasattr(cv2, 'dnn'))\n"
        "  PY\n"
        "On Jetson, the usual fix is to install/use an OpenCV build with DNN enabled "
        "(for example the system python3-opencv package) and remove any pip OpenCV "
        "package shadowing it."
    )


def require_onnxruntime():
    if ort is not None:
        return
    raise RuntimeError(
        "onnxruntime is not installed, so the ORT ONNX backend cannot run.\n"
        "On Jetson Nano with Python 3.6, try:\n"
        "  python3 -m pip install onnxruntime==1.8.1"
    )


class CvDnnModel:
    runtime_name = "opencv"

    def __init__(self, onnx_path, backend, target):
        require_opencv_dnn()
        self.net = cv2.dnn.readNetFromONNX(onnx_path)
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
        out = np.asarray(self.net.forward())
        if out.ndim == 2:
            out = out[None]
        if out.ndim != 3:
            raise RuntimeError(f"Unexpected ONNX output shape: {out.shape}")
        return out


class OrtModel:
    runtime_name = "onnxruntime"

    def __init__(self, onnx_path):
        require_onnxruntime()
        self.session = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name

    def infer(self, np_input):
        outputs = self.session.run(None, {self.input_name: np_input})
        out = np.asarray(outputs[0])
        if out.ndim == 2:
            out = out[None]
        if out.ndim != 3:
            raise RuntimeError(f"Unexpected ONNX output shape: {out.shape}")
        return out


class GstCapture:
    def __init__(self, pipeline_str):
        if Gst is None:
            raise RuntimeError(
                "python3-gi / GStreamer Python bindings are not available, so "
                "the fallback GStreamer capture backend cannot run."
            )

        Gst.init(None)
        self.pipeline = Gst.parse_launch(pipeline_str)
        self.sink = self.pipeline.get_by_name("appsink0") or self.pipeline.get_by_name("appsink")
        if self.sink is None:
            raise RuntimeError(
                "GStreamer pipeline must end with an appsink element. "
                "Example tail: ! videoconvert ! video/x-raw, format=BGR ! appsink"
            )

        for prop, value in (("emit-signals", False), ("sync", False), ("max-buffers", 1), ("drop", True)):
            try:
                self.sink.set_property(prop, value)
            except Exception:
                pass

        ret = self.pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            self.pipeline.set_state(Gst.State.NULL)
            raise RuntimeError("Failed to start GStreamer pipeline")

        self.pipeline.get_state(5 * Gst.SECOND)

    def isOpened(self):
        return True

    def read(self):
        sample = self.sink.emit("pull-sample")
        if sample is None:
            return False, None

        caps = sample.get_caps()
        if caps is None or caps.get_size() == 0:
            return False, None

        s = caps.get_structure(0)
        width = s.get_value("width")
        height = s.get_value("height")
        fmt = s.get_value("format")

        buf = sample.get_buffer()
        ok, mapinfo = buf.map(Gst.MapFlags.READ)
        if not ok:
            return False, None

        try:
            arr = np.frombuffer(mapinfo.data, dtype=np.uint8)
            if fmt == "BGR":
                frame = arr.reshape((height, width, 3)).copy()
            elif fmt == "BGRx":
                frame = arr.reshape((height, width, 4))[:, :, :3].copy()
            else:
                raise RuntimeError(f"Unsupported GStreamer frame format: {fmt}")
        finally:
            buf.unmap(mapinfo)

        return True, frame

    def release(self):
        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.NULL)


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


def open_source(args):
    if args.image:
        img = cv2.imread(args.image)
        if img is None:
            raise RuntimeError(f"Failed to read image: {args.image}")
        return "image", img

    if args.video:
        cap = cv2.VideoCapture(args.video)
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open video: {args.video}")
        return "video", cap

    if args.source:
        if "!" in args.source or "nvarguscamerasrc" in args.source:
            cap = cv2.VideoCapture(args.source, cv2.CAP_GSTREAMER)
            if not cap.isOpened():
                cap = GstCapture(args.source)
        else:
            cap = cv2.VideoCapture(args.source)
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open source: {args.source}")
        return "source", cap

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open camera index: {args.camera}")
    return "camera", cap


def load_model(onnx_path, runtime, backend, target):
    if runtime == "opencv":
        return CvDnnModel(onnx_path, backend, target)
    if runtime == "ort":
        return OrtModel(onnx_path)

    if hasattr(cv2, "dnn"):
        return CvDnnModel(onnx_path, backend, target)
    if ort is not None:
        return OrtModel(onnx_path)

    raise RuntimeError(
        "No usable ONNX runtime is available. This OpenCV build has no cv2.dnn and "
        "onnxruntime is not installed."
    )


def run_inference(model, frame, args):
    h, w = frame.shape[:2]
    inp, scale, pad_w, pad_h = preprocess(frame, args.img)
    t0 = time.time()
    out = model.infer(inp)
    dets = postprocess(out, args.conf, args.iou, args.class_id, scale, pad_w, pad_h)
    elapsed_ms = (time.time() - t0) * 1000.0

    annotated = frame.copy()
    best = None
    if dets:
        dets.sort(key=lambda d: d[0], reverse=True)
        best = dets[0]
        conf, x1, y1, x2, y2 = best
        x1 = int(max(0, min(w - 1, x1)))
        y1 = int(max(0, min(h - 1, y1)))
        x2 = int(max(0, min(w - 1, x2)))
        y2 = int(max(0, min(h - 1, y2)))
        best = (conf, float(x1), float(y1), float(x2), float(y2))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(
            annotated,
            f"STOP {conf:.2f}",
            (x1, max(15, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2,
        )
    cv2.putText(
        annotated,
        f"{elapsed_ms:.1f} ms",
        (10, 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 0),
        2,
    )
    return annotated, best, elapsed_ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--onnx", required=True)
    ap.add_argument("--img", type=int, default=320)
    ap.add_argument("--conf", type=float, default=0.40)
    ap.add_argument("--iou", type=float, default=0.45)
    ap.add_argument("--class-id", type=int, default=0)
    ap.add_argument("--runtime", choices=("auto", "opencv", "ort"), default="auto")
    ap.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--target", choices=("cpu", "cuda", "cuda_fp16"), default="cpu")
    ap.add_argument("--image")
    ap.add_argument("--video")
    ap.add_argument("--source")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--save")
    ap.add_argument("--max-frames", type=int, default=0)
    args = ap.parse_args()

    if not os.path.isfile(args.onnx):
        raise SystemExit(f"Missing ONNX file: {args.onnx}")

    if sum(bool(x) for x in [args.image, args.video, args.source]) > 1:
        raise SystemExit("Use only one of --image, --video, or --source. Omit all three to use --camera.")

    model = load_model(args.onnx, args.runtime, args.backend, args.target)
    print(f"Loaded {args.onnx}")
    print(f"runtime={model.runtime_name}")
    if model.runtime_name == "opencv":
        print(f"OpenCV backend={args.backend} target={args.target}")
    else:
        print("ONNX Runtime provider=CPUExecutionProvider")

    mode, src = open_source(args)

    if mode == "image":
        annotated, best, elapsed_ms = run_inference(model, src, args)
        if best is None:
            print(f"detected: no  inference_ms: {elapsed_ms:.1f}")
        else:
            conf, x1, y1, x2, y2 = best
            print(
                f"detected: yes  conf: {conf:.3f}  "
                f"bbox: ({x1:.1f}, {y1:.1f}, {x2:.1f}, {y2:.1f})  "
                f"inference_ms: {elapsed_ms:.1f}"
            )
        if args.save:
            cv2.imwrite(args.save, annotated)
            print(f"saved: {args.save}")
        if args.show:
            cv2.imshow("onnx_test", annotated)
            cv2.waitKey(0)
        return

    cap = src
    writer = None
    frame_count = 0
    total_ms = 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        annotated, best, elapsed_ms = run_inference(model, frame, args)
        total_ms += elapsed_ms
        frame_count += 1

        if best is None:
            print(f"frame {frame_count}: no detection  {elapsed_ms:.1f} ms")
        else:
            conf, x1, y1, x2, y2 = best
            print(
                f"frame {frame_count}: STOP conf={conf:.3f} "
                f"bbox=({x1:.1f},{y1:.1f},{x2:.1f},{y2:.1f})  {elapsed_ms:.1f} ms"
            )

        if args.save:
            if writer is None:
                h, w = annotated.shape[:2]
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(args.save, fourcc, 20.0, (w, h))
            writer.write(annotated)

        if args.show:
            cv2.imshow("onnx_test", annotated)
            if cv2.waitKey(1) & 0xFF == 27:
                break

        if args.max_frames and frame_count >= args.max_frames:
            break

    cap.release()
    if writer is not None:
        writer.release()
        print(f"saved: {args.save}")
    if args.show:
        cv2.destroyAllWindows()

    if frame_count:
        avg_ms = total_ms / frame_count
        print(f"frames: {frame_count}  avg_ms: {avg_ms:.1f}  avg_fps: {1000.0 / avg_ms:.1f}")


if __name__ == "__main__":
    main()
