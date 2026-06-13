cmake_minimum_required(VERSION 3.0.2)
project(stop_sign_detector)

find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  sensor_msgs
  geometry_msgs
  message_generation
)

## Custom message: detection result for one frame
add_message_files(
  FILES
  StopSignDetection.msg
)

generate_messages(
  DEPENDENCIES
  std_msgs
)

catkin_package(
  CATKIN_DEPENDS rospy std_msgs sensor_msgs geometry_msgs message_runtime
)

## Mark Python scripts executable on install
catkin_install_python(PROGRAMS
  scripts/camera_node.py
  scripts/detector_node.py
  scripts/detector_node_onnx.py
  scripts/controller_node.py
  scripts/cmd_vel_driver_node.py
  scripts/cmd_vel_stop_gate_node.py
  scripts/dashboard_server.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

## Install launch files and configs
install(DIRECTORY launch/
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/launch
)
install(DIRECTORY config/
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/config
)
install(DIRECTORY web/
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/web
)
