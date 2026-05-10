"""BrainCo Revo2 hand driver via bc_stark_sdk Python package."""

import asyncio
import sys

sys.path.insert(0, "/home/brainco/project/stark-serialport-example/python")

try:
    from common_imports import sdk, modbus_open
except ImportError:
    raise ImportError("bc_stark_sdk not installed. Run: pip install bc_stark_sdk")


class BrainCoHand:
    """Wrapper around bc_stark_sdk for controlling the Revo2 hand."""

    _FINGER_COUNT = 6

    def __init__(self, config: dict):
        """
        Args:
            config: 'hand' section from hand_config.yaml
        """
        self._port = config.get("port", "/dev/ttyUSB0")
        self._baudrate = config.get("baudrate", 460800)
        self._slave_id = config.get("slave_id", 126)
        self._client = None
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)

        self._open()

    def _open(self):
        """Open Modbus connection and initialize the hand."""
        print(f"[Driver] Opening {self._port} (slave_id={self._slave_id}) ...")
        self._client = self._loop.run_until_complete(
            modbus_open(self._port, self._baudrate)
        )
        print(f"[Driver] Connected to hand.")

        # Set to normalized mode (0~1000 range)
        print(f"[Driver] Setting normalized mode ...")
        self._loop.run_until_complete(
            self._client.set_finger_unit_mode(
                self._slave_id, sdk.FingerUnitMode.Normalized
            )
        )
        print(f"[Driver] Normalized mode set. Ready.")

    def set_finger_positions(self, positions: list[int]):
        """
        Set positions for all 6 fingers.

        Args:
            positions: List of 6 integers (0~1000). 0=open, 1000=closed.
        """
        if len(positions) != self._FINGER_COUNT:
            raise ValueError(f"Expected {self._FINGER_COUNT} positions, got {len(positions)}")

        print(f"[Driver] Sending positions: {positions}")
        self._loop.run_until_complete(
            self._client.set_finger_positions(self._slave_id, positions)
        )

    def get_motor_status(self) -> list[int] | None:
        """
        Get current motor positions for all 6 fingers.

        Returns:
            List of 6 position values (0~1000), or None on failure.
        """
        try:
            status = self._loop.run_until_complete(
                self._client.get_motor_status(self._slave_id)
            )
            return list(status.positions)
        except Exception:
            return None

    def close(self):
        """Close the Modbus connection."""
        if self._client:
            self._loop.run_until_complete(sdk.modbus_close(self._client))
            self._client = None
        self._loop.close()
