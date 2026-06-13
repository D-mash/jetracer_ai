#!/usr/bin/env python3
"""
prepare_gtsrb.py
----------------
Convert the official GTSRB training archive into YOLOv5/YOLOv8 detection layout.

Why a special converter?
  - GTSRB ships as per-class folders with CSV annotations.
  - Images are PPM and filenames repeat across classes.
  - The first filename token is a track id; splitting by track avoids
    putting near-duplicate frames of the same physical sign into both
    train and validation sets.

Examples:
  # Stop-sign-only detector for this repo
  python prepare_gtsrb.py \
    --src ./GTSRB/Training \
    --dst ./datasets/gtsrb_stop \
    --stop-only

  # All 43 classes
  python prepare_gtsrb.py \
    --src ./GTSRB/Training \
    --dst ./datasets/gtsrb_all
"""

import argparse
import csv
import random
import shutil
from collections import defaultdict
from pathlib import Path

from PIL import Image


def yolo_box(width, height, x1, y1, x2, y2):
    cx = ((x1 + x2) / 2.0) / width
    cy = ((y1 + y2) / 2.0) / height
    bw = (x2 - x1) / width
    bh = (y2 - y1) / height
    return cx, cy, bw, bh


def load_records(src_root, stop_only, stop_class_id):
    records = []
    class_dirs = sorted(p for p in src_root.iterdir() if p.is_dir() and p.name.isdigit())
    if not class_dirs:
        raise SystemExit(f"No class folders found under {src_root}")

    for class_dir in class_dirs:
        original_class_id = int(class_dir.name)
        csv_path = class_dir / f"GT-{class_dir.name}.csv"
        if not csv_path.exists():
            raise SystemExit(f"Missing annotation file: {csv_path}")

        with csv_path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh, delimiter=";")
            for row in reader:
                image_name = row["Filename"]
                image_path = class_dir / image_name
                if not image_path.exists():
                    raise SystemExit(f"Missing image referenced by CSV: {image_path}")

                if stop_only and original_class_id != stop_class_id:
                    continue

                target_class_id = 0 if stop_only else original_class_id
                track_id = image_name.split("_", 1)[0]
                records.append(
                    {
                        "image_path": image_path,
                        "width": int(row["Width"]),
                        "height": int(row["Height"]),
                        "x1": float(row["Roi.X1"]),
                        "y1": float(row["Roi.Y1"]),
                        "x2": float(row["Roi.X2"]),
                        "y2": float(row["Roi.Y2"]),
                        "original_class_id": original_class_id,
                        "target_class_id": target_class_id,
                        "track_key": f"{class_dir.name}_{track_id}",
                    }
                )
    if not records:
        raise SystemExit("No matching records found. Check --src / --stop-only settings.")
    return records


def split_tracks(records, val_split, seed):
    tracks = sorted({r["track_key"] for r in records})
    random.seed(seed)
    random.shuffle(tracks)
    n_val = max(1, int(len(tracks) * val_split))
    val_tracks = set(tracks[:n_val])
    return val_tracks


def ensure_layout(dst_root):
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        (dst_root / sub).mkdir(parents=True, exist_ok=True)


def write_dataset(records, dst_root, val_tracks):
    counts = defaultdict(int)
    for record in records:
        split = "val" if record["track_key"] in val_tracks else "train"

        src_image = record["image_path"]
        unique_stem = f"{record['original_class_id']:05d}_{src_image.stem}"
        dst_image = dst_root / "images" / split / f"{unique_stem}.png"
        dst_label = dst_root / "labels" / split / f"{unique_stem}.txt"

        cx, cy, bw, bh = yolo_box(
            record["width"],
            record["height"],
            record["x1"],
            record["y1"],
            record["x2"],
            record["y2"],
        )

        # Convert GTSRB's .ppm source files into .png so YOLOv5 can load them.
        with Image.open(src_image) as im:
            im.save(dst_image)
        dst_label.write_text(
            f"{record['target_class_id']} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}\n"
        )
        counts[split] += 1
    return counts


def write_yaml(dst_root, stop_only, stop_class_id):
    yaml_path = dst_root / "data.yaml"
    if stop_only:
        names = ["stop_sign"]
        note = f"# GTSRB stop-sign-only export from original class {stop_class_id}\n"
    else:
        names = [f"{i:05d}" for i in range(43)]
        note = "# GTSRB all-classes export preserving original class ids 0..42\n"

    yaml_text = (
        f"{note}"
        f"path: {dst_root.resolve()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test:\n"
        f"nc: {len(names)}\n"
        f"names: {names}\n"
    )
    yaml_path.write_text(yaml_text)
    return yaml_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="GTSRB/Training", help="official GTSRB Training folder")
    ap.add_argument("--dst", default="datasets/gtsrb_stop", help="output root")
    ap.add_argument("--val-split", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stop-only", action="store_true",
                    help="keep only the stop-sign class and remap it to class 0")
    ap.add_argument("--stop-class-id", type=int, default=14,
                    help="original GTSRB class id to keep when using --stop-only")
    args = ap.parse_args()

    src_root = Path(args.src)
    dst_root = Path(args.dst)
    if not src_root.exists():
        raise SystemExit(f"Missing source directory: {src_root}")

    ensure_layout(dst_root)
    records = load_records(src_root, args.stop_only, args.stop_class_id)
    val_tracks = split_tracks(records, args.val_split, args.seed)
    counts = write_dataset(records, dst_root, val_tracks)
    yaml_path = write_yaml(dst_root, args.stop_only, args.stop_class_id)

    print(f"Prepared {sum(counts.values())} images into {dst_root}")
    print(f"  train images: {counts['train']}")
    print(f"  val images:   {counts['val']}")
    print(f"  data yaml:    {yaml_path}")


if __name__ == "__main__":
    main()
