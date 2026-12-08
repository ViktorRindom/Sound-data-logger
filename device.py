"""Thread-safe live meter connection used by the desktop interface."""

import threading
import time

import serial
from serial.tools import list_ports

from meter import StreamParser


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
            self.stop_event.clear()
            self.thread = threading.Thread(target=self._read, args=(port,), daemon=True)
            self.thread.start()
            return {"ok": True}

    def _read(self, port):
        try:
            while not self.stop_event.is_set():
                data = port.read(256)
                if data:
                    with self.lock:
                        readings = self.parser.feed(data)
                        if readings:
                            timestamp = int(time.time() * 1000)
                            self.samples.extend([[timestamp, value] for value in readings])
                            self.last_reading = time.monotonic()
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
                "samples": samples,
            }
