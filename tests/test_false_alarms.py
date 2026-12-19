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

    def test_targets_in_an_included_file_count(self):
        files = {"Makefile": "include common.mk\n", "common.mk": "lint:\n\techo hi\n"}
        self.assertEqual(self.codes({**files, "AGENTS.md": "Run `make lint`.\n"}), [])
        self.assertEqual(self.codes({**files, "AGENTS.md": "Run `make lnit`.\n"}), ["make-missing"])

    def test_an_include_that_cannot_be_followed_means_it_cannot_tell(self):
        for line in ("include $(TOP)/common.mk", "include mk/*.mk", "-include local.mk"):
            files = {"Makefile": line + "\nbuild:\n\techo hi\n", "AGENTS.md": "Run `make lint`.\n"}
            self.assertEqual(self.codes(files), [], line)

    def test_a_pnpm_workspace_is_a_workspace(self):
        files = {"package.json": {"scripts": {"build": "x"}}, "pnpm-workspace.yaml": "packages:\n  - apps/*\n",
                 "AGENTS.md": "Run `pnpm run storybook`.\n"}
        self.assertEqual(self.codes(files), [])

    def test_every_way_of_saying_a_minimum(self):
        files = {".nvmrc": "22\n", ".python-version": "3.13\n"}
        for words in ("Node 18 or above", "Node 18 and up", "Node 18 or greater", "at least Node 18", "a minimum of Node 18",
                      "Python 3.10 or above", "Python 3.10 and up", "at least Python 3.10"):
            self.assertEqual(self.codes({**files, "AGENTS.md": f"Use {words}.\n"}), [], words)
        self.assertEqual(self.codes({**files, "AGENTS.md": "Use Node 18.\n"}), ["node-mismatch"])

    def test_exclude_takes_a_folder_however_it_is_written(self):
        files = {"examples/AGENTS.md": "Run `make gone`.\n", "examples/Makefile": "build:\n"}
        self.assertEqual(self.codes(files), ["make-missing"])
        for folder in ("examples", "./examples", "./examples/", "examples/../examples"):
            self.assertEqual(self.codes(files, [folder]), [], folder)

    def test_a_file_too_deep_to_be_listed_is_found(self):
        deep = "a/b/c/d/e/f/g/h/i/j.py"
        self.assertEqual(self.codes({deep: "", "AGENTS.md": f"See `{deep}`.\n"}), [])
        self.assertEqual(self.codes({deep: "", "AGENTS.md": "See `a/b/c/d/e/f/g/h/i/k.py`.\n"}), ["path-missing"])

    def test_a_folder_that_is_never_listed_is_found(self):
        self.assertEqual(self.codes({".idea/x.xml": "", "AGENTS.md": "Settings are in `.idea/`.\n"}), [])

    def test_vs_code_allows_comments_in_its_file(self):
        text = '{\n  // ours\n  "servers": { /* one */ "a": {"command": "npx", "args": ["http://x//y"],}, },\n}\n'
        self.assertEqual(self.codes({".vscode/mcp.json": text}), [])
        self.assertEqual(self.codes({".mcp.json": text}), ["settings-broken"])
        self.assertEqual(self.codes({".vscode/mcp.json": "{ nope"}), ["settings-broken"])

    @unittest.skipIf(os.name == "nt", "links need extra rights on Windows")
    def test_a_link_to_nothing_is_a_problem(self):
        p = Project({"README.md": "hi"})
        self.addCleanup(p.cleanup)
        os.symlink("AGENTS.md", p.root / "CLAUDE.md")
        (finding,) = check_project(p.root).findings
        self.assertEqual((finding.file, finding.level, finding.code), ("CLAUDE.md", "error", "unreadable"))
        self.assertIn("a link to AGENTS.md, which is not there", finding.message)
