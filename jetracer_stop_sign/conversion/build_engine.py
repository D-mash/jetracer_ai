#!/usr/bin/env python3
"""
build_engine.py
---------------
Builds a TensorRT engine from an ONNX file.  MUST be run on the same
Jetson Nano where the engine will be deployed - engines are tied to the
specific GPU architecture, CUDA / TRT version, and driver.

Typical Nano flow:
    python3 build_engine.py --onnx stop_sign.onnx \
                            --out  stop_sign_fp16.engine \
                            --fp16

This step usually takes 5-15 minutes on a Nano (TensorRT is profiling
kernels and tactics). After it succeeds the engine loads in <1s at runtime.

Make sure the 8GB swap file is enabled before running - the builder can
peak at ~3 GB RAM and the Nano only has 4 GB physical.
"""

import argparse
import sys
from pathlib import Path

import tensorrt as trt

try:
    import pycuda.autoinit  # noqa: F401  (side-effect: initializes a CUDA context)
    PYCUDA_STATUS = "ok"
except Exception as e:  # pragma: no cover - environment-specific
    PYCUDA_STATUS = f"unavailable ({e})"


TRT_LOGGER = trt.Logger(trt.Logger.INFO)


def set_workspace_limit(config, workspace_mb: int):
    workspace_bytes = int(workspace_mb) * (1 << 20)
    if hasattr(config, "set_memory_pool_limit") and hasattr(trt, "MemoryPoolType"):
        config.set_memory_pool_limit(trt.MemoryPoolType.WORKSPACE, workspace_bytes)
    else:
        # TensorRT 8.2 on JetPack still supports this older property.
        config.max_workspace_size = workspace_bytes


def set_tactic_sources(config, mode: str):
    if mode == "default":
        return

    sources = 0
    if mode == "cublas":
        sources |= 1 << int(trt.TacticSource.CUBLAS)
        if hasattr(trt.TacticSource, "CUBLAS_LT"):
            try:
                sources |= 1 << int(trt.TacticSource.CUBLAS_LT)
            except Exception:
                pass
    else:
        raise ValueError(f"Unsupported tactic source mode: {mode}")

    ok = config.set_tactic_sources(sources)
    if not ok:
        raise RuntimeError(f"Failed to set tactic sources for mode '{mode}'")


def build_engine_once(onnx_path: Path, engine_path: Path, fp16: bool, workspace_mb: int, tactic_mode: str):
    print(f"[0/4] CUDA context init via PyCUDA: {PYCUDA_STATUS}")
    builder = trt.Builder(TRT_LOGGER)
    network_flags = 1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH)
    network = builder.create_network(network_flags)
    parser  = trt.OnnxParser(network, TRT_LOGGER)

    print(f"[1/4] Parsing {onnx_path}")
    with open(onnx_path, "rb") as f:
        if not parser.parse(f.read()):
            for i in range(parser.num_errors):
                print("  ", parser.get_error(i))
            raise RuntimeError("ONNX parse failed")

    config = builder.create_builder_config()
    # Workspace is the scratch pool TRT uses while profiling tactics.
    # On Jetson Nano, smaller limits can avoid cuDNN tactic failures during build.
    set_workspace_limit(config, workspace_mb)
    set_tactic_sources(config, tactic_mode)
    print(f"[2/4] Workspace limit: {workspace_mb} MiB")
    print(f"       Tactic sources: {tactic_mode}")

    if fp16:
        if not builder.platform_has_fast_fp16:
            print("WARN: platform reports no fast FP16 - proceeding anyway")
        config.set_flag(trt.BuilderFlag.FP16)
        print("       FP16 precision enabled")
    else:
        print("       FP32 precision")

    # Log the network input/output for sanity
    for i in range(network.num_inputs):
        t = network.get_input(i)
        print(f"  input  [{i}] {t.name}  shape={t.shape}  dtype={t.dtype}")
    for i in range(network.num_outputs):
        t = network.get_output(i)
        print(f"  output [{i}] {t.name}  shape={t.shape}  dtype={t.dtype}")

    print("[3/4] Building serialized engine - this takes a few minutes on Jetson Nano")
    serialized = builder.build_serialized_network(network, config)
    if serialized is None:
        raise RuntimeError("Engine build returned None - check logs above for errors")

    print(f"[4/4] Writing engine to {engine_path}")
    with open(engine_path, "wb") as f:
        f.write(serialized)

    mb = engine_path.stat().st_size / (1024 * 1024)
    print(f"Done. {engine_path} ({mb:.1f} MB)")


def parse_retry_workspaces(csv_text: str):
    values = []
    for chunk in csv_text.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        values.append(int(chunk))
    return values


def parse_retry_tactic_modes(csv_text: str):
    values = []
    for chunk in csv_text.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        values.append(chunk)
    return values


def build_engine(onnx_path: Path, engine_path: Path, fp16: bool, workspace_mb: int, tactic_mode: str,
                 retry_workspaces, retry_tactic_modes):
    tried = []
    workspaces = [workspace_mb] + [w for w in retry_workspaces if w != workspace_mb]
    tactic_modes = []
    for mode in [tactic_mode] + retry_tactic_modes:
        if mode not in tactic_modes:
            tactic_modes.append(mode)

    last_error = None
    total_attempts = len(workspaces) * len(tactic_modes)
    attempt_idx = 0
    for tactic_mode in tactic_modes:
        for ws in workspaces:
            attempt_idx += 1
            print(f"\n=== Build attempt {attempt_idx}/{total_attempts}: "
                  f"workspace={ws} MiB, precision={'FP16' if fp16 else 'FP32'}, "
                  f"tactics={tactic_mode} ===")
            tried.append(f"{ws}MiB/{tactic_mode}")
            try:
                build_engine_once(onnx_path, engine_path, fp16, ws, tactic_mode)
                return
            except Exception as e:
                last_error = e
                print(f"Build attempt failed at workspace {ws} MiB with tactics={tactic_mode}: {e}")

    tried_str = ", ".join(str(x) for x in tried)
    raise RuntimeError(
        "Engine build failed for all workspace settings tried: "
        f"{tried_str}. Last error: {last_error}"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--onnx", required=True)
    ap.add_argument("--out",  required=True)
    ap.add_argument("--fp16", action="store_true",
                    help="enable FP16 mode (~2-3x faster on Nano, recommended)")
    ap.add_argument("--workspace-mb", type=int, default=128,
                    help="Initial TRT workspace in MB. Smaller values are often safer on Nano.")
    ap.add_argument("--tactic-mode", default="cublas",
                    help="Initial tactic source mode. Supported: default, cublas")
    ap.add_argument("--retry-workspaces", default="64",
                    help="Comma-separated extra workspace sizes to try if the first build fails.")
    ap.add_argument("--retry-tactic-modes", default="default",
                    help="Comma-separated extra tactic source modes to try after the initial mode. "
                         "Supported: cublas")
    args = ap.parse_args()

    onnx_path   = Path(args.onnx)
    engine_path = Path(args.out)
    assert onnx_path.exists(), f"Missing {onnx_path}"

    retry_workspaces = parse_retry_workspaces(args.retry_workspaces)
    retry_tactic_modes = parse_retry_tactic_modes(args.retry_tactic_modes)
    build_engine(
        onnx_path,
        engine_path,
        args.fp16,
        args.workspace_mb,
        args.tactic_mode,
        retry_workspaces,
        retry_tactic_modes,
    )


if __name__ == "__main__":
    main()
