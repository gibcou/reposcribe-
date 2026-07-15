# reposcribe

**Pack your codebase into a clean, token-budgeted context file for Claude, ChatGPT, or any LLM — in one command, with zero required dependencies.**

```bash
pip install reposcribe
reposcribe . --task "add rate limiting to the API" -o context.md
```

Paste `context.md` into your favorite chat interface (or pipe it straight into an API call) and you're working with an LLM that actually knows your codebase — not just the two files you remembered to attach.

---

## Why this exists

Copy-pasting files into a chat window doesn't scale past a handful of files.
Existing "repo to prompt" tools solve the copy-paste problem but usually stop
there. `reposcribe` goes a step further:

- **It respects a token budget.** Tell it `--max-tokens 50000` and it fits
  as much relevant code as possible into that budget instead of dumping
  everything (or truncating arbitrarily and calling it a day).
- **It ranks files by relevance to what you're actually doing.** Pass
  `--task "fix the login redirect bug"` and files that mention "login" or
  "redirect" — in their path or content — get prioritized when the budget
  is tight, so nothing important gets silently dropped in favor of a
  100-line config file that happened to come first alphabetically.
- **It has zero required dependencies.** `pip install reposcribe` and go.
  No `pathspec`, no `tiktoken`, no lock file to fight with. (Both are
  supported as *optional* extras if you want them — see below.)
- **It's `.gitignore`-aware.** Your `node_modules`, `venv`, and build
  artifacts are excluded automatically, same as they would be from `git
  status`.

It's a small, focused tool that does one thing: turn a directory of code into
the best possible LLM prompt, deterministically and fast.

## Installation

```bash
pip install reposcribe
```

Or, for the most accurate token counts (using the same tokenizer OpenAI's
GPT-4 models use, which is also a close approximation for Claude):

```bash
pip install "reposcribe[precise-tokens]"
```

Without this extra, `reposcribe` falls back to a character-based estimate
(~4 characters per token) that's slightly conservative — it will never wildly
undercount your budget.

## Quick start

```bash
# Pack the current directory into markdown, printed to stdout
reposcribe .

# Write to a file instead
reposcribe . -o context.md

# Budget the output to 50k tokens, prioritizing files relevant to a task
reposcribe . --task "add OAuth login" --max-tokens 50000 -o context.md

# Only include Python files, and skip the tests directory
reposcribe . --include "*.py" --exclude "tests/*"

# See what would be included without generating the full output
reposcribe . --dry-run --max-tokens 20000
```

Example `--dry-run` output:

```
reposcribe: 42/57 files selected, 19,987/20,000 tokens (tiktoken (cl100k_base))
  (15 file(s) left out to stay within the token budget — raise --max-tokens or narrow --include to fit more)
```

## Output formats

`reposcribe` supports three output formats via `-f`/`--format`:

| Format     | Best for                                              |
|------------|--------------------------------------------------------|
| `markdown` | Pasting into a chat UI (Claude, ChatGPT, etc.) — **default** |
| `xml`      | API calls to Claude, which tends to follow structured XML tags especially well |
| `plain`    | Piping into other tools, or models with no markdown support |

```bash
reposcribe . -f xml -o context.xml
```

## How file selection works

1. **Scan.** Walk the directory tree, skipping anything matched by
   `.gitignore` (plus sensible built-in defaults like `.git/`,
   `node_modules/`, and common binary file extensions).
2. **Score.** Every file gets a relevance score. Files always get a small
   boost for being conventionally important (`README.md`, `package.json`,
   `pyproject.toml`, etc.) and a small penalty for being huge. If you passed
   `--task`, files whose path or content overlaps with your task's keywords
   score higher.
3. **Budget.** Files are added to the output in score order until the token
   budget (`--max-tokens`, default 100,000) is used up. The final output is
   then re-sorted back into file-tree order, so the document you get is
   easy to read top-to-bottom — the scoring only affects *which* files make
   the cut, not the order they appear in.

This means `reposcribe .` with no arguments gives you a sensible, readable
snapshot of the whole repo (budget permitting), and adding `--task` sharpens
that snapshot around what you're actually trying to do.

## Configuration file

Drop a `.reposcribe.toml` in your repo root to set project-wide defaults
(Python 3.11+ required for config file support — the CLI flags always work
regardless of Python version):

```toml
[reposcribe]
max_tokens = 80000
max_file_kb = 200
include = ["*.py", "*.md"]
exclude = ["migrations/*", "*_test.py"]
```

CLI flags always override the config file.

## CLI reference

```
usage: reposcribe [-h] [-o OUTPUT] [-f {markdown,plain,xml}] [-t TASK]
                   [--max-tokens MAX_TOKENS] [--include INCLUDE]
                   [--exclude EXCLUDE] [--max-file-kb MAX_FILE_KB]
                   [--no-gitignore] [--include-hidden] [--dry-run] [--version]
                   [path]

positional arguments:
  path                  Root directory to scan (default: current directory)

options:
  -h, --help            show this help message and exit
  -o, --output OUTPUT   Output file path (default: print to stdout)
  -f, --format          markdown | xml | plain (default: markdown)
  -t, --task TASK       Describe what you're working on to rank relevant files first
  --max-tokens N        Token budget for the packed output (default: 100000)
  --include GLOB        Glob pattern to include (repeatable)
  --exclude GLOB        Glob pattern to exclude (repeatable)
  --max-file-kb N       Skip/truncate individual files larger than this (default: 300)
  --no-gitignore        Do not respect the repo's .gitignore file
  --include-hidden      Include dotfiles/dot-directories
  --dry-run             Show selection + token usage without generating output
  --version             Show version and exit
```

## Using it as a library

Everything the CLI does is also a small, importable API:

```python
from pathlib import Path
from reposcribe.scanner import ScanOptions, scan
from reposcribe.ranker import score_files
from reposcribe.formatter import render_tree, pack_markdown

files = scan(ScanOptions(root=Path(".")))
score_files(files, task="add OAuth login")
tree = render_tree([f.rel_path for f in files])
print(pack_markdown(files, tree, task="add OAuth login"))
```

## FAQ

**Does this send my code anywhere?**
No. `reposcribe` never makes a network call. It reads local files and writes
local output — what you do with that output (paste it into a chat, send it
to an API) is entirely up to you.

**Why not just use `tar` or `cat **/*.py`?**
You can! `reposcribe` adds three things those don't: a token budget so you
don't blow past a model's context window, relevance ranking so the most
useful files survive if you do hit that budget, and `.gitignore`-awareness
so you don't ship 40,000 tokens of `node_modules` by accident.

**Does it work on very large monorepos?**
Yes — that's the main use case for `--task` and `--max-tokens`. Instead of
trying to fit the whole repo, describe what you're working on and let
`reposcribe` pick the most relevant slice.

## Contributing

Contributions are very welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for
setup instructions and good first issues. The project intentionally has zero
required dependencies; please keep it that way (optional extras are fine).

## License

MIT — see [LICENSE](LICENSE).
