"""Cursor rules that are switched on by file patterns: does any file in the project match?"""
from __future__ import annotations

import re


def globs(text) -> list:
    """(line number, pattern) for each pattern in a rule file's header. Empty when the rule always applies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    header = []
    for number, line in enumerate(lines[1:], 2):
        if line.strip() == "---":
            break
        header.append((number, line))
    else:
        return []
    if any(re.match(r"^alwaysApply\s*:\s*true\b", line) for _, line in header):
        return []
    out = []
    inside = False
    for number, line in header:
        key = re.match(r"^globs\s*:(.*)$", line)
        if key:
            inside = True
            value = key.group(1).strip().strip("[]")
        elif inside and line.lstrip().startswith("- "):
            value = line.lstrip()[2:]
        else:
            inside = False
            continue
        for part in re.split(r",(?![^{}]*\})", value):
            part = part.strip().strip("\"'")
            if part:
                out.append((number, part))
    return out


def _expand(pattern):
    """a.{ts,tsx} -> a.ts, a.tsx"""
    m = re.search(r"\{([^{}]*)\}", pattern)
    if not m:
        return [pattern]
    return [x for option in m.group(1).split(",") for x in _expand(pattern[:m.start()] + option.strip() + pattern[m.end():])]


def _regex(pattern):
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        else:
            out += {"*": "[^/]*", "?": "[^/]"}.get(pattern[i], re.escape(pattern[i]))
            i += 1
    return re.compile("(?:.*/)?" + out + r"\Z")  # from any folder, so a near miss is never reported


def matches_any(pattern, paths) -> bool:
    for one in _expand(pattern):
        one = one[2:] if one.startswith("./") else one.lstrip("/")
        if one.endswith("/"):
            one += "**"
        rx = _regex(one)
        if any(rx.match(p) for p in paths):
            return True
    return False
