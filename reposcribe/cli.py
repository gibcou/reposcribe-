from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List

from . import __version__
from .config import load_config
from .formatter import PACKERS, render_tree
from .ranker import score_files
from .scanner import ScanOptions, ScannedFile, scan
from .tokens import count_tokens, using_precise_counting


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reposcribe",
        description="Pack a codebase into a clean, token-budgeted context file for LLMs.",
    )
    parser.add_argument("path", nargs="?", default=".", help="Root directory to scan (default: current directory)")
    parser.add_argument("-o", "--output", default=None, help="Output file path (default: print to stdout)")
    parser.add_argument("-f", "--format", choices=sorted(PACKERS.keys()), default="markdown", help="Output format (default: markdown)")
    parser.add_argument("-t", "--task", default="", help="Describe what you're working on to rank relevant files first")
    parser.add_argument("--max-tokens", type=int, default=100_000, help="Token budget for the packed output (default: 100000)")
    parser.add_argument("--include", action="append", default=[], help="Glob pattern to include (repeatable). If any --include is given, only matching files are considered.")
    parser.add_argument("--exclude", action="append", default=[], help="Glob pattern to exclude (repeatable)")
    parser.add_argument("--max-file-kb", type=int, default=300, help="Skip/truncate individual files larger than this (KB, default: 300)")
    parser.add_argument("--no-gitignore", action="store_true", help="Do not respect the repo's .gitignore file")
    parser.add_argument("--include-hidden", action="store_true", help="Include dotfiles/dot-directories")
    parser.add_argument("--dry-run", action="store_true", help="Print the file selection and token usage, but not the packed content")
    parser.add_argument("--version", action="version", version=f"reposcribe {__version__}")
    return parser


def _select_within_budget(files: List[ScannedFile], max_tokens: int) -> List[ScannedFile]:
    for f in files:
        f.tokens = count_tokens(f.content)

    ordered = sorted(files, key=lambda f: f.score, reverse=True)
    selected: List[ScannedFile] = []
    used = 0
    for f in ordered:
        if used + f.tokens > max_tokens and selected:
            continue
        if f.tokens > max_tokens:
            continue
        selected.append(f)
        used += f.tokens

    selected.sort(key=lambda f: f.rel_path)
    return selected


def main(argv: List[str] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"error: path does not exist: {root}", file=sys.stderr)
        return 1

    config = load_config(root)

    max_tokens = args.max_tokens if args.max_tokens != 100_000 else config.get("max_tokens", args.max_tokens)
    max_file_kb = args.max_file_kb if args.max_file_kb != 300 else config.get("max_file_kb", args.max_file_kb)
    include = args.include or config.get("include", [])
    exclude = args.exclude or config.get("exclude", [])

    options = ScanOptions(
        root=root,
        include_globs=include,
        exclude_globs=exclude,
        respect_gitignore=not args.no_gitignore,
        max_file_bytes=max_file_kb * 1024,
        include_hidden=args.include_hidden,
    )

    files = scan(options)
    if not files:
        print("No files matched. Check your --include/--exclude patterns or .gitignore.", file=sys.stderr)
        return 1

    score_files(files, task=args.task)
    selected = _select_within_budget(files, max_tokens)

    total_tokens = sum(f.tokens for f in selected)
    tree = render_tree([f.rel_path for f in files])

    _print_summary(files, selected, total_tokens, max_tokens)

    if args.dry_run:
        return 0

    packer = PACKERS[args.format]
    packed = packer(selected, tree, task=args.task)

    if args.output:
        Path(args.output).write_text(packed, encoding="utf-8")
        print(f"\nWrote {args.output} ({total_tokens:,} tokens, {len(selected)} files)", file=sys.stderr)
    else:
        print(packed)

    return 0


def _print_summary(all_files, selected, total_tokens, max_tokens) -> None:
    precise = "tiktoken (cl100k_base)" if using_precise_counting() else "approximate (~4 chars/token)"
    skipped = len(all_files) - len(selected)
    print(f"reposcribe: {len(selected)}/{len(all_files)} files selected, "
          f"{total_tokens:,}/{max_tokens:,} tokens ({precise})", file=sys.stderr)
    if skipped:
        print(f"  ({skipped} file(s) left out to stay within the token budget — "
              f"raise --max-tokens or narrow --include to fit more)", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
