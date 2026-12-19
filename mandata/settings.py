"""Check the agent's own settings files: do the commands they run point at things that exist? Nothing is run."""
from __future__ import annotations

import json
import re

SETTINGS = (".claude/settings.json", ".claude/settings.local.json")


def settings_files(facts) -> list:
    """Repo-relative paths of Claude Code settings files, at the root or in any sub-folder."""
    return sorted(r for r in facts.files if any(r == s or r.endswith("/" + s) for s in SETTINGS))


def project_folder(rel) -> str:
    """The folder a settings file belongs to, which is what $CLAUDE_PROJECT_DIR means for it."""
    return rel.rsplit("/.claude/", 1)[0] if "/.claude/" in rel else ""


def _without_comments(text):
    """VS Code allows // and /* */ comments and a comma after the last item. Words in quotes are left as they are."""
    quoted = r'("(?:\\.|[^"\\])*")'
    text = re.sub(quoted + r"|//[^\n]*|/\*.*?\*/", lambda m: m.group(1) or "", text, flags=re.S)
    return re.sub(quoted + r"|,(?=\s*[}\]])", lambda m: m.group(1) or "", text)


def read(facts, rel):
    """The file's text and its contents. The contents are None when it is not valid JSON."""
    try:
        text = (facts.root / rel).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None, None
    plain = _without_comments(text) if rel.endswith(".vscode/mcp.json") else text
    try:
        return text, json.loads(plain) if plain.strip() else {}
    except ValueError:
        return text, None


def hook_commands(data) -> list:
    """Every (label, command) a settings file asks the agent to run: its hooks, and its status line."""
    out = []
    status = data.get("statusLine") if isinstance(data, dict) else None
    if isinstance(status, dict) and isinstance(status.get("command"), str):
        out.append(("status line", status["command"]))
    hooks = data.get("hooks") if isinstance(data, dict) else None
    if not isinstance(hooks, dict):
        return out
    for event, groups in hooks.items():
        for group in groups if isinstance(groups, list) else []:
            entries = group.get("hooks") if isinstance(group, dict) else None
            for entry in entries if isinstance(entries, list) else []:
                if isinstance(entry, dict) and isinstance(entry.get("command"), str):
                    out.append((f"{event} hook", entry["command"]))
    return out


def allowed_commands(data) -> list:
    """Every (label, command) in the "always allow" list of a settings file, for rules like Bash(npm run lint:*)."""
    perms = data.get("permissions") if isinstance(data, dict) else None
    rules = perms.get("allow") if isinstance(perms, dict) else None
    out = []
    for rule in rules if isinstance(rules, list) else []:
        m = re.fullmatch(r"Bash\((.*?)(?::\*|\s\*)?\)", rule) if isinstance(rule, str) else None
        if m and m.group(1).strip():
            out.append(("allow rule", m.group(1).strip()))
    return out


def line_of(text, needle) -> int:
    """The first line that mentions something, or line 1."""
    wanted = json.dumps(needle)[1:-1]
    for number, line in enumerate(text.splitlines(), 1):
        if wanted in line or needle in line:
            return number
    return 1


def tool_servers(data) -> list:
    """Every (name, command, arguments) in a tool server file. Claude Code and Cursor say "mcpServers", VS Code "servers"."""
    servers = (data.get("mcpServers") or data.get("servers")) if isinstance(data, dict) else None
    out = []
    if not isinstance(servers, dict):
        return out
    for name, spec in servers.items():
        if isinstance(spec, dict) and isinstance(spec.get("command"), str):
            args = spec.get("args")
            out.append((str(name), spec["command"], [a for a in args if isinstance(a, str)] if isinstance(args, list) else []))
    return out


TOOL_SERVER_FILES = (".mcp.json", ".cursor/mcp.json", ".vscode/mcp.json")


def tool_server_files(facts) -> list:
    return sorted(r for r in facts.files if any(r == t or r.endswith("/" + t) for t in TOOL_SERVER_FILES))


def tool_server_folder(rel) -> str:
    """Paths in a tool server file start from the project folder, which is above .cursor and .vscode."""
    for t in TOOL_SERVER_FILES[1:]:
        if rel == t:
            return ""
        if rel.endswith("/" + t):
            return rel[: -len(t) - 1]
    return rel.rsplit("/", 1)[0] if "/" in rel else ""
