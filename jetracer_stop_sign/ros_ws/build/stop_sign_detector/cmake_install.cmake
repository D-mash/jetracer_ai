# Install script for directory: /home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector

# Set the install prefix
if(NOT DEFINED CMAKE_INSTALL_PREFIX)
  set(CMAKE_INSTALL_PREFIX "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/install")
endif()
string(REGEX REPLACE "/$" "" CMAKE_INSTALL_PREFIX "${CMAKE_INSTALL_PREFIX}")

# Set the install configuration name.
if(NOT DEFINED CMAKE_INSTALL_CONFIG_NAME)
  if(BUILD_TYPE)
    string(REGEX REPLACE "^[^A-Za-z0-9_]+" ""
           CMAKE_INSTALL_CONFIG_NAME "${BUILD_TYPE}")
  else()
    set(CMAKE_INSTALL_CONFIG_NAME "")
  endif()
  message(STATUS "Install configuration: \"${CMAKE_INSTALL_CONFIG_NAME}\"")
endif()

# Set the component getting installed.
if(NOT CMAKE_INSTALL_COMPONENT)
  if(COMPONENT)
    message(STATUS "Install component: \"${COMPONENT}\"")
    set(CMAKE_INSTALL_COMPONENT "${COMPONENT}")
  else()
    set(CMAKE_INSTALL_COMPONENT)
  endif()
endif()

# Install shared libraries without execute permission?
if(NOT DEFINED CMAKE_INSTALL_SO_NO_EXE)
  set(CMAKE_INSTALL_SO_NO_EXE "1")
endif()

# Is this installation the result of a crosscompile?
if(NOT DEFINED CMAKE_CROSSCOMPILING)
  set(CMAKE_CROSSCOMPILING "FALSE")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/msg" TYPE FILE FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/cmake" TYPE FILE FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/stop_sign_detector-msg-paths.cmake")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/include" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/devel/include/stop_sign_detector")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/roseus/ros" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/devel/share/roseus/ros/stop_sign_detector")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/common-lisp/ros" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/devel/share/common-lisp/ros/stop_sign_detector")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/gennodejs/ros" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/devel/share/gennodejs/ros/stop_sign_detector")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  execute_process(COMMAND "/usr/bin/python2" -m compileall "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/devel/lib/python2.7/dist-packages/stop_sign_detector")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/python2.7/dist-packages" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/devel/lib/python2.7/dist-packages/stop_sign_detector")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/pkgconfig" TYPE FILE FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/stop_sign_detector.pc")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/cmake" TYPE FILE FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/stop_sign_detector-msg-extras.cmake")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/cmake" TYPE FILE FILES
    "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/stop_sign_detectorConfig.cmake"
    "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/stop_sign_detectorConfig-version.cmake"
    )
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector" TYPE FILE FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/package.xml")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/camera_node.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/detector_node.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/detector_node_onnx.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/controller_node.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/cmd_vel_driver_node.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/cmd_vel_stop_gate_node.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/lib/stop_sign_detector" TYPE PROGRAM FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/build/stop_sign_detector/catkin_generated/installspace/dashboard_server.py")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/launch" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/launch/")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/config" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/config/")
endif()

if("x${CMAKE_INSTALL_COMPONENT}x" STREQUAL "xUnspecifiedx" OR NOT CMAKE_INSTALL_COMPONENT)
  file(INSTALL DESTINATION "${CMAKE_INSTALL_PREFIX}/share/stop_sign_detector/web" TYPE DIRECTORY FILES "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/web/")
endif()

