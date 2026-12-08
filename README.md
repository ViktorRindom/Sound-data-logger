# Sound Data Logger

A simple Windows application for the **RS PRO RS-8852** sound level meter.
It shows live readings from the meter over USB, downloads recordings stored
in the meter's memory, plots them against time, and lets you copy or save the
plot together with its measurement summary — a modern replacement for the
software that ships with the meter.

It does not yet save measurement sessions to disk; see
[Current limitations](#current-limitations).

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
| **Save plot** | Saves the plot as a PNG file. |
| **Download recordings** (sidebar) | Fetches the recordings stored in the meter's memory (made with its REC function). Recordings stay on the meter. Click a recording in the list to view it in the plot; press **Resume** to return to live readings. |

## Reading the display

- The **left panel** shows the latest reading and the meter's current
  settings: frequency weighting (dBA/dBC), response (FAST/SLOW) and whether
  the reading is within the selected level range.
- The **bottom panel** shows minimum, maximum, arithmetic mean and the number
  of readings for everything currently plotted.
- The mean is an **arithmetic mean of display readings, not Leq** (the
  equivalent continuous sound level used in acoustics standards).
- **UNDER / OVER** means the sound level is outside the range selected on the
  meter. Such readings stay in the plot but may be unreliable — press the
  meter's **LEVEL** button to pick a better range (or Auto).
- Timestamps for live readings come from the computer's clock.
- Timestamps of downloaded recordings come from the **meter's own clock**,
  which uses a 12-hour format without transmitting AM/PM — recorded times can
  therefore be off by 12 hours, and are wrong if the meter's clock is not
  set (see the meter manual's SETUP instructions).

## Troubleshooting

| Problem | What to try |
| --- | --- |
| No ports found | Check the USB cable, then click ↻. If it still does not appear, install the CP210x driver linked above. |
| "Access is denied" when connecting | Another program (or a second copy of this app) has the port open. Close it and try again. |
| Connected, but "No readings for 5 seconds" | Press **SETUP** briefly on the powered-on meter to enable USB transmission. |
| Download fails or times out | Make sure the meter is not currently recording (REC on the display) and try again. |
| Readings show UNDER or OVER | Press **LEVEL** on the meter to select a range that covers the sound level. |
| The window is blank | Install the WebView2 Runtime linked above. |

## Current limitations

- Measurement sessions cannot be saved and reopened yet.
- Measurement data cannot be exported as CSV yet.
- Meter settings cannot be changed from the software yet (planned for
  v0.2.0).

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
