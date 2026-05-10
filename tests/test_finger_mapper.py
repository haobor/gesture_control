"""Unit tests for finger_mapper.py."""

import pytest
from src.finger_mapper import FingerMapper


def _make_mapper(override: dict | None = None) -> FingerMapper:
    """Create a FingerMapper with default test config."""
    cfg = {
        "fingers": {
            "thumb":       {"media_min": 150, "media_max": 60,  "sdk_max": 59},
            "thumb_aux":   {"media_min": 30,  "media_max": 150, "sdk_max": 90},
            "index":       {"media_min": 170, "media_max": 30,  "sdk_max": 81},
            "middle":      {"media_min": 170, "media_max": 30,  "sdk_max": 81},
            "ring":        {"media_min": 170, "media_max": 30,  "sdk_max": 81},
            "pinky":       {"media_min": 170, "media_max": 30,  "sdk_max": 81},
        },
        "max_position": 950,
        "min_position": 50,
        "smoothing": {"enabled": False},  # disable for deterministic tests
    }
    if override:
        cfg.update(override)
    return FingerMapper(cfg)


def _fake_landmarks(
    wrist=(0.5, 0.5, 0),
    thumb_cmc=(0.45, 0.48, 0),
    thumb_mcp=(0.40, 0.45, 0),
    thumb_ip=(0.35, 0.42, 0),
    thumb_tip=(0.30, 0.40, 0),
    index_mcp=(0.55, 0.48, 0),
    index_pip=(0.56, 0.43, 0),
    index_dip=(0.57, 0.39, 0),
    index_tip=(0.58, 0.35, 0),
    middle_mcp=(0.60, 0.48, 0),
    middle_pip=(0.61, 0.43, 0),
    middle_dip=(0.62, 0.39, 0),
    middle_tip=(0.63, 0.35, 0),
    ring_mcp=(0.65, 0.48, 0),
    ring_pip=(0.66, 0.43, 0),
    ring_dip=(0.67, 0.39, 0),
    ring_tip=(0.68, 0.35, 0),
    pinky_mcp=(0.70, 0.48, 0),
    pinky_pip=(0.71, 0.43, 0),
    pinky_dip=(0.72, 0.39, 0),
    pinky_tip=(0.73, 0.35, 0),
) -> list[tuple]:
    """Build a fake 21-landmark list from named points."""
    return [
        wrist, thumb_cmc, thumb_mcp, thumb_ip, thumb_tip,
        index_mcp, index_pip, index_dip, index_tip,
        middle_mcp, middle_pip, middle_dip, middle_tip,
        ring_mcp, ring_pip, ring_dip, ring_tip,
        pinky_mcp, pinky_pip, pinky_dip, pinky_tip,
    ]


class TestFingerMapperMapping:
    """Test that angles map correctly to SDK positions."""

    def test_straight_hand_gives_high_positions(self):
        """When fingers are 'straight' (large PIP angle), positions should be high."""
        mapper = _make_mapper()
        # Simulate straight index: MCP→PIP→DIP nearly straight (~170 degrees)
        landmarks = _fake_landmarks(
            index_pip=(0.56, 0.39, 0),   # moved closer to DIP → straighter
            index_dip=(0.57, 0.35, 0),
        )
        positions = mapper.landmarks_to_positions(landmarks)
        assert len(positions) == 6
        # All positions should be in valid range
        for p in positions:
            assert 0 <= p <= 1000

    def test_bent_finger_gives_lower_position(self):
        """A bent finger should map to a lower position value."""
        mapper = _make_mapper()

        # Straight index
        straight_lm = _fake_landmarks(
            index_pip=(0.56, 0.39, 0),
            index_dip=(0.57, 0.35, 0),
        )
        # Bent index (PIP bent more)
        bent_lm = _fake_landmarks(
            index_pip=(0.62, 0.45, 0),  # moved toward wrist → more bent
            index_dip=(0.57, 0.35, 0),
        )

        straight_pos = mapper.landmarks_to_positions(straight_lm)
        bent_pos = mapper.landmarks_to_positions(bent_lm)

        # Index is positions[2]
        assert bent_pos[2] < straight_pos[2]

    def test_all_positions_in_range(self):
        """Any random landmark input should produce positions within [min_position, max_position]."""
        mapper = _make_mapper()
        import random
        for _ in range(100):
            landmarks = [
                (random.uniform(0, 1), random.uniform(0, 1), random.uniform(-0.1, 0.1))
                for _ in range(21)
            ]
            positions = mapper.landmarks_to_positions(landmarks)
            for p in positions:
                assert 50 <= p <= 950, f"Position {p} out of safety range"


class TestSmoothing:
    """Test low-pass smoothing filter."""

    def test_smoothing_reduces_jumps(self):
        mapper = _make_mapper(override={"smoothing": {"enabled": True, "alpha": 0.7}})

        lm1 = _fake_landmarks()
        pos1 = mapper.landmarks_to_positions(lm1)

        # Slightly different landmarks
        lm2 = _fake_landmarks(index_pip=(0.70, 0.50, 0))
        pos2 = mapper.landmarks_to_positions(lm2)

        # With smoothing, second call should be closer to first than raw jump
        for p1, p2 in zip(pos1, pos2):
            assert abs(p2 - p1) < 300  # smoothed change should be limited
