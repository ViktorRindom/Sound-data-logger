import unittest
from datetime import datetime
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backend_bases import MouseEvent

from plot_live import LivePlot


class FakePort:
    def __init__(self, data):
        self.data = data

    @property
    def in_waiting(self):
        return len(self.data)

    def read(self, size):
        data, self.data = self.data[:size], self.data[size:]
        return data


class LivePlotTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def click(self, button):
        canvas = button.ax.figure.canvas
        x, y = button.ax.transAxes.transform((0.5, 0.5))
        for event in ("button_press_event", "button_release_event"):
            canvas.callbacks.process(event, MouseEvent(event, canvas, x, y, button=1))

    def test_plot_updates_readings_statistics_and_range(self):
        port = FakePort(bytes.fromhex("a5 08 a5 0d 04 87 a5 0b 00 a5 0d 05 13 a5 0b 00"))
        plot = LivePlot(port)
        plot.update()
        self.assertEqual(list(plot.line.get_ydata()), [48.7, 51.3])
        self.assertIn("UNDER", plot.axes.get_title())
        self.assertIn("Min: 48.7 dB", plot.stats.get_text())
        self.assertIn("Max: 51.3 dB", plot.stats.get_text())
        self.assertIn("Arithmetic mean: 50.0 dB", plot.stats.get_text())
        self.assertEqual(
            plot.axes.xaxis.get_major_formatter().tz,
            datetime.now().astimezone().tzinfo,
        )

    def test_timeout_is_visible(self):
        plot = LivePlot(FakePort(b""))
        plot.deadline = 0
        with patch("sys.stderr"):
            plot.update()
        self.assertIn("No display readings", plot.error)
        self.assertIn("Stopped:", plot.axes.get_title())

    def test_pause_buffers_readings_until_resume(self):
        port = FakePort(bytes.fromhex("a5 0d 04 87 a5 0b 00"))
        plot = LivePlot(port)
        plot.update()
        self.click(plot.pause_button)
        self.assertEqual(plot.pause_button.label.get_text(), "Resume")
        port.data = bytes.fromhex("a5 0d 05 13 a5 0b 00")
        plot.update()
        self.assertEqual(list(plot.line.get_ydata()), [48.7])
        self.assertNotIn("51.3", plot.stats.get_text())
        self.assertIn("Paused (buffering)", plot.axes.get_title())
        self.click(plot.pause_button)
        self.assertEqual(list(plot.line.get_ydata()), [48.7, 51.3])
        self.assertIn("Max: 51.3 dB", plot.stats.get_text())
        self.assertEqual(plot.pause_button.label.get_text(), "Pause")

    def test_clear_discards_displayed_and_buffered_readings(self):
        port = FakePort(bytes.fromhex("a5 0d 04 87 a5 0b 00"))
        plot = LivePlot(port)
        plot.update()
        self.click(plot.pause_button)
        port.data = bytes.fromhex("a5 0d 05 13 a5 0b 00")
        plot.update()
        self.click(plot.clear_button)
        self.assertEqual(plot.values, [])
        self.assertEqual(list(plot.line.get_ydata()), [])
        self.assertEqual(plot.stats.get_text(), "Waiting for readings")
        port.data = bytes.fromhex("a5 0d 04 20 a5 0b 00")
        plot.update()
        self.click(plot.pause_button)
        self.assertEqual(list(plot.line.get_ydata()), [42.0])

    def test_malformed_stream_is_visible(self):
        plot = LivePlot(FakePort(bytes.fromhex("a5 ff")))
        with patch("sys.stderr"):
            plot.update()
        self.assertIn("Unknown packet", plot.error)


if __name__ == "__main__":
    unittest.main()
