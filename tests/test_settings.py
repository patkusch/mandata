import unittest

from helpers import Project
from mandata.facts import load_facts
from mandata.settings import hook_commands, line_of, project_folder, read, settings_files

HOOKS = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "./check.sh"}]}]}}


class ReadingSettings(unittest.TestCase):
    def project(self, files):
        p = Project(files)
        self.addCleanup(p.cleanup)
        return load_facts(p.root)

    def test_finds_settings_at_the_root_and_in_sub_folders(self):
        facts = self.project({".claude/settings.json": {}, "web/.claude/settings.local.json": {},
                              "web/settings.json": {}})
        self.assertEqual(settings_files(facts), [".claude/settings.json", "web/.claude/settings.local.json"])
        self.assertEqual(project_folder("web/.claude/settings.local.json"), "web")
        self.assertEqual(project_folder(".claude/settings.json"), "")

    def test_lists_hook_commands_with_their_event(self):
        self.assertEqual(hook_commands(HOOKS), [("PreToolUse", "./check.sh")])

    def test_odd_shapes_are_left_alone(self):
        for data in ([], {"hooks": []}, {"hooks": {"Stop": "x"}}, {"hooks": {"Stop": [{"hooks": [{}]}]}}):
            self.assertEqual(hook_commands(data), [])

    def test_broken_json_reads_as_nothing(self):
        facts = self.project({".claude/settings.json": "{ nope"})
        text, data = read(facts, ".claude/settings.json")
        self.assertEqual(text, "{ nope")
        self.assertIsNone(data)

    def test_line_of(self):
        self.assertEqual(line_of('{\n "command": "\\"x\\"/a.sh"\n}', '"x"/a.sh'), 2)
        self.assertEqual(line_of("{}", "missing"), 1)


if __name__ == "__main__":
    unittest.main()
