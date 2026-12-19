"""Things that are fine and must not be reported, and broken things that must be."""
import os
import unittest

from helpers import Project
from mandata.check import check_project


class FalseAlarms(unittest.TestCase):
    def codes(self, files, exclude=()):
        p = Project(files)
        self.addCleanup(p.cleanup)
        return [f.code for f in check_project(p.root, exclude).findings]

    def test_make_options_are_not_targets(self):
        files = {"Makefile": "build:\n\techo hi\n", "docs/Makefile": "html:\n\techo hi\n"}
        for command in ("make -j 4 build", "make -j4 build", "make -C docs html", "make --directory=docs html",
                        "make -f other.mk thing", "cd docs && make html"):
            self.assertEqual(self.codes({**files, "AGENTS.md": f"Run `{command}`.\n"}), [], command)
        self.assertEqual(self.codes({**files, "AGENTS.md": "Run `make -j 4 biuld`.\n"}), ["make-missing"])

    def test_a_target_with_two_colons_counts(self):
        files = {"Makefile": "X ::= 1\nbuild::\n\techo hi\n", "AGENTS.md": "Run `make build`.\n"}
        self.assertEqual(self.codes(files), [])
        self.assertEqual(self.codes({**files, "AGENTS.md": "Run `make X`.\n"}), ["make-missing"])
