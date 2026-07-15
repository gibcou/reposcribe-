# Contributing to reposcribe

Thanks for considering a contribution — this project is small on purpose,
and small, well-tested PRs are the easiest to review and merge quickly.

## Getting set up

```bash
git clone https://github.com/YOUR_USERNAME/reposcribe.git
cd reposcribe
pip install -e ".[dev]"
pytest tests/ -v
```

## Ground rules

- **Keep the core dependency-free.** `tiktoken` is an optional extra for
  precise token counts, but `reposcribe` must work with zero required
  dependencies out of the box. If your change needs a new dependency, open
  an issue to discuss it first.
- **Add tests.** Every new behavior should have a test under `tests/`. Bug
  fixes should include a regression test that fails before your fix and
  passes after.
- **Keep functions small and readable.** This is a tool other developers
  will read the source of; favor clarity over cleverness.
- **Match the existing style.** Run `python -m pytest` before opening a PR
  and make sure it's green.

## Good first issues

- Additional language extensions in `formatter.py`'s `LANG_BY_EXT` map.
- More entries in `ranker.py`'s `ALWAYS_IMPORTANT_NAMES` for other ecosystems
  (e.g. `Gemfile`, `composer.json`, `CMakeLists.txt`).
- Improving the `.gitignore` pattern matcher's edge-case handling in
  `ignore.py` (see the docstring for the currently-supported subset).
- A `--stdin-list` mode that reads an explicit file list instead of scanning.

## Reporting bugs / requesting features

Open a GitHub issue with:
- What you ran (the exact command)
- What you expected vs. what happened
- Your OS and Python version

## Code of conduct

Be respectful and constructive. This project follows the spirit of the
[Contributor Covenant](https://www.contributor-covenant.org/).
