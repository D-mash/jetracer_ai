# JetRacer Stop Sign

This project contains a full stop-sign workflow for JetRacer:

- camera capture on Jetson
- stop-sign training with YOLOv5n
- ONNX export and ONNX Runtime testing
- ROS Melodic detector and controller nodes

Reference model workflow:

1. train a base stop-sign model from GTSRB
2. retrain or fine-tune it with your real Jetson camera data
3. export the final `best.pt` to ONNX
4. run the ONNX model on Jetson with the ROS ONNX detector

Detailed guide:

- [Jetson Installation and Recovery Guide](docs/project%20guide/project%20installation%20guide/JETSON_INSTALLATION_AND_RECOVERY_GUIDE.html)
- PDF copy: [JETSON_INSTALLATION_AND_RECOVERY_GUIDE.pdf](docs/project%20guide/project%20installation%20guide/JETSON_INSTALLATION_AND_RECOVERY_GUIDE.pdf)
- Document copy: [JETSON_INSTALLATION_AND_RECOVERY_GUIDE.docx](docs/project%20guide/project%20installation%20guide/JETSON_INSTALLATION_AND_RECOVERY_GUIDE.docx)
- [Full Project Guide](docs/project%20guide/about%20project/JETRACER_STOP_SIGN_PROJECT_GUIDE.html)
- PDF copy: [JETRACER_STOP_SIGN_PROJECT_GUIDE.pdf](docs/project%20guide/about%20project/JETRACER_STOP_SIGN_PROJECT_GUIDE.pdf)
- Document copy: [JETRACER_STOP_SIGN_PROJECT_GUIDE.docx](docs/project%20guide/about%20project/JETRACER_STOP_SIGN_PROJECT_GUIDE.docx)
- [Stop Sign Training Guide](docs/project%20guide/teaining%20model%20guide/STOP_SIGN_TRAINING_GUIDE.md)
- PDF copy: [STOP_SIGN_TRAINING_GUIDE.pdf](docs/project%20guide/teaining%20model%20guide/STOP_SIGN_TRAINING_GUIDE.pdf)
- Document copy: [STOP_SIGN_TRAINING_GUIDE.docx](docs/project%20guide/teaining%20model%20guide/STOP_SIGN_TRAINING_GUIDE.docx)

## Main folders

- `training/`
  - dataset preparation scripts
  - YOLOv5 training repo
  - camera frame capture and retraining helpers
- `conversion/`
  - `export_onnx.py`
  - `test_onnx.py`
  - TensorRT build scripts
- `ros_ws/src/stop_sign_detector/`
  - detector nodes
  - controller nodes
  - launch files
- `docs/`
  - written guides and examples

## Runtime path

The Jetson runtime path used in this repository is:

- `best.pt -> .onnx` on the training PC
- `.onnx` tested on Jetson with `test_onnx.py`
- `.onnx` used in ROS with `stop_sign_demo_onnx.launch`

This path avoids the TensorRT engine build dependency on Jetson Nano.

## Web dashboard

The project includes a browser-based dashboard for Jetson Nano health and robot control.

It shows:

- camera preview
- stop-sign detection count and current detector state
- motor command and feedback topics
- Jetson CPU, RAM, disk, temperatures, and load
- network status and dashboard URLs for other devices
- buttons to start the camera, motor driver, ONNX stop-sign system, full stack, and emergency stop

Build the workspace on the Jetson:

```bash
cd /home/$USER/jetrace_ai/jetracer_stop_sign/ros_ws
source /opt/ros/melodic/setup.bash
catkin_make
source devel/setup.bash
```

Launch the dashboard:

```bash
roslaunch stop_sign_detector dashboard.launch \
  system_onnx_path:=/home/$USER/jetrace_ai/jetracer_stop_sign/conversion/camera_stop_rf_v2.onnx
```

Open it on the Jetson or another device on the same network:

```text
http://JETSON_IP:8080
```

Notes:

- the default motor driver mode is `waveshare`, which matches the serial `/cmd_vel` path
- if you want the local PCA9685 driver instead, launch with `driver_mode:=pca9685`; the dashboard will automatically switch the controller output to `/jetracer/cmd_vel`
- the dashboard binds to `0.0.0.0`, so it is reachable from phones, tablets, or laptops while the robot is moving
- the dashboard starts a camera-less ONNX core launch internally, so it can manage the camera process separately

## Quick links

Base GTSRB training:

```bash
cd /home/$USER/jetrace_ai/jetracer_stop_sign/training
conda activate jetracer-train
python prepare_gtsrb.py --src ./GTSRB/Training --dst ./datasets/gtsrb_stop --stop-only
python train_yolov5.py \
  --data ./datasets/gtsrb_stop/data.yaml \
  --weights yolov5n.pt \
  --img 320 \
  --epochs 100 \
  --batch 8 \
  --name gtsrb_stop_yolov5n_safe \
  --device 0 \
  --workers 0 \
  --cache none
```

Retraining with Roboflow camera data:

```bash
cd /home/$USER/jetrace_ai/jetracer_stop_sign/training
python3 convert_roboflow_polygons_to_detection.py \
  --src ./datasets/stop_sign_detection.v1i.yolov5pytorch \
  --dst ./datasets/stop_sign_detection.v1i.yolov5detect

cd /home/$USER/jetrace_ai/jetracer_stop_sign/training/yolov5
/home/$USER/miniconda3/envs/jetracer-train/bin/python train.py \
  --img 320 \
  --batch 8 \
  --epochs 40 \
  --data /home/$USER/jetrace_ai/jetracer_stop_sign/training/datasets/stop_sign_detection.v1i.yolov5detect/data.yaml \
  --weights /home/$USER/jetrace_ai/jetracer_stop_sign/training/yolov5/runs/train/gtsrb_stop_yolov5n_safe/weights/best.pt \
  --name camera_stop_rf_v2 \
  --device 0 \
  --workers 0 \
  --patience 20
```

Export final model:

```bash
cd /home/$USER/jetrace_ai/jetracer_stop_sign/conversion
conda activate jetracer-train
python export_onnx.py \
  --weights /home/$USER/jetrace_ai/jetracer_stop_sign/training/yolov5/runs/train/camera_stop_rf_v2/weights/best.pt \
  --img 320 \
  --out camera_stop_rf_v2.onnx
```
