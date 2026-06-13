// Auto-generated. Do not edit!

// (in-package stop_sign_detector.msg)


"use strict";

const _serializer = _ros_msg_utils.Serialize;
const _arraySerializer = _serializer.Array;
const _deserializer = _ros_msg_utils.Deserialize;
const _arrayDeserializer = _deserializer.Array;
const _finder = _ros_msg_utils.Find;
const _getByteLength = _ros_msg_utils.getByteLength;
let std_msgs = _finder('std_msgs');

//-----------------------------------------------------------

class StopSignDetection {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
      this.header = null;
      this.detected = null;
      this.confidence = null;
      this.bbox_x = null;
      this.bbox_y = null;
      this.bbox_w = null;
      this.bbox_h = null;
      this.bbox_area_ratio = null;
      this.inference_ms = null;
    }
    else {
      if (initObj.hasOwnProperty('header')) {
        this.header = initObj.header
      }
      else {
        this.header = new std_msgs.msg.Header();
      }
      if (initObj.hasOwnProperty('detected')) {
        this.detected = initObj.detected
      }
      else {
        this.detected = false;
      }
      if (initObj.hasOwnProperty('confidence')) {
        this.confidence = initObj.confidence
      }
      else {
        this.confidence = 0.0;
      }
      if (initObj.hasOwnProperty('bbox_x')) {
        this.bbox_x = initObj.bbox_x
      }
      else {
        this.bbox_x = 0.0;
      }
      if (initObj.hasOwnProperty('bbox_y')) {
        this.bbox_y = initObj.bbox_y
      }
      else {
        this.bbox_y = 0.0;
      }
      if (initObj.hasOwnProperty('bbox_w')) {
        this.bbox_w = initObj.bbox_w
      }
      else {
        this.bbox_w = 0.0;
      }
      if (initObj.hasOwnProperty('bbox_h')) {
        this.bbox_h = initObj.bbox_h
      }
      else {
        this.bbox_h = 0.0;
      }
      if (initObj.hasOwnProperty('bbox_area_ratio')) {
        this.bbox_area_ratio = initObj.bbox_area_ratio
      }
      else {
        this.bbox_area_ratio = 0.0;
      }
      if (initObj.hasOwnProperty('inference_ms')) {
        this.inference_ms = initObj.inference_ms
      }
      else {
        this.inference_ms = 0.0;
      }
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type StopSignDetection
    // Serialize message field [header]
    bufferOffset = std_msgs.msg.Header.serialize(obj.header, buffer, bufferOffset);
    // Serialize message field [detected]
    bufferOffset = _serializer.bool(obj.detected, buffer, bufferOffset);
    // Serialize message field [confidence]
    bufferOffset = _serializer.float32(obj.confidence, buffer, bufferOffset);
    // Serialize message field [bbox_x]
    bufferOffset = _serializer.float32(obj.bbox_x, buffer, bufferOffset);
    // Serialize message field [bbox_y]
    bufferOffset = _serializer.float32(obj.bbox_y, buffer, bufferOffset);
    // Serialize message field [bbox_w]
    bufferOffset = _serializer.float32(obj.bbox_w, buffer, bufferOffset);
    // Serialize message field [bbox_h]
    bufferOffset = _serializer.float32(obj.bbox_h, buffer, bufferOffset);
    // Serialize message field [bbox_area_ratio]
    bufferOffset = _serializer.float32(obj.bbox_area_ratio, buffer, bufferOffset);
    // Serialize message field [inference_ms]
    bufferOffset = _serializer.float32(obj.inference_ms, buffer, bufferOffset);
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type StopSignDetection
    let len;
    let data = new StopSignDetection(null);
    // Deserialize message field [header]
    data.header = std_msgs.msg.Header.deserialize(buffer, bufferOffset);
    // Deserialize message field [detected]
    data.detected = _deserializer.bool(buffer, bufferOffset);
    // Deserialize message field [confidence]
    data.confidence = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [bbox_x]
    data.bbox_x = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [bbox_y]
    data.bbox_y = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [bbox_w]
    data.bbox_w = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [bbox_h]
    data.bbox_h = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [bbox_area_ratio]
    data.bbox_area_ratio = _deserializer.float32(buffer, bufferOffset);
    // Deserialize message field [inference_ms]
    data.inference_ms = _deserializer.float32(buffer, bufferOffset);
    return data;
  }

  static getMessageSize(object) {
    let length = 0;
    length += std_msgs.msg.Header.getMessageSize(object.header);
    return length + 29;
  }

  static datatype() {
    // Returns string type for a message object
    return 'stop_sign_detector/StopSignDetection';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return '03b0b4e8fa57d1f41b48432fd0865380';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    # StopSignDetection.msg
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
    
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new StopSignDetection(null);
    if (msg.header !== undefined) {
      resolved.header = std_msgs.msg.Header.Resolve(msg.header)
    }
    else {
      resolved.header = new std_msgs.msg.Header()
    }

    if (msg.detected !== undefined) {
      resolved.detected = msg.detected;
    }
    else {
      resolved.detected = false
    }

    if (msg.confidence !== undefined) {
      resolved.confidence = msg.confidence;
    }
    else {
      resolved.confidence = 0.0
    }

    if (msg.bbox_x !== undefined) {
      resolved.bbox_x = msg.bbox_x;
    }
    else {
      resolved.bbox_x = 0.0
    }

    if (msg.bbox_y !== undefined) {
      resolved.bbox_y = msg.bbox_y;
    }
    else {
      resolved.bbox_y = 0.0
    }

    if (msg.bbox_w !== undefined) {
      resolved.bbox_w = msg.bbox_w;
    }
    else {
      resolved.bbox_w = 0.0
    }

    if (msg.bbox_h !== undefined) {
      resolved.bbox_h = msg.bbox_h;
    }
    else {
      resolved.bbox_h = 0.0
    }

    if (msg.bbox_area_ratio !== undefined) {
      resolved.bbox_area_ratio = msg.bbox_area_ratio;
    }
    else {
      resolved.bbox_area_ratio = 0.0
    }

    if (msg.inference_ms !== undefined) {
      resolved.inference_ms = msg.inference_ms;
    }
    else {
      resolved.inference_ms = 0.0
    }

    return resolved;
    }
};

module.exports = StopSignDetection;
