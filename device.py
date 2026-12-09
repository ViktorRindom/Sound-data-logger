"""Thread-safe live meter connection used by the desktop interface."""

import threading
import time

import serial
from serial.tools import list_ports

from meter import COMMANDS, REQUEST_RECORDINGS, StreamParser

DOWNLOAD_ATTEMPTS = 10
RESEND_INTERVAL = 1.0
SETTING_ATTEMPTS = 8
SETTING_RESEND = 1.2
POWEROFF_ATTEMPTS = 5
POWEROFF_SILENCE = 2.0

SETTING_VALUES = {
    "frequency_weighting": ("A", "C"),
    "time_weighting": ("FAST", "SLOW"),
    "mode": ("live", "MAX", "MIN"),
    "level_range": ("30-80", "50-100", "80-130", "auto"),
    "recording": (True, False),
}


class MeterConnection:
    def __init__(self):
        self.lock = threading.Lock()
        self.control = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.connected = False
        self.error = None
        self.samples = []
        self.parser = StreamParser()
        self.last_reading = None
        self.connected_at = None
        self.download = None
        self.recordings = None
        self.download_error = None
        self.adjusting = None
        self.poweroff = None
        self.setting_applied = None
        self.setting_error = None
        self.powered_off = False
        self.last_bytes = None
        self.clock_checked = False
        self.clock_warning = None

    def get_ports(self):
        try:
            return {"ports": [{"device": p.device, "description": p.description}
                              for p in list_ports.comports()]}
        except (serial.SerialException, OSError) as error:
            return {"error": str(error)}

    def connect(self, name):
        with self.control:
            if not isinstance(name, str) or not name.strip():
                return {"error": "Select a COM port first."}
            if self.thread and self.thread.is_alive():
                return {"error": "Disconnect the current meter before connecting another."}
            try:
                port = serial.Serial(name, 9600, timeout=0.2)
            except (serial.SerialException, OSError, ValueError) as error:
                return {"error": str(error)}
            with self.lock:
                self.parser = StreamParser()
                self.samples = []
                self.error = None
                self.last_reading = None
                self.connected_at = time.monotonic()
                self.connected = True
                self.download = None
                self.recordings = None
                self.download_error = None
                self.adjusting = None
                self.poweroff = None
                self.setting_applied = None
                self.setting_error = None
                self.powered_off = False
                self.last_bytes = time.monotonic()
                self.clock_checked = False
                self.clock_warning = None
            self.stop_event.clear()
            self.thread = threading.Thread(target=self._read, args=(port,), daemon=True)
            self.thread.start()
            return {"ok": True}

    def request_recordings(self):
        with self.lock:
            if not self.connected:
                return {"error": "Connect to the meter first."}
            if self.download is not None:
                return {"error": "A download is already in progress."}
            self.download = {"attempts": 0, "next_send": 0.0}
            self.download_error = None
        return {"ok": True}

    def _setting_value(self, name):
        return getattr(self.parser, name)

    def set_setting(self, name, value):
        with self.lock:
            if not self.connected:
                return {"error": "Connect to the meter first."}
            if name not in SETTING_VALUES or value not in SETTING_VALUES[name]:
                return {"error": "Unknown setting."}
            if self.adjusting is not None or self.poweroff is not None:
                return {"error": "Another adjustment is still in progress."}
            if self.download is not None or self.parser.dump is not None:
                return {"error": "Wait for the recording download to finish."}
            if name == "recording" and value is True and self.parser.memory_full:
                return {"error": "The meter's memory is full. Power it on while holding REC to clear it."}
            if name == "recording" and self.parser.mode != "live":
                return {"error": "Switch to Live mode before changing recording."}
            if name == "recording" and self.parser.recording is None:
                return {"error": "Waiting for the meter to report its recording state. Try again in a few seconds."}
            if self._setting_value(name) == value:
                return {"ok": True}
            self.adjusting = {
                "name": name, "target": value, "attempts": 0, "next_send": 0.0,
                "last_seen": self._setting_value(name),
            }
        return {"ok": True}

    def power_off(self):
        with self.lock:
            if not self.connected:
                return {"error": "Connect to the meter first."}
            if self.adjusting is not None or self.poweroff is not None:
                return {"error": "Another adjustment is still in progress."}
            if self.download is not None or self.parser.dump is not None:
                return {"error": "Wait for the recording download to finish."}
            self.poweroff = {"attempts": 0, "next_send": 0.0}
        return {"ok": True}

    def _service_setting(self, port):
        with self.lock:
            adjusting = self.adjusting
            if adjusting is None:
                return
            current = self._setting_value(adjusting["name"])
            if current == adjusting["target"]:
                self.adjusting = None
                self.setting_applied = adjusting["name"]
                return
            if current != adjusting["last_seen"]:
                # The meter moved one step through its cycle; keep going.
                adjusting["last_seen"] = current
                adjusting["attempts"] = 0
            now = time.monotonic()
            if now < adjusting["next_send"]:
                return
            if adjusting["attempts"] >= SETTING_ATTEMPTS:
                self.adjusting = None
                self.setting_error = "The meter did not accept the change. Try again."
                return
            adjusting["attempts"] += 1
            adjusting["next_send"] = now + SETTING_RESEND
            command = COMMANDS[adjusting["name"]]
        port.write(command)

    def _service_poweroff(self, port):
        with self.lock:
            poweroff = self.poweroff
            if poweroff is None:
                return
            now = time.monotonic()
            if poweroff["attempts"] >= 1 and now - self.last_bytes >= POWEROFF_SILENCE:
                self.poweroff = None
                self.powered_off = True
                self.stop_event.set()
                return
            if now < poweroff["next_send"]:
                return
            if poweroff["attempts"] >= POWEROFF_ATTEMPTS:
                self.poweroff = None
                self.setting_error = "The meter did not power off."
                return
            poweroff["attempts"] += 1
            poweroff["next_send"] = now + RESEND_INTERVAL
        port.write(COMMANDS["power_off"])

    def _service_download(self, port):
        with self.lock:
            if self.parser.recordings is not None:
                self.recordings = self.parser.recordings
                self.parser.recordings = None
                self.download = None
                return
            if self.download is None or self.parser.dump is not None:
                return
            now = time.monotonic()
            if now < self.download["next_send"]:
                return
            if self.download["attempts"] >= DOWNLOAD_ATTEMPTS:
                self.download = None
                self.download_error = (
                    "The meter did not send its recordings. Make sure it is not "
                    "recording (REC) and try again."
                )
                return
            self.download["attempts"] += 1
            self.download["next_send"] = now + RESEND_INTERVAL
        port.write(REQUEST_RECORDINGS)

    def _read(self, port):
        try:
            while not self.stop_event.is_set():
                data = port.read(256)
                if data:
                    with self.lock:
                        self.last_bytes = time.monotonic()
                        readings = self.parser.feed(data)
                        if readings:
                            timestamp = int(time.time() * 1000)
                            self.samples.extend([[timestamp, value, flag] for value, flag in readings])
                            self.last_reading = time.monotonic()
                        if not self.clock_checked and self.parser.meter_time is not None:
                            self.clock_checked = True
                            now = time.localtime()
                            pc = (now.tm_hour % 12) * 3600 + now.tm_min * 60 + now.tm_sec
                            diff = abs(self.parser.meter_time - pc)
                            diff = min(diff, 43200 - diff)  # 12-hour wrap-around
                            if diff > 120:
                                self.clock_warning = round(diff / 60)
                self._service_download(port)
                self._service_setting(port)
                self._service_poweroff(port)
        except (serial.SerialException, OSError, ValueError) as error:
            with self.lock:
                if not self.stop_event.is_set():
                    self.error = str(error)
        finally:
            try:
                port.close()
            except (serial.SerialException, OSError) as error:
                with self.lock:
                    self.error = str(error)
            with self.lock:
                self.connected = False

    def disconnect(self):
        with self.control:
            self.stop_event.set()
            if self.thread:
                self.thread.join(timeout=2)
                if self.thread.is_alive():
                    return {"error": "The meter connection did not close. Try again."}
            return {"ok": True}

    def clear_pending(self):
        with self.lock:
            self.samples.clear()
        return {"ok": True}

    def get_updates(self):
        with self.lock:
            samples, self.samples = self.samples, []
            recordings, self.recordings = self.recordings, None
            download_error, self.download_error = self.download_error, None
            setting_applied, self.setting_applied = self.setting_applied, None
            setting_error, self.setting_error = self.setting_error, None
            powered_off, self.powered_off = self.powered_off, False
            clock_warning, self.clock_warning = self.clock_warning, None
            last_activity = self.last_reading or self.connected_at
            waiting = (
                self.connected and last_activity is not None
                and time.monotonic() - last_activity >= 5
            )
            return {
                "connected": self.connected,
                "error": self.error,
                "waiting": waiting,
                "has_reading": self.last_reading is not None,
                "range": self.parser.range_status,
                "frequency": self.parser.frequency_weighting,
                "weighting": self.parser.time_weighting,
                "mode": self.parser.mode,
                "level_range": self.parser.level_range,
                "recording": self.parser.recording,
                "memory_full": self.parser.memory_full,
                "battery_low": self.parser.battery_low,
                "adjusting": (
                    self.adjusting["name"] if self.adjusting is not None
                    else "power_off" if self.poweroff is not None else None
                ),
                "setting_applied": setting_applied,
                "setting_error": setting_error,
                "powered_off": powered_off,
                "clock_warning": clock_warning,
                "samples": samples,
                "downloading": self.download is not None or self.parser.dump is not None,
                "download_error": download_error,
                "recordings": None if recordings is None else [
                    {
                        "weighting": record["weighting"],
                        "interval_seconds": record["interval_seconds"],
                        "start": record["samples"][0][0].isoformat(sep=" ") if record["samples"] else "",
                        "samples": [
                            [int(moment.timestamp() * 1000), value]
                            for moment, value in record["samples"]
                        ],
                    }
                    for record in recordings
                ],
            }
