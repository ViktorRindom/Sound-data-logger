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
  the selected meter range must not be presented as reliable measurements.
- Start and stop logging, and save and reopen measurement sessions.

## Plots

- Plot sound level against time for live measurements and downloaded
  recordings.
- Provide **Pause** and **Resume**: readings continue to be buffered while the
  display is paused and appear when it resumes.
- Provide **Clear**: remove plotted and buffered readings and reset plot
  statistics without changing the meter or deleting its stored recordings.
- Show minimum, maximum and average values, and allow individual points to be
  selected and annotated.
- Label an arithmetic average of decibel readings as such; do not identify it
  as an equivalent continuous sound level (Leq).
- Export measurement data and annotated plots. The exact data and image
  formats remain to be decided.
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

Live USB reading, plotting and downloading of stored recordings exist.
Saved sessions, annotations, data export and software control of meter
settings are future work. The numbered implementation queue is maintained in
[TODO.md](TODO.md).