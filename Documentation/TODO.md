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

Last assigned task number: **17**

# Outstanding tasks

- **#5 - Queued:** Preserve available measurement settings and units, including frequency and time weighting, and flag missing or invalid readings.
- **#6 - Queued:** Start and stop logging; save and reopen measurement sessions.
- **#9 - Queued:** Allow users to select and annotate individual measurement points.
- **#10 - Queued:** Export measurement data and annotated plots.
- **#11 - Queued:** Choose a suitable Windows application stack after confirming device connectivity and the desired export formats.
- **#12 - Queued:** Test parsing, calculations, session storage, and plotting using representative data, including error cases; validate live capture and recorded-data downloads with the RS-8852.
- **#13 - Queued:** Document setup, drivers, operation, and any device limitations.
- **#17 - Queued:** Adjust all meter settings from the software (v0.2.0): frequency weighting, time weighting, level range, Max/Min mode, recording on/off, power off.

# Completed tasks

- **#8 - Completed 2026-12-08T14:40:15+01:00:** Minimum, maximum and arithmetic mean are shown on the plot and measurement panel for both live readings and downloaded recordings; verified in the packaged application.
- **#7 - Completed 2026-12-08T14:40:15+01:00:** Sound level is plotted against time for live readings and for downloaded recordings selected from the meter-memory list; verified with the RS-8852.
- **#4 - Completed 2026-12-08T14:40:15+01:00:** Implemented downloading of stored recordings (0xAC request, 0xBB dump parsing with metadata, hour-flag and trailing-byte quirks) without deleting them; verified all 8 recordings on the connected RS-8852 from the packaged executable and covered the parser and device layer with tests.
- **#16 - Completed 2026-12-08T12:50:55+01:00:** Replaced text-glyph icons with Feather-style stroke SVG icons throughout the interface; verified icon rendering and pause/play toggle in the browser and the rebuilt executable.
- **#15 - Completed 2026-12-08T12:41:52+01:00:** Added copying of the displayed plot and measurement summary to the clipboard; tested the image, clipboard errors and packaged Windows application.
- **#14 - Completed 2026-12-08T12:12:31+01:00:** Created a neutral, scope-inspired WebView2 desktop interface with live readings, buffered pause, clear, statistics and PNG export; built a single Windows executable and verified live meter controls on COM5.
- **#3 - Completed 2026-12-08T10:53:28+01:00:** Captured timestamped live display readings over USB; verified readings on the connected RS-8852 and tested packet parsing.
- **#2 - Completed 2026-12-08T10:53:28+01:00:** Added serial connection and error reporting; verified live communication on COM5.
- **#1 - Completed 2026-12-08T10:53:28+01:00:** Investigated the USB serial interface and related protocol; verified the packet format against the connected RS-8852.
