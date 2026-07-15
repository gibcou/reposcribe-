"""Scores files by relevance to an optional free-text task description.

This is intentionally simple (no ML, no embeddings, no network calls) so the
tool stays fast and dependency-free. It combines a few cheap signals that
work surprisingly well in practice:

  1. Keyword overlap between the task description and the file's path.
  2. Keyword overlap between the task description and the file's content.
  3. A small boost for conventionally "important" files (README, entry
     points, config files) so they tend to survive budget trimming.
  4. A small penalty for very large files, since they eat the token budget.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Sequence

from .scanner import ScannedFile

_WORD_RE = re.compile(r"[A-Za-z0-9_]+")

ALWAYS_IMPORTANT_NAMES = {
    "readme.md", "readme", "readme.rst",
    "package.json", "pyproject.toml", "setup.py", "cargo.toml", "go.mod",
    "requirements.txt", "makefile", "dockerfile",
}


def _tokenize(text: str) -> List[str]:
    return [w.lower() for w in _WORD_RE.findall(text)]


def score_files(files: Sequence[ScannedFile], task: str = "") -> None:
    """Mutates each ScannedFile.score in place."""
    task_words = set(_tokenize(task)) if task else set()
    # Drop very common stopwords so they don't dominate matching.
    stopwords = {
        "the", "a", "an", "to", "of", "in", "for", "and", "or", "is", "on",
        "with", "this", "that", "it", "add", "fix", "update", "make", "please",
    }
    task_words -= stopwords

    for f in files:
        score = 0.0
        name = Path(f.rel_path).name.lower()

        if name in ALWAYS_IMPORTANT_NAMES:
            score += 5.0

        depth = f.rel_path.count("/")
        score += max(0.0, 2.0 - 0.3 * depth)  # prefer shallower files slightly

        if task_words:
            path_words = set(_tokenize(f.rel_path))
            path_hits = len(task_words & path_words)
            score += path_hits * 4.0

            content_words = _tokenize(f.content[:20_000])
            if content_words:
                content_hits = sum(1 for w in content_words if w in task_words)
                # Normalize a bit by length so huge files don't win purely on volume.
                score += min(6.0, content_hits * 0.5)

        # Mild penalty for very large files so they don't crowd out others
        # unless they're clearly relevant.
        if f.size_bytes > 50_000:
            score -= 1.5

        f.score = score
