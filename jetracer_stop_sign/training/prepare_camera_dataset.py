#!/usr/bin/env python3
"""
prepare_camera_dataset.py
-------------------------
Package labeled Jetson camera frames into a YOLOv5/YOLOv8 detection dataset.

Accepted source layouts:
  1. Labels next to each image:
       session_01/frame_00001.jpg
       session_01/frame_00001.txt

  2. Images/labels split under one root:
       source/images/session_01/frame_00001.jpg
       source/labels/session_01/frame_00001.txt

Missing labels are treated as an error unless --allow-negatives is used.
With --allow-negatives, missing labels become empty .txt files, which is useful
for background-only frames.

Example:
  python prepare_camera_dataset.py \
    --src ./camera_frames_labeled \
    --dst ./datasets/camera_stop \
    --allow-negatives
"""

import argparse
import random
import shutil
from pathlib import Path


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}


def find_images(src_root):
    images = []
    for path in sorted(src_root.rglob("*")):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
            images.append(path)
    if not images:
        raise SystemExit(f"No images found under {src_root}")
    return images


def maybe_relative_to(path, root):
    try:
        return path.relative_to(root)
    except ValueError:
        return None


def find_label_path(src_root, image_path):
    candidates = []

    # Same-folder labelImg style.
    candidates.append(image_path.with_suffix(".txt"))

    # source/images/... -> source/labels/...
    images_root = src_root / "images"
    rel_from_images = maybe_relative_to(image_path, images_root)
    if rel_from_images is not None:
        candidates.append((src_root / "labels" / rel_from_images).with_suffix(".txt"))

    # Generic mirrored tree under labels/.
    rel_from_root = image_path.relative_to(src_root)
    candidates.append((src_root / "labels" / rel_from_root).with_suffix(".txt"))

    for cand in candidates:
        if cand.exists():
            return cand
    return None


def ensure_layout(dst_root):
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        (dst_root / sub).mkdir(parents=True, exist_ok=True)


def write_yaml(dst_root):
    yaml_path = dst_root / "data.yaml"
    yaml_path.write_text(
        "# Jetson camera scene dataset for stop-sign detection\n"
        f"path: {dst_root.resolve()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test:\n"
        "nc: 1\n"
        "names: ['stop_sign']\n"
    )
    return yaml_path


def package_dataset(images, src_root, dst_root, val_split, seed, allow_negatives):
    random.seed(seed)
    images = images[:]
    random.shuffle(images)
    n_val = max(1, int(len(images) * val_split))
    val_set = set(images[:n_val])

    copied = {"train": 0, "val": 0}
    empty_labels = 0

    for image_path in images:
        split = "val" if image_path in val_set else "train"
        label_path = find_label_path(src_root, image_path)
        if label_path is None and not allow_negatives:
            raise SystemExit(
                f"Missing label for {image_path}\n"
                "Add the .txt file or rerun with --allow-negatives to treat it as background-only."
            )

        rel = image_path.relative_to(src_root)
        stem = "__".join(rel.with_suffix("").parts)
        dst_image = dst_root / "images" / split / f"{stem}{image_path.suffix.lower()}"
        dst_label = dst_root / "labels" / split / f"{stem}.txt"

        shutil.copy2(image_path, dst_image)
        if label_path is not None:
            shutil.copy2(label_path, dst_label)
        else:
            dst_label.write_text("")
            empty_labels += 1

        copied[split] += 1

    return copied, empty_labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="camera_frames_labeled")
    ap.add_argument("--dst", default="datasets/camera_stop")
    ap.add_argument("--val-split", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--allow-negatives", action="store_true")
    args = ap.parse_args()

    src_root = Path(args.src)
    dst_root = Path(args.dst)
    if not src_root.exists():
        raise SystemExit(f"Missing source directory: {src_root}")
    if not 0.0 < args.val_split < 1.0:
        raise SystemExit("--val-split must be between 0 and 1")

    images = find_images(src_root)
    ensure_layout(dst_root)
    copied, empty_labels = package_dataset(
        images,
        src_root,
        dst_root,
        args.val_split,
        args.seed,
        args.allow_negatives,
    )
    yaml_path = write_yaml(dst_root)

    print(f"Prepared {sum(copied.values())} images into {dst_root}")
    print(f"  train images: {copied['train']}")
    print(f"  val images:   {copied['val']}")
    print(f"  empty labels: {empty_labels}")
    print(f"  data yaml:    {yaml_path}")


if __name__ == "__main__":
    main()
