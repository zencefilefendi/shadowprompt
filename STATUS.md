# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v1.9 ✅
Export & Batch Download — json/jsonl/csv/csv_full/markdown, API, CLI, frontend UI

## Üzerinde Çalışılan: v2.0 🚧
API Key Auth + Rate Limiting + Webhook + Admin Panel

**Branch:** `feature/v2.0-auth`
**Worktree:** `.worktrees/v2.0-auth/`

### Tamamlananlar:
- `src/auth/keys.py` ✅
- `src/auth/middleware.py` ✅
- `src/webhooks/store.py` ✅
- `src/webhooks/dispatcher.py` ✅

### Yapılacaklar:
- [ ] `src/api/routes/auth.py`
- [ ] `src/api/routes/webhooks.py`
- [ ] `src/api/main.py` — router ekle, version → 2.0.0
- [ ] `frontend/app/admin/page.tsx`
- [ ] `frontend/lib/api.ts` — auth/webhook metodları
- [ ] `frontend/components/Nav.tsx` — Admin linki
- [ ] `docs/ROADMAP.md` — v2.0 bölümü
- [ ] TypeScript build ✓
- [ ] Commit + merge

## Hızlı Başlangıç
```bash
# Backend
source .venv/bin/activate
uvicorn src.api.main:app --reload --port 8000

# Frontend
cd frontend && npm run dev
```

## ⚠️ Yeni Bilgisayara Taşırken
`BASE = Path(...)` satırını tüm `src/` dosyalarında güncelle!
Detay: `HANDOFF.md` → "Kurulum" bölümü
