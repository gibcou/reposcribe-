"""Renders a file tree and packs selected files into an LLM-friendly document."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Sequence

from .scanner import ScannedFile

LANG_BY_EXT = {
    ".py": "python", ".js": "javascript", ".jsx": "jsx", ".ts": "typescript",
    ".tsx": "tsx", ".go": "go", ".rs": "rust", ".java": "java", ".rb": "ruby",
    ".php": "php", ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp",
    ".cs": "csharp", ".swift": "swift", ".kt": "kotlin", ".sh": "bash",
    ".md": "markdown", ".json": "json", ".yaml": "yaml", ".yml": "yaml",
    ".toml": "toml", ".html": "html", ".css": "css", ".sql": "sql",
}


def _lang_for(rel_path: str) -> str:
    return LANG_BY_EXT.get(Path(rel_path).suffix.lower(), "")


def render_tree(paths: Sequence[str]) -> str:
    """Renders a compact ASCII directory tree from a flat list of relative paths."""
    root: Dict[str, dict] = {}
    for p in paths:
        parts = p.split("/")
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node.setdefault("__files__", []).append(parts[-1])

    lines: List[str] = []

    def _walk(node: dict, prefix: str = "") -> None:
        dirs = sorted(k for k in node.keys() if k != "__files__")
        files = sorted(node.get("__files__", []))
        entries = [(d, True) for d in dirs] + [(f, False) for f in files]
        for i, (name, is_dir) in enumerate(entries):
            last = i == len(entries) - 1
            connector = "└── " if last else "├── "
            lines.append(f"{prefix}{connector}{name}{'/' if is_dir else ''}")
            if is_dir:
                extension = "    " if last else "│   "
                _walk(node[name], prefix + extension)

    _walk(root)
    return "\n".join(lines)


def pack_markdown(files: Sequence[ScannedFile], tree: str, task: str = "") -> str:
    parts: List[str] = []
    parts.append("# Repository Context\n")
    if task:
        parts.append(f"**Task:** {task}\n")
    parts.append("## File tree\n")
    parts.append(f"```\n{tree}\n```\n")
    parts.append("## Files\n")
    for f in files:
        lang = _lang_for(f.rel_path)
        note = "  _(truncated — file exceeds size limit)_" if f.truncated else ""
        parts.append(f"### `{f.rel_path}`{note}\n")
        parts.append(f"```{lang}\n{f.content}\n```\n")
    return "\n".join(parts)


def pack_xml(files: Sequence[ScannedFile], tree: str, task: str = "") -> str:
    parts: List[str] = []
    parts.append("<repository_context>")
    if task:
        parts.append(f"<task>{_xml_escape(task)}</task>")
    parts.append(f"<file_tree>\n{tree}\n</file_tree>")
    parts.append("<files>")
    for f in files:
        truncated_attr = ' truncated="true"' if f.truncated else ""
        parts.append(f'<file path="{_xml_escape(f.rel_path)}"{truncated_attr}>')
        parts.append(f.content)
        parts.append("</file>")
    parts.append("</files>")
    parts.append("</repository_context>")
    return "\n".join(parts)


def pack_plain(files: Sequence[ScannedFile], tree: str, task: str = "") -> str:
    parts: List[str] = []
    parts.append("REPOSITORY CONTEXT")
    if task:
        parts.append(f"Task: {task}")
    parts.append("")
    parts.append("File tree:")
    parts.append(tree)
    parts.append("")
    for f in files:
        parts.append("=" * 80)
        parts.append(f"FILE: {f.rel_path}" + (" (truncated)" if f.truncated else ""))
        parts.append("=" * 80)
        parts.append(f.content)
        parts.append("")
    return "\n".join(parts)


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


PACKERS = {
    "markdown": pack_markdown,
    "xml": pack_xml,
    "plain": pack_plain,
}
