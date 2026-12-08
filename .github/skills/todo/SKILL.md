---
name: todo
description: Run the numbered project task workflow in Documentation/TODO.md. Use /todo to resume the queue, check its status, add work, or change task priorities.
argument-hint: "[status, task to add, or priority change]"
user-invocable: true
disable-model-invocation: true
---

# Project TODO workflow

## Find the task list first

1. In the active project root, check for the `Documentation` directory and the `Documentation/TODO.md` file. Do not search other projects or use a different task list.
2. If either is missing, ask for explicit permission to create only what is missing and wait for approval. If permission is declined or not given, leave the workspace unchanged. If a path exists but is the wrong type or cannot be read, report the problem rather than replacing it.
3. If approved, recheck the paths before creating anything. Initialize a new file from the template below, never overwrite a file that already exists, then continue with the original request.
4. Read the entire file before editing. The existing file is the source of truth for workflow rules, task content, IDs, priorities, and history, but NOT for document formatting. Enforce the canonical format below in every repository. Preserve repository-specific workflow rules; never substitute this template's rules for existing rules without an explicit request.
5. On a write invocation, normalize an existing file to the canonical format before updating tasks, provided the conversion is unambiguous and lossless. Preserve all task descriptions, existing IDs, completion timestamps, outstanding order, and the last-assigned counter. Never invent completion dates or discard notes. If IDs, statuses, dates, or section ownership cannot be determined unambiguously, explain the issue and ask for the missing decision before editing. A read-only invocation reports formatting errors but does not normalize the file.

## Use the queue

- `/todo` resumes the current task. If there is no active task, take the unblocked **Next** item, or the first other unblocked item in queue order. If nothing can proceed, report the blockers or that the queue is empty. `/todo status` is read-only.
- `/todo <new task>` appends the requested work to **Outstanding tasks** and updates **Last assigned task number**. Assign one more than the highest number in either task section or the last-assigned record. Acknowledge the new task number and say which task is active; keep working on the active item unless the user explicitly changes priorities.
- `/todo mark #N next` gives that queued task the sole **Next** marker without interrupting the active task. A blocked **Next** task retains its priority; track both its priority and its blocker.
- Keep status in `Documentation/TODO.md`, not just in chat or a session task list. Always use the canonical entry style below, never the existing repository's alternative style. State why blocked work cannot proceed and what would unblock it. Do not mark work complete while required deployment or verification is pending.
- When work is verified, move its entry to **Completed tasks** with the same number, a concise account of what was done and verified, and an ISO 8601 timestamp with timezone. Keep completions newest first by timestamp, not task number. Preserve every existing completion and the protected workflow text.

## Mandatory document format

These are requirements, not examples to adapt to a repository's appearance.

- Use `Documentation/TODO.md`, with exactly these three level-one headings, once each, in this order: `# Workflow - DO NOT EDIT`, `# Outstanding tasks`, `# Completed tasks`. No document title, additional headings, tables, checkboxes, numbered Markdown lists, status-group subheadings, or horizontal rules.
- The file begins immediately with `# Workflow - DO NOT EDIT`, followed by one blank line, then `Do not edit this section unless the user explicitly requests a workflow change.` Preserve existing workflow rules verbatim below it. New files use the exact rules in the template.
- Put `Last assigned task number: **N**` after the workflow and before `# Outstanding tasks`, with one blank line on each side. `N` is a nonnegative decimal integer without leading zeros. Never lower an existing counter; it must be at least every task ID, including completed tasks.
- Put one blank line after each heading and before the next heading. Tasks are consecutive, unindented, single-line Markdown bullets. Do not hard-wrap entries or put blank lines between them. Editor soft-wrapping is fine. Use no tabs or trailing whitespace; end the file with exactly one newline. LF or consistent CRLF is acceptable.
- Each task has one globally unique positive integer ID without leading zeros. Preserve IDs permanently. A task may occur in only one section.
- Outstanding entries use exactly one of these forms, including bold placement, capitalization and colon:

  ```markdown
  - **#51 - Queued:** Task description.
  - **#52 - In progress:** Task description.
  - **#53 - Next:** Task description.
  - **#54 - Blocked:** Task description. Blocker and what is needed to resume.
  - **#55 - Blocked (Next):** Task description. Blocker and what is needed to resume.
  ```

- `Blocked (Next)` represents a blocked task retaining its Next priority. There may be at most one `In progress` entry and at most one `Next` priority across `Next` and `Blocked (Next)`. Do not reorder outstanding tasks just to group statuses.
- Completed entries use exactly `- **#N - Completed YYYY-MM-DDTHH:mm:ss+HH:mm:** Description and verification.` A negative timezone offset is also valid. Require a real calendar date and explicit numeric UTC offset, not `Z`, a naive local time, or a guessed date. Sort by the actual completion instant descending; retain existing relative order for equal instants.
- Leave an empty task section empty: no `None`, `No tasks`, sample tasks, or placeholder bullets.
- During normalization, replace only presentation. Convert alternative layouts to these entries only when the mapping is clear. Preserve nested notes or table-cell content in the appropriate task description without dropping information; if that cannot be done losslessly, ask rather than flattening blindly. Protected workflow wording and historical facts must not change.

## Required validation

Run the bundled [validator](scripts/validate_todo.py) against the active project's task file after every edit and before reporting success:

```text
python "<this skill directory>/scripts/validate_todo.py" "<project root>/Documentation/TODO.md"
```

Use the available Python interpreter and native path separators on the current OS. The validator is read-only. Fix all reported formatting errors before claiming the file is compliant. It checks structure, task syntax, ID/counter consistency, status limits, timestamps, completion ordering, and whitespace. It does not authorize changing workflow rules or prove that task descriptions/history were preserved; compare the diff to verify those separately.

For `/todo status`, run the same validator and report any drift without modifying the file. If Python is unavailable, perform these checks explicitly and state that automated validation was not run; do not install dependencies just for this skill.

## Template for a new TODO.md

```markdown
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

Last assigned task number: **0**

# Outstanding tasks

# Completed tasks
```
