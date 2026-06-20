# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`

## Son Tamamlanan: v2.1.2 ✅ — v2.1 KAPANDI 🎉
v2.0 (auth+webhook+admin) → v2.0.1 (triggers) → v2.1.0 (moderation) → v2.1.1 (contributors) → **v2.1.2 (hall of fame)**
- **v2.0.1:** webhook tetikleyicileri — `monitor → new_prompt/updated_prompt`, `scan → high_threat`
- **v2.1.0:** `POST /submit/{id}/approve|reject` + admin **Submission Queue**; onayda diske yaz + `new_prompt`
- **v2.1.1:** `contributors.py` (community.db + git aggregation), `/community/contributors`, `CONTRIBUTORS.md`
- **v2.1.2:** Hall of Fame `most_commented` / `most_discussed` / `recently_changed` kategorileri + dead-code temizliği
- Version → **2.1.2** (API + pyproject)
- **Mimari:** hardcoded path yok → `src/paths.py` (`PROJECT_ROOT`)

### Doğrulama
- 84 test geçti (auth 9, webhooks 8, triggers 6, review 5, contributors 5, hall 5, mevcut 46)
- Canlı entegrasyon + TestClient + build_hall_of_fame smoke geçti; `next build` temiz

## Sırada 📋
- **Productionizasyon:** `Depends(auth_optional)` tüm endpoint'lere yay, Docker imajını 2.1'e güncelle, CI'da pytest+build gate
- **v2.2:** gerçek transformer embedding (`sentence-transformers`) + caching
- Opsiyonel cilalama: Hall of Fame kategori filtresi (dropdown), aylık Featured Prompt (voting)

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
