# Changelog

All notable changes to this project are listed here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.1](https://github.com/patkusch/mandata/releases/tag/v0.1.1) (2026-12-25)

### Fixed
- An instruction file that was a link to a file that is gone was counted as checked, and the answer was "everything is still true". It is now a problem.
- A `.vscode/mcp.json` with comments in it was reported as broken. VS Code allows comments there.
- A file more than eight folders down, or in a folder such as `.idea`, was reported as not in the project when it was there.
- `--exclude ./examples` left nothing out, because of the `./` in front.
- "Node 18 or above", "Node 18 and up" and "at least Node 18" were read as exactly 18, and reported as wrong in a project on a newer version.
- In a pnpm workspace, a script that lives in a sub-package was reported as missing. It is now left alone, as it already was for npm and yarn workspaces.
- A target kept in a file the Makefile includes was reported as missing. Included files are now read too, and when one cannot be read, unknown targets are left alone.
- A Makefile target written with two colons (`build::`) was reported as missing.
- `make -j 4 build` and `make -C docs html` were reported as wrong, because the option's value was taken for a target. `make` in another folder is now left alone.

## [0.1.0](https://github.com/patkusch/mandata/releases/tag/v0.1.0) (2026-12-10)

### Changed
- Hook commands are read more carefully: a script the hook checks for first, a path that is only text (`echo`, `grep`) or a file being copied, and arguments handed to a program are no longer treated as files the hook needs.

### Added
- "Always allow" rules in `.claude/settings.json` for package scripts or `make` targets that no longer exist are listed as things to check.
- Claude Code's custom slash commands (`.claude/commands/`), sub-agents (`.claude/agents/`) and skills (`.claude/skills/*/SKILL.md`) are read as instruction files too.
- Agent settings are checked too: a hook that runs a script, package command or `make` target that is not there, a hook script that is not marked as runnable, a tool server in `.mcp.json`, `.cursor/mcp.json` or `.vscode/mcp.json` that starts from a missing file, a status line command that points at nothing, a settings file that is not valid JSON, and a Cursor rule whose file patterns match nothing.
- First version. It reads the files that tell a coding agent what to do (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, `.windsurfrules`, `CONVENTIONS.md`, Copilot and Cursor rules) and checks what it can against the project:
  - package commands such as `npm run lint`, and `make` targets, against `package.json` and the `Makefile`;
  - file and folder paths, and `@file` imports, against the files that exist, with a hint when a file has moved;
  - Node and Python versions against `engines`, `.nvmrc`, `requires-python` and `.python-version`;
  - the package manager against the lock file, and two instruction files that disagree with each other.
- In a project with sub-folders, each instruction file is judged against the nearest `package.json`, `Makefile` and lock file, not only the root one.
- Two files with exactly the same words in the same folder (for example `AGENTS.md` linking to `CLAUDE.md`) are checked once.
- `--exclude FOLDER` leaves out the instruction files under a folder, for sample projects used in tests.
- A GitHub Action (`uses: patkusch/mandata@main`), so checking a repository takes one line.
- `--github` marks each finding on its line in a GitHub Actions run. Words from your files are escaped, so they cannot run workflow commands.
- `--json`, and `--fail-on error|warn|never` to choose when the exit code is 1.
