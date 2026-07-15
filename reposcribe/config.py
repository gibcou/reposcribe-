"""Loads optional per-project defaults from a .reposcribe.toml file.

Uses the standard library's tomllib on Python 3.11+. On older interpreters,
config-file support is silently skipped (CLI flags still work fine) rather
than forcing users to install a TOML parser just to use the tool.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

try:
    import tomllib  # Python 3.11+

    _HAVE_TOML = True
except ModuleNotFoundError:  # pragma: no cover - exercised on older Pythons
    _HAVE_TOML = False


CONFIG_FILENAME = ".reposcribe.toml"


def load_config(root: Path) -> Dict[str, Any]:
    if not _HAVE_TOML:
        return {}
    config_path = root / CONFIG_FILENAME
    if not config_path.exists():
        return {}
    try:
        with open(config_path, "rb") as fh:
            data = tomllib.load(fh)
    except Exception:
        return {}
    return data.get("reposcribe", data)
