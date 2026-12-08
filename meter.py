"""Read live display measurements from an RS-8852 sound meter."""

import argparse
from datetime import datetime
import sys
import time

import serial


PACKET_LENGTHS = {
    0x02: 0, 0x03: 0, 0x04: 0, 0x05: 0, 0x06: 3, 0x07: 0,
    0x08: 0, 0x09: 0, 0x0A: 0, 0x0B: 1, 0x0C: 0, 0x0D: 2,
    0x0E: 0, 0x0F: 0, 0x11: 0, 0x19: 0, 0x1A: 0, 0x1B: 1,
    0x1C: 1, 0x1F: 0, 0x30: 0, 0x40: 0, 0x4B: 0, 0x4C: 0,
}


class StreamParser:
    def __init__(self):
        self.buffer = bytearray()
        self.pending_measurement = None
        self.range_status = "unknown"
        self.frequency_weighting = "unknown"
        self.time_weighting = "unknown"

    def feed(self, data):
        self.buffer.extend(data)
        readings = []
        while self.buffer:
            if self.buffer[0] != 0xA5:
                del self.buffer[0]
                continue
            if len(self.buffer) < 2:
                break
            token = self.buffer[1]
            if token not in PACKET_LENGTHS:
                raise ValueError(f"Unknown packet token 0x{token:02x}")
            length = 2 + PACKET_LENGTHS[token]
            if len(self.buffer) < length:
                break
            payload = self.buffer[2:length]
            del self.buffer[:length]
            if token in (0x07, 0x08, 0x11):
                self.range_status = {0x07: "OVER", 0x08: "UNDER", 0x11: "in range"}[token]
            if token in (0x1B, 0x1C):
                self.frequency_weighting = {0x1B: "A", 0x1C: "C"}[token]
            if token in (0x02, 0x03):
                self.time_weighting = {0x02: "FAST", 0x03: "SLOW"}[token]
            if token == 0x0D:
                digits = [digit for byte in payload for digit in (byte >> 4, byte & 0x0F)]
                if any(digit > 9 for digit in digits):
                    raise ValueError("Invalid BCD sound level")
                self.pending_measurement = sum(
                    digit * place for digit, place in zip(digits, (1000, 100, 10, 1))
                ) / 10
            elif token == 0x0B:
                if self.pending_measurement is not None:
                    readings.append(self.pending_measurement)
                self.pending_measurement = None
            else:
                self.pending_measurement = None
        return readings


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, help="serial port, for example COM5")
    parser.add_argument("--count", type=positive_int, help="exit after this many readings")
    args = parser.parse_args()

    stream = StreamParser()
    received = 0
    deadline = time.monotonic() + 5
    try:
        with serial.Serial(args.port, 9600, timeout=1) as port:
            print("Listening for display readings; press Ctrl+C to stop.", flush=True)
            while True:
                for reading in stream.feed(port.read(64)):
                    print(f"{datetime.now().astimezone().isoformat(timespec='milliseconds')}  {reading:.1f} dB", flush=True)
                    received += 1
                    deadline = time.monotonic() + 5
                    if args.count is not None and received >= args.count:
                        return 0
                if time.monotonic() >= deadline:
                    print("No display readings for 5 seconds. Check the connection and press SETUP on the powered-on meter to enable USB transmission.", file=sys.stderr)
                    return 1
    except (serial.SerialException, OSError, ValueError) as error:
        print(f"Meter read failed: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
