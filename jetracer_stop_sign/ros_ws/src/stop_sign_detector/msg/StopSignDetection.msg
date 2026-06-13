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
