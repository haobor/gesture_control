"""MediaPipe hand landmark detection from webcam."""

import os
import cv2
import numpy as np
import mediapipe as mp


class HandTracker:
    """Capture webcam frames and detect hand landmarks via MediaPipe."""

    def __init__(self, config: dict):
        """
        Args:
            config: 'mediapipe' + 'camera' sections from hand_config.yaml
        """
        # Download the hand_landmarker model if not present
        import urllib.request
        model_path = "/tmp/hand_landmarker.task"
        if not os.path.exists(model_path):
            model_url = (
                "https://storage.googleapis.com/mediapipe-models/"
                "hand_landmarker/hand_landmarker/float16/1/"
                "hand_landmarker.task"
            )
            print(f"[Tracker] Downloading hand model to {model_path} ...")
            try:
                urllib.request.urlretrieve(model_url, model_path)
            except Exception as e:
                print(f"[Tracker] Model download failed: {e}")
                print("[Tracker] Please download manually and place at {model_path}")
                raise

        mp_config = config.get("mediapipe", {})
        cam_config = config.get("camera", {})

        opts = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=model_path
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=mp_config.get(
                "min_detection_confidence", 0.7
            ),
            min_hand_presence_confidence=mp_config.get(
                "min_tracking_confidence", 0.5
            ),
            min_tracking_confidence=mp_config.get(
                "min_tracking_confidence", 0.5
            ),
        )
        self._landmarker = mp.tasks.vision.HandLandmarker.create_from_options(opts)
        self._connections = mp.tasks.vision.HandLandmarksConnections

        self._device_id = cam_config.get("device_id", 0)
        self._cap = None
        self._frame_count = 0

    def start(self):
        """Open the webcam."""
        self._cap = cv2.VideoCapture(self._device_id)
        if not self._cap.isOpened():
            raise RuntimeError(f"Cannot open camera device {self._device_id}")

    def read_frame(self):
        """
        Read one frame and detect hand landmarks.

        Returns:
            (frame, landmarks) where frame is the annotated image (or None on EOF)
            and landmarks is a list of 21 (x, y, z) tuples or None if no hand detected.
        """
        ret, frame = self._cap.read()
        if not ret:
            return None, None

        height, width = frame.shape[:2]

        # MediaPipe expects BGR → RGB, wrapped in mp.Image
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # VIDEO mode requires monotonically increasing timestamps
        self._frame_count += 1
        timestamp_ms = self._frame_count * 16  # ~60fps equivalent

        # Provide image dimensions for proper landmark projection
        image_options = mp.tasks.vision.ImageProcessingOptions(
            rotation_degrees=0
        )
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms, image_options)

        landmarks = None
        if result.hand_landmarks:
            hand = result.hand_landmarks[0]
            landmarks = [
                (lm.x, lm.y, lm.z) for lm in hand
            ]

            # Draw skeleton on frame
            # Normalize keypoints to pixel coordinates for drawing
            pixel_landmarks = [
                (int(lm.x * width), int(lm.y * height)) for lm in hand
            ]
            for connection in self._connections.HAND_CONNECTIONS:
                start = pixel_landmarks[connection.start]
                end = pixel_landmarks[connection.end]
                cv2.line(frame, start, end, (0, 255, 0), 2)
            for pt in pixel_landmarks:
                cv2.circle(frame, pt, 3, (0, 0, 255), -1)

        return frame, landmarks

    def stop(self):
        """Release the webcam and MediaPipe resources."""
        if self._cap:
            self._cap.release()
            self._cap = None
        try:
            self._landmarker.close()
        except (TypeError, AttributeError):
            pass  # Known issue in mediapipe 0.10.x during shutdown
