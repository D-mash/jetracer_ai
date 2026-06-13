# Camera Dataset Workflow

For the full workflow, including:

- first training from GTSRB
- retraining from locally labeled camera data
- retraining from Roboflow export
- ONNX export and Jetson test

see:

- `/home/$USER/jetrace_ai/jetracer_stop_sign/docs/project guide/teaining model guide/STOP_SIGN_TRAINING_GUIDE.md`

This file describes the practical next step after collecting Jetson camera
frames for stop-sign retraining.

## 1. What you already have

Raw camera frames under:

`training/camera_frames/session_01`

These frames are suitable for scene-based fine-tuning because they match the
Jetson camera, lighting, background clutter, and sign scale more closely than GTSRB.

## 2. What still must be done manually

The frames need bounding-box labels.

This step is manual. A labeling tool should be used to create YOLO `.txt`
annotations for the collected scene images.

## 3. Folder layout while labeling

You can label in place, or copy first:

```text
training/
  camera_frames/
    session_01/
      frame_00001.jpg
      frame_00001.txt
      ...
```

One `.txt` per image, same basename, YOLO format:

```text
0 cx cy w h
```

Class `0` means `stop_sign`.

Use this class list file:

`training/stop_sign_classes.txt`

## 4. After labeling

Package the dataset:

```bash
cd ~/jetrace_ai/jetracer_stop_sign/training
python3 prepare_camera_dataset.py \
  --src ./camera_frames \
  --dst ./datasets/camera_stop \
  --allow-negatives
```

This creates:

```text
datasets/camera_stop/
  images/train
  images/val
  labels/train
  labels/val
  data.yaml
```

## 5. Fine-tune from the current GTSRB model

On the training PC:

```bash
cd /home/$USER/jetrace_ai/jetracer_stop_sign/training
conda activate jetracer-train
python train_yolov5.py \
  --data ./datasets/camera_stop/data.yaml \
  --weights ./yolov5/runs/train/gtsrb_stop_yolov5n_safe/weights/best.pt \
  --img 320 \
  --epochs 40 \
  --batch 8 \
  --name camera_stop_finetune \
  --device cpu
```

If GPU works on the training PC, replace `--device cpu` with `--device 0`.

## 6. Data collection notes

- Capture both positive and negative frames.
- Vary distance, angle, clutter, and lighting.
- Include scenes where the sign is small in the image.
- Include some motion blur and slight tilt.
- 200 to 600 total frames is a practical first fine-tuning set.
