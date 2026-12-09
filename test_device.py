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
        self.on_write = None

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
        if self.on_write:
            self.on_write(data)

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
        self.port.data.put(bytes.fromhex(
            "a5 02 a5 1b 00 a5 08 a5 0d 04 87 a5 0b 00"  # UNDER, 48.7
            "a5 07 a5 0d 09 99 a5 0b 00"                  # OVER, 99.9
            "a5 11 a5 0d 05 00 a5 0b 00"                  # in range, 50.0
        ))
        self.wait_for(lambda: len(self.meter.samples) >= 3)
        update = self.meter.get_updates()
        self.assertTrue(update["connected"])
        self.assertTrue(update["has_reading"])
        self.assertEqual([[v, f] for _, v, f in update["samples"]], [[48.7, 1], [99.9, 2], [50.0, 0]])
        self.assertEqual((update["frequency"], update["weighting"], update["range"]), ("A", "FAST", "in range"))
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

    def encode_meter_time(self, seconds):
        hour = (seconds // 3600) % 12
        display = 12 if hour == 0 else hour
        bcd = lambda n: ((n // 10) << 4) | (n % 10)
        return bytes([0xA5, 0x06, 0x20 | bcd(display), bcd(seconds % 3600 // 60), bcd(seconds % 60)])

    def pc_clock_seconds(self):
        now = time.localtime()
        return (now.tm_hour % 12) * 3600 + now.tm_min * 60 + now.tm_sec

    def test_clock_offset_warns_once_on_connect(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(self.encode_meter_time((self.pc_clock_seconds() + 1800) % 43200))
        self.wait_for(lambda: self.meter.clock_warning is not None)
        update = self.meter.get_updates()
        self.assertAlmostEqual(update["clock_warning"], 30, delta=1)
        self.assertIsNone(self.meter.get_updates()["clock_warning"])

    def test_clock_in_sync_does_not_warn(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(self.encode_meter_time(self.pc_clock_seconds()))
        self.wait_for(lambda: self.meter.clock_checked)
        self.assertIsNone(self.meter.get_updates()["clock_warning"])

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

    def test_set_setting_sends_toggle_until_stream_confirms(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(bytes.fromhex("a5 02"))  # stream reports FAST
        self.wait_for(lambda: self.meter.parser.time_weighting == "FAST")
        self.assertEqual(self.meter.set_setting("time_weighting", "FAST"), {"ok": True})
        self.assertEqual(self.port.writes, [])
        with patch("device.SETTING_RESEND", 0.05):
            self.assertEqual(self.meter.set_setting("time_weighting", "SLOW"), {"ok": True})
            self.assertIn("error", self.meter.set_setting("frequency_weighting", "C"))
            self.wait_for(lambda: self.port.writes.count(b"\x77") >= 2)  # first toggle ignored
            self.port.data.put(bytes.fromhex("a5 03"))  # meter now reports SLOW
            self.wait_for(lambda: self.meter.setting_applied is not None)
        update = self.meter.get_updates()
        self.assertEqual(update["setting_applied"], "time_weighting")
        self.assertIsNone(update["adjusting"])
        self.assertEqual(update["weighting"], "SLOW")

    def test_level_range_cycles_until_target(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(bytes.fromhex("a5 30"))  # Lo
        self.wait_for(lambda: self.meter.parser.level_range == "30-80")
        advance = iter([bytes.fromhex("a5 4b"), bytes.fromhex("a5 4c")])  # Lo -> Med -> Hi
        self.port.on_write = lambda data: self.port.data.put(next(advance)) if data == b"\x88" else None
        with patch("device.SETTING_RESEND", 0.05):
            self.meter.set_setting("level_range", "80-130")
            self.wait_for(lambda: self.meter.setting_applied is not None)
        self.assertEqual(self.meter.get_updates()["level_range"], "80-130")

    def test_setting_timeout_reports_error(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(bytes.fromhex("a5 1b 00"))
        self.wait_for(lambda: self.meter.parser.frequency_weighting == "A")
        with patch("device.SETTING_ATTEMPTS", 2), patch("device.SETTING_RESEND", 0.01):
            self.meter.set_setting("frequency_weighting", "C")
            self.wait_for(lambda: self.meter.setting_error is not None)
        self.assertIn("did not accept", self.meter.get_updates()["setting_error"])
        self.assertEqual(self.meter.set_setting("frequency_weighting", "C"), {"ok": True})

    def test_recording_blocked_when_memory_full_and_invalid_settings_rejected(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.assertIn("error", self.meter.set_setting("volume", "11"))
        self.assertIn("error", self.meter.set_setting("time_weighting", "fast"))
        self.port.data.put(bytes.fromhex("a5 09 a5 1a a5 0e"))
        self.wait_for(lambda: self.meter.parser.memory_full is True)
        self.assertIn("memory is full", self.meter.set_setting("recording", True)["error"])
        self.assertEqual(self.meter.set_setting("recording", False), {"ok": True})

    def test_recording_requires_live_mode_and_known_state(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        self.port.data.put(bytes.fromhex("a5 04"))  # MAX mode, recording state never reported
        self.wait_for(lambda: self.meter.parser.mode == "MAX")
        self.assertIn("Live mode", self.meter.set_setting("recording", True)["error"])
        self.port.data.put(bytes.fromhex("a5 0e"))
        self.wait_for(lambda: self.meter.parser.mode == "live")
        self.assertIn("recording state", self.meter.set_setting("recording", True)["error"])

    def test_power_off_sends_command_and_disconnects_on_silence(self):
        with patch("device.serial.Serial", return_value=self.port):
            self.meter.connect("COM5")
        with patch("device.POWEROFF_SILENCE", 0.1), patch("device.RESEND_INTERVAL", 0.05):
            self.assertEqual(self.meter.power_off(), {"ok": True})
            self.wait_for(lambda: not self.meter.connected)
        self.assertIn(b"\x33", self.port.writes)
        update = self.meter.get_updates()
        self.assertTrue(update["powered_off"])
        self.assertFalse(update["connected"])
        self.assertTrue(self.port.closed)


if __name__ == "__main__":
    unittest.main()
