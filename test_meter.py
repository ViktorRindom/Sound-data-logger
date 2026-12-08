import unittest

from meter import StreamParser


class StreamParserTests(unittest.TestCase):
    def test_fragmented_display_reading(self):
        parser = StreamParser()
        self.assertEqual(parser.feed(bytes.fromhex("ff a5 0d 04")), [])
        self.assertEqual(parser.feed(bytes.fromhex("87 a5 0b")), [])
        self.assertEqual(parser.feed(bytes.fromhex("00")), [48.7])

    def test_bargraph_readings_are_not_display_readings(self):
        parser = StreamParser()
        self.assertEqual(
            parser.feed(bytes.fromhex("a5 0d 04 99 a5 0c a5 0d 04 87 a5 0b 00")),
            [48.7],
        )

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


if __name__ == "__main__":
    unittest.main()
