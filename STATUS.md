# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`, güvenlik için → `SECURITY.md`

## Son Tamamlanan: v3.2.0 ✅ — Ölçeklenme (Shared Rate-Limit) 📈
Productionizasyon planı (A→D) kapandı; v3.x ileri geliştirme fazı.
v3.0.0 (ürünleştirme) → v3.1.0 (arama kalitesi) → **v3.2.0 (ölçeklenme)**
- **Pluggable rate-limit store** (`src/auth/ratelimit.py`): Redis sorted-set sliding window **veya** in-memory; `SHADOWPROMPT_REDIS_URL` yoksa/erişilemezse graceful fallback, transient hata fail-open
- **Çok-worker doğruluğu:** anonim limit artık worker'lar arası paylaşımlı (önce process-içi → 10/dk, N worker'da 10×N idi). Keyed limit zaten SQLite (shared).
- v3.1.0: pluggable embedder + index cache + "benzer promptlar"; **~250x load fix** (node_modules walk), embedder degenerate-corpus sertleştirme
- Version → **3.2.0** · **148 test geçti** · `next build` temiz
- **README baştan yazıldı:** badge'ler, özellik tablosu, tam endpoint listesi, mimari diyagram, deployment/security linkleri
- **`DEPLOYMENT.md` (yeni):** topology, compose prod, admin bootstrap, reverse-proxy+TLS, persistence/backup, observability, hardening checklist, çok-worker uyarısı
- **`docs/ARCHITECTURE.md`:** güncel katmanlar (auth/webhooks/observability router tablosu + tasarım kararları)
- **`docs/CONTRIBUTING.md`:** submit akışı + feature-branch workflow + SECURITY referansı
- Version → **2.5.0**
- **Yeni modül `src/observability/`:** `logging.py` (JSON formatter + `configure_logging`), `metrics.py` (thread-safe sayaçlar + latency histogram, JSON+Prometheus), `middleware.py` (`RequestContextMiddleware`: request-ID + access log + metrics)
- **`main.py`:** global exception handler (tutarlı JSON zarfı + request_id), `/health` (liveness) ↔ `/ready` (readiness, 503 until warm), `/metrics` (`?format=prometheus`)
- Docker/compose healthcheck → `/ready` (start_period 90s)
- Version → **2.4.0**

### Doğrulama
- 119 test geçti (observability 10, admin_auth 13, ssrf 7, export rate-limit 5, auth 9, webhooks 8, triggers 6, review 5, contributors 5, hall 5, mevcut 46)
- `next build` temiz

## Sırada 📋 (opsiyonel cilalama — çekirdek ürün hazır)
- **Canlı deploy** (kullanıcı tarafı): hesap+sunucu+domain → `DEPLOYMENT.md` adımları hazır
- Sertleştirme: `/auth/register` abuse koruması (captcha/IP limit), key expiry/rotation, ETag caching
- Wow: prompt sürüm timeline UI'ı (versions.db), "prompt arkeolojisi" (sağlayıcı kalıp tespiti)
- Metrics çok-worker agregasyonu (şu an process-içi; Prometheus'ta topla)
- Opsiyonel: Hall of Fame kategori dropdown, aylık Featured Prompt

## Operasyon Uçları (v2.4)
```
GET /health    → liveness (her zaman 200)
GET /ready     → readiness (index warm değilse 503)
GET /metrics   → JSON; ?format=prometheus → text exposition
```
Her yanıtta `X-Request-ID` header'ı; yapısal JSON loglar stderr'e.

## Hızlı Başlangıç
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 scripts/create_admin.py "ops-laptop"   # ilk admin anahtarı
uvicorn src.api.main:app --reload --port 8000
cd frontend && npm install && npm run dev

# Docker
colima start && docker compose up -d
```

## 🔐 Güvenlik (v2.3+)
Yönetim uçları admin gate arkasında. Prod: `SHADOWPROMPT_ENV=production`, güçlü `SHADOWPROMPT_ADMIN_TOKEN`, `SHADOWPROMPT_CORS_ORIGINS`. Detay → `SECURITY.md`.

## ✅ Yeni Bilgisayara Taşıma
`src/paths.py` projeyi otomatik bulur — `BASE` düzenlemesi yok. Gerekirse `SHADOWPROMPT_ROOT`.
