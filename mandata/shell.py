"""Pick out, from a shell command, the parts that must exist in the project. Anything unclear is left alone."""
from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

SCRIPT_ENDINGS = (".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1")
HERE = re.compile(r"^\$\{?(?:CLAUDE_PROJECT_DIR|workspaceFolder)\}?/")
MANAGERS = ("npm", "pnpm", "yarn", "bun")
RUNNERS = {"python", "python3", "node", "bash", "sh", "zsh", "ruby", "perl", "deno", "tsx", "ts-node", "php", "pwsh", "powershell"}
TESTERS = {"test", "[", "[["}  # `[ -f ./x.sh ] && ./x.sh` says the file may be missing, so it is not a mistake when it is


@dataclass
class Use:
    kind: str            # "file", "script" or "make"
    name: str            # a path inside the project, a package.json script, or a Makefile target
    direct: bool = False  # the file is run by itself, so it must be marked as runnable


def _segments(command):
    """The simple commands in a line, split at ; && || | and new lines. None when the quoting cannot be read."""
    out = []
    for line in command.replace("\\\n", " ").splitlines():
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        try:
            tokens = list(lex)
        except ValueError:
            return None
        current = []
        skip_next = False
        for token in tokens:
            if skip_next:
                skip_next = False
            elif token and set(token) <= set("<>&") and ("<" in token or ">" in token):
                skip_next = True  # what follows a redirect is where output goes, not something that must exist
            elif token and set(token) <= set("();|&"):
                out.append(current)
                current = []
            else:
                current.append(token)
        out.append(current)
    return [s for s in out if s]


def project_path(token):
    """The path inside the project a word points at, or None. Returns (path, anchored to the project folder)."""
    anchored = bool(HERE.match(token))
    path = HERE.sub("", token)
    if not path or path.startswith(("/", "~", "-")) or "://" in path or any(c in path for c in "$*?[{}`= "):
        return None
    if not anchored and "/" not in path:
        return None  # a bare name is a program found on the computer, not a file in the project
    return (path[2:] if path.startswith("./") else path), anchored


def uses(command) -> list:
    """What a command needs from the project."""
    segments = _segments(command)
    if segments is None:
        return []
    optional = set()
    moved = any(s[0] in ("cd", "pushd") for s in segments)  # after a cd, plain relative paths mean something else
    out = []
    for words in segments:
        while words and re.match(r"^[A-Za-z_]\w*=", words[0]):
            words = words[1:]  # NAME=value in front of a command
        if not words:
            continue
        head = words[0]
        if not moved and head in MANAGERS and len(words) > 2 and words[1] == "run" and not words[2].startswith("-"):
            out.append(Use("script", words[2]))
            continue
        if not moved and head == "make" and len(words) == 2 and re.match(r"^[A-Za-z0-9][\w.-]*$", words[1]):
            out.append(Use("make", words[1]))
            continue
        if head in TESTERS:
            optional.update(p for p in (project_path(w) for w in words[1:]) if p)
            continue
        candidates = []
        found = project_path(head)
        if found:
            candidates.append((found, True))
        if head.rsplit("/", 1)[-1] in RUNNERS and not {"-c", "-e", "-m", "-p", "--eval"} & set(words[1:]):
            # the script is the first word that is not a flag; the rest are things the script is given
            script = next((w for w in words[1:] if not w.startswith("-")), None)
            found = project_path(script) if script else None
            if found and found[0].endswith(SCRIPT_ENDINGS):
                candidates.append((found, False))
        for (path, anchored), direct in candidates:
            if moved and not anchored:
                continue
            out.append(Use("file", path, direct))
    return [u for u in out if u.kind != "file" or (u.name, True) not in optional and (u.name, False) not in optional]
