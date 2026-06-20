# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v2.2.0 ✅ — Productionizasyon KAPANDI 🎉
v2.0 (auth+webhook+admin) → v2.0.1 (triggers) → v2.1.0 (moderation) → v2.1.1 (contributors) → v2.1.2 (hall of fame) → **v2.2.0 (productionizasyon)**
- **v2.2.0:** `/export` rate-limit (`auth_optional` dependency), Dockerfile yeniden yazım (`python:3.13-slim`, stdlib healthcheck), docker-compose düzeltme (`SHADOWPROMPT_ROOT`, `sp_data` volume), CI yeniden yazım (backend pytest + httpx, frontend npm ci + next build), `tests/test_export_ratelimit.py` (5 test)
- Version → **2.2.0** (API + pyproject)
- **Mimari:** hardcoded path yok → `src/paths.py` (`PROJECT_ROOT`); bulk-egress rate-limit aktif

### Doğrulama
- 89 test geçti (export rate-limit 5, auth 9, webhooks 8, triggers 6, review 5, contributors 5, hall 5, mevcut 46)
- `next build` temiz
- Docker: Colima gerekliyse `colima start && docker compose build` ile doğrula

## Sırada 📋
- **v2.3:** Gerçek transformer embedding (`sentence-transformers`) + caching
- Opsiyonel cilalama: Hall of Fame kategori filtresi (dropdown), aylık Featured Prompt (voting)

## Hızlı Başlangıç
```bash
# Backend (artık path düzenlemesi GEREKMİYOR)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api.main:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev

# Docker (Colima gerekli)
colima start
docker compose up -d
```

## ✅ Yeni Bilgisayara Taşıma
Artık `BASE` path düzenlemesi yok — `src/paths.py` projeyi otomatik bulur.
Gerekirse `SHADOWPROMPT_ROOT` env değişkeniyle override edilebilir.
