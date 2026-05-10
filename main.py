"""Main entry: dual-thread gesture control for BrainCo Revo2 hand."""

import asyncio
import os
import sys
import queue
import threading

import cv2
import yaml

# SDK imports using official Revo2 utilities
sys.path.insert(0, "/home/brainco/project/stark-serialport-example/python")
sys.path.insert(0, "/home/brainco/project/stark-serialport-example/python/revo2")
from revo2_utils import open_modbus_revo2
from common_imports import sdk, modbus_open

# Add project root to path so we can import src modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.hand_tracker import HandTracker
from src.finger_mapper import FingerMapper


def load_config(config_path: str) -> dict:
    """Load YAML configuration."""
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


async def async_hand_loop(
    hand_cfg: dict,
    cmd_queue: queue.Queue,
    stop_event: threading.Event,
):
    """Async control loop: connects to hand and processes commands from queue."""
    port = hand_cfg.get("port", "/dev/ttyUSB0")
    slave_id = hand_cfg.get("slave_id", 126)

    print(f"[Control] Connecting to hand on {port} ...")
    try:
        client, detected_slave = await open_modbus_revo2(port)
    except Exception as e:
        print(f"[Control] Failed to connect: {e}")
        print("[Control] Vision will still run, but no hand commands sent.")
        while not stop_event.is_set():
            stop_event.wait(0.1)
        return

    # Verify mode
    mode = await client.get_finger_unit_mode(detected_slave)
    print(f"[Control] Mode: {mode}")

    print("[Control] Connected. Sending commands.")

    try:
        while not stop_event.is_set():
            try:
                positions = cmd_queue.get(timeout=0.05)
            except queue.Empty:
                continue

            if positions is None:
                # No hand detected — keep last position
                continue

            try:
                await client.set_finger_positions(detected_slave, positions)
            except Exception as e:
                print(f"[Control] Error sending command: {e}")
    finally:
        # Safety: open hand on exit
        try:
            await client.set_finger_positions(detected_slave, [0, 0, 0, 0, 0, 0])
        except Exception:
            pass
        await sdk.modbus_close(client)
        print("[Control] Disconnected from hand.")


def control_thread(
    config: dict,
    cmd_queue: queue.Queue,
    stop_event: threading.Event,
):
    """Wrapper: runs async_hand_loop in its own event loop."""
    hand_cfg = config.get("hand", {})
    asyncio.run(async_hand_loop(hand_cfg, cmd_queue, stop_event))
    print("[Control] Thread exited.")


def main():
    # Load config
    config_path = os.path.join(os.path.dirname(__file__), "config", "hand_config.yaml")
    if not os.path.exists(config_path):
        print(f"Config not found: {config_path}")
        sys.exit(1)

    config = load_config(config_path)

    # Initialize components
    tracker = HandTracker(config)
    mapper = FingerMapper(config["mapping"])

    # Start tracker
    tracker.start()
    print("[Main] Camera started. Press 'q' to quit.")

    # Create communication queue and start control thread
    cmd_queue = queue.Queue(maxsize=32)
    stop_event = threading.Event()
    ctrl = threading.Thread(
        target=control_thread,
        args=(config, cmd_queue, stop_event),
        daemon=True,
    )
    ctrl.start()

    # Main loop: vision + display
    try:
        while True:
            frame, landmarks = tracker.read_frame()
            if frame is None:
                break

            if landmarks:
                positions = mapper.landmarks_to_positions(landmarks)
                raw = mapper.get_raw_measurements(landmarks)

                # Non-blocking put — drop oldest if queue full
                try:
                    cmd_queue.put_nowait(positions)
                except queue.Full:
                    pass

                # Display positions on screen
                cv2.putText(
                    frame,
                    f"Positions: {positions}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2,
                )
                # Display raw measurements for calibration
                raw_str = f"Raw: T={raw['thumb']:.0f} Ta={raw['thumb_aux']:.2f} I={raw['index']:.0f} M={raw['middle']:.0f} R={raw['ring']:.0f} P={raw['pinky']:.0f}"
                cv2.putText(
                    frame,
                    raw_str,
                    (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 0),
                    2,
                )
            else:
                cv2.putText(
                    frame,
                    "No hand detected",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2,
                )
                try:
                    cmd_queue.put_nowait(None)
                except queue.Full:
                    pass

            cv2.imshow("Gesture Control", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:
        print("\n[Main] Interrupted.")
    finally:
        stop_event.set()
        tracker.stop()
        cv2.destroyAllWindows()
        ctrl.join(timeout=2.0)
        print("[Main] All threads stopped.")


if __name__ == "__main__":
    main()
