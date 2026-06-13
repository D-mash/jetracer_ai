# generated from genmsg/cmake/pkg-genmsg.cmake.em

message(STATUS "stop_sign_detector: 1 messages, 0 services")

set(MSG_I_FLAGS "-Istop_sign_detector:/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg;-Istd_msgs:/opt/ros/melodic/share/std_msgs/cmake/../msg")

# Find all generators
find_package(gencpp REQUIRED)
find_package(geneus REQUIRED)
find_package(genlisp REQUIRED)
find_package(gennodejs REQUIRED)
find_package(genpy REQUIRED)

add_custom_target(stop_sign_detector_generate_messages ALL)

# verify that message/service dependencies have not changed since configure



get_filename_component(_filename "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" NAME_WE)
add_custom_target(_stop_sign_detector_generate_messages_check_deps_${_filename}
  COMMAND ${CATKIN_ENV} ${PYTHON_EXECUTABLE} ${GENMSG_CHECK_DEPS_SCRIPT} "stop_sign_detector" "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" "std_msgs/Header"
)

#
#  langs = gencpp;geneus;genlisp;gennodejs;genpy
#

### Section generating for lang: gencpp
### Generating Messages
_generate_msg_cpp(stop_sign_detector
  "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg"
  "${MSG_I_FLAGS}"
  "/opt/ros/melodic/share/std_msgs/cmake/../msg/Header.msg"
  ${CATKIN_DEVEL_PREFIX}/${gencpp_INSTALL_DIR}/stop_sign_detector
)

### Generating Services

### Generating Module File
_generate_module_cpp(stop_sign_detector
  ${CATKIN_DEVEL_PREFIX}/${gencpp_INSTALL_DIR}/stop_sign_detector
  "${ALL_GEN_OUTPUT_FILES_cpp}"
)

add_custom_target(stop_sign_detector_generate_messages_cpp
  DEPENDS ${ALL_GEN_OUTPUT_FILES_cpp}
)
add_dependencies(stop_sign_detector_generate_messages stop_sign_detector_generate_messages_cpp)

# add dependencies to all check dependencies targets
get_filename_component(_filename "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" NAME_WE)
add_dependencies(stop_sign_detector_generate_messages_cpp _stop_sign_detector_generate_messages_check_deps_${_filename})

# target for backward compatibility
add_custom_target(stop_sign_detector_gencpp)
add_dependencies(stop_sign_detector_gencpp stop_sign_detector_generate_messages_cpp)

# register target for catkin_package(EXPORTED_TARGETS)
list(APPEND ${PROJECT_NAME}_EXPORTED_TARGETS stop_sign_detector_generate_messages_cpp)

### Section generating for lang: geneus
### Generating Messages
_generate_msg_eus(stop_sign_detector
  "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg"
  "${MSG_I_FLAGS}"
  "/opt/ros/melodic/share/std_msgs/cmake/../msg/Header.msg"
  ${CATKIN_DEVEL_PREFIX}/${geneus_INSTALL_DIR}/stop_sign_detector
)

### Generating Services

### Generating Module File
_generate_module_eus(stop_sign_detector
  ${CATKIN_DEVEL_PREFIX}/${geneus_INSTALL_DIR}/stop_sign_detector
  "${ALL_GEN_OUTPUT_FILES_eus}"
)

add_custom_target(stop_sign_detector_generate_messages_eus
  DEPENDS ${ALL_GEN_OUTPUT_FILES_eus}
)
add_dependencies(stop_sign_detector_generate_messages stop_sign_detector_generate_messages_eus)

# add dependencies to all check dependencies targets
get_filename_component(_filename "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" NAME_WE)
add_dependencies(stop_sign_detector_generate_messages_eus _stop_sign_detector_generate_messages_check_deps_${_filename})

# target for backward compatibility
add_custom_target(stop_sign_detector_geneus)
add_dependencies(stop_sign_detector_geneus stop_sign_detector_generate_messages_eus)

# register target for catkin_package(EXPORTED_TARGETS)
list(APPEND ${PROJECT_NAME}_EXPORTED_TARGETS stop_sign_detector_generate_messages_eus)

### Section generating for lang: genlisp
### Generating Messages
_generate_msg_lisp(stop_sign_detector
  "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg"
  "${MSG_I_FLAGS}"
  "/opt/ros/melodic/share/std_msgs/cmake/../msg/Header.msg"
  ${CATKIN_DEVEL_PREFIX}/${genlisp_INSTALL_DIR}/stop_sign_detector
)

### Generating Services

### Generating Module File
_generate_module_lisp(stop_sign_detector
  ${CATKIN_DEVEL_PREFIX}/${genlisp_INSTALL_DIR}/stop_sign_detector
  "${ALL_GEN_OUTPUT_FILES_lisp}"
)

add_custom_target(stop_sign_detector_generate_messages_lisp
  DEPENDS ${ALL_GEN_OUTPUT_FILES_lisp}
)
add_dependencies(stop_sign_detector_generate_messages stop_sign_detector_generate_messages_lisp)

# add dependencies to all check dependencies targets
get_filename_component(_filename "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" NAME_WE)
add_dependencies(stop_sign_detector_generate_messages_lisp _stop_sign_detector_generate_messages_check_deps_${_filename})

# target for backward compatibility
add_custom_target(stop_sign_detector_genlisp)
add_dependencies(stop_sign_detector_genlisp stop_sign_detector_generate_messages_lisp)

# register target for catkin_package(EXPORTED_TARGETS)
list(APPEND ${PROJECT_NAME}_EXPORTED_TARGETS stop_sign_detector_generate_messages_lisp)

### Section generating for lang: gennodejs
### Generating Messages
_generate_msg_nodejs(stop_sign_detector
  "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg"
  "${MSG_I_FLAGS}"
  "/opt/ros/melodic/share/std_msgs/cmake/../msg/Header.msg"
  ${CATKIN_DEVEL_PREFIX}/${gennodejs_INSTALL_DIR}/stop_sign_detector
)

### Generating Services

### Generating Module File
_generate_module_nodejs(stop_sign_detector
  ${CATKIN_DEVEL_PREFIX}/${gennodejs_INSTALL_DIR}/stop_sign_detector
  "${ALL_GEN_OUTPUT_FILES_nodejs}"
)

add_custom_target(stop_sign_detector_generate_messages_nodejs
  DEPENDS ${ALL_GEN_OUTPUT_FILES_nodejs}
)
add_dependencies(stop_sign_detector_generate_messages stop_sign_detector_generate_messages_nodejs)

# add dependencies to all check dependencies targets
get_filename_component(_filename "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" NAME_WE)
add_dependencies(stop_sign_detector_generate_messages_nodejs _stop_sign_detector_generate_messages_check_deps_${_filename})

# target for backward compatibility
add_custom_target(stop_sign_detector_gennodejs)
add_dependencies(stop_sign_detector_gennodejs stop_sign_detector_generate_messages_nodejs)

# register target for catkin_package(EXPORTED_TARGETS)
list(APPEND ${PROJECT_NAME}_EXPORTED_TARGETS stop_sign_detector_generate_messages_nodejs)

### Section generating for lang: genpy
### Generating Messages
_generate_msg_py(stop_sign_detector
  "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg"
  "${MSG_I_FLAGS}"
  "/opt/ros/melodic/share/std_msgs/cmake/../msg/Header.msg"
  ${CATKIN_DEVEL_PREFIX}/${genpy_INSTALL_DIR}/stop_sign_detector
)

### Generating Services

### Generating Module File
_generate_module_py(stop_sign_detector
  ${CATKIN_DEVEL_PREFIX}/${genpy_INSTALL_DIR}/stop_sign_detector
  "${ALL_GEN_OUTPUT_FILES_py}"
)

add_custom_target(stop_sign_detector_generate_messages_py
  DEPENDS ${ALL_GEN_OUTPUT_FILES_py}
)
add_dependencies(stop_sign_detector_generate_messages stop_sign_detector_generate_messages_py)

# add dependencies to all check dependencies targets
get_filename_component(_filename "/home/jetson/jetrace_ai/jetracer_stop_sign/ros_ws/src/stop_sign_detector/msg/StopSignDetection.msg" NAME_WE)
add_dependencies(stop_sign_detector_generate_messages_py _stop_sign_detector_generate_messages_check_deps_${_filename})

# target for backward compatibility
add_custom_target(stop_sign_detector_genpy)
add_dependencies(stop_sign_detector_genpy stop_sign_detector_generate_messages_py)

# register target for catkin_package(EXPORTED_TARGETS)
list(APPEND ${PROJECT_NAME}_EXPORTED_TARGETS stop_sign_detector_generate_messages_py)



if(gencpp_INSTALL_DIR AND EXISTS ${CATKIN_DEVEL_PREFIX}/${gencpp_INSTALL_DIR}/stop_sign_detector)
  # install generated code
  install(
    DIRECTORY ${CATKIN_DEVEL_PREFIX}/${gencpp_INSTALL_DIR}/stop_sign_detector
    DESTINATION ${gencpp_INSTALL_DIR}
  )
endif()
if(TARGET std_msgs_generate_messages_cpp)
  add_dependencies(stop_sign_detector_generate_messages_cpp std_msgs_generate_messages_cpp)
endif()

if(geneus_INSTALL_DIR AND EXISTS ${CATKIN_DEVEL_PREFIX}/${geneus_INSTALL_DIR}/stop_sign_detector)
  # install generated code
  install(
    DIRECTORY ${CATKIN_DEVEL_PREFIX}/${geneus_INSTALL_DIR}/stop_sign_detector
    DESTINATION ${geneus_INSTALL_DIR}
  )
endif()
if(TARGET std_msgs_generate_messages_eus)
  add_dependencies(stop_sign_detector_generate_messages_eus std_msgs_generate_messages_eus)
endif()

if(genlisp_INSTALL_DIR AND EXISTS ${CATKIN_DEVEL_PREFIX}/${genlisp_INSTALL_DIR}/stop_sign_detector)
  # install generated code
  install(
    DIRECTORY ${CATKIN_DEVEL_PREFIX}/${genlisp_INSTALL_DIR}/stop_sign_detector
    DESTINATION ${genlisp_INSTALL_DIR}
  )
endif()
if(TARGET std_msgs_generate_messages_lisp)
  add_dependencies(stop_sign_detector_generate_messages_lisp std_msgs_generate_messages_lisp)
endif()

if(gennodejs_INSTALL_DIR AND EXISTS ${CATKIN_DEVEL_PREFIX}/${gennodejs_INSTALL_DIR}/stop_sign_detector)
  # install generated code
  install(
    DIRECTORY ${CATKIN_DEVEL_PREFIX}/${gennodejs_INSTALL_DIR}/stop_sign_detector
    DESTINATION ${gennodejs_INSTALL_DIR}
  )
endif()
if(TARGET std_msgs_generate_messages_nodejs)
  add_dependencies(stop_sign_detector_generate_messages_nodejs std_msgs_generate_messages_nodejs)
endif()

if(genpy_INSTALL_DIR AND EXISTS ${CATKIN_DEVEL_PREFIX}/${genpy_INSTALL_DIR}/stop_sign_detector)
  install(CODE "execute_process(COMMAND \"/usr/bin/python2\" -m compileall \"${CATKIN_DEVEL_PREFIX}/${genpy_INSTALL_DIR}/stop_sign_detector\")")
  # install generated code
  install(
    DIRECTORY ${CATKIN_DEVEL_PREFIX}/${genpy_INSTALL_DIR}/stop_sign_detector
    DESTINATION ${genpy_INSTALL_DIR}
  )
endif()
if(TARGET std_msgs_generate_messages_py)
  add_dependencies(stop_sign_detector_generate_messages_py std_msgs_generate_messages_py)
endif()
