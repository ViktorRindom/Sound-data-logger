import unittest

from validate_todo import validate


PREFIX = """# Workflow - DO NOT EDIT

Do not edit this section unless the user explicitly requests a workflow change.

- Keep repository-specific rules intact.

Last assigned task number: **5**

# Outstanding tasks

"""


class TodoFormatTests(unittest.TestCase):
    def test_valid_nonsequential_ids_and_empty_sections(self):
        empty = PREFIX + "# Completed tasks\n"
        self.assertEqual(validate(empty), [])
        text = PREFIX + (
            "- **#3 - In progress:** Working.\n"
            "- **#1 - Blocked (Next):** Waiting for a board.\n\n"
            "# Completed tasks\n\n"
            "- **#5 - Completed 2026-11-24T10:00:00+01:00:** Verified.\n"
            "- **#2 - Completed 2026-11-24T09:30:00+02:00:** Earlier instant.\n"
        )
        self.assertEqual(validate(text), [])
        self.assertEqual(validate(text.replace("\n", "\r\n")), [])

    def test_rejects_alternative_layouts_and_whitespace(self):
        base = PREFIX + "- **#1 - Queued:** Work.\n\n# Completed tasks\n"
        for text in (
            base.replace("# Outstanding tasks", "## Outstanding tasks"),
            base.replace("- **#1 - Queued:** Work.", "- [ ] #1 Work"),
            base.replace("- **#1 - Queued:** Work.", "- **#1 - Pending:** Work."),
            base.replace("Work.", "Work.\n  More information."),
            base.replace("Work.", "Work. "),
            base + "\n",
            base.replace("**5**", "**05**"),
            base.replace("- **#1 - Queued:** Work.", "None"),
        ):
            with self.subTest(text=text):
                self.assertTrue(validate(text))

    def test_rejects_duplicate_ids_counter_regression_and_status_conflicts(self):
        for tasks in (
            "- **#1 - Queued:** One.\n- **#1 - Queued:** Duplicate.",
            "- **#6 - Queued:** Beyond counter.",
            "- **#1 - In progress:** One.\n- **#2 - In progress:** Two.",
            "- **#1 - Next:** One.\n- **#2 - Blocked (Next):** Two.",
        ):
            with self.subTest(tasks=tasks):
                self.assertTrue(validate(PREFIX + tasks + "\n\n# Completed tasks\n"))

    def test_requires_real_dates_numeric_offsets_and_chronological_order(self):
        base = PREFIX + "# Completed tasks\n\n"
        for entries in (
            "- **#1 - Completed 2026-02-30T10:00:00+01:00:** Invalid day.",
            "- **#1 - Completed 2026-11-24T10:00:00Z:** Wrong format.",
            "- **#1 - Completed 2026-11-24T10:00:00+01:60:** Bad offset.",
            "- **#1 - Completed 2026-11-24T10:00:00:** Missing timezone.",
            "- **#1 - Completed 2026-11-24T10:00:00+02:00:** Older.\n"
            "- **#2 - Completed 2026-11-24T09:30:00+01:00:** Newer instant.",
        ):
            with self.subTest(entries=entries):
                self.assertTrue(validate(base + entries + "\n"))


if __name__ == "__main__":
    unittest.main()
