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
import shutil
from pathlib import Path

# src/paths.py  →  parent = src/  →  parent.parent = repo root
_DEFAULT_ROOT = Path(__file__).resolve().parent.parent

PROJECT_ROOT: Path = Path(
    os.environ.get("SHADOWPROMPT_ROOT") or _DEFAULT_ROOT
).resolve()

# All runtime-mutable SQLite databases live under DATA_DIR so that a SINGLE
# mounted volume (Fly.io / Docker / HF Spaces → /app/data) persists EVERY one of
# them across restarts and deploys. Historically auth.db / webhooks.db lived at
# the repo root, which on a `/app/data`-only volume meant API keys silently reset
# on every deploy — a critical durability bug. They now live under DATA_DIR too.
# Override with SHADOWPROMPT_DATA_DIR for non-standard layouts.
DATA_DIR: Path = Path(
    os.environ.get("SHADOWPROMPT_DATA_DIR") or (PROJECT_ROOT / "data")
).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _migrate_legacy_root_db(name: str) -> None:
    """One-time relocation of a DB (and its WAL/SHM siblings) that used to sit at
    the repo root into DATA_DIR — so existing deployments keep their data."""
    target = DATA_DIR / name
    if target.exists():
        return
    legacy = PROJECT_ROOT / name
    if not legacy.exists() or legacy.resolve() == target:
        return
    for suffix in ("", "-wal", "-shm"):
        src = PROJECT_ROOT / (name + suffix)
        if src.exists():
            try:
                shutil.move(str(src), str(DATA_DIR / (name + suffix)))
            except Exception:
                pass


# Relocate the two legacy root-level databases before any store opens them.
for _legacy in ("auth.db", "webhooks.db"):
    _migrate_legacy_root_db(_legacy)
