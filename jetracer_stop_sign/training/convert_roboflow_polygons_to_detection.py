#!/usr/bin/env python3
"""
convert_roboflow_polygons_to_detection.py
-----------------------------------------
Convert a Roboflow YOLO export that contains segmentation polygons into a
YOLO detection dataset with bounding boxes.

Input layout:
  dataset/
    train/images
    train/labels
    valid/images
    valid/labels
    test/images
    test/labels
    data.yaml

Output layout:
  dataset_det/
    train/images
    train/labels
    valid/images
    valid/labels
    test/images
    test/labels
    data.yaml

Each polygon label line:
  class_id x1 y1 x2 y2 ... xn yn

is converted into a YOLO detection box:
  class_id cx cy w h
"""

import argparse
import shutil
from pathlib import Path


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS = ("train", "valid", "test")


def clamp01(value):
    return max(0.0, min(1.0, value))


def parse_label_line(line, line_no, label_path):
    parts = line.strip().split()
    if not parts:
        return None

    cls = parts[0]
    if len(parts) == 5:
        try:
            cx, cy, w, h = [float(v) for v in parts[1:]]
        except ValueError as exc:
            raise ValueError(f"{label_path}:{line_no}: bad detection values") from exc
        x1 = clamp01(cx - w / 2.0)
        y1 = clamp01(cy - h / 2.0)
        x2 = clamp01(cx + w / 2.0)
        y2 = clamp01(cy + h / 2.0)
        w = max(0.0, x2 - x1)
        h = max(0.0, y2 - y1)
        if w == 0.0 or h == 0.0:
            return None
        cx = (x1 + x2) / 2.0
        cy = (y1 + y2) / 2.0
        return f"{cls} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"

    coords = parts[1:]
    if len(coords) < 6 or len(coords) % 2 != 0:
        raise ValueError(
            f"{label_path}:{line_no}: expected polygon with even x/y pairs, got {len(coords)} values"
        )

    try:
        floats = [float(v) for v in coords]
    except ValueError as exc:
        raise ValueError(f"{label_path}:{line_no}: bad polygon values") from exc

    xs = [clamp01(v) for v in floats[0::2]]
    ys = [clamp01(v) for v in floats[1::2]]

    x1, x2 = clamp01(min(xs)), clamp01(max(xs))
    y1, y2 = clamp01(min(ys)), clamp01(max(ys))
    w = max(0.0, x2 - x1)
    h = max(0.0, y2 - y1)
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0

    if w == 0.0 or h == 0.0:
        return None

    return f"{cls} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"


def convert_label_file(src_label, dst_label):
    converted = []
    with src_label.open() as f:
        for line_no, line in enumerate(f, start=1):
            parsed = parse_label_line(line, line_no, src_label)
            if parsed is not None:
                converted.append(parsed)
    dst_label.write_text("\n".join(converted) + ("\n" if converted else ""))
    return len(converted)


def copy_split(src_root, dst_root, split):
    src_images = src_root / split / "images"
    src_labels = src_root / split / "labels"
    dst_images = dst_root / split / "images"
    dst_labels = dst_root / split / "labels"

    dst_images.mkdir(parents=True, exist_ok=True)
    dst_labels.mkdir(parents=True, exist_ok=True)

    image_count = 0
    label_count = 0
    object_count = 0

    for image_path in sorted(src_images.iterdir()):
        if image_path.is_file() and image_path.suffix.lower() in IMAGE_EXTS:
            shutil.copy2(image_path, dst_images / image_path.name)
            image_count += 1

    for label_path in sorted(src_labels.glob("*.txt")):
        label_count += 1
        object_count += convert_label_file(label_path, dst_labels / label_path.name)

    return image_count, label_count, object_count


def write_data_yaml(src_root, dst_root):
    src_yaml = src_root / "data.yaml"
    names = "['stop sign']"
    nc = 1

    if src_yaml.exists():
        lines = src_yaml.read_text().splitlines()
        for line in lines:
            if line.startswith("nc:"):
                nc = int(line.split(":", 1)[1].strip())
            elif line.startswith("names:"):
                names = line.split(":", 1)[1].strip()

    (dst_root / "data.yaml").write_text(
        f"path: {dst_root.resolve()}\n"
        "train: train/images\n"
        "val: valid/images\n"
        "test: test/images\n\n"
        f"nc: {nc}\n"
        f"names: {names}\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="Roboflow export root")
    ap.add_argument("--dst", required=True, help="Output YOLO detection dataset root")
    args = ap.parse_args()

    src_root = Path(args.src)
    dst_root = Path(args.dst)
    if not src_root.exists():
        raise SystemExit(f"Missing source dataset: {src_root}")

    if dst_root.exists():
        shutil.rmtree(dst_root)
    dst_root.mkdir(parents=True, exist_ok=True)

    totals = {"images": 0, "labels": 0, "objects": 0}
    for split in SPLITS:
        if not (src_root / split).exists():
            continue
        images, labels, objects = copy_split(src_root, dst_root, split)
        totals["images"] += images
        totals["labels"] += labels
        totals["objects"] += objects
        print(f"{split}: images={images} labels={labels} objects={objects}")

    write_data_yaml(src_root, dst_root)
    print(f"wrote: {dst_root / 'data.yaml'}")
    print(
        "total: "
        f"images={totals['images']} labels={totals['labels']} objects={totals['objects']}"
    )


if __name__ == "__main__":
    main()
