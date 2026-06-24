"""
Production durability (v6.10): every runtime SQLite DB must live under DATA_DIR
so a single mounted volume persists them all. This is a regression guard for the
bug where auth.db / webhooks.db sat at the repo root and reset on every deploy.
"""

import importlib

from src.paths import DATA_DIR


def test_all_runtime_dbs_live_under_data_dir():
    from src.auth import keys, audit
    from src.webhooks import store as wstore
    from src.billing import store as bstore, bank_store
    from src.intelligence import store as istore

    for db in (keys.DB_PATH, audit.DB_PATH, wstore.DB_PATH,
               bstore.DB_PATH, bank_store.DB_PATH, istore.DB_PATH):
        assert str(db).startswith(str(DATA_DIR)), f"{db} is NOT under DATA_DIR"


def test_auth_and_webhooks_no_longer_at_repo_root():
    from src.paths import PROJECT_ROOT
    from src.auth import keys
    from src.webhooks import store as wstore
    # The exact bug: these must not resolve to <root>/auth.db or <root>/webhooks.db.
    assert keys.DB_PATH != PROJECT_ROOT / "auth.db"
    assert wstore.DB_PATH != PROJECT_ROOT / "webhooks.db"


def test_data_dir_override(monkeypatch, tmp_path):
    monkeypatch.setenv("SHADOWPROMPT_DATA_DIR", str(tmp_path / "d"))
    import src.paths as paths
    importlib.reload(paths)
    assert str(paths.DATA_DIR) == str((tmp_path / "d").resolve())
    assert paths.DATA_DIR.is_dir()
    # Restore the default for other tests.
    monkeypatch.delenv("SHADOWPROMPT_DATA_DIR", raising=False)
    importlib.reload(paths)


def test_legacy_root_db_is_migrated(monkeypatch, tmp_path):
    """A legacy <root>/auth.db is moved into DATA_DIR on import."""
    root = tmp_path / "app"
    root.mkdir()
    (root / "auth.db").write_text("legacy")
    monkeypatch.setenv("SHADOWPROMPT_ROOT", str(root))
    monkeypatch.setenv("SHADOWPROMPT_DATA_DIR", str(root / "data"))
    import src.paths as paths
    importlib.reload(paths)
    moved = root / "data" / "auth.db"
    assert moved.exists() and moved.read_text() == "legacy"
    assert not (root / "auth.db").exists()
    # Restore env + module for the rest of the suite.
    monkeypatch.delenv("SHADOWPROMPT_ROOT", raising=False)
    monkeypatch.delenv("SHADOWPROMPT_DATA_DIR", raising=False)
    importlib.reload(paths)
