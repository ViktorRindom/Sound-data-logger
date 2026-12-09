# Workflow - DO NOT EDIT

Do not edit this section unless the user explicitly requests a workflow change.

- Append new requested tasks to this list without interrupting the current item, unless explicitly asked to change priorities.
- Give every task a permanent, unique number. Assign the next number above all task numbers and the last-assigned number recorded below, then update that record. Never reuse a number or lower the record, even if the user deletes tasks.
- Continue working on the current item and tell the user which item is being worked on when acknowledging new tasks or moving to the next item.
- Mark only one item as **In progress**.
- Mark at most one queued item as **Next**. Finish and verify the current item before starting it, then prioritize it over other unblocked tasks. A new **Next** assignment replaces the previous **Next** marker without interrupting the current item.
- Mark tasks that cannot proceed as **Blocked**, stating the reason and what is needed to resume. Keep them on the list; do not treat them as completed.
- Skip blocked tasks and continue with the next unblocked task. If **Next** is blocked, retain its priority but work on other unblocked tasks until it can resume. Revisit blockers when relevant new information or resolved dependencies allow progress, without interrupting the current item.
- After implementation and verification, move the task to **Completed tasks**, retaining its number and adding a completion timestamp with timezone. Keep tasks awaiting required deployment or verification outstanding.
- Order **Completed tasks** by completion timestamp, most recent first. Insert new completions at the top; retain existing task numbers and timestamps.
- Completed tasks form a permanent user-visible completion log. Only the user may delete them; the AI must not delete completed tasks.

Last assigned task number: **26**

# Outstanding tasks

# Completed tasks

- **#26 - Completed 2026-12-09T08:49:42+01:00:** Built the v0.2.0 release executable after a clean 42-test run and smoke-tested it against the RS-8852 (live readings in Danish format, recordings loaded); README version history finalized for the release.
- **#25 - Completed 2026-12-09T08:41:26+01:00:** Live chart marks recording start and stop with red dashed vertical lines labelled REC, tracked from the meter's recording-state transitions and cleared by the Clear button; verified in the interface including marker rendering on the canvas.
- **#24 - Completed 2026-12-09T08:41:26+01:00:** Displayed values use Danish formatting (comma decimals, period thousands separators) with explicit 24-hour times, and Export CSV now uses semicolons with comma decimals for Danish Excel; verified in the interface and unit tests, and README screenshots retaken with the new formats.
- **#23 - Completed 2026-12-09T08:28:00+01:00:** Retook both README screenshots at a taller window so the entire interface is visible without scrolling — full sidebar (settings, meter control, meter memory with recordings), the complete toolbar including Export CSV, and current features such as UNDER hatching in the live view.
- **#22 - Completed 2026-12-09T08:25:31+01:00:** On connect the app compares the meter's 12-hour clock with the PC clock and shows a warning toast with the measured offset when they differ by more than two minutes; clock-setting instructions added to the README (the protocol cannot set the meter clock). Covered by parser and device tests and verified on the RS-8852, which reported its clock about 297 minutes off.
- **#21 - Completed 2026-12-09T08:13:03+01:00:** Replaced the always-visible UNDER/OVER note with hatched plot regions that distinguish direction (amber backslash hatch = UNDER, red forward hatch = OVER) and a legend shown only when such readings are displayed; each reading is now tagged with its range status in the parser, covered by unit tests and verified visually including the clean-data case.
- **#20 - Completed 2026-12-09T07:51:18+01:00:** Added hover explanations to every interface control: toolbar buttons (with dynamic Connect/Disconnect and Pause/Resume text), port selector, all meter-setting segments (Range, Frequency, Response, Mode, Level), recording/power-off/Load buttons, recording list items, the current reading and the arithmetic-mean metric; verified no control lacks a tooltip.
- **#10 - Completed 2026-12-09T07:51:18+01:00:** Added Export CSV for whatever is plotted (live readings or a loaded recording) with timestamp and dB columns, Excel-friendly UTF-8 BOM and CRLF, an empty-state guard and save-dialog flow; covered by unit and interface tests and layout re-verified at fourteen resolutions.
- **#12 - Completed 2026-12-09T07:41:43+01:00:** Closed at user request: testing is a continuous practice with 36 automated unit tests covering the protocol parser, device layer, clipboard and plotting including error cases, and live capture, recording loads and settings control validated on the RS-8852 per feature.
- **#19 - Completed 2026-12-09T07:37:39+01:00:** Reworked the README as a first-visit showcase with two application screenshots (live view and a loaded recording), a feature list, and a version history table for v0.0.0 through the unreleased v0.2.0.
- **#18 - Completed 2026-12-09T07:31:11+01:00:** Fixed text overflowing sidebar buttons and segmented controls (wider sidebar, smaller sidebar-button text, wrapping control rows, removed sidebar-shrinking media queries, renamed the download button to Load); automated overflow checks pass at twelve viewport sizes from 900x600 to 2560x1440 and the executable was rebuilt.
- **#13 - Completed 2026-12-09T07:31:11+01:00:** The README documents requirements and drivers (CP210x, WebView2), quick start, every control, reading interpretation, troubleshooting, and device limitations such as the 12-hour meter clock without AM/PM; instructions verified while testing.
- **#11 - Completed 2026-12-09T07:31:11+01:00:** Application stack chosen and proven in task #14 after confirming device connectivity: Python with pywebview/WebView2 for the HTML interface and PyInstaller for the single-file Windows executable.
- **#5 - Completed 2026-12-09T07:31:11+01:00:** Measurement settings and units are preserved and displayed for live readings (dBA/dBC, Fast/Slow, mode, level range) and loaded recordings (weighting, interval, start time); UNDER/OVER, missing-data timeouts and invalid BCD data are flagged. Delivered across tasks #4, #14 and #17 and verified on the RS-8852.
- **#17 - Completed 2026-12-08T15:15:53+01:00:** Added software control of all meter settings (dBA/dBC, Fast/Slow, Max/Min/Live mode, level range, recording on/off, power off) with send-verify-retry against the settings stream, plus low-battery and memory-full indicators; every setting verified on the RS-8852 from source and a settings change verified through the packaged v0.2.0 executable.
- **#8 - Completed 2026-12-08T14:40:15+01:00:** Minimum, maximum and arithmetic mean are shown on the plot and measurement panel for both live readings and downloaded recordings; verified in the packaged application.
- **#7 - Completed 2026-12-08T14:40:15+01:00:** Sound level is plotted against time for live readings and for downloaded recordings selected from the meter-memory list; verified with the RS-8852.
- **#4 - Completed 2026-12-08T14:40:15+01:00:** Implemented downloading of stored recordings (0xAC request, 0xBB dump parsing with metadata, hour-flag and trailing-byte quirks) without deleting them; verified all 8 recordings on the connected RS-8852 from the packaged executable and covered the parser and device layer with tests.
- **#16 - Completed 2026-12-08T12:50:55+01:00:** Replaced text-glyph icons with Feather-style stroke SVG icons throughout the interface; verified icon rendering and pause/play toggle in the browser and the rebuilt executable.
- **#15 - Completed 2026-12-08T12:41:52+01:00:** Added copying of the displayed plot and measurement summary to the clipboard; tested the image, clipboard errors and packaged Windows application.
- **#14 - Completed 2026-12-08T12:12:31+01:00:** Created a neutral, scope-inspired WebView2 desktop interface with live readings, buffered pause, clear, statistics and PNG export; built a single Windows executable and verified live meter controls on COM5.
- **#3 - Completed 2026-12-08T10:53:28+01:00:** Captured timestamped live display readings over USB; verified readings on the connected RS-8852 and tested packet parsing.
- **#2 - Completed 2026-12-08T10:53:28+01:00:** Added serial connection and error reporting; verified live communication on COM5.
- **#1 - Completed 2026-12-08T10:53:28+01:00:** Investigated the USB serial interface and related protocol; verified the packet format against the connected RS-8852.
