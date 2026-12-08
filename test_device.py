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

    def read(self, _size):
        try:
            data = self.data.get(timeout=0.05)
        except queue.Empty:
            return b""
        if isinstance(data, Exception):
            raise data
        return data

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


if __name__ == "__main__":
    unittest.main()
