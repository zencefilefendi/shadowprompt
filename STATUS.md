# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v2.0 ✅
API Key Auth + Rate Limiting + Webhook + Admin Panel
- `src/auth/` (keys, middleware) + `src/api/routes/auth.py` → `/auth/*`
- `src/webhooks/` (store, dispatcher) + `src/api/routes/webhooks.py` → `/webhooks/*`
- `frontend/app/admin/` — key yönetimi + webhook kaydı + delivery log
- Version → **2.0.0** (API + pyproject)
- **Mimari düzeltme:** hardcoded path kaldırıldı → `src/paths.py` (`PROJECT_ROOT`)

### Doğrulama
- 63 test geçti (auth: 9, webhooks: 8, mevcut: 46)
- Canlı endpoint entegrasyon testi geçti (auth + webhooks uçtan uca)
- `next build` temiz (TypeScript + ESLint)

## Sırada: v2.1 📋
Contributor sistemi + Gelişmiş Hall of Fame
**Ayrıca devralınan v2.0 artığı:**
- `dispatch_event()` tetikleyicilerini pipeline'lara bağla (submit-approve → `new_prompt`,
  monitor-change → `updated_prompt`, scan-high → `high_threat`). Mekanizma hazır + test edildi.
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
