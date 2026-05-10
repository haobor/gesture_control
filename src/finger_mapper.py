"""Map MediaPipe 21 hand landmarks to 6-finger positions (0~1000) for BrainCo Revo2."""

import numpy as np


def _angle_between(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Calculate the angle at point b given three 3D points a, b, c (degrees)."""
    ba = a - b
    bc = c - b
    cos = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-8)
    return float(np.degrees(np.arccos(np.clip(cos, -1.0, 1.0))))


def _distance(p1: np.ndarray, p2: np.ndarray) -> float:
    """Euclidean distance between two 3D points."""
    return float(np.linalg.norm(p1 - p2))


class FingerMapper:
    """Map MediaPipe landmarks to BrainCo Revo2 finger positions."""

    # MediaPipe landmark indices
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4

    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8

    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12

    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16

    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20

    def __init__(self, config: dict):
        """
        Args:
            config: 'mapping' section from hand_config.yaml
        """
        self._fingers_cfg = config["fingers"]
        self._max_pos = config.get("max_position", 950)
        self._min_pos = config.get("min_position", 50)

        smoothing = config.get("smoothing", {})
        self._smoothing_enabled = smoothing.get("enabled", True)
        self._alpha = smoothing.get("alpha", 0.7)
        self._prev_positions: list[float] | None = None

    def landmarks_to_positions(self, landmarks: list[tuple]) -> list[int]:
        """
        Convert 21 MediaPipe landmarks to 6 finger positions (0~1000).

        Args:
            landmarks: List of 21 (x, y, z) tuples from MediaPipe.

        Returns:
            List of 6 integers [thumb, thumb_aux, index, middle, ring, pinky].
        """
        pts = np.array(landmarks, dtype=np.float32)

        # Calculate joint angles from landmark chains
        angles = {
            # Thumb flexion: angle at IP joint (mcp→ip→tip)
            "thumb": _angle_between(pts[self.THUMB_MCP], pts[self.THUMB_IP], pts[self.THUMB_TIP]),
            # Thumb abduction: distance from thumb tip to index MCP (normalized by palm size)
            "thumb_aux": _distance(pts[self.THUMB_TIP], pts[self.INDEX_MCP]) / _distance(pts[self.WRIST], pts[self.MIDDLE_MCP]),
            "index": _angle_between(pts[self.INDEX_MCP], pts[self.INDEX_PIP], pts[self.INDEX_DIP]),
            "middle": _angle_between(pts[self.MIDDLE_MCP], pts[self.MIDDLE_PIP], pts[self.MIDDLE_DIP]),
            "ring": _angle_between(pts[self.RING_MCP], pts[self.RING_PIP], pts[self.RING_DIP]),
            "pinky": _angle_between(pts[self.PINKY_MCP], pts[self.PINKY_PIP], pts[self.PINKY_DIP]),
        }

        # Map each angle to 0~1000 SDK position
        raw = []
        for name in ["thumb", "thumb_aux", "index", "middle", "ring", "pinky"]:
            pos = self._map_angle(name, angles[name])
            raw.append(pos)

        # Apply low-pass smoothing
        if self._smoothing_enabled and self._prev_positions is not None:
            smoothed = []
            for prev, cur in zip(self._prev_positions, raw):
                smoothed.append(self._alpha * prev + (1 - self._alpha) * cur)
            self._prev_positions = smoothed
        else:
            self._prev_positions = raw

        return [int(p) for p in self._prev_positions]

    def _map_angle(self, finger_name: str, measured_value: float) -> float:
        """Map a measured angle to SDK position range [0, 1000]."""
        cfg = self._fingers_cfg[finger_name]
        media_min = cfg["media_min"]
        media_max = cfg["media_max"]
        sdk_max = cfg["sdk_max"]

        # Linear mapping, handle inverted min/max (e.g. index: 170→30)
        if media_min == media_max:
            return self._min_pos

        ratio = (measured_value - media_max) / (media_min - media_max)
        ratio = np.clip(ratio, 0.0, 1.0)
        # Invert: ratio=1 (extended) → position=0 (open), ratio=0 (curled) → position=1000 (grip)
        position = (1.0 - ratio) * 1000

        # Apply safety limits
        return float(np.clip(position, self._min_pos, self._max_pos))

    def get_raw_measurements(self, landmarks: list[tuple]) -> dict:
        """Return raw measurement values for calibration (angles in degrees, ratios)."""
        pts = np.array(landmarks, dtype=np.float32)
        return {
            "thumb": _angle_between(pts[self.THUMB_MCP], pts[self.THUMB_IP], pts[self.THUMB_TIP]),
            "thumb_aux": _distance(pts[self.THUMB_TIP], pts[self.INDEX_MCP]) / _distance(pts[self.WRIST], pts[self.MIDDLE_MCP]),
            "index": _angle_between(pts[self.INDEX_MCP], pts[self.INDEX_PIP], pts[self.INDEX_DIP]),
            "middle": _angle_between(pts[self.MIDDLE_MCP], pts[self.MIDDLE_PIP], pts[self.MIDDLE_DIP]),
            "ring": _angle_between(pts[self.RING_MCP], pts[self.RING_PIP], pts[self.RING_DIP]),
            "pinky": _angle_between(pts[self.PINKY_MCP], pts[self.PINKY_PIP], pts[self.PINKY_DIP]),
        }
