"""Plot live display measurements from an RS-8852 sound meter."""

import argparse
from datetime import datetime
import sys
import time

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.widgets import Button
import serial

from meter import StreamParser


class LivePlot:
    def __init__(self, port):
        self.port = port
        self.parser = StreamParser()
        self.times = []
        self.values = []
        self.paused = False
        self.error = None
        self.deadline = time.monotonic() + 5

        self.figure, self.axes = plt.subplots()
        self.figure.canvas.manager.set_window_title("RS-8852 live sound level")
        self.line, = self.axes.plot([], [], marker=".", linewidth=1)
        self.axes.set_xlabel("Local time")
        self.axes.set_ylabel("Sound level (dB)")
        self.axes.grid(True, alpha=0.3)
        self.axes.xaxis.set_major_formatter(
            mdates.DateFormatter("%H:%M:%S", tz=datetime.now().astimezone().tzinfo)
        )
        self.stats = self.figure.text(0.5, 0.14, "Waiting for readings", ha="center")
        self.figure.subplots_adjust(bottom=0.28)
        self.pause_button = Button(self.figure.add_axes([0.35, 0.03, 0.12, 0.07]), "Pause")
        self.clear_button = Button(self.figure.add_axes([0.53, 0.03, 0.12, 0.07]), "Clear")
        self.pause_button.on_clicked(self.toggle_pause)
        self.clear_button.on_clicked(self.clear)
        self._set_title()
        self.timer = self.figure.canvas.new_timer(interval=200)
        self.timer.add_callback(self.update)
        self.timer.start()

    def _set_title(self):
        if self.error:
            self.axes.set_title(f"Stopped: {self.error}", color="red", wrap=True)
        else:
            state = "Paused (buffering) - " if self.paused else ""
            self.axes.set_title(f"{state}Meter range: {self.parser.range_status} (check dBA/dBC and FAST/SLOW on meter)")

    def _refresh_plot(self):
        self.line.set_data(self.times, self.values)
        self.axes.relim()
        if self.values:
            self.axes.autoscale_view()
            self.stats.set_text(
                f"Min: {min(self.values):.1f} dB   Max: {max(self.values):.1f} dB   "
                f"Arithmetic mean: {sum(self.values) / len(self.values):.1f} dB (not Leq)"
            )
        else:
            now = mdates.date2num(datetime.now().astimezone())
            self.axes.set_xlim(now - 1 / 86400, now + 1 / 86400, auto=True)
            self.axes.set_ylim(0, 130, auto=True)
            self.stats.set_text("Waiting for readings")

    def toggle_pause(self, _event):
        self.paused = not self.paused
        self.pause_button.label.set_text("Resume" if self.paused else "Pause")
        if not self.paused:
            self._refresh_plot()
        self._set_title()
        self.figure.canvas.draw_idle()

    def clear(self, _event):
        self.times.clear()
        self.values.clear()
        self._refresh_plot()
        self.figure.canvas.draw_idle()

    def update(self):
        try:
            data = self.port.read(min(self.port.in_waiting, 4096))
            readings = [value for value, _flag in self.parser.feed(data)]
            if readings:
                now = datetime.now().astimezone()
                self.times.extend([now] * len(readings))
                self.values.extend(readings)
                self.deadline = time.monotonic() + 5
                if not self.paused:
                    self._refresh_plot()
            if time.monotonic() >= self.deadline:
                raise TimeoutError("No display readings for 5 seconds. Check the connection and press SETUP on the powered-on meter.")
            self._set_title()
        except (serial.SerialException, OSError, ValueError) as error:
            self.error = str(error)
            self.timer.stop()
            self._set_title()
            print(f"Meter read failed: {self.error}", file=sys.stderr)
        self.figure.canvas.draw_idle()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, help="serial port, for example COM5")
    args = parser.parse_args()
    try:
        with serial.Serial(args.port, 9600, timeout=0) as port:
            plot = LivePlot(port)
            try:
                plt.show()
            finally:
                plot.timer.stop()
            return 1 if plot.error else 0
    except (serial.SerialException, OSError) as error:
        print(f"Could not open meter: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
