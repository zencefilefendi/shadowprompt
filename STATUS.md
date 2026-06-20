# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v2.1.1 ✅ — Contributor System
v2.0 (auth+webhook+admin) → v2.0.1 (triggers) → v2.1.0 (moderation) → **v2.1.1 (contributors)**
- `src/auth/` + `/auth/*`, `src/webhooks/` + `/webhooks/*`, `frontend/app/admin/`
- **v2.0.1:** webhook tetikleyicileri — `monitor → new_prompt/updated_prompt`, `scan → high_threat`
- **v2.1.0:** `POST /submit/{id}/approve|reject` + admin **Submission Queue**; onayda diske yaz + `new_prompt`
- **v2.1.1:** `src/community/contributors.py` (community.db + git aggregation), `GET /community/contributors`,
  `CONTRIBUTORS.md` (`scripts/contributors.py`), `/community` leaderboard tablosu
- Version → **2.1.1** (API + pyproject)
- **Mimari:** hardcoded path yok → `src/paths.py` (`PROJECT_ROOT`)

### Doğrulama
- 79 test geçti (auth 9, webhooks 8, triggers 6, review 5, contributors 5, mevcut 46)
- Canlı entegrasyon + TestClient route testleri geçti; `next build` temiz

## Sırada: v2.1 (kalan) 📋
- **Gelişmiş Hall of Fame** — most_commented / most_discussed / recently_changed kategorileri
- `Depends(auth_optional)` yaygınlaştır (şu an yalnız `/auth/usage` korumalı)
- Sonra v2.2: gerçek transformer embedding + caching

## Hızlı Başlangıç
```bash
# Backend (artık path düzenlemesi GEREKMİYOR)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api.main:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev
```

## ✅ Yeni Bilgisayara Taşıma
Artık `BASE` path düzenlemesi yok — `src/paths.py` projeyi otomatik bulur.
Gerekirse `SHADOWPROMPT_ROOT` env değişkeniyle override edilebilir.
