#!/usr/bin/env python3
"""
prepare_dataset.py
------------------
Converts a folder of labelled images into the YOLO directory layout that
ultralytics expects:

    datasets/stop_signs/
        images/train/*.jpg
        images/val/*.jpg
        labels/train/*.txt    <- one line per box:  0 cx cy w h  (all normalised 0-1)
        labels/val/*.txt

Two input formats are accepted:

  (a) Pascal VOC XML (one .xml per image, same basename)
  (b) YOLO TXT already (just rearranges into train/val split)

Usage:
  python prepare_dataset.py --src ./raw_images --val-split 0.15

Recommended public sources for stop-sign data:
  - LISA Traffic Sign Dataset
  - Mapillary Traffic Sign Dataset
  - Self-captured frames from the JetRacer camera (best generalisation!)
"""

import argparse
import random
import shutil
from pathlib import Path
import xml.etree.ElementTree as ET


def voc_to_yolo(xml_path, img_w, img_h):
    """Parse a single Pascal VOC XML into YOLO lines for class 0 only."""
    tree = ET.parse(xml_path)
    lines = []
    for obj in tree.findall("object"):
        name = obj.find("name").text.lower().strip()
        if "stop" not in name:        # we only care about stop signs
            continue
        b = obj.find("bndbox")
        xmin = float(b.find("xmin").text)
        ymin = float(b.find("ymin").text)
        xmax = float(b.find("xmax").text)
        ymax = float(b.find("ymax").text)
        cx = ((xmin + xmax) / 2) / img_w
        cy = ((ymin + ymax) / 2) / img_h
        w  = (xmax - xmin) / img_w
        h  = (ymax - ymin) / img_h
        lines.append(f"0 {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")
    return lines


def get_image_size(img_path):
    """Cheap image-size read without importing all of OpenCV."""
    from PIL import Image
    with Image.open(img_path) as im:
        return im.size  # (w, h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src",  required=True, help="folder of images + annotations")
    ap.add_argument("--dst",  default="datasets/stop_signs", help="output root")
    ap.add_argument("--val-split", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    src = Path(args.src)
    dst = Path(args.dst)
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        (dst / sub).mkdir(parents=True, exist_ok=True)

    images = sorted(
        p for p in src.rglob("*")
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
    )
    if not images:
        raise SystemExit(f"No images found under {src}")

    random.seed(args.seed)
    random.shuffle(images)
    n_val = max(1, int(len(images) * args.val_split))
    val_set = set(images[:n_val])

    n_kept = 0
    for img in images:
        split = "val" if img in val_set else "train"
        label_lines = []

        xml_path = img.with_suffix(".xml")
        txt_path = img.with_suffix(".txt")

        if xml_path.exists():
            w, h = get_image_size(img)
            label_lines = voc_to_yolo(xml_path, w, h)
        elif txt_path.exists():
            # Assume already YOLO format - just copy lines through but force class 0
            for line in txt_path.read_text().splitlines():
                parts = line.strip().split()
                if len(parts) == 5:
                    label_lines.append("0 " + " ".join(parts[1:]))
        else:
            # No annotation -> skip (negatives can be added later as empty .txt)
            continue

        if not label_lines:
            continue

        shutil.copy2(img, dst / "images" / split / img.name)
        (dst / "labels" / split / (img.stem + ".txt")).write_text("\n".join(label_lines))
        n_kept += 1

    print(f"Prepared {n_kept} labelled images into {dst}")
    print(f"  train: {len(list((dst/'images/train').iterdir()))}")
    print(f"  val:   {len(list((dst/'images/val').iterdir()))}")


if __name__ == "__main__":
    main()
