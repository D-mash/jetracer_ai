
(cl:in-package :asdf)

(defsystem "stop_sign_detector-msg"
  :depends-on (:roslisp-msg-protocol :roslisp-utils :std_msgs-msg
)
  :components ((:file "_package")
    (:file "StopSignDetection" :depends-on ("_package_StopSignDetection"))
    (:file "_package_StopSignDetection" :depends-on ("_package"))
  ))