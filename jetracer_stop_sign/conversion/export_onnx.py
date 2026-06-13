#!/usr/bin/env python3
"""
export_onnx.py
--------------
Exports a YOLOv5 .pt checkpoint to ONNX, ready for TensorRT engine building.

Critical Jetson-Nano-specific choices:
  - opset 12        : highest opset reliably supported by TensorRT 8.2
  - static shapes   : dynamic axes are slower on TRT and unnecessary here
  - simplify=True   : runs onnx-simplifier to collapse fold-able subgraphs

Run on your training PC or any machine with PyTorch installed. The ONNX
file is portable; only the downstream .engine is device-specific.
"""

import argparse
import sys
from pathlib import Path

import torch


def load_yolov5_model(weights_path, device):
    """Load a YOLOv5 checkpoint without needing the full ultralytics repo at runtime."""
    # torch.hub will pull the model definition once and cache it
    model = torch.hub.load(
        "ultralytics/yolov5",
        "custom",
        path=str(weights_path),
        force_reload=False,
        autoshape=False,           # we want the raw model, not the wrapped inference helper
        device=str(device),
    )
    return model


def unwrap_export_model(model):
    """
    torch.hub.load('custom') may return a DetectMultiBackend wrapper.
    For ONNX export we want the underlying PyTorch nn.Module when available.
    """
    inner = getattr(model, "model", None)
    if isinstance(inner, torch.nn.Module):
        return inner
    return model


def configure_for_export(model):
    """
    Match YOLOv5's export.py behavior so Detect returns a single raw output tensor.
    """
    for module in model.modules():
        if module.__class__.__name__ == "Detect":
            module.inplace = True
            module.dynamic = False
            module.export = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True, help="input .pt checkpoint")
    ap.add_argument("--img",     type=int, default=416, help="square input size")
    ap.add_argument("--out",     default="stop_sign.onnx")
    ap.add_argument("--opset",   type=int, default=12)
    ap.add_argument("--device",  default="cuda:0" if torch.cuda.is_available() else "cpu",
                    help="export device, e.g. cpu or cuda:0")
    ap.add_argument("--no-simplify", action="store_true")
    args = ap.parse_args()

    weights = Path(args.weights)
    assert weights.exists(), f"Missing {weights}"
    device = torch.device(args.device)

    print(f"[1/4] Loading {weights} on {device}")
    model = load_yolov5_model(weights, device)
    model = unwrap_export_model(model)
    model.to(device).eval().float()
    configure_for_export(model)

    # Fuse Conv+BN for a cleaner ONNX graph
    fuse_fn = getattr(model, "fuse", None)
    if callable(fuse_fn):
        try:
            model = fuse_fn().to(device).eval().float()
        except Exception as e:
            print(f"  (fuse skipped: {e})")

    print(f"[2/4] Tracing at {args.img}x{args.img}")
    dummy = torch.zeros(1, 3, args.img, args.img, device=device)
    with torch.no_grad():
        out = model(dummy)
    out_tensor = out[0] if isinstance(out, tuple) else out
    print(f"  output type: {type(out)}")
    print(f"  output shape: {tuple(out_tensor.shape)}")

    print(f"[3/4] Exporting to {args.out} (opset {args.opset})")
    torch.onnx.export(
        model,
        dummy,
        args.out,
        verbose=False,
        opset_version=args.opset,
        do_constant_folding=True,
        input_names=["images"],
        output_names=["output"],
        # Static batch=1, static spatial dims. Don't use dynamic_axes on Nano - slower.
    )

    if not args.no_simplify:
        print("[4/4] Simplifying ONNX graph")
        try:
            import onnx
            from onnxsim import simplify
            onnx_model = onnx.load(args.out)
            simplified, ok = simplify(onnx_model)
            assert ok, "onnx-simplifier failed"
            onnx.save(simplified, args.out)
        except ImportError:
            print("  onnxsim not installed - skipping (pip install onnx-simplifier)")
        except Exception as e:
            print(f"  simplify failed: {e} - continuing with non-simplified graph")

    sz_mb = Path(args.out).stat().st_size / (1024 * 1024)
    print(f"Done. {args.out} ({sz_mb:.1f} MB)")


if __name__ == "__main__":
    main()
