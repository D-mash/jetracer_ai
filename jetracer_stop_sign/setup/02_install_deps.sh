#!/usr/bin/env bash
# 02_install_deps.sh
# Installs runtime dependencies for the JetRacer stop-sign project.
#
# Assumptions:
# - ROS Melodic is already installed (see setup/01_install_ros.sh)
# - Target platform is Jetson Nano / Ubuntu 18.04
#
# Notes:
# - The current recommended runtime path is ONNX Runtime, not TensorRT.
# - TensorRT / PyCUDA extras can still be installed by setting:
#     INSTALL_TENSORRT_DEPS=1 ./02_install_deps.sh

set -euo pipefail

log() {
    echo ""
    echo "==> $*"
}

warn() {
    echo "WARNING: $*" >&2
}

have_apt_pkg() {
    apt-cache show "$1" >/dev/null 2>&1
}

install_optional_apt_pkg() {
    local pkg="$1"
    if have_apt_pkg "$pkg"; then
        sudo apt install -y "$pkg"
    else
        warn "Skipping unavailable apt package: $pkg"
    fi
}

CUDA_ROOT=""
CUDA_INCLUDE_DIR=""
CUDA_LIB_DIR=""

detect_cuda_layout() {
    local candidate
    for candidate in /usr/local/cuda /usr/local/cuda-* /usr; do
        if [[ -f "${candidate}/include/cuda.h" ]]; then
            CUDA_ROOT="${candidate}"
            CUDA_INCLUDE_DIR="${candidate}/include"
            if [[ -d "${candidate}/lib64" ]]; then
                CUDA_LIB_DIR="${candidate}/lib64"
            elif [[ -d "${candidate}/lib" ]]; then
                CUDA_LIB_DIR="${candidate}/lib"
            fi
            return 0
        fi

        if [[ -f "${candidate}/targets/aarch64-linux/include/cuda.h" ]]; then
            CUDA_ROOT="${candidate}"
            CUDA_INCLUDE_DIR="${candidate}/targets/aarch64-linux/include"
            if [[ -d "${candidate}/targets/aarch64-linux/lib" ]]; then
                CUDA_LIB_DIR="${candidate}/targets/aarch64-linux/lib"
            elif [[ -d "${candidate}/targets/aarch64-linux/lib/stubs" ]]; then
                CUDA_LIB_DIR="${candidate}/targets/aarch64-linux/lib/stubs"
            fi
            return 0
        fi
    done
    return 1
}

log "Checking Ubuntu release"
UBUNTU_CODENAME="$(lsb_release -cs 2>/dev/null || true)"
if [[ -n "${UBUNTU_CODENAME}" && "${UBUNTU_CODENAME}" != "bionic" ]]; then
    warn "This script targets Ubuntu 18.04 (bionic) / ROS Melodic. Current codename: ${UBUNTU_CODENAME}"
fi

log "Updating apt package lists"
sudo apt update

log "Installing base OS and Python runtime packages"
sudo apt install -y \
    git \
    curl \
    wget \
    ca-certificates \
    gnupg2 \
    lsb-release \
    software-properties-common \
    build-essential \
    net-tools \
    iproute2 \
    i2c-tools \
    wireless-tools \
    python3-pip \
    python3-dev \
    python3-setuptools \
    python3-wheel \
    python3-numpy \
    python3-opencv \
    python3-smbus \
    python3-gi \
    python3-gst-1.0 \
    python3-rospkg \
    python3-yaml \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good

log "Installing ROS runtime packages used by this project"
sudo apt install -y \
    ros-melodic-gscam \
    ros-melodic-image-transport \
    ros-melodic-compressed-image-transport \
    ros-melodic-image-view \
    ros-melodic-rqt-image-view \
    ros-melodic-rqt-reconfigure \
    ros-melodic-tf \
    ros-melodic-robot-pose-ekf \
    ros-melodic-dynamic-reconfigure

log "Upgrading Python packaging tools"
python3 -m pip install --user --upgrade pip setuptools wheel Cython

log "Installing ONNX Runtime (preferred Jetson inference path)"
python3 -m pip install --user onnxruntime==1.8.1

if [[ "${INSTALL_TENSORRT_DEPS:-0}" == "1" ]]; then
    log "Installing optional TensorRT / PyCUDA dependencies"
    install_optional_apt_pkg python3-libnvinfer
    if ! detect_cuda_layout; then
        warn "Skipping PyCUDA install because cuda.h was not found."
        warn "This usually means the Jetson was reflashed without the full JetPack/CUDA toolkit."
        warn "Checked paths included:"
        warn "  /usr/local/cuda/include/cuda.h"
        warn "  /usr/local/cuda/targets/aarch64-linux/include/cuda.h"
        warn "  /usr/local/cuda-*/include/cuda.h"
        warn "  /usr/local/cuda-*/targets/aarch64-linux/include/cuda.h"
        warn "For this project, TensorRT is optional. ONNX Runtime is the recommended path."
    else
        log "Found CUDA root: ${CUDA_ROOT}"
        log "Using CUDA include dir: ${CUDA_INCLUDE_DIR}"
        if [[ -n "${CUDA_LIB_DIR}" ]]; then
            log "Using CUDA library dir: ${CUDA_LIB_DIR}"
        fi
        export CUDA_ROOT
        export CUDA_INC_DIR="${CUDA_INCLUDE_DIR}"
        export PATH="${CUDA_ROOT}/bin:${PATH}"
        export CPATH="${CUDA_INCLUDE_DIR}:${CPATH:-}"
        export CPLUS_INCLUDE_PATH="${CUDA_INCLUDE_DIR}:${CPLUS_INCLUDE_PATH:-}"
        export C_INCLUDE_PATH="${CUDA_INCLUDE_DIR}:${C_INCLUDE_PATH:-}"
        export CPPFLAGS="-I${CUDA_INCLUDE_DIR} ${CPPFLAGS:-}"
        export CFLAGS="-I${CUDA_INCLUDE_DIR} ${CFLAGS:-}"
        export CXXFLAGS="-I${CUDA_INCLUDE_DIR} ${CXXFLAGS:-}"
        if [[ -n "${CUDA_LIB_DIR}" ]]; then
            export LIBRARY_PATH="${CUDA_LIB_DIR}:${LIBRARY_PATH:-}"
            export LD_LIBRARY_PATH="${CUDA_LIB_DIR}:${LD_LIBRARY_PATH:-}"
            export LDFLAGS="-L${CUDA_LIB_DIR} ${LDFLAGS:-}"
        fi
        if ! command -v nvcc >/dev/null 2>&1; then
            warn "Skipping PyCUDA install because nvcc was not found in PATH."
            warn "Checked CUDA root: ${CUDA_ROOT}"
            warn "Expected compiler location: ${CUDA_ROOT}/bin/nvcc"
            warn "This usually means the CUDA toolkit compiler packages are not installed on the Jetson."
            warn "For this project, TensorRT/PyCUDA are optional. ONNX Runtime is the recommended path."
        else
            python3 -m pip install --user --no-build-isolation pycuda
        fi
    fi
else
    log "Skipping optional TensorRT / PyCUDA dependencies"
    echo "    Set INSTALL_TENSORRT_DEPS=1 to install them as well."
fi

log "Verifying Python runtime imports"
python3 - <<'PY2'
import sys
print(f"Python:      {sys.version.split()[0]}")

import numpy
print(f"NumPy:       {numpy.__version__}")

import cv2
print(f"OpenCV:      {cv2.__version__}")

import onnxruntime as ort
print(f"ONNXRuntime: {ort.__version__}")
print(f"ORT prov:    {ort.get_available_providers()}")

import rospkg
print(f"rospkg:      {rospkg.__version__}")
PY2

if [[ -f /opt/ros/melodic/setup.bash ]]; then
    log "Verifying ROS package visibility"
    bash -lc 'source /opt/ros/melodic/setup.bash && rospack find gscam >/dev/null && echo "ROS package check: ok"'
else
    warn "/opt/ros/melodic/setup.bash not found. Run setup/01_install_ros.sh first."
fi

if [[ "${INSTALL_TENSORRT_DEPS:-0}" == "1" ]]; then
    log "Verifying optional TensorRT / CUDA imports"
    python3 - <<'PY3'
try:
    import tensorrt as trt
    print(f"TensorRT:    {trt.__version__}")
except Exception as exc:
    print(f"TensorRT:    unavailable ({exc})")

try:
    import pycuda.driver as cuda
    cuda.init()
    print(f"CUDA device: {cuda.Device(0).name()}")
except Exception as exc:
    print(f"PyCUDA:      unavailable ({exc})")
PY3
fi

echo ""
echo "==============================================="
echo " Runtime dependency install complete."
echo " Recommended next step:"
echo "   cd ~/jetrace_ai/jetracer_stop_sign/ros_ws"
echo "   source /opt/ros/melodic/setup.bash"
echo "   catkin_make"
echo "   source devel/setup.bash"
echo "==============================================="
