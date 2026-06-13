# JetRacer Stop Sign Detection and Line-Follow Integration

This repository contains a full Jetson Nano pipeline for:

- training a stop-sign detector on a PC
- exporting the trained model to ONNX
- building a TensorRT engine on the Jetson
- running ROS Melodic stop-sign detection on a Waveshare JetRacer
- optionally combining stop-sign detection with the Waveshare line-follow stack

The current runtime path in this repo is based on:

- `gscam` for the CSI camera
- `detector_node.py` for TensorRT inference
- either:
  - `controller_node.py` + `/jetracer/cmd_vel`, or
  - `cmd_vel_stop_gate_node.py` in front of the Waveshare line-follow controller

## 1. Supported Workflows

This repo supports three practical modes:

1. Detector only
   - camera + TensorRT detector
   - no motor output
2. Stop-sign demo with local motor driver
   - camera + detector + controller + local PCA9685 `/jetracer/cmd_vel` driver
3. Waveshare line-follow + stop-sign override
   - Waveshare `line_follow.py` computes steering and speed
   - this repo detects stop signs
   - `cmd_vel_stop_gate_node.py` forces `/cmd_vel = 0` during a stop event

## 2. Hardware and Software Assumptions

| Component | Value |
|---|---|
| Robot | Waveshare JetRacer Pro AI Kit |
| Compute | Jetson Nano 4 GB |
| OS | Ubuntu 18.04 / JetPack 4.6.x |
| ROS | Melodic |
| Python on Jetson | 3.6 |
| CUDA on Jetson | 10.2 |
| TensorRT on Jetson | 8.2.x |
| Camera | CSI camera via `nvarguscamerasrc` |
| Training machine | x86_64 Linux PC with NVIDIA GPU recommended |

## 3. Runtime Architectures

### A. Stop-Sign Demo Architecture

Use this when the stop-sign detector controls the throttle directly.

```text
/csi_cam/image_raw
        |
        v
+-------------------+
| detector_node.py  |
| TensorRT YOLOv5   |
+-------------------+
        |
        v
/stop_sign/detection
        |
        v
+-------------------+
| controller_node.py|
| stop / cooldown   |
+-------------------+
        |
        v
/jetracer/cmd_vel
        |
        v
+----------------------+
| cmd_vel_driver_node  |
| PCA9685 over I2C     |
+----------------------+
        |
        v
motor / steering
```

### B. Line-Follow Plus Stop-Sign Architecture

Use this when the Waveshare line-follow stack already computes steering and speed.

```text
                         /csi_cam_0/image_raw/compressed
                                      |
                                      v
                         +----------------------------+
                         | Waveshare line_follow.py   |
                         | publishes /line_follow/... |
                         +-------------+--------------+
                                       |
                                       v
                              /line_follow/cmd_vel

/csi_cam_0/image_raw
        |
        v
+-------------------+
| detector_node.py  |
| TensorRT YOLOv5   |
+-------------------+
        |
        v
/stop_sign/detection
        |
        +---------------------------+
                                    v
                       +---------------------------+
                       | cmd_vel_stop_gate_node.py |
                       | DRIVING / STOPPED /       |
                       | COOLDOWN state machine    |
                       +-------------+-------------+
                                     |
                                     v
                                  /cmd_vel
                                     |
                                     v
                       +---------------------------+
                       | Waveshare jetracer node   |
                       | or local motor driver     |
                       +---------------------------+
```

Important detail:

- Waveshare `line_follow.py` publishes to `/cmd_vel` by default
- for integration, it must be remapped to `/line_follow/cmd_vel`
- the stop gate then forwards or blocks that command stream

## 4. Setup Dependencies

### 4.1 Jetson Base Preparation

Recommended once after flashing JetPack:

```bash
sudo nvpmodel -m 0
sudo jetson_clocks
sudo apt update && sudo apt upgrade -y
```

Add swap before building TensorRT engines:

```bash
sudo fallocate -l 8G /var/swapfile
sudo chmod 600 /var/swapfile
sudo mkswap /var/swapfile
sudo swapon /var/swapfile
echo '/var/swapfile swap swap defaults 0 0' | sudo tee -a /etc/fstab
```

### 4.2 ROS Melodic

The provided script installs the base ROS stack used by this project:

```bash
cd setup
chmod +x 01_install_ros.sh
./01_install_ros.sh
source ~/.bashrc
```

This script installs:

- `ros-melodic-ros-base`
- `ros-melodic-image-transport`
- `ros-melodic-vision-msgs`
- `ros-melodic-sensor-msgs`
- `ros-melodic-geometry-msgs`
- `ros-melodic-std-msgs`
- `python-rosdep`
- `python-rosinstall`
- `python-rosinstall-generator`
- `python-wstool`
- `python-catkin-tools`
- `build-essential`

### 4.3 Jetson Runtime Dependencies for This Repo

The provided script installs the core Nano runtime and engine-build packages:

```bash
cd setup
chmod +x 02_install_deps.sh
./02_install_deps.sh
```

This script installs:

- `python3-pip`
- `python3-dev`
- `python3-numpy`
- `python3-opencv`
- `python3-libnvinfer`
- `build-essential`
- `setuptools`
- `wheel`
- `Cython`
- `pycuda`

Additional packages used by the current runtime and line-follow integration:

```bash
sudo apt install -y \
  ros-melodic-gscam \
  ros-melodic-tf \
  ros-melodic-robot-pose-ekf \
  ros-melodic-dynamic-reconfigure \
  ros-melodic-rqt-reconfigure \
  ros-melodic-cv-bridge \
  ros-melodic-compressed-image-transport \
  python3-smbus \
  i2c-tools
```

Notes:

- `gscam` is required because the CSI camera path in this repo uses GStreamer directly, not OpenCV's `CAP_GSTREAMER`
- `python3-smbus` and `i2c-tools` are required if you use the local `cmd_vel_driver_node.py`
- `rqt_reconfigure` and `compressed-image-transport` are required for the Waveshare line-follow workflow

### 4.4 Optional Cleanup of Old Jetson PyTorch Installs

PyTorch is not needed on the Jetson for runtime. If the Jetson still has an old Nano-side torch install from an earlier attempt:

```bash
cd setup
chmod +x 03_remove_old_pytorch.sh
./03_remove_old_pytorch.sh
```

### 4.5 Training PC Dependencies

Training and ONNX export are done on the PC, not on the Jetson.

Recommended environment:

```bash
conda create -n jetracer-train python=3.10 -y
conda activate jetracer-train
pip install --upgrade pip setuptools wheel
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install pillow onnx onnxsim
```

YOLOv5 dependencies:

```bash
pip install -r training/yolov5/requirements.txt
```

## 5. Workspace Setup

### 5.1 Build This Repo

```bash
cd ~/jetrace_ai/jetracer_stop_sign/ros_ws
catkin_make
source /opt/ros/melodic/setup.bash
source devel/setup.bash
```


## 6. Training a Custom Stop-Sign Model with GTSRB

### 6.1 Which Training Files Matter

For the current GTSRB workflow, use:

- [prepare_gtsrb.py](/home/ubuntu/jetrace_ai/jetracer_stop_sign/training/prepare_gtsrb.py:1)
- [datasets/gtsrb_stop/data.yaml](/home/ubuntu/jetrace_ai/jetracer_stop_sign/training/datasets/gtsrb_stop/data.yaml:1)
- [train_yolov5.py](/home/ubuntu/jetrace_ai/jetracer_stop_sign/training/train_yolov5.py:1)

These older files are optional and not used by the GTSRB path:

- [prepare_dataset.py](/home/ubuntu/jetrace_ai/jetracer_stop_sign/training/prepare_dataset.py:1)
- [data.yaml](/home/ubuntu/jetrace_ai/jetracer_stop_sign/training/data.yaml:1)
- [download_pretrained.py](/home/ubuntu/jetrace_ai/jetracer_stop_sign/training/download_pretrained.py:1)

### 6.2 What `prepare_gtsrb.py` Does

`prepare_gtsrb.py` expects the official GTSRB training folder layout:

```text
GTSRB/Training/
  00000/
    GT-00000.csv
    *.ppm
  00001/
    GT-00001.csv
    *.ppm
  ...
  00014/
    GT-00014.csv
    *.ppm
```

It converts:

- source images: `.ppm`
- source annotations: GTSRB CSV ROI boxes
- output images: `.png`
- output labels: YOLO `.txt`

For stop-sign-only mode:

- original GTSRB stop-sign class: `14`
- remapped YOLO class id: `0`

Example:

```bash
cd /home/ubuntu/jetrace_ai/jetracer_stop_sign/training
python prepare_gtsrb.py \
  --src ./GTSRB/Training \
  --dst ./datasets/gtsrb_stop \
  --stop-only
```

### 6.3 Train YOLOv5n

Safer settings for small `/dev/shm` environments:

```bash
cd /home/ubuntu/jetrace_ai/jetracer_stop_sign/training
conda activate jetracer-train
python train_yolov5.py \
  --data ./datasets/gtsrb_stop/data.yaml \
  --weights yolov5n.pt \
  --img 416 \
  --epochs 100 \
  --batch 16 \
  --name gtsrb_stop_yolov5n_safe \
  --device 0 \
  --workers 0 \
  --cache none
```

Output checkpoint:

```text
training/yolov5/runs/train/gtsrb_stop_yolov5n_safe/weights/best.pt
```

## 7. Export and Deploy the Model

### 7.1 Export ONNX on the PC

```bash
cd /home/ubuntu/jetrace_ai/jetracer_stop_sign/conversion
conda activate jetracer-train
python export_onnx.py \
  --weights /home/ubuntu/jetrace_ai/jetracer_stop_sign/training/yolov5/runs/train/gtsrb_stop_yolov5n_safe/weights/best.pt \
  --img 416 \
  --out gtsrb_stop.onnx
```

### 7.2 Copy ONNX to the Jetson
Using USB flash or by network using command bellow:
```bash
scp /home/ubuntu/jetrace_ai/jetracer_stop_sign/conversion/gtsrb_stop.onnx \
  jetracer08@<JETSON_IP>:~/jetrace_ai/jetracer_stop_sign/conversion/
```

### 7.3 Build TensorRT Engine on the Jetson

```bash
cd ~/jetrace_ai/jetracer_stop_sign/conversion
python3 build_engine.py --onnx gtsrb_stop.onnx --out gtsrb_stop_fp16.engine --fp16
cp gtsrb_stop_fp16.engine ~/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/config/
```

Important:

- TensorRT engines are device-specific
- build the `.engine` on the same Jetson that will run it

### 7.4 Class ID Setting

Use the correct class id for your model:

- custom GTSRB stop-only model: `stop_sign_class_id:=0`
- COCO-pretrained stop sign path: `stop_sign_class_id:=11`

## 8. Running the System

### 8.1 Detector Only

This is the safest first test.

```bash
source /opt/ros/melodic/setup.bash
source ~/jetrace_ai/jetracer_stop_sign/ros_ws/devel/setup.bash
roslaunch stop_sign_detector stop_sign_demo.launch \
  engine_path:=/home/jetracer08/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/config/gtsrb_stop_fp16.engine \
  input_size:=416 \
  stop_sign_class_id:=0 \
  use_cmd_vel_driver:=false
```

Check detections:

```bash
rostopic echo /stop_sign/detection
```

### 8.2 Stop-Sign Demo with Local I2C Driver

This path uses the repo's own PCA9685 driver on `/jetracer/cmd_vel`.

```bash
source /opt/ros/melodic/setup.bash
source ~/jetrace_ai/jetracer_stop_sign/ros_ws/devel/setup.bash
roslaunch stop_sign_detector stop_sign_demo.launch \
  engine_path:=/home/jetracer08/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/config/gtsrb_stop_fp16.engine \
  input_size:=416 \
  stop_sign_class_id:=0 \
  use_cmd_vel_driver:=true
```

### 8.3 Line Follow Plus Stop-Sign Stop Gate

This is the integration path with the Waveshare package.

#### Step 1: Start the chassis node

```bash
roslaunch jetracer jetracer.launch
```

#### Step 2: Provide a raw camera topic

If using this repo's camera:

```bash
roslaunch stop_sign_detector camera_only_gscam.launch
```
or
```bash
roslaunch jetracer csi_camera.launch
```

This publishes:

- `/csi_cam/image_raw`

If your Waveshare line-follow node expects `csi_cam_0`, either:

- launch it with `cam_name:=csi_cam`, or
- provide a matching topic name from another camera launch

#### Step 3: Provide the compressed topic for Waveshare line follow

Waveshare `line_follow.py` subscribes to:

- `/<camera_name>/image_raw/compressed`

If you only have raw images, republish them:

```bash
rosrun image_transport republish raw in:=/csi_cam/image_raw compressed out:=/csi_cam/image_raw
```

#### Step 4: Remap Waveshare line follow away from `/cmd_vel`

Add this inside the `line_follow` node in:

- [ros_ws/src/jetracer_ros/launch/line_follow.launch](/home/ubuntu/jetrace_ai/jetracer_stop_sign/ros_ws/src/jetracer_ros/launch/line_follow.launch:1)

```xml
<remap from="/cmd_vel" to="/line_follow/cmd_vel"/>
```

Then launch it:

```bash
roslaunch jetracer line_follow.launch cam_name:=csi_cam
```

#### Step 5: Launch the stop-sign gate

```bash
source /opt/ros/melodic/setup.bash
source ~/jetrace_ai/jetracer_stop_sign/ros_ws/devel/setup.bash
roslaunch stop_sign_detector line_follow_stop_sign.launch \
  engine_path:=/home/jetracer08/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/config/gtsrb_stop_fp16.engine \
  input_size:=416 \
  stop_sign_class_id:=0 \
  image_topic:=/csi_cam/image_raw
```

Check the final gated motion command:

```bash
rostopic echo /cmd_vel
rostopic echo /stop_sign/state
```

## 9. Topic Summary

| Topic | Type | Producer | Consumer |
|---|---|---|---|
| `/csi_cam/image_raw` | `sensor_msgs/Image` | `gscam` | `detector_node.py` |
| `/csi_cam_0/image_raw/compressed` | `sensor_msgs/CompressedImage` | camera + `image_transport` | Waveshare `line_follow.py` |
| `/stop_sign/detection` | `stop_sign_detector/StopSignDetection` | `detector_node.py` | `controller_node.py` or `cmd_vel_stop_gate_node.py` |
| `/stop_sign/state` | `std_msgs/String` | controller / stop gate | debug |
| `/jetracer/cmd_vel` | `geometry_msgs/Twist` | `controller_node.py` | `cmd_vel_driver_node.py` |
| `/line_follow/cmd_vel` | `geometry_msgs/Twist` | Waveshare `line_follow.py` | `cmd_vel_stop_gate_node.py` |
| `/cmd_vel` | `geometry_msgs/Twist` | stop gate or Waveshare line follow | Waveshare chassis node |

## 10. Troubleshooting

### `cv.findContours` gives `ValueError: too many values to unpack`

The Waveshare `line_follow.py` script uses the OpenCV 4 return signature, but ROS Melodic often runs with OpenCV 3.

If you hit this in:

- [ros_ws/src/jetracer_ros/scripts/line_follow.py](/home/ubuntu/jetrace_ai/jetracer_stop_sign/ros_ws/src/jetracer_ros/scripts/line_follow.py:1)

replace:

```python
contours, hierarchy = cv.findContours(binary, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
```

with:

```python
contours_info = cv.findContours(binary, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
if len(contours_info) == 3:
    _, contours, hierarchy = contours_info
else:
    contours, hierarchy = contours_info
```

### `Engine file not found`

Pass the engine explicitly:

```bash
engine_path:=/full/path/to/gtsrb_stop_fp16.engine
```

### Detector runs but never reports a stop sign

Common causes:

- wrong `stop_sign_class_id`
- engine built from a different model than expected
- threshold too high in [detector.yaml](/home/ubuntu/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/config/detector.yaml:1)

### Wheels do not move but `jetracer.launch` starts

Check:

- `/cmd_vel`
- `/motor/lset`
- `/motor/rset`
- rear motor power and wiring

### Camera raw topic exists but compressed topic does not

Use:

```bash
rosrun image_transport republish raw in:=/csi_cam/image_raw compressed out:=/csi_cam/image_raw
```

## 11. File Map

```text
jetracer_stop_sign/
├── README.md
├── setup/
│   ├── 01_install_ros.sh
│   ├── 02_install_deps.sh
├── training/
│   ├── prepare_gtsrb.py
│   ├── train_yolov5.py
│   └── datasets/gtsrb_stop/data.yaml
├── conversion/
│   ├── export_onnx.py
│   └── build_engine.py
└── ros_ws/src/stop_sign_detector/
    ├── config/
    │   ├── detector.yaml
    │   ├── controller.yaml
    │   └── stop_gate.yaml
    ├── launch/
    │   ├── camera_only_gscam.launch
    │   ├── jetracer_cmd_vel.launch
    │   ├── stop_sign_demo.launch
    │   └── line_follow_stop_sign.launch
    └── scripts/
        ├── detector_node.py
        ├── controller_node.py
        ├── cmd_vel_driver_node.py
        └── cmd_vel_stop_gate_node.py
```
