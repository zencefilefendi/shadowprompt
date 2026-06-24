#!/usr/bin/env python3
"""
Go-live preflight — a single go/no-go readiness report before deploying.

    python3 scripts/preflight.py

Checks the things that silently break a production launch: writable data dir
(so API keys/orders persist), admin credential set, CORS locked down, payment
provider selection, and that the app imports + the index warms. Exits non-zero
if any BLOCKER fails, so it can gate a deploy pipeline. Warnings don't block.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OK, WARN, FAIL = "✅", "⚠️ ", "❌"


def main() -> int:
    blockers = 0
    warnings = 0
    lines: list[str] = []

    def check(label: str, ok: bool, *, blocker: bool, hint: str = "") -> None:
        nonlocal blockers, warnings
        if ok:
            lines.append(f"{OK} {label}")
        elif blocker:
            blockers += 1
            lines.append(f"{FAIL} {label}" + (f" — {hint}" if hint else ""))
        else:
            warnings += 1
            lines.append(f"{WARN} {label}" + (f" — {hint}" if hint else ""))

    env = os.environ.get("SHADOWPROMPT_ENV", "").lower()
    is_prod = env == "production"

    # 1) Data dir is writable → keys/orders/audit persist across restarts.
    from src.paths import DATA_DIR
    writable = False
    try:
        probe = DATA_DIR / ".preflight"
        probe.write_text("ok")
        probe.unlink()
        writable = True
    except Exception:
        pass
    check(f"Veri dizini yazılabilir ({DATA_DIR})", writable, blocker=True,
          hint="kalıcı volume buraya mount edilmeli (Fly/compose → /app/data)")

    # 2) All runtime DBs live under the data dir (durability regression guard).
    from src.auth import keys, audit
    from src.webhooks import store as wstore
    from src.billing import store as bstore, bank_store
    all_under = all(
        str(p).startswith(str(DATA_DIR))
        for p in (keys.DB_PATH, audit.DB_PATH, wstore.DB_PATH, bstore.DB_PATH, bank_store.DB_PATH)
    )
    check("Tüm runtime veritabanları DATA_DIR altında", all_under, blocker=True,
          hint="aksi halde tek-volume deploy'da veri kaybı olur")

    # 3) Admin credential (needed to confirm bank orders / manage keys).
    admin = os.environ.get("SHADOWPROMPT_ADMIN_TOKEN", "")
    check("Admin token ayarlı (yeterince uzun)", len(admin) >= 16, blocker=is_prod,
          hint="SHADOWPROMPT_ADMIN_TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')")

    # 4) CORS not wide-open in production.
    cors = os.environ.get("SHADOWPROMPT_CORS_ORIGINS", "")
    cors_ok = (not is_prod) or (cors and "localhost" not in cors and "*" not in cors)
    check("CORS origin'leri production için kısıtlı", bool(cors_ok), blocker=False,
          hint="SHADOWPROMPT_CORS_ORIGINS=https://<frontend-domain>")

    # 5) SHADOWPROMPT_ENV=production (enables HSTS, disables /billing/simulate).
    check("SHADOWPROMPT_ENV=production", is_prod, blocker=False,
          hint="prod'da set et: HSTS açılır, simulate kapanır")

    # 6) Payment rails — informational.
    from src.billing.provider import get_provider
    from src.billing.bank_transfer import bank_details
    provider_id = get_provider().provider_id
    bank = bank_details()
    bank_ready = "<" not in bank["iban"]
    lines.append(f"ℹ️  Online ödeme sağlayıcısı: {provider_id}")
    check("Havale/EFT banka bilgileri girilmiş", bank_ready, blocker=False,
          hint="SHADOWPROMPT_BANK_IBAN / _NAME / _ACCOUNT_NAME")

    # 7) App imports + index warms (catches an import/data error before deploy).
    index_ok = False
    try:
        from src.api.routes import search as search_route
        engine = search_route.build_index(use_cache=True)
        index_ok = len(engine._chunks) > 0
    except Exception as e:  # pragma: no cover
        lines.append(f"{FAIL} Index ısınması: {e}")
    check("Arama index'i ısındı (prompt korpusu yüklendi)", index_ok, blocker=True,
          hint="korpus dizinleri image'a dahil mi?")

    print("\n".join(["", "SHADOWPROMPT — Go-Live Preflight", "=" * 34, *lines, ""]))
    verdict = "NO-GO ❌" if blockers else ("GO (uyarılarla) ⚠️" if warnings else "GO ✅")
    print(f"Sonuç: {verdict}  ·  {blockers} blocker, {warnings} uyarı\n")
    return 1 if blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
