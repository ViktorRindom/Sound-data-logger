"""Read live display measurements from an RS-8852 sound meter."""

import argparse
from datetime import datetime, timedelta
import sys
import time

import serial


PACKET_LENGTHS = {
    0x02: 0, 0x03: 0, 0x04: 0, 0x05: 0, 0x06: 3, 0x07: 0,
    0x08: 0, 0x09: 0, 0x0A: 0, 0x0B: 1, 0x0C: 0, 0x0D: 2,
    0x0E: 0, 0x0F: 0, 0x11: 0, 0x19: 0, 0x1A: 0, 0x1B: 1,
    0x1C: 1, 0x1F: 0, 0x30: 0, 0x40: 0, 0x4B: 0, 0x4C: 0,
}

REQUEST_RECORDINGS = b"\xac"

COMMANDS = {
    "power_off": b"\x33",
    "recording": b"\x55",
    "mode": b"\x11",
    "time_weighting": b"\x77",
    "level_range": b"\x88",
    "frequency_weighting": b"\x99",
}


def bcd(byte):
    high, low = byte >> 4, byte & 0x0F
    if high > 9 or low > 9:
        raise ValueError(f"Invalid BCD byte 0x{byte:02x}")
    return high * 10 + low


def decode_level(high_byte, low_byte):
    return (bcd(high_byte) * 100 + bcd(low_byte)) / 10


class RecordingDump:
    """Parses the 0xBB memory dump the meter sends after REQUEST_RECORDINGS."""

    def __init__(self, length_field):
        self.expected = (length_field[0] << 8 | length_field[1]) - 100
        self.consumed = 0
        self.records = []
        self.current = None
        self.metadata = None

    def _finish_record(self):
        if self.current is None:
            return
        raw = self.current.pop("raw")
        if len(raw) % 2:
            raw = raw[:-1]  # the meter appends a stray half-sample byte
        start = self.current.pop("start_datetime")
        interval = self.current["interval_seconds"]
        self.current["samples"] = [
            [start + timedelta(seconds=index * interval), decode_level(raw[position], raw[position + 1])]
            for index, position in enumerate(range(0, len(raw), 2))
        ]
        self.records.append(self.current)
        self.current = None

    def _finish_metadata(self):
        meta = self.metadata
        self.metadata = None
        # The meter has a 12-hour clock; the hour byte's high bits are an
        # undocumented flag (observed 0x20/0x30), so AM/PM is not available.
        hour = bcd(meta[3] & 0x1F)
        self.current["start_datetime"] = datetime(
            2000 + bcd(meta[0]), bcd(meta[1]), bcd(meta[2]), hour, bcd(meta[4]), bcd(meta[5])
        )
        interval = bcd(meta[6])
        self.current["interval_seconds"] = interval if interval > 0 else 1
        self.current["raw"] = bytearray()

    def feed_byte(self, byte):
        """Consumes one dump byte; returns True when the dump is complete."""
        if self.metadata is not None:
            self.metadata.append(byte)
            self.consumed += 1
            if len(self.metadata) == 7:
                self._finish_metadata()
            return False
        if byte == 0xDD:
            self._finish_record()
            return True
        if byte in (0xAA, 0xCC):
            self._finish_record()
            self.consumed += 1
            if self.expected > self.consumed:
                self.current = {"weighting": "A" if byte == 0xAA else "C"}
                self.metadata = bytearray()
            return False
        if byte == 0xAC:
            return False
        if self.current is None or "raw" not in self.current:
            raise ValueError(f"Unexpected recording dump byte 0x{byte:02x}")
        self.current["raw"].append(byte)
        self.consumed += 1
        return False


class StreamParser:
    def __init__(self):
        self.buffer = bytearray()
        self.pending_measurement = None
        self.range_status = "unknown"
        self.frequency_weighting = "unknown"
        self.time_weighting = "unknown"
        self.mode = "unknown"
        self.level_range = "unknown"
        self.recording = None
        self.memory_full = None
        self.battery_low = None
        self.meter_time = None
        self.dump = None
        self.recordings = None

    def feed(self, data):
        self.buffer.extend(data)
        readings = []
        while self.buffer:
            if self.dump is not None:
                if self.dump.feed_byte(self.buffer.pop(0)):
                    self.recordings = self.dump.records
                    self.dump = None
                continue
            if self.buffer[0] == 0xBB:
                if len(self.buffer) < 3:
                    break
                self.dump = RecordingDump(self.buffer[1:3])
                del self.buffer[:3]
                continue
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
            if token in (0x04, 0x05, 0x0E):
                self.mode = {0x04: "MAX", 0x05: "MIN", 0x0E: "live"}[token]
            if token in (0x30, 0x40, 0x4B, 0x4C):
                self.level_range = {0x30: "30-80", 0x40: "auto", 0x4B: "50-100", 0x4C: "80-130"}[token]
            if token in (0x0A, 0x1A):
                self.recording = token == 0x0A
            if token in (0x09, 0x19):
                self.memory_full = token == 0x09
            if token in (0x0F, 0x1F):
                self.battery_low = token == 0x0F
            if token == 0x06:
                try:
                    # 12-hour clock; the hour byte's high bits are a flag.
                    self.meter_time = (
                        (bcd(payload[0] & 0x1F) % 12) * 3600
                        + bcd(payload[1]) * 60 + bcd(payload[2])
                    )
                except ValueError:
                    self.meter_time = None
            if token == 0x0D:
                digits = [digit for byte in payload for digit in (byte >> 4, byte & 0x0F)]
                if any(digit > 9 for digit in digits):
                    raise ValueError("Invalid BCD sound level")
                self.pending_measurement = sum(
                    digit * place for digit, place in zip(digits, (1000, 100, 10, 1))
                ) / 10
            elif token == 0x0B:
                if self.pending_measurement is not None:
                    flag = {"UNDER": 1, "OVER": 2}.get(self.range_status, 0)
                    readings.append([self.pending_measurement, flag])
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
                for reading, _flag in stream.feed(port.read(64)):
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
