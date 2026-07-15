"""A small, dependency-free .gitignore-style pattern matcher.

This intentionally supports the common subset of gitignore syntax that covers
the vast majority of real-world .gitignore files:

- Blank lines and lines starting with '#' are ignored.
- A leading '!' negates a pattern (re-includes a previously excluded path).
- A trailing '/' anchors the pattern to directories only.
- A leading '/' anchors the pattern to the root of the scanned tree.
- '*', '?', and '[...]' behave like shell globs (via fnmatch).
- '**' matches across directory boundaries.

It does not aim to be a 100% faithful git implementation (git's own rules
have a few obscure edge cases around escaping), but it handles everyday
.gitignore files correctly.
"""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class Pattern:
    raw: str
    negated: bool
    dir_only: bool
    anchored: bool
    regex_glob: str

    def matches(self, rel_posix_path: str, is_dir: bool) -> bool:
        if self.dir_only and not is_dir:
            return False

        candidate = rel_posix_path
        pattern = self.regex_glob

        if self.anchored:
            return fnmatch.fnmatch(candidate, pattern)

        # Unanchored: pattern may match at any directory level.
        if fnmatch.fnmatch(candidate, pattern):
            return True
        for part_start in range(len(candidate)):
            if candidate[part_start] == "/":
                if fnmatch.fnmatch(candidate[part_start + 1 :], pattern):
                    return True
        return False


def _compile_pattern(line: str) -> Optional[Pattern]:
    raw = line.rstrip("\n")
    if not raw.strip() or raw.strip().startswith("#"):
        return None

    negated = raw.startswith("!")
    if negated:
        raw = raw[1:]

    dir_only = raw.endswith("/")
    if dir_only:
        raw = raw[:-1]

    anchored = raw.startswith("/")
    if anchored:
        raw = raw[1:]

    if not raw:
        return None

    # '**' should match zero or more path segments; fnmatch treats '*' as
    # "anything except nothing special", so we translate '**' to a glob
    # that fnmatch can approximate reasonably well.
    glob = raw.replace("**/", "*/").replace("/**", "/*")

    return Pattern(
        raw=line,
        negated=negated,
        dir_only=dir_only,
        anchored=anchored or ("/" in raw),
        regex_glob=glob,
    )


class IgnoreSpec:
    """Combined ignore rules loaded from one or more .gitignore-style files."""

    def __init__(self, patterns: Optional[List[Pattern]] = None) -> None:
        self.patterns: List[Pattern] = patterns or []

    @classmethod
    def from_lines(cls, lines: List[str]) -> "IgnoreSpec":
        patterns = [p for p in (_compile_pattern(l) for l in lines) if p]
        return cls(patterns)

    @classmethod
    def from_file(cls, path: Path) -> "IgnoreSpec":
        if not path.exists():
            return cls()
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return cls()
        return cls.from_lines(text.splitlines())

    def extend(self, other: "IgnoreSpec") -> "IgnoreSpec":
        return IgnoreSpec(self.patterns + other.patterns)

    def is_ignored(self, rel_path: str, is_dir: bool) -> bool:
        rel_posix = rel_path.replace(os.sep, "/")
        ignored = False
        for pattern in self.patterns:
            if pattern.matches(rel_posix, is_dir):
                ignored = not pattern.negated
        return ignored


DEFAULT_IGNORES = [
    ".git/",
    ".hg/",
    ".svn/",
    "__pycache__/",
    "*.pyc",
    "node_modules/",
    ".venv/",
    "venv/",
    ".mypy_cache/",
    ".pytest_cache/",
    ".ruff_cache/",
    "dist/",
    "build/",
    "*.egg-info/",
    ".DS_Store",
    ".idea/",
    ".vscode/",
    "*.min.js",
    "*.lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
]
