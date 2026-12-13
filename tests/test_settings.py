import json
import os
import unittest

from helpers import Project
from mandata import report
from mandata.check import check_project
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
        self.assertEqual(hook_commands(HOOKS), [("PreToolUse hook", "./check.sh")])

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


def hooks(*commands, event="PostToolUse"):
    return {"hooks": {event: [{"hooks": [{"type": "command", "command": c} for c in commands]}]}}


class CheckingHooks(unittest.TestCase):
    def check(self, files, runnable=()):
        p = Project(files)
        self.addCleanup(p.cleanup)
        for rel in runnable:
            (p.root / rel).chmod(0o755)
        return check_project(p.root)

    def codes(self, result):
        return [f.code for f in result.findings]

    def test_a_missing_hook_script_is_a_problem_on_its_line(self):
        text = json.dumps(hooks('"$CLAUDE_PROJECT_DIR"/.claude/hooks/gone.sh'), indent=2)
        r = self.check({".claude/settings.json": text})
        self.assertEqual(self.codes(r), ["hook-missing"])
        f = r.findings[0]
        self.assertEqual((f.level, f.said), ("error", "PostToolUse hook"))
        self.assertIn("gone.sh", text.splitlines()[f.line - 1])

    def test_a_moved_script_is_pointed_out(self):
        r = self.check({".claude/settings.json": hooks("./hooks/a.sh"), "scripts/a.sh": ""})
        self.assertIn("A file with that name is at scripts/a.sh.", r.findings[0].message)
        r = self.check({".claude/settings.json": hooks("./hooks/a.sh"), "x/a.sh": "", "y/a.sh": ""})
        self.assertNotIn("A file with that name", r.findings[0].message)

    def test_a_script_that_is_there_and_runnable_is_fine(self):
        r = self.check({".claude/settings.json": hooks("./hooks/a.sh"), "hooks/a.sh": "#!/bin/sh\n"},
                       runnable=["hooks/a.sh"])
        self.assertEqual(r.findings, [])

    @unittest.skipIf(os.name == "nt", "no runnable mark on Windows")
    def test_run_directly_without_the_runnable_mark(self):
        r = self.check({".claude/settings.json": hooks("./hooks/a.sh"), "hooks/a.sh": "#!/bin/sh\n"})
        self.assertEqual(self.codes(r), ["hook-not-runnable"])

    def test_given_to_an_interpreter_needs_no_mark(self):
        r = self.check({".claude/settings.json": hooks("python3 hooks/a.py"), "hooks/a.py": ""})
        self.assertEqual(r.findings, [])

    def test_missing_package_script_and_make_target(self):
        r = self.check({".claude/settings.json": hooks("npm run lint", "make fmt"),
                        "package.json": {"scripts": {"test": "x"}}, "Makefile": "test:\\n\\ttrue\\n"})
        self.assertEqual(sorted(self.codes(r)), ["make-missing", "script-missing"])

    def test_sub_folder_settings_start_from_that_folder(self):
        r = self.check({"web/.claude/settings.json": hooks('"$CLAUDE_PROJECT_DIR"/check.py'), "web/check.py": ""},
                       runnable=["web/check.py"])
        self.assertEqual(r.findings, [])

    def test_build_output_is_not_expected_to_exist(self):
        self.assertEqual(self.check({".claude/settings.json": hooks("node dist/hook.js")}).findings, [])

    def test_the_status_line_command_is_checked_too(self):
        r = self.check({".claude/settings.json": {"statusLine": {"type": "command", "command": "bash .claude/status.sh"}}})
        self.assertEqual([(f.code, f.said) for f in r.findings], [("hook-missing", "status line")])
        r = self.check({".claude/settings.json": {"statusLine": {"type": "command", "command": "bash .claude/status.sh"}},
                        ".claude/status.sh": ""})
        self.assertEqual(r.findings, [])

    def test_an_allow_rule_for_a_gone_script_is_only_something_to_check(self):
        rules = {"permissions": {"allow": ["Bash(npm run old:*)", "Bash(make nope *)", "Bash(npm run lint)", "Read(src/**)", "Bash(git push:*)"]}}
        r = self.check({".claude/settings.json": rules, "package.json": {"scripts": {"lint": "x"}}, "Makefile": "test:\n\ttrue\n"})
        self.assertEqual(sorted((f.level, f.code, f.said) for f in r.findings),
                         [("warn", "make-missing", "allow rule"), ("warn", "script-missing", "allow rule")])

    def test_broken_settings(self):
        self.assertEqual(self.codes(self.check({".claude/settings.json": "{,}"})), ["settings-broken"])

    def test_report_says_what_was_checked(self):
        r = self.check({".claude/settings.json": hooks("echo hi")})
        self.assertIn("checked 1 settings file", report.text(r))
        self.assertEqual(r.to_dict()["settings"], [".claude/settings.json"])


class CheckingToolServers(unittest.TestCase):
    def check(self, servers, files=None):
        p = Project({".mcp.json": {"mcpServers": servers}, **(files or {})})
        self.addCleanup(p.cleanup)
        return check_project(p.root).findings

    def test_a_missing_server_script(self):
        f = self.check({"db": {"command": "node", "args": ["./tools/db.js"]}})
        self.assertEqual([(x.code, x.said) for x in f], [("tool-server-missing", 'tool server "db"')])

    def test_a_moved_server_script_is_pointed_out(self):
        f = self.check({"db": {"command": "node", "args": ["./tools/db.js"]}}, {"servers/db.js": ""})
        self.assertIn("A file with that name is at servers/db.js.", f[0].message)

    def test_present_scripts_and_installed_programs_are_fine(self):
        self.assertEqual(self.check({"db": {"command": "python3", "args": ["tools/db.py", "--root", "data/x"]},
                                     "web": {"command": "npx", "args": ["-y", "@scope/server-name"]},
                                     "built": {"command": "node", "args": ["dist/index.js"]},
                                     "remote": {"url": "https://example.com/mcp"}},
                                    {"tools/db.py": ""}), [])

    def test_cursor_and_vs_code_files_start_from_the_project_folder(self):
        p = Project({".cursor/mcp.json": {"mcpServers": {"a": {"command": "node", "args": ["tools/a.js"]}}},
                     ".vscode/mcp.json": {"servers": {"b": {"command": "python3", "args": ["${workspaceFolder}/tools/b.py"]}}},
                     "tools/a.js": ""})
        self.addCleanup(p.cleanup)
        f = check_project(p.root).findings
        self.assertEqual([(x.file, x.said) for x in f], [(".vscode/mcp.json", 'tool server "b"')])

    def test_a_broken_tool_server_file(self):
        for text, want in (("{,}", ["settings-broken"]), ("", []), ("[]", [])):
            p = Project()
            self.addCleanup(p.cleanup)
            (p.root / ".mcp.json").write_text(text)
            self.assertEqual([f.code for f in check_project(p.root).findings], want, repr(text))

    def test_unknown_variables_are_left_alone(self):
        self.assertEqual(self.check({"x": {"command": "${HOME}/bin/x.sh", "args": ["${TOOLS_DIR}/y.py"]}}), [])


if __name__ == "__main__":
    unittest.main()
