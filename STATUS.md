# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v2.1.0 ✅ — Submission Moderation
v2.0 (auth + webhook + admin) → v2.0.1 (webhook triggers) → **v2.1.0 (moderation)**
- `src/auth/` + `/auth/*`, `src/webhooks/` + `/webhooks/*`, `frontend/app/admin/`
- **v2.0.1:** webhook event tetikleyicileri — `monitor → new_prompt/updated_prompt`, `scan → high_threat`
- **v2.1.0:** `POST /submit/{id}/approve|reject` + admin **Submission Queue** bölümü;
  onayda `writer.approve_submission` diske yazar + `new_prompt` webhook (3. kaynak)
- Version → **2.1.0** (API + pyproject)
- **Mimari:** hardcoded path yok → `src/paths.py` (`PROJECT_ROOT`)

### Doğrulama
- 74 test geçti (auth 9, webhooks 8, triggers 6, review 5, mevcut 46)
- Canlı entegrasyon + TestClient route testleri geçti; `next build` temiz

## Sırada: v2.1 (kalan) 📋
- **Contributor sistemi** — `src/community/contributors.py`, leaderboard, `CONTRIBUTORS.md`
- **Gelişmiş Hall of Fame** — most_commented / most_discussed / recently_changed
- `Depends(auth_optional)` yaygınlaştır (şu an yalnız `/auth/usage` korumalı)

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
