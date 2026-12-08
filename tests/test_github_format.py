import unittest

from mandata import report
from mandata.check import ERROR, WARN, Finding, Result


def result(*findings):
    return Result(root="/repo", files=["CLAUDE.md"], findings=list(findings))


class Annotations(unittest.TestCase):
    def test_a_wrong_claim_is_an_error_and_a_stale_one_a_warning_on_their_own_lines(self):
        out = report.github(result(Finding(ERROR, "CLAUDE.md", 3, "x", "npm run lint", "no such script."),
                                   Finding(WARN, "docs/AGENTS.md", 9, "y", "src/a.ts", "not there."))).splitlines()
        self.assertEqual(out[0], "::error file=CLAUDE.md,line=3,title=mandata::npm run lint: no such script.")
        self.assertEqual(out[1], "::warning file=docs/AGENTS.md,line=9,title=mandata::src/a.ts: not there.")

    def test_words_from_the_file_cannot_start_another_workflow_command(self):
        nasty = Finding(WARN, "CLAUDE.md", 1, "x", "a%0A::error::boom\n::stop-commands::t", "100% gone\r")
        out = report.github(result(nasty))
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("a%250A::error::boom%0A::stop-commands::t: 100%25 gone%0D", out)

    def test_a_file_name_with_a_comma_or_colon_cannot_add_properties(self):
        out = report.github(result(Finding(ERROR, "a,line=99:x.md", 2, "x", "s", "m")))
        self.assertTrue(out.startswith("::error file=a%2Cline=99%3Ax.md,line=2,"))

    def test_when_a_sub_folder_was_checked_the_path_is_given_from_the_repo_root(self):
        f = Finding(ERROR, "CLAUDE.md", 4, "x", "s", "m")
        for prefix in ("web", "web/", "./web"):
            self.assertIn("file=web/CLAUDE.md,", report.github(result(f), prefix), prefix)
        for prefix in ("", "."):
            self.assertIn("file=CLAUDE.md,", report.github(result(f), prefix), prefix)

    def test_line_zero_becomes_line_one_because_github_counts_from_one(self):
        self.assertIn("line=1,", report.github(result(Finding(ERROR, "CLAUDE.md", 0, "x", "s", "m"))))

    def test_nothing_found_prints_nothing(self):
        self.assertEqual(report.github(result()), "")


if __name__ == "__main__":
    unittest.main()
