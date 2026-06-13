#!/usr/bin/env python3
"""
dashboard_server.py
-------------------
Web dashboard for JetRacer / stop-sign ROS stack.

Features:
  - component health overview
  - live camera snapshot
  - stop-sign detection stats
  - motor feedback and emergency-stop control
  - start/stop managed ROS launch processes
  - Jetson host metrics (CPU, RAM, disk, temperatures)
  - network interface/config visibility

The server binds to 0.0.0.0 by default so it can be opened from other devices
on the same network while the robot is moving.
"""

import json
import os
import signal
import socket
import subprocess
import threading
import time
from collections import deque
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from socketserver import ThreadingMixIn
from urllib.parse import urlparse

import cv2
import numpy as np
import rospkg
import rospy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Image
from std_msgs.msg import Int32, String

from stop_sign_detector.msg import StopSignDetection


try:
    from http.server import ThreadingHTTPServer
except ImportError:
    class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
        daemon_threads = True


def safe_float(value, default=0.0):
    try:
        return float(value)
    except Exception:
        return default


def format_seconds(seconds):
    seconds = int(max(0, seconds))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or parts:
        parts.append(f"{hours}h")
    if minutes or parts:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)


def load_text_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read().encode("utf-8")


def topic_age(timestamp):
    if not timestamp:
        return None
    return max(0.0, time.time() - timestamp)


def current_fps(samples):
    if len(samples) < 2:
        return 0.0
    duration = samples[-1] - samples[0]
    if duration <= 0:
        return 0.0
    return (len(samples) - 1) / duration


def clamp_status(age_s, ok_age, warn_age=None):
    if age_s is None:
        return "down"
    if age_s <= ok_age:
        return "ok"
    if warn_age is None or age_s <= warn_age:
        return "warn"
    return "down"


def image_msg_to_bgr(msg):
    if msg.step <= 0 or msg.height <= 0 or msg.width <= 0:
        return None

    rows = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
    if msg.encoding in ("rgb8", "bgr8"):
        frame = rows[:, : msg.width * 3].reshape(msg.height, msg.width, 3)
        if msg.encoding == "rgb8":
            frame = frame[:, :, ::-1]
        return frame.copy()

    if msg.encoding == "mono8":
        gray = rows[:, : msg.width].reshape(msg.height, msg.width)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    return None


class ManagedProcess:
    def __init__(self, name, command, process, log_path, log_handle):
        self.name = name
        self.command = command
        self.process = process
        self.log_path = str(log_path)
        self.log_handle = log_handle
        self.started_at = time.time()

    def is_running(self):
        return self.process.poll() is None

    def return_code(self):
        return self.process.poll()

    def close(self):
        try:
            self.log_handle.close()
        except Exception:
            pass


class DashboardState:
    def __init__(self):
        rospy.init_node("dashboard_server", anonymous=False, disable_signals=True)

        self.package_path = Path(rospkg.RosPack().get_path("stop_sign_detector"))
        self.web_dir = self.package_path / "web"
        self.project_root = self.package_path.parents[2]
        self.conversion_dir = self.project_root / "conversion"

        self.host = rospy.get_param("~host", "0.0.0.0")
        self.port = int(rospy.get_param("~port", 8080))
        self.camera_topic = rospy.get_param("~camera_topic", "/csi_cam/image_raw")
        self.preview_topic = rospy.get_param("~preview_topic", "/stop_sign/image_annotated")
        self.detection_topic = rospy.get_param("~detection_topic", "/stop_sign/detection")
        self.state_topic = rospy.get_param("~state_topic", "/stop_sign/state")
        self.driver_mode = rospy.get_param("~driver_mode", "waveshare")
        self.camera_sensor_id = int(rospy.get_param("~camera_sensor_id", 0))
        self.camera_flip = int(rospy.get_param("~camera_flip", 0))
        self.system_input_size = int(rospy.get_param("~system_input_size", 320))
        self.system_stop_sign_class_id = int(rospy.get_param("~system_stop_sign_class_id", 0))
        self.system_onnx_runtime = rospy.get_param("~system_onnx_runtime", "ort")
        self.system_controller_cmd_topic = rospy.get_param("~system_controller_cmd_topic", "")
        self.system_onnx_path = rospy.get_param("~system_onnx_path", "")

        self.log_dir = Path(rospy.get_param("~log_dir", str(Path.home() / ".ros" / "dashboard_logs")))
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.lock = threading.RLock()
        self.processes = {}
        self.last_error = ""
        self.estop_active = False

        self.raw_frame = None
        self.raw_frame_stamp = 0.0
        self.raw_frame_size = [0, 0]
        self.raw_frame_samples = deque(maxlen=60)

        self.preview_frame = None
        self.preview_frame_stamp = 0.0
        self.preview_frame_size = [0, 0]

        self.last_detection_msg = None
        self.last_detection_stamp = 0.0
        self.last_state = "UNKNOWN"
        self.last_state_stamp = 0.0
        self.prev_detected = False
        self.detection_event_count = 0

        self.last_cmd_vel = {"topic": "", "linear_x": 0.0, "angular_z": 0.0, "stamp": 0.0}
        self.last_jetracer_cmd = {"topic": "", "linear_x": 0.0, "angular_z": 0.0, "stamp": 0.0}
        self.motor_feedback = {
            "lset": {"value": 0, "stamp": 0.0},
            "rset": {"value": 0, "stamp": 0.0},
            "lvel": {"value": 0, "stamp": 0.0},
            "rvel": {"value": 0, "stamp": 0.0},
        }

        self.cmd_pub = rospy.Publisher("/cmd_vel", Twist, queue_size=1)
        self.jetracer_cmd_pub = rospy.Publisher("/jetracer/cmd_vel", Twist, queue_size=1)

        rospy.Subscriber(self.camera_topic, Image, self._camera_cb, queue_size=1)
        if self.preview_topic != self.camera_topic:
            rospy.Subscriber(self.preview_topic, Image, self._preview_cb, queue_size=1)
        rospy.Subscriber(self.detection_topic, StopSignDetection, self._detection_cb, queue_size=1)
        rospy.Subscriber(self.state_topic, String, self._state_cb, queue_size=1)
        rospy.Subscriber("/cmd_vel", Twist, self._cmd_vel_cb, queue_size=1)
        rospy.Subscriber("/jetracer/cmd_vel", Twist, self._jetracer_cmd_cb, queue_size=1)
        rospy.Subscriber("/motor/lset", Int32, self._make_motor_cb("lset"), queue_size=1)
        rospy.Subscriber("/motor/rset", Int32, self._make_motor_cb("rset"), queue_size=1)
        rospy.Subscriber("/motor/lvel", Int32, self._make_motor_cb("lvel"), queue_size=1)
        rospy.Subscriber("/motor/rvel", Int32, self._make_motor_cb("rvel"), queue_size=1)

        self._cpu_prev = self._read_proc_cpu()
        self._cpu_prev_time = time.time()

        rospy.Timer(rospy.Duration(0.1), self._estop_tick)

    # ------------------------------------------------------------------ ROS callbacks

    def _camera_cb(self, msg):
        frame = image_msg_to_bgr(msg)
        if frame is None:
            return
        now = time.time()
        with self.lock:
            self.raw_frame = frame
            self.raw_frame_stamp = now
            self.raw_frame_size = [msg.width, msg.height]
            self.raw_frame_samples.append(now)
            if self.preview_topic == self.camera_topic:
                self.preview_frame = frame
                self.preview_frame_stamp = now
                self.preview_frame_size = [msg.width, msg.height]

    def _preview_cb(self, msg):
        frame = image_msg_to_bgr(msg)
        if frame is None:
            return
        now = time.time()
        with self.lock:
            self.preview_frame = frame
            self.preview_frame_stamp = now
            self.preview_frame_size = [msg.width, msg.height]

    def _detection_cb(self, msg):
        now = time.time()
        with self.lock:
            self.last_detection_msg = msg
            self.last_detection_stamp = now
            if msg.detected and not self.prev_detected:
                self.detection_event_count += 1
            self.prev_detected = bool(msg.detected)

    def _state_cb(self, msg):
        with self.lock:
            self.last_state = msg.data
            self.last_state_stamp = time.time()

    def _cmd_vel_cb(self, msg):
        with self.lock:
            self.last_cmd_vel = {
                "topic": "/cmd_vel",
                "linear_x": float(msg.linear.x),
                "angular_z": float(msg.angular.z),
                "stamp": time.time(),
            }

    def _jetracer_cmd_cb(self, msg):
        with self.lock:
            self.last_jetracer_cmd = {
                "topic": "/jetracer/cmd_vel",
                "linear_x": float(msg.linear.x),
                "angular_z": float(msg.angular.z),
                "stamp": time.time(),
            }

    def _make_motor_cb(self, key):
        def _cb(msg):
            with self.lock:
                self.motor_feedback[key] = {"value": int(msg.data), "stamp": time.time()}
        return _cb

    def _estop_tick(self, _event):
        if self.estop_active:
            self.publish_zero()

    # ------------------------------------------------------------------ process control

    def _detect_onnx_path(self):
        if self.system_onnx_path and Path(self.system_onnx_path).is_file():
            return self.system_onnx_path

        preferred = [
            self.conversion_dir / "camera_stop_rf_v3_512.onnx",
            self.conversion_dir / "camera_stop_rf_v2.onnx",
            self.conversion_dir / "gtsrb_stop_320.onnx",
            self.conversion_dir / "gtsrb_stop.onnx",
        ]
        for path in preferred:
            if path.is_file():
                return str(path)

        candidates = sorted(self.conversion_dir.glob("*.onnx"), key=lambda p: p.stat().st_mtime, reverse=True)
        if candidates:
            return str(candidates[0])
        return ""

    def _effective_controller_cmd_topic(self):
        if self.system_controller_cmd_topic:
            return self.system_controller_cmd_topic
        if self.driver_mode == "pca9685":
            return "/jetracer/cmd_vel"
        return "/cmd_vel"

    def _build_command(self, name):
        if name == "camera":
            return [
                "roslaunch",
                "stop_sign_detector",
                "camera_only_gscam.launch",
                f"sensor_id:={self.camera_sensor_id}",
                f"flip:={self.camera_flip}",
            ]

        if name == "driver":
            if self.driver_mode == "pca9685":
                return [
                    "roslaunch",
                    "stop_sign_detector",
                    "jetracer_cmd_vel.launch",
                    "cmd_vel_topic:=/jetracer/cmd_vel",
                ]
            return ["roslaunch", "jetracer", "jetracer.launch"]

        if name == "system":
            onnx_path = self._detect_onnx_path()
            if not onnx_path:
                raise RuntimeError("No ONNX file found in conversion/. Export a model first.")
            return [
                "roslaunch",
                "stop_sign_detector",
                "stop_sign_core_onnx.launch",
                f"onnx_path:={onnx_path}",
                f"input_size:={self.system_input_size}",
                f"stop_sign_class_id:={self.system_stop_sign_class_id}",
                f"onnx_runtime:={self.system_onnx_runtime}",
                f"image_topic:={self.camera_topic}",
                f"controller_cmd_topic:={self._effective_controller_cmd_topic()}",
            ]

        raise RuntimeError(f"Unknown managed process: {name}")

    def start_process(self, name):
        with self.lock:
            existing = self.processes.get(name)
            if existing and existing.is_running():
                return True, f"{name} is already running"

            command = self._build_command(name)
            log_path = self.log_dir / f"{name}.log"
            log_handle = open(log_path, "ab")
            process = subprocess.Popen(
                command,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                env=os.environ.copy(),
                preexec_fn=os.setsid,
            )
            self.processes[name] = ManagedProcess(name, command, process, log_path, log_handle)
            return True, f"Started {name}"

    def stop_process(self, name):
        with self.lock:
            proc = self.processes.get(name)
            if not proc:
                return True, f"{name} is already stopped"
            if not proc.is_running():
                proc.close()
                self.processes.pop(name, None)
                return True, f"{name} is already stopped"

            try:
                os.killpg(proc.process.pid, signal.SIGTERM)
                proc.process.wait(timeout=5)
            except Exception:
                try:
                    os.killpg(proc.process.pid, signal.SIGKILL)
                except Exception:
                    pass
            proc.close()
            self.processes.pop(name, None)
            return True, f"Stopped {name}"

    def start_full_stack(self):
        messages = []
        ok, msg = self.start_process("driver")
        messages.append(msg)
        ok2, msg2 = self.start_process("camera")
        messages.append(msg2)
        ok3, msg3 = self.start_process("system")
        messages.append(msg3)
        return ok and ok2 and ok3, " | ".join(messages)

    def stop_all(self):
        messages = []
        final_ok = True
        for name in ("system", "camera", "driver"):
            ok, msg = self.stop_process(name)
            final_ok = final_ok and ok
            messages.append(msg)
        return final_ok, " | ".join(messages)

    def publish_zero(self):
        msg = Twist()
        self.cmd_pub.publish(msg)
        self.jetracer_cmd_pub.publish(msg)
        with self.lock:
            now = time.time()
            self.last_cmd_vel = {"topic": "/cmd_vel", "linear_x": 0.0, "angular_z": 0.0, "stamp": now}
            self.last_jetracer_cmd = {
                "topic": "/jetracer/cmd_vel",
                "linear_x": 0.0,
                "angular_z": 0.0,
                "stamp": now,
            }

    # ------------------------------------------------------------------ health + metrics

    def _ros_master_alive(self):
        try:
            rospy.get_published_topics()
            return True
        except Exception:
            return False

    def _read_proc_cpu(self):
        stats = {}
        with open("/proc/stat", "r", encoding="utf-8") as f:
            for line in f:
                if not line.startswith("cpu"):
                    break
                parts = line.split()
                name = parts[0]
                values = [int(v) for v in parts[1:]]
                idle = values[3] + (values[4] if len(values) > 4 else 0)
                total = sum(values)
                stats[name] = {"idle": idle, "total": total}
        return stats

    def _cpu_usage(self):
        now = time.time()
        current = self._read_proc_cpu()
        prev = self._cpu_prev
        out = {"total": 0.0, "per_core": []}

        if prev:
            def calc(name):
                if name not in prev or name not in current:
                    return 0.0
                total_delta = current[name]["total"] - prev[name]["total"]
                idle_delta = current[name]["idle"] - prev[name]["idle"]
                if total_delta <= 0:
                    return 0.0
                return round(100.0 * (1.0 - idle_delta / total_delta), 2)

            out["total"] = calc("cpu")
            for name in sorted(k for k in current if k.startswith("cpu") and k != "cpu"):
                out["per_core"].append({"name": name, "percent": calc(name)})

        self._cpu_prev = current
        self._cpu_prev_time = now
        return out

    def _memory_usage(self):
        values = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                key, val = line.split(":", 1)
                values[key] = int(val.strip().split()[0]) * 1024

        mem_total = values.get("MemTotal", 1)
        mem_avail = values.get("MemAvailable", 0)
        mem_used = max(0, mem_total - mem_avail)
        swap_total = values.get("SwapTotal", 0)
        swap_free = values.get("SwapFree", 0)
        swap_used = max(0, swap_total - swap_free)

        return {
            "mem_total": mem_total,
            "mem_used": mem_used,
            "mem_percent": round(100.0 * mem_used / max(1, mem_total), 2),
            "swap_total": swap_total,
            "swap_used": swap_used,
            "swap_percent": round(100.0 * swap_used / max(1, swap_total), 2) if swap_total else 0.0,
        }

    def _disk_usage(self):
        st = os.statvfs("/")
        total = st.f_blocks * st.f_frsize
        avail = st.f_bavail * st.f_frsize
        used = total - avail
        return {
            "disk_total": total,
            "disk_used": used,
            "disk_percent": round(100.0 * used / max(1, total), 2),
        }

    def _temperatures(self):
        temps = []
        thermal_root = Path("/sys/class/thermal")
        for zone in sorted(thermal_root.glob("thermal_zone*")):
            try:
                zone_type = (zone / "type").read_text().strip()
                raw = (zone / "temp").read_text().strip()
                temp_c = safe_float(raw) / 1000.0 if len(raw) > 3 else safe_float(raw)
                temps.append({"name": zone_type, "temp_c": round(temp_c, 2)})
            except Exception:
                continue
        return temps

    def _network_info(self):
        interfaces = []
        try:
            output = subprocess.check_output(["ip", "-j", "address", "show"], text=True)
            data = json.loads(output)
            for item in data:
                addrs = []
                for addr in item.get("addr_info", []):
                    addrs.append({
                        "family": addr.get("family", ""),
                        "local": addr.get("local", ""),
                        "prefixlen": addr.get("prefixlen", 0),
                    })
                interfaces.append({
                    "name": item.get("ifname", ""),
                    "state": item.get("operstate", "UNKNOWN"),
                    "addresses": addrs,
                })
        except Exception:
            pass

        default_route = ""
        try:
            default_route = subprocess.check_output(["bash", "-lc", "ip route show default | head -n 1"], text=True).strip()
        except Exception:
            pass

        ssid = ""
        try:
            ssid = subprocess.check_output(["bash", "-lc", "iwgetid -r"], text=True).strip()
        except Exception:
            pass

        hostname = socket.gethostname()
        urls = []
        for iface in interfaces:
            if iface["name"] == "lo":
                continue
            if iface["state"] not in ("UP", "UNKNOWN"):
                continue
            for addr in iface["addresses"]:
                if addr["family"] == "inet" and addr["local"]:
                    urls.append(f"http://{addr['local']}:{self.port}")

        return {
            "hostname": hostname,
            "ssid": ssid,
            "default_route": default_route,
            "interfaces": interfaces,
            "urls": urls,
        }

    def _uptime(self):
        try:
            with open("/proc/uptime", "r", encoding="utf-8") as f:
                seconds = safe_float(f.read().split()[0])
            return format_seconds(seconds)
        except Exception:
            return "unknown"

    def _loadavg(self):
        try:
            one, five, fifteen = os.getloadavg()
            return [round(one, 2), round(five, 2), round(fifteen, 2)]
        except Exception:
            return [0.0, 0.0, 0.0]

    def _component_health(self):
        camera_age = topic_age(self.raw_frame_stamp)
        preview_age = topic_age(self.preview_frame_stamp)
        det_age = topic_age(self.last_detection_stamp)
        state_age = topic_age(self.last_state_stamp)
        lset_age = topic_age(self.motor_feedback["lset"]["stamp"])
        lvel_age = topic_age(self.motor_feedback["lvel"]["stamp"])

        components = [
            {
                "name": "ROS Master",
                "status": "ok" if self._ros_master_alive() else "down",
                "detail": "reachable" if self._ros_master_alive() else "not reachable",
            },
            {
                "name": "Camera",
                "status": clamp_status(camera_age, 2.0, 5.0),
                "detail": f"{self.camera_topic} | age={camera_age:.1f}s" if camera_age is not None else "no frames",
            },
            {
                "name": "Preview",
                "status": clamp_status(preview_age, 2.0, 5.0),
                "detail": f"{self.preview_topic} | age={preview_age:.1f}s" if preview_age is not None else "no preview frames",
            },
            {
                "name": "Detector",
                "status": clamp_status(det_age, 2.0, 5.0),
                "detail": f"{self.detection_topic} | age={det_age:.1f}s" if det_age is not None else "no detection topic data",
            },
            {
                "name": "Controller",
                "status": clamp_status(state_age, 2.0, 5.0),
                "detail": f"{self.state_topic} | state={self.last_state}",
            },
            {
                "name": "Motor Feedback",
                "status": "ok" if lset_age is not None and lset_age < 2.0 else "warn",
                "detail": (
                    f"lset={self.motor_feedback['lset']['value']} "
                    f"lvel={self.motor_feedback['lvel']['value']} "
                    f"feedback_age={lvel_age:.1f}s"
                    if lvel_age is not None
                    else "no motor feedback yet"
                ),
            },
            {
                "name": "E-Stop",
                "status": "warn" if self.estop_active else "ok",
                "detail": "ACTIVE" if self.estop_active else "released",
            },
        ]
        return components

    def _process_status(self):
        data = {}
        with self.lock:
            names = set(self.processes.keys()) | {"camera", "driver", "system"}
            for name in sorted(names):
                proc = self.processes.get(name)
                if not proc:
                    try:
                        command = self._build_command(name) if name in ("camera", "driver", "system") else []
                    except Exception as exc:
                        command = [f"unavailable: {exc}"]
                    data[name] = {
                        "managed": False,
                        "running": False,
                        "command": command,
                        "log_path": "",
                        "pid": None,
                        "started_at": None,
                        "return_code": None,
                    }
                    continue
                data[name] = {
                    "managed": True,
                    "running": proc.is_running(),
                    "command": proc.command,
                    "log_path": proc.log_path,
                    "pid": proc.process.pid,
                    "started_at": proc.started_at,
                    "return_code": proc.return_code(),
                }
        return data

    def status_payload(self):
        with self.lock:
            detection = self.last_detection_msg
            current_objects = int(detection.detected) if detection else 0
            camera_fps = current_fps(self.raw_frame_samples)
            active_cmd = self.last_cmd_vel
            if self.last_jetracer_cmd["stamp"] > active_cmd["stamp"]:
                active_cmd = self.last_jetracer_cmd

            payload = {
                "timestamp": time.time(),
                "host": self.host,
                "port": self.port,
                "uptime": self._uptime(),
                "loadavg": self._loadavg(),
                "health": self._component_health(),
                "camera": {
                    "topic": self.camera_topic,
                    "preview_topic": self.preview_topic,
                    "width": self.raw_frame_size[0],
                    "height": self.raw_frame_size[1],
                    "fps": round(camera_fps, 2),
                    "age_s": topic_age(self.raw_frame_stamp),
                },
                "detection": {
                    "topic": self.detection_topic,
                    "current_objects": current_objects,
                    "events_total": self.detection_event_count,
                    "detected": bool(detection.detected) if detection else False,
                    "confidence": round(float(detection.confidence), 4) if detection else 0.0,
                    "bbox_area_ratio": round(float(detection.bbox_area_ratio), 6) if detection else 0.0,
                    "bbox": {
                        "x": round(float(detection.bbox_x), 1) if detection else -1.0,
                        "y": round(float(detection.bbox_y), 1) if detection else -1.0,
                        "w": round(float(detection.bbox_w), 1) if detection else 0.0,
                        "h": round(float(detection.bbox_h), 1) if detection else 0.0,
                    },
                    "inference_ms": round(float(detection.inference_ms), 2) if detection else 0.0,
                    "age_s": topic_age(self.last_detection_stamp),
                    "stop_state": self.last_state,
                },
                "motors": {
                    "estop_active": self.estop_active,
                    "active_cmd": active_cmd,
                    "motor_feedback": self.motor_feedback,
                },
                "performance": {
                    "cpu": self._cpu_usage(),
                    "memory": self._memory_usage(),
                    "disk": self._disk_usage(),
                    "temperatures": self._temperatures(),
                },
                "network": self._network_info(),
                "processes": self._process_status(),
                "last_error": self.last_error,
            }
        return payload

    # ------------------------------------------------------------------ HTTP actions

    def perform_action(self, action):
        try:
            if action == "start_camera":
                return self.start_process("camera")
            if action == "stop_camera":
                return self.stop_process("camera")
            if action == "start_driver":
                return self.start_process("driver")
            if action == "stop_driver":
                return self.stop_process("driver")
            if action == "start_system":
                return self.start_process("system")
            if action == "stop_system":
                return self.stop_process("system")
            if action == "start_full_stack":
                return self.start_full_stack()
            if action == "stop_all":
                return self.stop_all()
            if action == "force_stop":
                self.estop_active = True
                self.publish_zero()
                return True, "Emergency stop engaged"
            if action == "release_stop":
                self.estop_active = False
                self.publish_zero()
                return True, "Emergency stop released"
            if action == "ping_zero":
                self.publish_zero()
                return True, "Published zero motor command"
            return False, f"Unknown action: {action}"
        except Exception as exc:
            self.last_error = str(exc)
            return False, str(exc)

    def camera_jpeg(self):
        with self.lock:
            frame = None
            if topic_age(self.preview_frame_stamp) is not None and topic_age(self.preview_frame_stamp) < 3.0:
                frame = self.preview_frame.copy()
            elif self.raw_frame is not None:
                frame = self.raw_frame.copy()

        if frame is None:
            return None

        if frame.shape[1] > 960:
            scale = 960.0 / frame.shape[1]
            frame = cv2.resize(frame, (int(frame.shape[1] * scale), int(frame.shape[0] * scale)))

        stamp = time.strftime("%H:%M:%S")
        cv2.putText(frame, f"{stamp}", (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        if not ok:
            return None
        return encoded.tobytes()


class DashboardHttpServer(ThreadingHTTPServer):
    def __init__(self, server_address, handler_class, state):
        super().__init__(server_address, handler_class)
        self.state = state


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "JetRacerDashboard/0.1"

    def log_message(self, _format, *_args):
        return

    def _send(self, status, body, content_type):
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            # Browsers can cancel in-flight preview/image requests during refresh.
            # Treat that as a normal disconnect instead of crashing the handler.
            return

    def _send_json(self, payload, status=HTTPStatus.OK):
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

    def _serve_file(self, path, content_type):
        if not path.is_file():
            self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")
            return
        self._send(HTTPStatus.OK, path.read_bytes(), content_type)

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        state = self.server.state
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._serve_file(state.web_dir / "dashboard.html", "text/html; charset=utf-8")
            return
        if path == "/dashboard.css":
            self._serve_file(state.web_dir / "dashboard.css", "text/css; charset=utf-8")
            return
        if path == "/dashboard.js":
            self._serve_file(state.web_dir / "dashboard.js", "application/javascript; charset=utf-8")
            return
        if path == "/api/status":
            self._send_json(state.status_payload())
            return
        if path == "/api/camera.jpg":
            jpeg = state.camera_jpeg()
            if jpeg is None:
                self._send(HTTPStatus.SERVICE_UNAVAILABLE, b"no frame", "text/plain")
                return
            self._send(HTTPStatus.OK, jpeg, "image/jpeg")
            return

        self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")

    def do_POST(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/action/"):
            self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")
            return
        action = parsed.path.rsplit("/", 1)[-1]
        ok, message = self.server.state.perform_action(action)
        self._send_json({"ok": ok, "message": message, "action": action}, HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST)


def main():
    state = DashboardState()
    rospy.loginfo(f"Dashboard ready on http://{state.host}:{state.port}")
    server = DashboardHttpServer((state.host, state.port), DashboardHandler, state)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            server.shutdown()
        except Exception:
            pass
        state.stop_all()


if __name__ == "__main__":
    main()
