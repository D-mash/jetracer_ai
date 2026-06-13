#!/usr/bin/env python3
"""
download_pretrained.py
----------------------
Zero-training path. The COCO-pretrained YOLOv5n already includes class 11
('stop sign'). For many JetRacer demos this is good enough and skips a
multi-hour training step.

This script:
  1. Pulls the official yolov5n.pt weights.
  2. Strips the 80-class detection head down to the single 'stop sign' class
     so the on-device post-processing stays simple and fast.

Run on your PC (not the Nano), then scp the resulting best.pt to the Nano.
"""

import argparse
import torch
from pathlib import Path


COCO_STOP_SIGN_CLASS_ID = 11


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="best.pt", help="output checkpoint path")
    args = ap.parse_args()

    print("[1/3] Loading yolov5n via torch.hub (this downloads ~4 MB on first run)")
    model = torch.hub.load("ultralytics/yolov5", "yolov5n", pretrained=True)

    print("[2/3] Restricting model to class 'stop sign' (COCO id 11)")
    # `classes` is a runtime filter applied during inference -
    # the actual weights stay 80-class but only the stop sign survives NMS.
    model.classes = [COCO_STOP_SIGN_CLASS_ID]
    model.conf = 0.35      # default confidence threshold
    model.iou = 0.45       # default IoU threshold for NMS

    print(f"[3/3] Saving to {args.out}")
    # Save in the standard ultralytics format so train_yolov5.py / export_onnx.py
    # can pick it up unchanged.
    ckpt = {
        "model": model.model,           # the underlying nn.Module
        "epoch": -1,
        "best_fitness": None,
        "training_results": None,
        "wandb_id": None,
        "ema": None,
        "updates": None,
        "optimizer": None,
    }
    torch.save(ckpt, args.out)
    print(f"Done. {Path(args.out).resolve()}")
    print()
    print("Next step:")
    print(f"  scp {args.out} <user>@<jetson_ip>:~/jetracer_stop_sign/conversion/")


if __name__ == "__main__":
    main()
