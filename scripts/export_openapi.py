#!/usr/bin/env python3
"""
Export the FastAPI OpenAPI schema to openapi.json (repo root).

This lets consumers import the API spec into Postman/Insomnia/Stoplight or
generate client SDKs without running the server. Regenerate after API changes:

    python3 scripts/export_openapi.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.api.main import app  # noqa: E402


def main() -> int:
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "openapi.json")
    schema = app.openapi()
    with open(out, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
    paths = len(schema.get("paths", {}))
    print(f"✓ Wrote {out} — {paths} paths, OpenAPI {schema.get('openapi')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
