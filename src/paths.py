"""
Single source of truth for the project root.

Previously every module hardcoded an absolute path to one developer's
machine (``/Users/<someone>/Desktop/CL4R1T4S-main``). That broke the moment
the repo was cloned anywhere else. This module computes the root from this
file's own location and allows an explicit override via the
``SHADOWPROMPT_ROOT`` environment variable (useful for Docker / CI).

Usage:
    from src.paths import PROJECT_ROOT as BASE
    DB_PATH = BASE / "auth.db"
"""

import os
from pathlib import Path

# src/paths.py  →  parent = src/  →  parent.parent = repo root
_DEFAULT_ROOT = Path(__file__).resolve().parent.parent

PROJECT_ROOT: Path = Path(
    os.environ.get("SHADOWPROMPT_ROOT") or _DEFAULT_ROOT
).resolve()
