; Auto-generated. Do not edit!


(cl:in-package stop_sign_detector-msg)


;//! \htmlinclude StopSignDetection.msg.html

(cl:defclass <StopSignDetection> (roslisp-msg-protocol:ros-message)
  ((header
    :reader header
    :initarg :header
    :type std_msgs-msg:Header
    :initform (cl:make-instance 'std_msgs-msg:Header))
   (detected
    :reader detected
    :initarg :detected
    :type cl:boolean
    :initform cl:nil)
   (confidence
    :reader confidence
    :initarg :confidence
    :type cl:float
    :initform 0.0)
   (bbox_x
    :reader bbox_x
    :initarg :bbox_x
    :type cl:float
    :initform 0.0)
   (bbox_y
    :reader bbox_y
    :initarg :bbox_y
    :type cl:float
    :initform 0.0)
   (bbox_w
    :reader bbox_w
    :initarg :bbox_w
    :type cl:float
    :initform 0.0)
   (bbox_h
    :reader bbox_h
    :initarg :bbox_h
    :type cl:float
    :initform 0.0)
   (bbox_area_ratio
    :reader bbox_area_ratio
    :initarg :bbox_area_ratio
    :type cl:float
    :initform 0.0)
   (inference_ms
    :reader inference_ms
    :initarg :inference_ms
    :type cl:float
    :initform 0.0))
)

(cl:defclass StopSignDetection (<StopSignDetection>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <StopSignDetection>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'StopSignDetection)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name stop_sign_detector-msg:<StopSignDetection> is deprecated: use stop_sign_detector-msg:StopSignDetection instead.")))

(cl:ensure-generic-function 'header-val :lambda-list '(m))
(cl:defmethod header-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:header-val is deprecated.  Use stop_sign_detector-msg:header instead.")
  (header m))

(cl:ensure-generic-function 'detected-val :lambda-list '(m))
(cl:defmethod detected-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:detected-val is deprecated.  Use stop_sign_detector-msg:detected instead.")
  (detected m))

(cl:ensure-generic-function 'confidence-val :lambda-list '(m))
(cl:defmethod confidence-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:confidence-val is deprecated.  Use stop_sign_detector-msg:confidence instead.")
  (confidence m))

(cl:ensure-generic-function 'bbox_x-val :lambda-list '(m))
(cl:defmethod bbox_x-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:bbox_x-val is deprecated.  Use stop_sign_detector-msg:bbox_x instead.")
  (bbox_x m))

(cl:ensure-generic-function 'bbox_y-val :lambda-list '(m))
(cl:defmethod bbox_y-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:bbox_y-val is deprecated.  Use stop_sign_detector-msg:bbox_y instead.")
  (bbox_y m))

(cl:ensure-generic-function 'bbox_w-val :lambda-list '(m))
(cl:defmethod bbox_w-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:bbox_w-val is deprecated.  Use stop_sign_detector-msg:bbox_w instead.")
  (bbox_w m))

(cl:ensure-generic-function 'bbox_h-val :lambda-list '(m))
(cl:defmethod bbox_h-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:bbox_h-val is deprecated.  Use stop_sign_detector-msg:bbox_h instead.")
  (bbox_h m))

(cl:ensure-generic-function 'bbox_area_ratio-val :lambda-list '(m))
(cl:defmethod bbox_area_ratio-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:bbox_area_ratio-val is deprecated.  Use stop_sign_detector-msg:bbox_area_ratio instead.")
  (bbox_area_ratio m))

(cl:ensure-generic-function 'inference_ms-val :lambda-list '(m))
(cl:defmethod inference_ms-val ((m <StopSignDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader stop_sign_detector-msg:inference_ms-val is deprecated.  Use stop_sign_detector-msg:inference_ms instead.")
  (inference_ms m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <StopSignDetection>) ostream)
  "Serializes a message object of type '<StopSignDetection>"
  (roslisp-msg-protocol:serialize (cl:slot-value msg 'header) ostream)
  (cl:write-byte (cl:ldb (cl:byte 8 0) (cl:if (cl:slot-value msg 'detected) 1 0)) ostream)
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'confidence))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'bbox_x))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'bbox_y))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'bbox_w))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'bbox_h))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'bbox_area_ratio))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
  (cl:let ((bits (roslisp-utils:encode-single-float-bits (cl:slot-value msg 'inference_ms))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) bits) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) bits) ostream))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <StopSignDetection>) istream)
  "Deserializes a message object of type '<StopSignDetection>"
  (roslisp-msg-protocol:deserialize (cl:slot-value msg 'header) istream)
    (cl:setf (cl:slot-value msg 'detected) (cl:not (cl:zerop (cl:read-byte istream))))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'confidence) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'bbox_x) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'bbox_y) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'bbox_w) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'bbox_h) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'bbox_area_ratio) (roslisp-utils:decode-single-float-bits bits)))
    (cl:let ((bits 0))
      (cl:setf (cl:ldb (cl:byte 8 0) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) bits) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) bits) (cl:read-byte istream))
    (cl:setf (cl:slot-value msg 'inference_ms) (roslisp-utils:decode-single-float-bits bits)))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<StopSignDetection>)))
  "Returns string type for a message object of type '<StopSignDetection>"
  "stop_sign_detector/StopSignDetection")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'StopSignDetection)))
  "Returns string type for a message object of type 'StopSignDetection"
  "stop_sign_detector/StopSignDetection")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<StopSignDetection>)))
  "Returns md5sum for a message object of type '<StopSignDetection>"
  "03b0b4e8fa57d1f41b48432fd0865380")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'StopSignDetection)))
  "Returns md5sum for a message object of type 'StopSignDetection"
  "03b0b4e8fa57d1f41b48432fd0865380")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<StopSignDetection>)))
  "Returns full string definition for message of type '<StopSignDetection>"
  (cl:format cl:nil "# StopSignDetection.msg~%# Per-frame detection summary. Empty/zero fields when nothing was detected.~%~%std_msgs/Header header~%bool detected             # true if at least one stop sign passed conf threshold~%float32 confidence        # confidence of the best detection (0.0 if none)~%float32 bbox_x            # top-left x in pixels   (-1 if none)~%float32 bbox_y            # top-left y in pixels   (-1 if none)~%float32 bbox_w            # width in pixels         (0 if none)~%float32 bbox_h            # height in pixels        (0 if none)~%float32 bbox_area_ratio   # bbox area / frame area  (0 if none)  -> proxy for distance~%float32 inference_ms      # detector latency for this frame~%~%================================================================================~%MSG: std_msgs/Header~%# Standard metadata for higher-level stamped data types.~%# This is generally used to communicate timestamped data ~%# in a particular coordinate frame.~%# ~%# sequence ID: consecutively increasing ID ~%uint32 seq~%#Two-integer timestamp that is expressed as:~%# * stamp.sec: seconds (stamp_secs) since epoch (in Python the variable is called 'secs')~%# * stamp.nsec: nanoseconds since stamp_secs (in Python the variable is called 'nsecs')~%# time-handling sugar is provided by the client library~%time stamp~%#Frame this data is associated with~%string frame_id~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'StopSignDetection)))
  "Returns full string definition for message of type 'StopSignDetection"
  (cl:format cl:nil "# StopSignDetection.msg~%# Per-frame detection summary. Empty/zero fields when nothing was detected.~%~%std_msgs/Header header~%bool detected             # true if at least one stop sign passed conf threshold~%float32 confidence        # confidence of the best detection (0.0 if none)~%float32 bbox_x            # top-left x in pixels   (-1 if none)~%float32 bbox_y            # top-left y in pixels   (-1 if none)~%float32 bbox_w            # width in pixels         (0 if none)~%float32 bbox_h            # height in pixels        (0 if none)~%float32 bbox_area_ratio   # bbox area / frame area  (0 if none)  -> proxy for distance~%float32 inference_ms      # detector latency for this frame~%~%================================================================================~%MSG: std_msgs/Header~%# Standard metadata for higher-level stamped data types.~%# This is generally used to communicate timestamped data ~%# in a particular coordinate frame.~%# ~%# sequence ID: consecutively increasing ID ~%uint32 seq~%#Two-integer timestamp that is expressed as:~%# * stamp.sec: seconds (stamp_secs) since epoch (in Python the variable is called 'secs')~%# * stamp.nsec: nanoseconds since stamp_secs (in Python the variable is called 'nsecs')~%# time-handling sugar is provided by the client library~%time stamp~%#Frame this data is associated with~%string frame_id~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <StopSignDetection>))
  (cl:+ 0
     (roslisp-msg-protocol:serialization-length (cl:slot-value msg 'header))
     1
     4
     4
     4
     4
     4
     4
     4
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <StopSignDetection>))
  "Converts a ROS message object to a list"
  (cl:list 'StopSignDetection
    (cl:cons ':header (header msg))
    (cl:cons ':detected (detected msg))
    (cl:cons ':confidence (confidence msg))
    (cl:cons ':bbox_x (bbox_x msg))
    (cl:cons ':bbox_y (bbox_y msg))
    (cl:cons ':bbox_w (bbox_w msg))
    (cl:cons ':bbox_h (bbox_h msg))
    (cl:cons ':bbox_area_ratio (bbox_area_ratio msg))
    (cl:cons ':inference_ms (inference_ms msg))
))
