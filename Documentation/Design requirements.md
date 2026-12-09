# Sound Data Logger - Design Requirements

## Purpose

Create a simple Windows application for the RS PRO RS-8852 sound level meter.
It should make it easy to view and log measurements and produce plots with
useful measurements on them.

## Interface

- Use a dark, instrument-style interface inspired by the workflow in
  PicoScope, with the plot as the main focus and frequently used controls
  readily accessible. The design should have its own identity rather than
  reproduce PicoScope's branding or artwork.
- Use neutral dark grays for most of the interface. Reserve color for useful
  accents such as the trace, channel indicator and status warnings.
- Use simple stroke-based line icons (Feather style) rather than text glyphs.
- Use an HTML-based interface hosted in a Python desktop application with
  Windows WebView2.
- Make connection state, current readings, measurement settings and errors
  easy to understand.
- Allow the user to select the meter's COM port and connect or disconnect.

## Measurement and logging

- Read live measurements from the connected meter over USB.
- Download recordings already stored on the meter without deleting them.
- Capture timestamps and preserve available meter settings and units,
  including frequency and time weighting.
- Clearly indicate missing, invalid, UNDER and OVER readings. Readings outside
  the selected meter range must not be presented as reliable measurements:
  they are drawn over a hatched background on the plot (amber = UNDER,
  red = OVER) with a legend that appears only when such readings are shown.
- Start and stop logging from the software.
- Hovering any control shows a brief explanation of what it does.

## Plots

- Plot sound level against time for live measurements and downloaded
  recordings.
- Provide **Pause** and **Resume**: readings continue to be buffered while the
  display is paused and appear when it resumes.
- Provide **Clear**: remove plotted and buffered readings and reset plot
  statistics without changing the meter or deleting its stored recordings.
- Show minimum, maximum and average values.
- Label an arithmetic average of decibel readings as such; do not identify it
  as an equivalent continuous sound level (Leq).
- Export measurement data as CSV and plots as PNG images or clipboard
  pictures.
- Copy an image containing the displayed plot and its measurement summary to
  the Windows clipboard.

## Distribution and reliability

- Deliver a single Windows executable so other people can use the application
  without installing Python.
- Document any required meter driver and the Windows WebView2 runtime, as well
  as connection and setup steps.
- Report connection failures, lost communication and other errors clearly.
- Test the protocol, calculations and interface, and verify device-specific
  behaviour with an actual RS-8852.

## Current scope

Live USB reading, plotting, loading of stored recordings, CSV export, and
software control of the meter's settings (weighting, response, range, Max/Min
mode, recording, power off) exist. Saving and reopening sessions in the app
and point annotations were considered and dropped. The numbered
implementation queue is maintained in [TODO.md](TODO.md).