"""Say what was found, in plain words."""
from __future__ import annotations

import json

from .check import ERROR


def _plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def as_json(result) -> str:
    return json.dumps(result.to_dict(), indent=2)


def text(result) -> str:
    lines = []
    count = len(result.files)
    if not count and not result.settings:
        return ("No agent instruction files found (CLAUDE.md, AGENTS.md, GEMINI.md, .cursorrules and the like) in "
                f"{result.root}. Nothing to check.")
    what = [_plural(count, "instruction file")] if count else []
    if result.settings:
        what.append(_plural(len(result.settings), "settings file"))
    lines.append(f"mandata checked {' and '.join(what)} in {result.root}")
    current = None
    for f in result.findings:
        if f.file != current:
            current = f.file
            lines += ["", current]
        tag = "PROBLEM" if f.level == ERROR else "CHECK  "
        lines.append(f"  line {f.line:<4} {tag}  {f.said}: {f.message}")
    errors, warnings = result.counts()
    lines.append("")
    if not result.findings:
        lines.append("Everything it could test is still true.")
    else:
        lines.append(f"{_plural(errors, 'problem')} (wrong now), {_plural(warnings, 'thing')} to check (probably stale).")
    for copy, original in sorted(result.copies.items()):
        lines.append(f"{copy} says the same as {original}, so it was only checked once.")
    if result.unchecked:
        left = ", ".join(f"{why} ({n})" for why, n in sorted(result.unchecked.items()))
        lines.append(f"Left alone because it could not tell: {left}.")
    lines.append("It only tests claims it can check against your files: commands, file paths, imports, versions and hooks. "
                 "It cannot judge advice such as \"write clean code\".")
    return "\n".join(lines)


def _escape(value, prop=False) -> str:
    """Escape a value for a GitHub workflow command, so a file's words cannot start a command of their own."""
    out = str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return out.replace(":", "%3A").replace(",", "%2C") if prop else out


def github(result, prefix="") -> str:
    """One GitHub Actions annotation per finding: it appears on that line of the file."""
    lines = []
    folder = prefix.strip("/")
    folder = "" if folder in ("", ".") else (folder[2:] if folder.startswith("./") else folder) + "/"
    for f in result.findings:
        level = "error" if f.level == ERROR else "warning"
        where = f"file={_escape(folder + f.file, True)},line={max(int(f.line), 1)},title={_escape('mandata', True)}"
        lines.append(f"::{level} {where}::{_escape(f.said + ': ' + f.message)}")
    return "\n".join(lines)
