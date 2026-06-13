#!/usr/bin/env bash
# 01_install_ros_desktop_full.sh
# Installs ROS Melodic desktop-full on Ubuntu 18.04.
#
# Intended use:
# - VirtualBox / VMware Ubuntu 18.04 development VM
# - Desktop or laptop Ubuntu 18.04 machine
#
# Run with:
#   chmod +x 01_install_ros_desktop_full.sh
#   ./01_install_ros_desktop_full.sh
#
# Do not run with sudo. This script uses sudo internally.

set -euo pipefail

log() {
    echo ""
    echo "==> $*"
}

warn() {
    echo "WARNING: $*" >&2
}

ROS_DISTRO="melodic"

log "Checking Ubuntu version"
UBUNTU_CODENAME="$(lsb_release -cs 2>/dev/null || true)"
if [[ "${UBUNTU_CODENAME}" != "bionic" ]]; then
    warn "This script is designed for Ubuntu 18.04 (bionic)."
    warn "Detected codename: ${UBUNTU_CODENAME:-unknown}"
    read -r -p "Continue anyway? [y/N] " yn
    if [[ ! "${yn}" =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

log "Installing prerequisites"
sudo apt update
sudo apt install -y \
    curl \
    gnupg2 \
    lsb-release \
    ca-certificates \
    software-properties-common

log "Adding ROS apt repository"
sudo sh -c 'echo "deb http://packages.ros.org/ros/ubuntu $(lsb_release -sc) main" > /etc/apt/sources.list.d/ros-latest.list'

log "Adding ROS apt key"
curl -fsSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.asc | sudo apt-key add -

log "Refreshing apt package lists"
sudo apt update

log "Installing ROS ${ROS_DISTRO} desktop-full"
sudo apt install -y \
    ros-${ROS_DISTRO}-desktop-full \
    ros-${ROS_DISTRO}-rqt \
    ros-${ROS_DISTRO}-rqt-common-plugins \
    ros-${ROS_DISTRO}-image-view \
    ros-${ROS_DISTRO}-rqt-image-view \
    ros-${ROS_DISTRO}-rqt-reconfigure

log "Installing rosdep and catkin tooling"
sudo apt install -y \
    python-rosdep \
    python-rosinstall \
    python-rosinstall-generator \
    python-wstool \
    python-catkin-tools \
    build-essential

log "Initializing rosdep"
if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
    sudo rosdep init
fi
rosdep update

log "Adding ROS environment to ~/.bashrc"
if ! grep -q "source /opt/ros/${ROS_DISTRO}/setup.bash" "${HOME}/.bashrc"; then
    echo "source /opt/ros/${ROS_DISTRO}/setup.bash" >> "${HOME}/.bashrc"
fi

if [[ "$(uname -m)" == "aarch64" ]]; then
    if ! grep -q "OPENBLAS_CORETYPE=ARMV8" "${HOME}/.bashrc"; then
        echo "export OPENBLAS_CORETYPE=ARMV8" >> "${HOME}/.bashrc"
    fi
fi

log "Verifying installation"
bash -lc "source /opt/ros/${ROS_DISTRO}/setup.bash && rosversion -d && roscore --help >/dev/null"

echo ""
echo "==============================================="
echo " ROS ${ROS_DISTRO} desktop-full install complete."
echo " Open a new terminal or run:"
echo "   source ~/.bashrc"
echo ""
echo " Quick checks:"
echo "   rosversion -d"
echo "   roscore"
echo "   rqt"
echo "==============================================="
