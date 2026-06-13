;; Auto-generated. Do not edit!


(when (boundp 'stop_sign_detector::StopSignDetection)
  (if (not (find-package "STOP_SIGN_DETECTOR"))
    (make-package "STOP_SIGN_DETECTOR"))
  (shadow 'StopSignDetection (find-package "STOP_SIGN_DETECTOR")))
(unless (find-package "STOP_SIGN_DETECTOR::STOPSIGNDETECTION")
  (make-package "STOP_SIGN_DETECTOR::STOPSIGNDETECTION"))

(in-package "ROS")
;;//! \htmlinclude StopSignDetection.msg.html
(if (not (find-package "STD_MSGS"))
  (ros::roseus-add-msgs "std_msgs"))


(defclass stop_sign_detector::StopSignDetection
  :super ros::object
  :slots (_header _detected _confidence _bbox_x _bbox_y _bbox_w _bbox_h _bbox_area_ratio _inference_ms ))

(defmethod stop_sign_detector::StopSignDetection
  (:init
   (&key
    ((:header __header) (instance std_msgs::Header :init))
    ((:detected __detected) nil)
    ((:confidence __confidence) 0.0)
    ((:bbox_x __bbox_x) 0.0)
    ((:bbox_y __bbox_y) 0.0)
    ((:bbox_w __bbox_w) 0.0)
    ((:bbox_h __bbox_h) 0.0)
    ((:bbox_area_ratio __bbox_area_ratio) 0.0)
    ((:inference_ms __inference_ms) 0.0)
    )
   (send-super :init)
   (setq _header __header)
   (setq _detected __detected)
   (setq _confidence (float __confidence))
   (setq _bbox_x (float __bbox_x))
   (setq _bbox_y (float __bbox_y))
   (setq _bbox_w (float __bbox_w))
   (setq _bbox_h (float __bbox_h))
   (setq _bbox_area_ratio (float __bbox_area_ratio))
   (setq _inference_ms (float __inference_ms))
   self)
  (:header
   (&rest __header)
   (if (keywordp (car __header))
       (send* _header __header)
     (progn
       (if __header (setq _header (car __header)))
       _header)))
  (:detected
   (&optional __detected)
   (if __detected (setq _detected __detected)) _detected)
  (:confidence
   (&optional __confidence)
   (if __confidence (setq _confidence __confidence)) _confidence)
  (:bbox_x
   (&optional __bbox_x)
   (if __bbox_x (setq _bbox_x __bbox_x)) _bbox_x)
  (:bbox_y
   (&optional __bbox_y)
   (if __bbox_y (setq _bbox_y __bbox_y)) _bbox_y)
  (:bbox_w
   (&optional __bbox_w)
   (if __bbox_w (setq _bbox_w __bbox_w)) _bbox_w)
  (:bbox_h
   (&optional __bbox_h)
   (if __bbox_h (setq _bbox_h __bbox_h)) _bbox_h)
  (:bbox_area_ratio
   (&optional __bbox_area_ratio)
   (if __bbox_area_ratio (setq _bbox_area_ratio __bbox_area_ratio)) _bbox_area_ratio)
  (:inference_ms
   (&optional __inference_ms)
   (if __inference_ms (setq _inference_ms __inference_ms)) _inference_ms)
  (:serialization-length
   ()
   (+
    ;; std_msgs/Header _header
    (send _header :serialization-length)
    ;; bool _detected
    1
    ;; float32 _confidence
    4
    ;; float32 _bbox_x
    4
    ;; float32 _bbox_y
    4
    ;; float32 _bbox_w
    4
    ;; float32 _bbox_h
    4
    ;; float32 _bbox_area_ratio
    4
    ;; float32 _inference_ms
    4
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; std_msgs/Header _header
       (send _header :serialize s)
     ;; bool _detected
       (if _detected (write-byte -1 s) (write-byte 0 s))
     ;; float32 _confidence
       (sys::poke _confidence (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _bbox_x
       (sys::poke _bbox_x (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _bbox_y
       (sys::poke _bbox_y (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _bbox_w
       (sys::poke _bbox_w (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _bbox_h
       (sys::poke _bbox_h (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _bbox_area_ratio
       (sys::poke _bbox_area_ratio (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;; float32 _inference_ms
       (sys::poke _inference_ms (send s :buffer) (send s :count) :float) (incf (stream-count s) 4)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; std_msgs/Header _header
     (send _header :deserialize buf ptr-) (incf ptr- (send _header :serialization-length))
   ;; bool _detected
     (setq _detected (not (= 0 (sys::peek buf ptr- :char)))) (incf ptr- 1)
   ;; float32 _confidence
     (setq _confidence (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _bbox_x
     (setq _bbox_x (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _bbox_y
     (setq _bbox_y (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _bbox_w
     (setq _bbox_w (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _bbox_h
     (setq _bbox_h (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _bbox_area_ratio
     (setq _bbox_area_ratio (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;; float32 _inference_ms
     (setq _inference_ms (sys::peek buf ptr- :float)) (incf ptr- 4)
   ;;
   self)
  )

(setf (get stop_sign_detector::StopSignDetection :md5sum-) "03b0b4e8fa57d1f41b48432fd0865380")
(setf (get stop_sign_detector::StopSignDetection :datatype-) "stop_sign_detector/StopSignDetection")
(setf (get stop_sign_detector::StopSignDetection :definition-)
      "# StopSignDetection.msg
# Per-frame detection summary. Empty/zero fields when nothing was detected.

std_msgs/Header header
bool detected             # true if at least one stop sign passed conf threshold
float32 confidence        # confidence of the best detection (0.0 if none)
float32 bbox_x            # top-left x in pixels   (-1 if none)
float32 bbox_y            # top-left y in pixels   (-1 if none)
float32 bbox_w            # width in pixels         (0 if none)
float32 bbox_h            # height in pixels        (0 if none)
float32 bbox_area_ratio   # bbox area / frame area  (0 if none)  -> proxy for distance
float32 inference_ms      # detector latency for this frame

================================================================================
MSG: std_msgs/Header
# Standard metadata for higher-level stamped data types.
# This is generally used to communicate timestamped data 
# in a particular coordinate frame.
# 
# sequence ID: consecutively increasing ID 
uint32 seq
#Two-integer timestamp that is expressed as:
# * stamp.sec: seconds (stamp_secs) since epoch (in Python the variable is called 'secs')
# * stamp.nsec: nanoseconds since stamp_secs (in Python the variable is called 'nsecs')
# time-handling sugar is provided by the client library
time stamp
#Frame this data is associated with
string frame_id

")



(provide :stop_sign_detector/StopSignDetection "03b0b4e8fa57d1f41b48432fd0865380")


