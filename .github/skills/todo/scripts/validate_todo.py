"""Read-only validator for the canonical /todo Markdown format. No dependencies."""

from datetime import datetime
from pathlib import Path
import re
import sys


HEADINGS = ("# Workflow - DO NOT EDIT", "# Outstanding tasks", "# Completed tasks")
GUARD = "Do not edit this section unless the user explicitly requests a workflow change."
COUNTER = re.compile(r"Last assigned task number: \*\*(0|[1-9][0-9]*)\*\*")
OPEN = re.compile(r"- \*\*#([1-9][0-9]*) - (Queued|In progress|Next|Blocked|Blocked \(Next\)):\*\* (\S.*)")
DONE = re.compile(
    r"- \*\*#([1-9][0-9]*) - Completed "
    r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}):\*\* (\S.*)"
)


def validate(text):
    errors = []
    if "\r" in text:
        if "\r" in text.replace("\r\n", "") or "\n" in text.replace("\r\n", ""):
            errors.append("Use consistent LF or CRLF line endings.")
        text = text.replace("\r\n", "\n")
    if not text.endswith("\n") or text.endswith("\n\n"):
        errors.append("End the file with exactly one newline.")
    lines = text.splitlines()
    for number, line in enumerate(lines, 1):
        if "\t" in line or line != line.rstrip():
            errors.append(f"Line {number}: tabs or trailing whitespace.")
    if lines[:3] != [HEADINGS[0], "", GUARD]:
        errors.append("Start with the exact Workflow heading, one blank line, and the protection notice.")
    headings = [(i, line) for i, line in enumerate(lines) if line.startswith("#")]
    if [line for _, line in headings] != list(HEADINGS):
        errors.append("Use exactly the three canonical headings in the required order, with no others.")
        return errors
    _, outstanding, completed = [i for i, _ in headings]
    counters = [(i, COUNTER.fullmatch(line)) for i, line in enumerate(lines)
                if line.startswith("Last assigned task number:")]
    if len(counters) != 1 or counters[0][1] is None:
        errors.append("Include exactly one canonical Last assigned task number record.")
        return errors
    counter_line, match = counters[0]
    counter = int(match[1])
    if counter_line < 5 or lines[counter_line + 1:outstanding] != [""] or lines[counter_line - 1] != "":
        errors.append("Put the counter after the workflow, separated by one blank line from the rules and Outstanding heading.")
    if not any(line.startswith("- ") for line in lines[3:counter_line]):
        errors.append("Keep the workflow rules above the counter.")
    for index in (outstanding, completed):
        if index + 1 >= len(lines) or lines[index + 1] != "" or lines[index - 1] != "":
            # A final empty section has its heading followed by the single EOF newline.
            if not (index == len(lines) - 1 and index == completed and lines[index - 1] == ""):
                errors.append(f"Line {index + 1}: separate headings and entries with one blank line.")
    seen = set()
    active = next_count = 0
    previous = None
    for start, stop, pattern in (
        (outstanding + 2, completed - 1, OPEN),
        (completed + 2, len(lines), DONE),
    ):
        for index in range(start, stop):
            entry = pattern.fullmatch(lines[index])
            if entry is None:
                errors.append(f"Line {index + 1}: expected a single canonical task bullet, with no blank lines between entries.")
                continue
            number = int(entry[1])
            if number in seen:
                errors.append(f"Line {index + 1}: duplicate task ID #{number}.")
            seen.add(number)
            if number > counter:
                errors.append(f"Line {index + 1}: task #{number} exceeds the last-assigned counter.")
            if pattern is OPEN:
                active += entry[2] == "In progress"
                next_count += entry[2] in ("Next", "Blocked (Next)")
            else:
                timestamp = entry[2]
                try:
                    # fromisoformat accepts offsets such as +01:60; reject them explicitly.
                    if int(timestamp[-5:-3]) > 23 or int(timestamp[-2:]) > 59:
                        raise ValueError("Invalid timezone offset")
                    instant = datetime.fromisoformat(timestamp)
                    if previous is not None and instant > previous:
                        errors.append(f"Line {index + 1}: completions must be newest first by instant.")
                    previous = instant
                except ValueError:
                    errors.append(f"Line {index + 1}: invalid completion date or timezone.")
    if active > 1:
        errors.append("At most one task may be In progress.")
    if next_count > 1:
        errors.append("At most one task may have Next priority, including Blocked (Next).")
    return errors


def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_todo.py <Documentation/TODO.md>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            errors = validate(stream.read())
    except (OSError, UnicodeError) as error:
        print(f"Cannot read TODO: {error}", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("TODO format is valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
