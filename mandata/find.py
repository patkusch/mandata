"""Find the files that tell a coding agent what to do."""
from __future__ import annotations

NAMES = {
    "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", "CONVENTIONS.md",
    ".cursorrules", ".windsurfrules",
}


def _in_claude_folder(rel, name) -> bool:
    """Custom slash commands, sub-agents and skills: more words the agent is told to follow."""
    parts = rel.split("/")
    if ".claude" not in parts[:-1]:
        return False
    after = parts[parts.index(".claude") + 1:]
    if len(after) >= 2 and after[0] in ("commands", "agents") and name.endswith(".md"):
        return True
    return len(after) == 3 and after[0] == "skills" and name == "SKILL.md"


def instruction_files(facts) -> list:
    """Repo-relative paths of every instruction file, root-level ones first."""
    found = []
    for rel in sorted(facts.files):
        name = rel.rsplit("/", 1)[-1]
        if name in NAMES:
            found.append(rel)
        elif rel == ".github/copilot-instructions.md":
            found.append(rel)
        elif rel.startswith(".cursor/rules/") and name.endswith((".mdc", ".md")):
            found.append(rel)
        elif rel.startswith(".github/instructions/") and name.endswith(".md"):
            found.append(rel)
        elif _in_claude_folder(rel, name):
            found.append(rel)
    return sorted(found, key=lambda r: (r.count("/"), r))
