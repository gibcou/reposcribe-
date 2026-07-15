"""Walks a directory tree and produces a filtered, ordered list of files."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence

from .ignore import DEFAULT_IGNORES, IgnoreSpec

# Extensions we treat as binary/non-textual and always skip, regardless of
# other settings, because packing them into an LLM prompt is never useful.
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".tiff",
    ".pdf", ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar",
    ".exe", ".dll", ".so", ".dylib", ".bin", ".class", ".jar",
    ".mp3", ".mp4", ".mov", ".avi", ".wav", ".flac", ".ogg",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
    ".pyc", ".pyo", ".o", ".a",
    ".sqlite", ".db",
}


@dataclass
class ScannedFile:
    abs_path: Path
    rel_path: str  # posix-style, relative to scan root
    size_bytes: int
    content: str = ""
    tokens: int = 0
    score: float = 0.0
    truncated: bool = False


@dataclass
class ScanOptions:
    root: Path
    include_globs: Sequence[str] = field(default_factory=list)
    exclude_globs: Sequence[str] = field(default_factory=list)
    respect_gitignore: bool = True
    max_file_bytes: int = 300_000
    follow_symlinks: bool = False
    include_hidden: bool = False


def _looks_binary(sample: bytes) -> bool:
    if b"\x00" in sample:
        return True
    # Heuristic: if a large fraction of bytes are non-text control chars,
    # treat the file as binary.
    text_chars = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7F})
    nontext = sum(1 for b in sample if b not in text_chars)
    return sample and (nontext / len(sample)) > 0.30


def _build_ignore_spec(root: Path, respect_gitignore: bool) -> IgnoreSpec:
    spec = IgnoreSpec.from_lines(DEFAULT_IGNORES)
    if respect_gitignore:
        gitignore_path = root / ".gitignore"
        spec = spec.extend(IgnoreSpec.from_file(gitignore_path))
    return spec


def _matches_any_glob(rel_posix: str, globs: Sequence[str]) -> bool:
    import fnmatch

    return any(fnmatch.fnmatch(rel_posix, g) or fnmatch.fnmatch(os.path.basename(rel_posix), g) for g in globs)


def scan(options: ScanOptions) -> List[ScannedFile]:
    root = options.root.resolve()
    ignore_spec = _build_ignore_spec(root, options.respect_gitignore)
    results: List[ScannedFile] = []

    for dirpath, dirnames, filenames in os.walk(root, followlinks=options.follow_symlinks):
        dirpath_p = Path(dirpath)
        rel_dir = dirpath_p.relative_to(root).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir

        # Filter subdirectories in-place so os.walk doesn't descend into them.
        kept_dirs = []
        for d in dirnames:
            if not options.include_hidden and d.startswith("."):
                if d != ".github":  # keep CI configs visible in tree by default
                    continue
            rel_d = f"{rel_dir}/{d}" if rel_dir else d
            if ignore_spec.is_ignored(rel_d, is_dir=True):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in filenames:
            if not options.include_hidden and fname.startswith("."):
                continue
            rel_path = f"{rel_dir}/{fname}" if rel_dir else fname
            abs_path = dirpath_p / fname

            if ignore_spec.is_ignored(rel_path, is_dir=False):
                continue
            if options.exclude_globs and _matches_any_glob(rel_path, options.exclude_globs):
                continue
            if options.include_globs and not _matches_any_glob(rel_path, options.include_globs):
                continue

            ext = Path(fname).suffix.lower()
            if ext in BINARY_EXTENSIONS:
                continue

            try:
                size = abs_path.stat().st_size
            except OSError:
                continue

            if size == 0:
                continue

            try:
                with open(abs_path, "rb") as fh:
                    sample = fh.read(4096)
            except OSError:
                continue

            if _looks_binary(sample):
                continue

            truncated = False
            read_bytes = min(size, options.max_file_bytes)
            if size > options.max_file_bytes:
                truncated = True

            try:
                with open(abs_path, "rb") as fh:
                    raw = fh.read(read_bytes)
                content = raw.decode("utf-8", errors="replace")
            except OSError:
                continue

            results.append(
                ScannedFile(
                    abs_path=abs_path,
                    rel_path=rel_path,
                    size_bytes=size,
                    content=content,
                    truncated=truncated,
                )
            )

    results.sort(key=lambda f: f.rel_path)
    return results
