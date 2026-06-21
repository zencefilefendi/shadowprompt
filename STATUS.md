# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`, güvenlik için → `SECURITY.md`

## Son Tamamlanan: v2.3.0 ✅ — Güvenlik Sertleştirme (NSA katmanı) 🛡️
v2.1.2 → v2.2.0 (productionizasyon) → **v2.3.0 (güvenlik)**
- **Kapatılan açıklar:** Yönetim uçları (key listele/iptal, webhook yönet) tamamen açıktı → enumerate + DoS + SSRF. Hepsi kapatıldı.
- **Admin gate** (`admin_required`): `is_admin` anahtar (RBAC) **veya** `SHADOWPROMPT_ADMIN_TOKEN` (constant-time). `scripts/create_admin.py` ile bootstrap.
- **SSRF guard** (`src/webhooks/ssrf.py`): DNS çözümleme + loopback/private/link-local/metadata reddi; prod'da https zorunlu. Kayıt **ve** delivery'de.
- **Audit log** (`src/auth/audit.py`): admin mutasyonları `auth.db`'ye yazılır; `GET /auth/audit`.
- **Security headers + CORS** middleware (`main.py`): CSP/nosniff/frame-deny/HSTS + origin allow-list.
- **Frontend:** Admin panelinde admin-key kapısı (localStorage), admin-aware `api.ts` helper'ları.
- Version → **2.3.0** (API + pyproject)

### Doğrulama
- 106 test geçti (admin_auth 10, ssrf 7, export rate-limit 5, auth 9, webhooks 8, triggers 6, review 5, contributors 5, hall 5, mevcut 46)
- `next build` temiz · `scripts/create_admin.py` smoke geçti

## Sırada 📋
- **v2.3.1:** `/submit/{id}/approve|reject` → `admin_required` (hâlâ açık)
- **v2.4:** Gözlemlenebilirlik — yapısal JSON log, `/ready`, metrics, global exception handler
- **v2.5:** Gerçek transformer embedding (`sentence-transformers`) + caching
- Opsiyonel: Hall of Fame kategori dropdown, aylık Featured Prompt

## Hızlı Başlangıç
```bash
# Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api.main:app --reload --port 8000

# İlk admin anahtarını üret
python3 scripts/create_admin.py "ops-laptop"

# Frontend
cd frontend && npm install && npm run dev

# Docker (Colima gerekli)
colima start && docker compose up -d
```

## 🔐 Güvenlik (v2.3+)
- Yönetim uçları admin gate arkasında — `SECURITY.md`'deki hardening checklist'i izle.
- Prod: `SHADOWPROMPT_ENV=production`, güçlü `SHADOWPROMPT_ADMIN_TOKEN`, `SHADOWPROMPT_CORS_ORIGINS` ayarla.

## ✅ Yeni Bilgisayara Taşıma
`src/paths.py` projeyi otomatik bulur — `BASE` düzenlemesi yok. Gerekirse `SHADOWPROMPT_ROOT` ile override.
