# Sound Data Logger

A modern Windows companion app for the **RS PRO RS-8852** sound level meter —
a replacement for the dated software that ships with it. Connect the meter
over USB and watch live decibel readings stream into a scope-style plot,
load the recordings stored in the meter's memory, and control every meter
setting without touching the device.

![Live measurement view](Documentation/screenshots/live-view.png)

## Features

- **Live plotting** — display readings stream in about twice per second and
  are plotted against time, with minimum, maximum and arithmetic mean always
  visible
- **Meter memory** — load the recordings stored by the meter's REC
  datalogger (without deleting them) and view any of them in the plot
- **Full meter control** — switch dBA/dBC weighting, Fast/Slow response,
  Live/Max/Min mode and the level range, start/stop recording, or power the
  meter off, all from the sidebar; every change is verified against the
  meter and retried automatically
- **Share results** — copy a picture of the plot and its measurement summary
  straight to the clipboard, save it as a PNG, or export the readings as a
  CSV file for Excel and analysis tools
- **Explained controls** — hover any button for a short explanation of what
  it does
- **Pause without losing data** — the plot freezes while readings keep
  buffering in the background
- **Honest measurements** — UNDER/OVER readings are flagged, the mean is
  clearly labelled as arithmetic (not Leq), and low battery or full memory
  are surfaced immediately
- **Single executable** — one `SoundDataLogger.exe`, no installation and no
  Python required

![Viewing a recording loaded from the meter](Documentation/screenshots/recording-view.png)

## Version history

| Version | Highlights |
| --- | --- |
| **v0.2.0** | Full meter control from the software: dBA/dBC, Fast/Slow, Live/Max/Min, level range, start/stop recording (with start/stop markers on the plot), power off. CSV export in Danish Excel format. UNDER/OVER readings visualized with hatched plot regions. Hover explanations on every control. Meter-clock check with warning on connect. Low-battery and memory-full indicators. Danish number formats and 24-hour times. Layout verified across PC resolutions from 900×600 to 2560×1440. |
| **v0.1.0** | Meter memory: load recordings stored on the meter (REC function) with their start time, interval and weighting, and view them in the plot. |
| **v0.0.0** | First release: live USB readings in a dark, scope-inspired WebView2 interface with plot statistics, buffered pause, clear, copy-to-clipboard, PNG export, single-file executable, and command-line tools. |

## What you need

- Windows 10 or 11 (64-bit)
- An RS PRO RS-8852 sound level meter and its USB cable
- The meter's USB serial driver ([Silicon Labs CP210x](https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers)).
  Windows usually installs it automatically the first time you plug the
  meter in.
- The [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/)
  (preinstalled on most Windows 10/11 systems)

No Python installation is needed to run the application.

## Quick start

1. Connect the meter to the computer with the USB cable and power it on.
2. **Briefly press the SETUP button** while the meter is on. This enables USB
   data transmission (and disables auto power-off). The app cannot see any
   readings until you do this.
3. Close the meter's original software if it is running — it holds the COM
   port.
4. Start `SoundDataLogger.exe`.
5. Pick the meter's port in the **METER PORT** list (it appears as a
   *Silicon Labs CP210x USB to UART Bridge*) and click **Connect**.
6. Readings appear in the plot about twice per second.

## The toolbar

| Button | What it does |
| --- | --- |
| **Connect / Disconnect** | Opens or closes the connection to the meter. Plotted readings stay on screen after disconnecting. |
| **↻** | Refreshes the list of COM ports. |
| **Pause / Resume** | Freezes the plot. New readings keep arriving in the background and appear when you press Resume. |
| **Clear** | Removes all plotted and buffered readings and resets the statistics. The meter itself is not changed. |
| **Copy image** | Puts a picture of the plot and the measurement summary on the clipboard, ready to paste into email, documents or chat. |
| **Export CSV** | Saves the plotted readings as a CSV file (`timestamp;sound_level_db`, semicolon-separated with Danish comma decimals — opens directly in Danish Excel). Exports whatever is displayed — live readings or a loaded recording. |
| **Save plot** | Saves the plot as a PNG file. |
| **Load** (sidebar, under METER MEMORY) | Fetches the recordings stored in the meter's memory (made with its REC function). Recordings stay on the meter. Click a recording in the list to view it in the plot; press **Resume** to return to live readings. |

## Controlling the meter

When connected, the sidebar lets you change the meter's settings directly —
the software sends the change and verifies it against the meter, retrying
automatically (the meter often ignores commands, so a change can take a few
seconds):

- **Frequency**: dBA / dBC weighting
- **Response**: Fast / Slow time weighting
- **Mode**: Live / Max hold / Min hold
- **Level**: measurement range — Lo (30–80 dB), Med (50–100 dB),
  Hi (80–130 dB) or Auto (30–130 dB)
- **Start/Stop recording**: toggles the meter's own REC datalogger. The meter
  must be in Live mode, and its memory must not be full. Start and stop are
  marked on the live plot with red dashed lines.
- **Power off meter**: turns the meter off (it must be turned back on by
  hand).

A **LOW BATTERY** indicator appears in the title bar when the meter reports a
low battery, and the sidebar warns when the meter's memory is full (clear it
by powering the meter on while holding REC).

## Reading the display

- The **left panel** shows the latest reading and the meter's current
  settings: frequency weighting (dBA/dBC), response (FAST/SLOW) and whether
  the reading is within the selected level range.
- The **bottom panel** shows minimum, maximum, arithmetic mean and the number
  of readings for everything currently plotted.
- The mean is an **arithmetic mean of display readings, not Leq** (the
  equivalent continuous sound level used in acoustics standards).
- **UNDER / OVER** means the sound level is outside the range selected on the
  meter. Such readings are drawn over a hatched background (amber = UNDER,
  red = OVER) because they may be unreliable — press the meter's **LEVEL**
  button (or use the Level control) to pick a better range. The hatching and
  its legend only appear when such readings are on screen.
- Timestamps for live readings come from the computer's clock.
- Timestamps of loaded recordings come from the **meter's own clock**,
  which uses a 12-hour format without transmitting AM/PM — recorded times can
  therefore be off by 12 hours, and are wrong if the meter's clock is not
  set. When connecting, the app compares the meter's clock with the PC and
  shows a warning with the measured offset if they differ by more than two
  minutes.

## Setting the meter's clock

The clock cannot be set over USB — it is set on the meter itself:

1. With the meter **off**, hold **SETUP** and power it on. When **TIME**
   appears, release SETUP; the display shows the date.
2. Press **SETUP** again to step through the fields: minute → hour
   (`h-A` = AM, `h-P` = PM) → day → month → year. For each field press
   **LEVEL** to change the value and **HOLD** to save it.
3. A final SETUP press offers time-chip initialization (HOLD resets the
   clock); use it first if the clock refuses to adjust after a battery
   change.
4. Power-cycle the meter normally, then press SETUP briefly to re-enable USB
   data.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| No ports found | Check the USB cable, then click ↻. If it still does not appear, install the CP210x driver linked above. |
| "Access is denied" when connecting | Another program (or a second copy of this app) has the port open. Close it and try again. |
| Connected, but "No readings for 5 seconds" | Press **SETUP** briefly on the powered-on meter to enable USB transmission. |
| Loading recordings fails or times out | Make sure the meter is not currently recording (REC on the display) and try again. |
| "The meter's clock is off" warning | Recordings will carry wrong timestamps until the clock is set — see [Setting the meter's clock](#setting-the-meters-clock). |
| Readings show UNDER or OVER | Press **LEVEL** on the meter to select a range that covers the sound level. |
| The window is blank | Install the WebView2 Runtime linked above. |

## Current limitations

- Measurement sessions cannot be saved and reopened in the app; use
  **Export CSV** to keep the data.

The plan is tracked in [Documentation/TODO.md](Documentation/TODO.md) and the
design in
[Documentation/Design requirements.md](Documentation/Design%20requirements.md).

## For developers

Run from source (Python 3.13+ on Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Run the tests:

```powershell
.\.venv\Scripts\python -m unittest
```

Build the single-file executable (output: `dist\SoundDataLogger.exe`):

```powershell
.\.venv\Scripts\python -m pip install -r requirements-build.txt
.\.venv\Scripts\python -m PyInstaller --noconfirm --onefile --windowed --name SoundDataLogger --add-data "$(Get-Location)\ui;ui" --specpath build app.py
```

Two earlier command-line tools remain available: `meter.py` prints timestamped
readings to the terminal and `plot_live.py` shows a basic matplotlib plot.
Both take `--port COM5`.

```powershell
.\.venv\Scripts\python meter.py --port COM5 --count 5
.\.venv\Scripts\python plot_live.py --port COM5
```

## Acknowledgements

- The meter speaks the live packet format documented for the related
  [CEM DT-8852](https://sigrok.org/wiki/CEM_DT-8852); compatibility was
  verified against an actual RS-8852.
- Interface icons are based on [Feather Icons](https://feathericons.com/)
  (MIT license).
