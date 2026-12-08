import unittest

from helpers import Project
from mandata.check import check_project
from mandata.rules import globs, matches_any


class RuleHeaders(unittest.TestCase):
    def test_comma_separated_and_list_forms(self):
        self.assertEqual(globs("---\nglobs: src/**/*.ts, *.{js,jsx}\n---\nx"), [(2, "src/**/*.ts"), (2, "*.{js,jsx}")])
        self.assertEqual(globs('---\nglobs:\n  - "a/*.py"\n  - b.md\nalwaysApply: false\n---\n'),
                         [(3, "a/*.py"), (4, "b.md")])

    def test_no_header_or_always_applied(self):
        self.assertEqual(globs("globs: *.ts"), [])
        self.assertEqual(globs("---\nglobs: *.ts\nalwaysApply: true\n---\n"), [])
        self.assertEqual(globs("---\nglobs: *.ts\nnever closed"), [])
        self.assertEqual(globs("---\nglobs:\n---\n"), [])


class Matching(unittest.TestCase):
    files = {"src/a.ts", "web/src/deep/b.tsx", "docs/x.md"}

    def test_matches(self):
        for pattern in ("*.ts", "src/**/*.ts", "src/**/*.{ts,tsx}", "docs/", "docs/**", "./src/a.ts", "**/*.md"):
            self.assertTrue(matches_any(pattern, self.files), pattern)

    def test_no_match(self):
        for pattern in ("*.py", "lib/**/*.ts", "src/*.tsx", "doc/**"):
            self.assertFalse(matches_any(pattern, self.files), pattern)


class CheckingRules(unittest.TestCase):
    def check(self, header, files=None):
        p = Project({".cursor/rules/a.mdc": f"---\n{header}\n---\nBe careful.\n", **(files or {})})
        self.addCleanup(p.cleanup)
        return check_project(p.root).findings

    def test_a_rule_for_files_that_are_not_there(self):
        f = self.check("globs: src/**/*.vue", {"src/a.ts": ""})
        self.assertEqual([(x.code, x.level, x.line, x.said) for x in f],
                         [("rule-never-applies", "warn", 2, "src/**/*.vue")])

    def test_one_matching_pattern_is_enough(self):
        self.assertEqual(self.check("globs: *.vue, *.ts", {"src/a.ts": ""}), [])

    def test_rules_for_build_output_are_left_alone(self):
        self.assertEqual(self.check("globs: dist/**"), [])


if __name__ == "__main__":
    unittest.main()
