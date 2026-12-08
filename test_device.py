import queue
import time
import unittest
from unittest.mock import patch

import serial

from device import MeterConnection


class FakeSerial:
    def __init__(self):
        self.data = queue.Queue()
        self.closed = False
        self.writes = []

    def read(self, _size):
        try:
            data = self.data.get(timeout=0.05)
        except queue.Empty:
            return b""
        if isinstance(data, Exception):
            raise data
        return data

    def write(self, data):
        self.writes.append(data)

    def close(self):
        self.closed = True


class MeterConnectionTests(unittest.TestCase):
    def setUp(self):
        self.meter = MeterConnection()
        self.port = FakeSerial()

    def tearDown(self):
        self.meter.disconnect()

    def wait_for(self, condition):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.01)
        self.fail("Timed out waiting for meter worker")

    def test_reads_settings_and_drains_samples(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.assertEqual(self.meter.connect("COM5"), {"ok": True})
        self.port.data.put(bytes.fromhex("a5 02 a5 1b 00 a5 08 a5 0d 04 87 a5 0b 00"))
        self.wait_for(lambda: bool(self.meter.samples))
        update = self.meter.get_updates()
        self.assertTrue(update["connected"])
        self.assertTrue(update["has_reading"])
        self.assertEqual(update["samples"][0][1], 48.7)
        self.assertEqual((update["frequency"], update["weighting"], update["range"]), ("A", "FAST", "UNDER"))
        self.assertEqual(self.meter.get_updates()["samples"], [])
        self.assertEqual(self.meter.disconnect(), {"ok": True})
        self.assertTrue(self.port.closed)

    def test_clear_discards_pending_samples(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(bytes.fromhex("a5 0d 04 87 a5 0b 00"))
        self.wait_for(lambda: bool(self.meter.samples))
        self.meter.clear_pending()
        self.assertEqual(self.meter.get_updates()["samples"], [])

    def test_open_failure_and_invalid_port_are_reported(self):
        self.assertIn("error", self.meter.connect(""))
        with patch("device.serial.Serial", side_effect=serial.SerialException("port busy")):
            self.assertIn("port busy", self.meter.connect("COM5")["error"])
        self.assertFalse(self.meter.get_updates()["connected"])

    def test_read_failure_is_reported_and_port_closed(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(serial.SerialException("device disconnected"))
        self.wait_for(lambda: not self.meter.connected)
        self.assertIn("device disconnected", self.meter.get_updates()["error"])
        self.assertTrue(self.port.closed)

    def test_no_readings_reports_waiting(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        with self.meter.lock:
            self.meter.connected_at = time.monotonic() - 6
        self.assertTrue(self.meter.get_updates()["waiting"])
        self.assertFalse(self.meter.get_updates()["has_reading"])

    def test_download_requests_and_delivers_recordings(self):
        self.assertIn("error", self.meter.request_recordings())
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.assertEqual(self.meter.request_recordings(), {"ok": True})
        self.assertIn("error", self.meter.request_recordings())
        self.wait_for(lambda: b"\xac" in self.port.writes)
        self.assertTrue(self.meter.get_updates()["downloading"])
        self.port.data.put(bytes.fromhex("bb 00 70 aa 25 12 08 14 30 00 02 ac 04 87 05 13 dd"))
        self.wait_for(lambda: self.meter.recordings is not None)
        update = self.meter.get_updates()
        self.assertFalse(update["downloading"])
        record = update["recordings"][0]
        self.assertEqual(record["weighting"], "A")
        self.assertEqual(record["interval_seconds"], 2)
        self.assertEqual(record["start"], "2025-12-08 14:30:00")
        self.assertEqual([value for _, value in record["samples"]], [48.7, 51.3])
        self.assertEqual(record["samples"][1][0] - record["samples"][0][0], 2000)
        self.assertIsNone(self.meter.get_updates()["recordings"])

    def test_download_timeout_reports_error_and_recovers(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        with patch("device.DOWNLOAD_ATTEMPTS", 2), patch("device.RESEND_INTERVAL", 0.01):
            self.meter.request_recordings()
            self.wait_for(lambda: self.meter.download_error is not None)
        update = self.meter.get_updates()
        self.assertIn("did not send", update["download_error"])
        self.assertFalse(update["downloading"])
        self.assertEqual(self.meter.request_recordings(), {"ok": True})


if __name__ == "__main__":
    unittest.main()
