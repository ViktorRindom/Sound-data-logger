import unittest
from datetime import datetime

from meter import StreamParser

# One dBA record: metadata 2025-12-08 14:30:00, 2 s interval, samples 48.7 and 51.3 dB.
DUMP = bytes.fromhex("bb 00 70 aa 25 12 08 14 30 00 02 ac 04 87 05 13 dd")


class StreamParserTests(unittest.TestCase):
    def test_fragmented_display_reading(self):
        parser = StreamParser()
        self.assertEqual(parser.feed(bytes.fromhex("ff a5 0d 04")), [])
        self.assertEqual(parser.feed(bytes.fromhex("87 a5 0b")), [])
        self.assertEqual(parser.feed(bytes.fromhex("00")), [[48.7, 0]])

    def test_bargraph_readings_are_not_display_readings(self):
        parser = StreamParser()
        self.assertEqual(
            parser.feed(bytes.fromhex("a5 0d 04 99 a5 0c a5 0d 04 87 a5 0b 00")),
            [[48.7, 0]],
        )

    def test_readings_are_flagged_with_under_or_over(self):
        parser = StreamParser()
        readings = parser.feed(bytes.fromhex(
            "a5 08 a5 0d 04 87 a5 0b 00"  # UNDER
            "a5 07 a5 0d 09 99 a5 0b 00"  # OVER
            "a5 11 a5 0d 05 00 a5 0b 00"  # in range
        ))
        self.assertEqual(readings, [[48.7, 1], [99.9, 2], [50.0, 0]])

    def test_invalid_bcd_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Invalid BCD"):
            StreamParser().feed(bytes.fromhex("a5 0d 0a 99"))

    def test_display_marker_does_not_reuse_stale_measurement(self):
        parser = StreamParser()
        self.assertEqual(parser.feed(bytes.fromhex("a5 0d 04 87 a5 02 a5 0b 00")), [])

    def test_unknown_packet_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Unknown packet"):
            StreamParser().feed(bytes.fromhex("a5 ff"))

    def test_range_status_is_updated(self):
        parser = StreamParser()
        self.assertEqual(parser.range_status, "unknown")
        parser.feed(bytes.fromhex("a5 08"))
        self.assertEqual(parser.range_status, "UNDER")
        parser.feed(bytes.fromhex("a5 11"))
        self.assertEqual(parser.range_status, "in range")

    def test_setting_tokens_are_tracked(self):
        parser = StreamParser()
        self.assertEqual((parser.mode, parser.level_range, parser.recording), ("unknown", "unknown", None))
        parser.feed(bytes.fromhex("a5 04 a5 30 a5 0a a5 09 a5 0f"))
        self.assertEqual(parser.mode, "MAX")
        self.assertEqual(parser.level_range, "30-80")
        self.assertTrue(parser.recording)
        self.assertTrue(parser.memory_full)
        self.assertTrue(parser.battery_low)
        parser.feed(bytes.fromhex("a5 0e a5 40 a5 1a a5 19 a5 1f"))
        self.assertEqual(parser.mode, "live")
        self.assertEqual(parser.level_range, "auto")
        self.assertFalse(parser.recording)
        self.assertFalse(parser.memory_full)
        self.assertFalse(parser.battery_low)

    def test_recording_dump_between_live_packets(self):
        parser = StreamParser()
        readings = parser.feed(bytes.fromhex("a5 0d 04 87 a5 0b 00") + DUMP + bytes.fromhex("a5 0d 05 00 a5 0b 00"))
        self.assertEqual(readings, [[48.7, 0], [50.0, 0]])
        self.assertEqual(len(parser.recordings), 1)
        record = parser.recordings[0]
        self.assertEqual(record["weighting"], "A")
        self.assertEqual(record["interval_seconds"], 2)
        self.assertEqual(record["samples"], [
            [datetime(2025, 12, 8, 14, 30, 0), 48.7],
            [datetime(2025, 12, 8, 14, 30, 2), 51.3],
        ])

    def test_meter_time_is_parsed(self):
        parser = StreamParser()
        self.assertIsNone(parser.meter_time)
        parser.feed(bytes.fromhex("a5 06 25 54 51"))  # flag nibble + 5:54:51
        self.assertEqual(parser.meter_time, 5 * 3600 + 54 * 60 + 51)
        parser.feed(bytes.fromhex("a5 06 32 00 00"))  # 12 o'clock wraps to 0
        self.assertEqual(parser.meter_time, 0)
        parser.feed(bytes.fromhex("a5 06 25 7f 00"))  # invalid BCD is ignored
        self.assertIsNone(parser.meter_time)

    def test_recording_dump_fed_byte_by_byte(self):
        parser = StreamParser()
        for index in range(len(DUMP)):
            parser.feed(DUMP[index:index + 1])
        self.assertEqual(len(parser.recordings[0]["samples"]), 2)

    def test_trailing_garbage_byte_is_discarded(self):
        dump = bytes.fromhex("bb 00 71 aa 25 12 08 14 30 00 02 ac 04 87 05 13 04 dd")
        parser = StreamParser()
        parser.feed(dump)
        self.assertEqual([value for _, value in parser.recordings[0]["samples"]], [48.7, 51.3])

    def test_empty_memory_dump(self):
        parser = StreamParser()
        parser.feed(bytes.fromhex("bb 00 64 aa dd"))
        self.assertEqual(parser.recordings, [])

    def test_hour_flag_nibble_is_masked_and_dbc_weighting(self):
        dump = bytes.fromhex("bb 00 6d cc 25 12 08 30 30 00 01 ac 04 87 dd")
        parser = StreamParser()
        parser.feed(dump)
        record = parser.recordings[0]
        self.assertEqual(record["weighting"], "C")
        self.assertEqual(record["samples"][0][0], datetime(2025, 12, 8, 10, 30, 0))

    def test_corrupt_dump_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Unexpected recording dump byte"):
            StreamParser().feed(bytes.fromhex("bb 00 70 04 87"))


if __name__ == "__main__":
    unittest.main()
