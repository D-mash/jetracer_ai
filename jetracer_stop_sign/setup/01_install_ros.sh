#!/usr/bin/env bash
# 01_install_ros.sh
# Installs ROS Melodic on Jetson Nano (Ubuntu 18.04).
# Run with: chmod +x 01_install_ros.sh && ./01_install_ros.sh
# Do NOT run with sudo - the script invokes sudo itself where needed.

set -e

echo "==> Step 1/6: Checking Ubuntu version"
UBUNTU_CODENAME=$(lsb_release -cs)
if [ "$UBUNTU_CODENAME" != "bionic" ]; then
    echo "WARNING: this script targets Ubuntu 18.04 (bionic). You are on '$UBUNTU_CODENAME'."
    echo "If you are on Ubuntu 20.04 (focal), replace 'melodic' with 'noetic' throughout this script."
    read -p "Continue anyway? [y/N] " yn
    [[ ! "$yn" =~ ^[Yy]$ ]] && exit 1
fi

echo "==> Step 2/6: Adding ROS apt source"
sudo sh -c 'echo "deb http://packages.ros.org/ros/ubuntu $(lsb_release -sc) main" \
    > /etc/apt/sources.list.d/ros-latest.list'

# Use the ROS package signing key (mirror in case keyserver is down)
sudo apt install -y curl
curl -sSL 'https://raw.githubusercontent.com/ros/rosdistro/master/ros.asc' | sudo apt-key add -

echo "==> Step 3/6: apt update"
sudo apt update

echo "==> Step 4/6: Installing ROS Melodic base (~600 MB, will take a while on first run)"
# ros-base is enough for headless robot use; no need for the full desktop stack on the Nano.
sudo apt install -y ros-melodic-ros-base \
    ros-melodic-image-transport \
    ros-melodic-vision-msgs \
    ros-melodic-sensor-msgs \
    ros-melodic-geometry-msgs \
    ros-melodic-std-msgs

echo "==> Step 5/6: Installing rosdep, rosinstall, catkin tools"
sudo apt install -y python-rosdep python-rosinstall python-rosinstall-generator \
    python-wstool build-essential python-catkin-tools

if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
    sudo rosdep init
fi
rosdep update

echo "==> Step 6/6: Sourcing ROS in ~/.bashrc"
if ! grep -q "source /opt/ros/melodic/setup.bash" ~/.bashrc; then
    echo "source /opt/ros/melodic/setup.bash" >> ~/.bashrc
fi

# Numpy ARM workaround - prevents 'Illegal instruction' on the Nano
if ! grep -q "OPENBLAS_CORETYPE=ARMV8" ~/.bashrc; then
    echo "export OPENBLAS_CORETYPE=ARMV8" >> ~/.bashrc
fi

echo ""
echo "==============================================="
echo " ROS Melodic install complete."
echo " Open a NEW terminal (or run: source ~/.bashrc)"
echo " then verify with:   roscore"
echo "==============================================="
