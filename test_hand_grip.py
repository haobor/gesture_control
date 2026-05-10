"""Simple hand grip test: open/close cycle to verify Modbus communication."""

import asyncio
import sys
import os

# Add SDK example path so we can use common_imports
sys.path.insert(0, "/home/brainco/project/stark-serialport-example/python")

from common_imports import sdk, modbus_open

PORT = "/dev/ttyUSB0"
BAUDRATE = 460800
SLAVE_ID = 126  # Left hand

FINGER_COUNT = 6
OPEN_POS = [0] * FINGER_COUNT
CLOSE_POS = [1000] * FINGER_COUNT


async def main():
    print(f"Opening {PORT} ...")
    client = await modbus_open(PORT, BAUDRATE)

    print("Setting normalized mode ...")
    await client.set_finger_unit_mode(SLAVE_ID, sdk.FingerUnitMode.Normalized)

    # Get device info
    info = await client.get_device_info(SLAVE_ID)
    print(f"Device: {info.description}")

    print("Starting grip test — 5 cycles (Ctrl+C to stop)")
    count = 0
    try:
        while count < 5:
            # Close (grip)
            print(f"  [{count+1}/5] Closing ...")
            await client.set_finger_positions(SLAVE_ID, CLOSE_POS)
            await asyncio.sleep(1.5)

            # Open (release)
            print(f"  [{count+1}/5] Opening ...")
            await client.set_finger_positions(SLAVE_ID, OPEN_POS)
            await asyncio.sleep(1.5)

            count += 1
    except KeyboardInterrupt:
        pass
    finally:
        print("Opening all fingers before exit ...")
        await client.set_finger_positions(SLAVE_ID, OPEN_POS)
        await sdk.modbus_close(client)
        print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
