import unittest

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


if __name__ == "__main__":
    unittest.main()
