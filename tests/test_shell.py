import unittest

from mandata.shell import Use, project_path, uses


def files(command):
    return [(u.name, u.direct) for u in uses(command) if u.kind == "file"]


class WhatACommandNeeds(unittest.TestCase):
    def test_project_dir_paths_quoted_or_not(self):
        for command in ('"$CLAUDE_PROJECT_DIR"/.claude/hooks/a.sh', "$CLAUDE_PROJECT_DIR/.claude/hooks/a.sh",
                        '"${CLAUDE_PROJECT_DIR}/.claude/hooks/a.sh" --quiet'):
            self.assertEqual(files(command), [(".claude/hooks/a.sh", True)], command)

    def test_a_script_given_to_an_interpreter_is_not_run_directly(self):
        self.assertEqual(files("python3 scripts/check.py src/"), [("scripts/check.py", False)])
        self.assertEqual(files("FOO=1 node ./tools/lint.mjs"), [("tools/lint.mjs", False)])

    def test_each_part_of_a_chain_is_read(self):
        self.assertEqual(files("./a/one.sh && ./a/two.sh; echo hi | ./a/three.sh"),
                         [("a/one.sh", True), ("a/two.sh", True), ("a/three.sh", True)])

    def test_package_scripts_and_make_targets(self):
        self.assertEqual(uses("npm run lint && make test"), [Use("script", "lint"), Use("make", "test")])

    def test_programs_on_the_computer_are_left_alone(self):
        for command in ("prettier --write .", "jq -r '.tool_input.file_path'", "/usr/local/bin/x.sh", "~/hooks/x.sh",
                        'echo "$FOO"/x.sh', "cat logs/*.sh", "curl https://example.com/install.sh", "npm test"):
            self.assertEqual(uses(command), [], command)

    def test_a_file_that_is_checked_for_first_may_be_missing(self):
        self.assertEqual(uses("if [ -f ./x.sh ]; then ./x.sh; fi"), [])
        self.assertEqual(uses("test -x scripts/a.sh && scripts/a.sh"), [])

    def test_only_the_script_given_to_an_interpreter_is_required(self):
        self.assertEqual(files("node --trace x/y.js arg/z.js"), [("x/y.js", False)])
        for command in ("python3 -m pytest tests/t.py", "node -e \"x\" lib/a.js", "echo ./docs/a.py", "cp a/b.py c/d.py",
                        "npx tsc src/a.ts", "grep -q src/foo.ts notes.txt"):
            self.assertEqual(uses(command), [], command)

    def test_where_output_goes_is_not_required(self):
        self.assertEqual(files("echo hi >> logs/run.sh"), [])

    def test_after_cd_only_project_dir_paths_count(self):
        self.assertEqual(uses("cd web && npm run lint && ./x/y.sh"), [])
        self.assertEqual(files('cd web && "$CLAUDE_PROJECT_DIR"/hooks/y.sh'), [("hooks/y.sh", True)])

    def test_unreadable_quoting_is_left_alone(self):
        self.assertEqual(uses('echo "unfinished ./a/b.sh'), [])

    def test_project_path(self):
        self.assertIsNone(project_path("bare.sh"))
        self.assertEqual(project_path("$CLAUDE_PROJECT_DIR/bare.sh"), ("bare.sh", True))


if __name__ == "__main__":
    unittest.main()
