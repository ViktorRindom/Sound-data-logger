# Sound Data Logger

This Windows application reads and plots live display values from the
RS PRO RS-8852. It does not yet save measurement sessions or download stored
recordings.

## Desktop application

The application requires the meter's USB serial driver and the Microsoft Edge
WebView2 Runtime. In the application, select the meter's COM port and click
**Connect**. Briefly press SETUP while the meter is powered on to enable USB
transmission. Close the original meter software if it is using the port.

Pause freezes the plot while readings continue to be buffered; Resume displays
them. Clear removes the displayed and buffered readings and resets the
statistics, without changing the meter. Save plot exports a PNG.
Copy image places the displayed plot and measurement summary on the Windows
clipboard for pasting into other applications.

The displayed mean is an arithmetic mean of display readings, not an
equivalent continuous sound level (Leq). UNDER or OVER values remain in the
plot and statistics; they are outside the selected measurement range and may
be unreliable. Adjust LEVEL as described in the meter's manual. Timestamps
come from the computer, not the meter.

## Run from source

Install Python 3, then in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

## Build a single Windows executable

On Windows, with the virtual environment created as above:

```powershell
.\.venv\Scripts\python -m pip install -r requirements-build.txt
.\.venv\Scripts\python -m PyInstaller --noconfirm --onefile --windowed --name SoundDataLogger --add-data "$(Get-Location)\ui;ui" --specpath build app.py
```

The output is `dist\SoundDataLogger.exe`. Users do not need Python, but still
need the USB driver and WebView2 Runtime. See
[Design requirements](Documentation/Design%20requirements.md) and
[TODO](Documentation/TODO.md) for planned capabilities.

## Earlier command-line tools

The original reader remains available:

```powershell
.\.venv\Scripts\python meter.py --port COM5
```

Press Ctrl+C to stop, or add `--count 5` to read five display values and exit.

To display a live plot instead, run:

```powershell
.\.venv\Scripts\python plot_live.py --port COM5
```

Close the plot window to stop.

The reader uses the live packet format documented for the related
[CEM DT-8852](https://sigrok.org/wiki/CEM_DT-8852); compatibility with this
RS PRO unit has been checked against its live stream.

Interface icons are based on [Feather Icons](https://feathericons.com/)
(MIT license).
