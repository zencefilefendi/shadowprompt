"""
On-disk cache for the warmed search index.

Fitting the embedder and embedding every chunk takes 5-10s at startup. Nothing
about that work changes unless the corpus, the embedder backend, or the chunker
parameters change — so we persist the result and reload it on the next boot.

A `fingerprint` captures exactly those inputs:
  - each entry's file_path + content hash (any edit/add/remove invalidates),
  - the active embedder backend id (switching backends invalidates),
  - the chunker window/stride.

The cached payload pickles `entries`, `chunks`, `vectors` AND the fitted
`embedder` together in one dump, so pickle's memo preserves the shared
`chunk.entry` references — the reloaded chunks point at the reloaded entries,
keeping filter logic consistent. The embedder is cached because query vectors
must be produced in the exact same basis as the corpus vectors (critical for
LSA, where `fit()` derives an SVD basis from the corpus).

The cache is best-effort: any error (corrupt file, version skew, unpicklable
object) is swallowed and the index is simply rebuilt.
"""

from __future__ import annotations

import hashlib
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from src.models.prompt import PromptEntry
from src.observability.logging import get_logger
from src.paths import PROJECT_ROOT

_log = get_logger("shadowprompt.index_cache")

CACHE_PATH = PROJECT_ROOT / "data" / "index_cache.pkl"

# Bump when the on-disk layout changes so stale caches are ignored.
CACHE_VERSION = 1


@dataclass
class CachedIndex:
    version: int
    fingerprint: str
    backend_id: str
    entries: list
    chunks: list
    vectors: list
    embedder: object


def fingerprint(entries: List[PromptEntry], backend_id: str,
                window: int, stride: int) -> str:
    """Stable digest of the inputs that determine the index contents."""
    h = hashlib.sha256()
    h.update(f"v{CACHE_VERSION}|{backend_id}|w{window}|s{stride}|".encode())
    for fp, ehash in sorted((e.file_path, e.hash) for e in entries):
        h.update(f"{fp}:{ehash};".encode())
    return h.hexdigest()


def save(fp: str, backend_id: str, entries: list, chunks: list, vectors: list,
         embedder: object, path: Path = CACHE_PATH) -> bool:
    """Persist the warmed index. Returns True on success, False on any error."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = CachedIndex(
            version=CACHE_VERSION, fingerprint=fp, backend_id=backend_id,
            entries=entries, chunks=chunks, vectors=vectors, embedder=embedder,
        )
        tmp = path.with_suffix(".pkl.tmp")
        with open(tmp, "wb") as f:
            pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(path)  # atomic
        _log.info("index_cache_saved", extra={"chunks": len(chunks), "path": str(path)})
        return True
    except Exception as e:
        _log.warning("index_cache_save_failed", extra={"reason": str(e)})
        return False


def load(expected_fp: str, path: Path = CACHE_PATH) -> Optional[CachedIndex]:
    """
    Load the cache if present and matching `expected_fp`. Returns None on miss,
    mismatch, or any error (so the caller rebuilds).
    """
    try:
        if not path.exists():
            return None
        with open(path, "rb") as f:
            payload = pickle.load(f)
        if not isinstance(payload, CachedIndex):
            return None
        if payload.version != CACHE_VERSION or payload.fingerprint != expected_fp:
            _log.info("index_cache_stale", extra={"path": str(path)})
            return None
        _log.info("index_cache_hit", extra={"chunks": len(payload.chunks)})
        return payload
    except Exception as e:
        _log.warning("index_cache_load_failed", extra={"reason": str(e)})
        return None
