# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v2.0.1 ✅
API Key Auth + Rate Limiting + Webhook + Admin Panel
- `src/auth/` (keys, middleware) + `src/api/routes/auth.py` → `/auth/*`
- `src/webhooks/` (store, dispatcher) + `src/api/routes/webhooks.py` → `/webhooks/*`
- `frontend/app/admin/` — key yönetimi + webhook kaydı + delivery log
- **v2.0.1:** webhook event tetikleyicileri canlı — `monitor → new_prompt/updated_prompt`,
  `scan → high_threat` (`emit_webhooks` + `routes/scan.py`)
- Version → **2.0.1** (API + pyproject)
- **Mimari düzeltme:** hardcoded path kaldırıldı → `src/paths.py` (`PROJECT_ROOT`)

### Doğrulama
- 69 test geçti (auth 9, webhooks 8, triggers 6, mevcut 46)
- Canlı endpoint entegrasyon testi geçti (auth + webhooks uçtan uca, 3x retry kanıtlandı)
- `next build` temiz (TypeScript + ESLint)

## Sırada: v2.1 📋
Contributor sistemi + Gelişmiş Hall of Fame
**Ayrıca devralınan kalan işler:**
- `submit/queue.py`'ye `approve()` ekle → onayda `new_prompt` ateşle (queue'da onay akışı yok)
- Korumalı endpoint'lere `Depends(auth_optional)` uygulamayı yaygınlaştır.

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
