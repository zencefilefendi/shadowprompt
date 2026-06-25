# SHADOWPROMPT — Proje Devir Teslim Belgesi

> Bu belge projeyi yeni bir bilgisayara taşırken veya yeni bir geliştirme oturumu başlatırken
> referans alınacak tek kaynaktır. Tüm durum buradadır.

---

## Proje Nedir?

**SHADOWPROMPT** — Büyük AI modellerinin gizli sistem promptlarını toplayan, analiz eden,
karşılaştıran ve toplulukla paylaşan açık kaynak bir şeffaflık platformu.

**Tech Stack:**
- Backend: Python 3.13 + FastAPI + SQLite (birden fazla .db)
- Frontend: Next.js 16.2.9 (App Router) + TypeScript, sıfır harici UI bağımlılığı
- Arama: LSA Embedder (TF-IDF + SVD via scipy) + ChunkSearchEngine
- Veritabanları: `versions.db`, `community.db`, `monitor.db` (root dizinde, git-ignore edilmiş)

---

## Kurulum (Yeni Bilgisayar)

### 1. Python ortamı
```bash
cd CL4R1T4S-main
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Backend başlat
```bash
uvicorn src.api.main:app --reload --port 8000
```

İlk çalışmada embedder fit edilir (~5-10 sn). Sonraki çalışmalarda warm-up hızlanır.

### 3. Frontend başlat
```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
```

### 4. Ortam değişkenleri
```bash
# frontend/.env.local — yoksa oluştur
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 5. Path yönetimi (v2.0+ — artık OTOMATİK)
Eski sürümlerde her modül `BASE = Path("/Users/.../CL4R1T4S-main")` ile makineye özel
mutlak bir path hardcode ediyordu — repo klonlandığı an kırılıyordu. **v2.0'da kaldırıldı.**
Artık tek kaynak `src/paths.py`:
```python
from src.paths import PROJECT_ROOT as BASE   # tüm modüller bunu kullanır
```
`PROJECT_ROOT`, `paths.py`'nin kendi konumundan türetilir → **hiçbir path düzenlemesi
gerekmez.** Farklı bir kök gerekiyorsa (Docker/CI) `SHADOWPROMPT_ROOT` ile override:
```bash
SHADOWPROMPT_ROOT=/srv/shadowprompt uvicorn src.api.main:app --port 8000
```

---

## Versiyon Geçmişi

| Versiyon | Branch (merge edildi) | Özellik |
|----------|----------------------|---------|
| v1.0 | main | Temel altyapı, diff, TF-IDF arama, injection scanner, FastAPI |
| v1.1 | feature/v1.1-search | LSA embedder, chunk-level indexing, fuzzy search, gelişmiş filtreler |
| v1.2 | feature/v1.2-frontend | Next.js UI — tüm sayfalar, dark theme, Docker Compose |
| v1.3 | feature/v1.3-monitor | Scraper altyapısı, GitHub Actions, Discord/Slack notifikasyon, RSS feed |
| v1.4 | feature/v1.4-analysis | 8-kategori analiz, provider karşılaştırma, trend analizi, radar chart |
| v1.5 | feature/v1.5-mcp | MCP server (stdio JSON-RPC), Python SDK, pyproject.toml |
| v1.6 | feature/v1.6-community | Satır yorumları, extraction proof, verification badge, Hall of Fame |
| v1.7 | feature/v1.7-search | Gelişmiş arama sidebar, provider dashboard, ana sayfa iyileştirme |
| v1.8 | feature/v1.8-submit | Prompt submission pipeline (validate → queue → approve/reject) |
| v1.9 | feature/v1.9-export | Export: json/jsonl/csv/csv_full/markdown, CLI, frontend download UI |
| v2.0 | feature/v2.0-auth | API key auth (tiered rate limit), webhook sistemi (HMAC + 3x retry), admin paneli, path-fix |
| v2.0.1 | feature/v2.0.1-webhook-events | Webhook event tetikleyicileri: monitor→new/updated_prompt, scan→high_threat |
| v2.1.0 | feature/v2.1.0-submission-moderation | Submission approve/reject API + admin moderation UI + onayda new_prompt dispatch |
| v2.1.1 | feature/v2.1.1-contributors | Contributor leaderboard (community.db + git aggregation), /community/contributors, CONTRIBUTORS.md, frontend tablo |
| v2.1.2 | feature/v2.1.2-hall-of-fame | Gelişmiş Hall of Fame: most_commented/most_discussed/recently_changed kategorileri + dead-code temizliği |
| v2.2.0 | feature/v2.2.0-productionization | Productionizasyon: /export rate-limit (auth_optional), Dockerfile yeniden yazım, docker-compose düzeltme, CI gate, 89 test |
| v2.3.0 | feature/v2.3.0-security-hardening | Güvenlik sertleştirme: admin gate (RBAC + break-glass token), SSRF guard, audit log, security headers, CORS, 106 test |
| v2.3.1 | feature/v2.3.1-submission-gate | Submission moderation gate: /submit/queue + approve/reject admin-only + audit, 109 test |
| v2.4.0 | feature/v2.4.0-observability | Gözlemlenebilirlik: yapısal JSON log, request-ID middleware, /ready, /metrics (json+prometheus), global exception handler, 119 test |
| v2.5.0 | feature/v2.5.0-documentation | Dokümantasyon (Faz C): README baştan yazım, DEPLOYMENT.md, ARCHITECTURE.md güncel katmanlar, CONTRIBUTING güncellemeleri |
| v3.0.0 | feature/v3.0.0-productization | Ürünleştirme (Faz D): landing hero (değer önermesi + CTA + value props), self-serve /developers sayfası (key al + kademe + quickstart + usage), Nav ⚡ API linki |
| v3.1.0 | feature/v3.1.0-search-quality | Arama kalitesi: pluggable embedder (transformer/LSA), disk index cache, "benzer promptlar" + UI, ~250x load hızlanması (node_modules walk fix), embedder degenerate-corpus sertleştirme, 140 test |
| v3.2.0 | feature/v3.2.0-shared-ratelimit | Ölçeklenme: pluggable rate-limit store (Redis sorted-set sliding window / in-memory fallback), çok-worker anonim limit doğruluğu, fail-open, 148 test |
| v3.3.0 | feature/v3.3.0-auth-lifecycle | Auth yaşam döngüsü: /auth/register IP-abuse limiti (5/saat), key TTL (expires_at + migration), key rotation (POST /auth/keys/{id}/rotate), admin UI rotate+TTL, 158 test |
| v3.4.0 | feature/v3.4.0-http-caching | HTTP caching: ETagMiddleware (content-ETag + If-None-Match → 304 + Cache-Control) read-heavy uçlarda; /export bypass, 164 test |
| v3.5.0 | feature/v3.5.0-prompt-archaeology | Prompt arkeolojisi: sağlayıcılar arası ortak cümle tespiti (`src/analysis/archaeology.py`), GET /analysis/archaeology, /archaeology frontend sayfası, 172 test |
| v3.6.0 | feature/v3.6.0-deploy-configs | Deploy configs: fly.toml (API, /ready healthcheck, volume), render.yaml (api+frontend+disk blueprint), .env.example, DEPLOYMENT one-click bölümü, .env gitignore |
| v3.7.0 | feature/v3.7.0-legal-compliance | Hukuki & compliance: takedown sistemi (`src/legal/takedowns.py` + /legal API, IP-limitli public form + admin resolve + audit), LEGAL.md, /legal frontend sayfası + footer disclaimer, 181 test |
| v3.8.0 | feature/v3.8.0-analytics | Privacy-friendly analytics: cookieless tracker (`src/analytics/`, günlük-rotasyonlu salted-IP hash, IP saklamaz), AnalyticsMiddleware (pageview+search query), GET /analytics/summary (admin), admin dashboard, 190 test |
| v3.9.0 | feature/v3.9.0-seo-launch | SEO + launch kit: zengin metadata (OG/twitter/keywords/template), app/sitemap.ts + robots.ts, LAUNCH.md (HN/Reddit/X copy + demo + strateji), NEXT_PUBLIC_SITE_URL |
| v4.0.0 | feature/v4.0.0-billing | Billing iskeleti: pluggable provider (Stub/Stripe, env), plans, billing.db session lifecycle, checkout→fulfill→keys.set_tier (idempotent), /billing API, /developers upgrade kartı, 199 test |
| v4.1.0 | feature/v4.1.0-monitor-sources | Config-driven scraper: `src/monitor/sources.py` (ConfigSource + GenericConfigScraper raw/json/regex, JSON ile kod yazmadan kaynak ekleme), runner config kaynaklarını çalıştırır, monitor_sources.example.json, 208 test |
| v4.2.0 | feature/v4.2.0-commercial-legal | Ticari hukuk + fiyatlandırma: TERMS.md + PRIVACY.md, /terms /privacy /pricing sayfaları (dönüşüm kartları + FAQ + CTA), footer + nav linkleri, LegalDoc bileşeni |
| v4.3.0 | feature/v4.3.0-account-subscription | Hesap & abonelik: iptal/düşürme (service.cancel→free), POST /billing/cancel, Stripe subscription.deleted webhook lifecycle, /account sayfası (plan+kullanım+iptal), 213 test |
| v4.4.0 | feature/v4.4.0-email | Transactional email: pluggable mailer (`src/email/` Stub/Console/SMTP, env), welcome + receipt templates, billing fulfill makbuz gönderir (opsiyonel email), /developers makbuz alanı, 223 test — **SATIŞA HAZIR** |
| v4.5.0 | feature/v4.5.0-docs | Kapsamlı dokümantasyon: README baştan (amaç, topology diyagramı, sistem mimarisi, teknoloji yığını, proje yapısı, tam endpoint referansı, doküman haritası), docs/ROADMAP güncel durum |
| v4.6.0 | feature/v4.6.0-diagram-postman | Görsel + API araçları: `docs/assets/architecture.svg` (dark/violet katmanlı mimari şema), `postman_collection.json` (10 klasör, 38 istek, değişkenli), README'ye gömüldü |
| v4.7.0 | feature/v4.7.0-sales-artifacts | Satış/pazarlama araçları: `openapi.json` (60 path, `scripts/export_openapi.py` ile üretilir), `DEMO.md` (shot-by-shot demo senaryosu), `PITCH.md` (10-slide pitch deck taslağı) |

| v4.8.0 | feature/v4.8.0-go-live | Yayına alma runbook'u: GO-LIVE.md (domain→deploy Fly/Render/Vercel→domain bağlama→Stripe→SMTP→admin→launch), checklist + hukuki not |
| (yerel) | fix branch'leri | Canlı çalıştırmada 3 prod bug: ProviderCard "use client" (SSR 500), toLocaleString en-US (hydration), SQLite check_same_thread=False (/monitor 500) |
| v5.0.0 | feature/v5.0.0-llm-intelligence | LLM Zekâ Katmanı: `src/intelligence/` (pluggable Claude/heuristic provider, models, cache store, service), GET /intelligence/{p}/{f} + /rules + /stats, prompt sayfası 🧠 bölümü, 235 test |
| v5.1.0 | feature/v5.1.0-e2e-tests | Playwright E2E: `frontend/e2e/smoke.spec.ts` (21 test — SSR 500 + hydration + /monitor 500 sınıfını yakalar), playwright.config (API+frontend webServer), CI'a `e2e` job |
| v5.2.0 | feature/v5.2.0-behavioral-policy | Davranışsal diff (`src/intelligence/behavioral_diff.py`, POST /intelligence/diff — eklenen/kaldırılan kural + kategori delta) + politika matrisi (GET /analysis/policy-matrix, comparator yeniden kullanımı), /matrix heatmap sayfası + /diff davranışsal bölüm, 242 test + 22 E2E |
| v5.3.0 | feature/v5.3.0-nl-qa | NL soru-cevap (RAG): `src/intelligence/qa.py` (search retrieval + provider.ask), `GET /intelligence/ask?q=`, /ask frontend sayfası (örnek sorular + kaynaklar), LLM'le sentez / key'siz retrieval-grounded, 247 test + 23 E2E |
| v6.0.0 | feature/v6.0.0-b2b-audit | B2B pivot: `scripts/prompt_audit.py` (kendi promptlarını tara → injection+kategori+intelligence, md/json rapor, CI exit-code), GitHub Action (`action.yml`+`Dockerfile.action`+`entrypoint.sh`, saf-python hafif image), `B2B.md`, 255 test |
| v6.1.0 | feature/v6.1.0-sdk | Resmî SDK'lar: `sdk/python/shadowprompt` (zero-dep urllib client, enjekte-edilebilir transport) + `sdk/typescript` (tipli fetch client). 13 metod, README+pyproject/package.json, test_sdk (TestClient transport ile uçtan uca), 264 test |
| v6.2.0 | feature/v6.2.0-vector-index | Pluggable ANN index: `src/search/vector_index.py` (`BruteForceIndex` exact-default numpy + opsiyonel `HnswIndex`, `SHADOWPROMPT_ANN=hnsw` ile, yoksa graceful fallback). `chunk_search_engine` lazy `_ensure_index` ile bağlandı (cache-restore yolunu da kapsar), davranış değişmedi. pyproject `ann` extra, 270 test |
| v6.3.0 | feature/v6.3.0-observability | Pluggable observability: `src/observability/tracing.py` — Sentry hata takibi (`SENTRY_DSN`) + OpenTelemetry tracing (`SHADOWPROMPT_OTEL=1`), ikisi de opsiyonel/graceful (dep yoksa no-op, startup çökmez). `main.py` startup'ta `init_observability(app)`, global handler'da `capture_exception`. pyproject `sentry`/`otel` extra, `.env.example`, 275 test |
| v6.4.0 | feature/v6.4.0-transparency-report | Otomatik AI Transparency Report: `src/reports/transparency.py` (`build_report`+`to_markdown`, comparator + archaeology kompozisyonu, enjekte-edilebilir) → `GET /reports/transparency`(.md), `scripts/generate_report.py` (REPORT.md üretir), `frontend/app/report` sayfası + Nav 📊 + e2e, haftalık `report.yml` workflow. 280 test, openapi 68 path |
| v6.5.0 | feature/v6.5.0-frontend-unit-tests | Frontend birim testleri (vitest): `frontend/test/api.test.ts` (7) — `lib/api.ts` istek sözleşmesini kilitler (search query inşası, scan `{content}`→`{text}` eşlemesi, ask URL-encode, transparency URL, admin X-SHADOWPROMPT-KEY header, non-ok throw). `vitest.config.ts` (node env, global fetch mock), `test:unit` script, CI frontend job'una vitest adımı. Kalite açığını kapatır (B7) |
| v6.6.0 | feature/v6.6.0-ci-hardening | CI sertleştirme (B8): `.github/dependabot.yml` (pip + npm + actions, haftalık gruplu). Frontend CI job'una **lint + typecheck** gate'leri (build+vitest'e ek). 4 mekanik `no-unescaped-entities` hatası düzeltildi; opinionated React Compiler kuralları (`react-hooks/set-state-in-effect`/`purity`/`immutability`) bilinçli "warn"a indirildi (E2E ile kanıtlı çalışan kod, riskli refactor yerine); dead `del()` + kullanılmayan catch param temizlendi. tsc 0, lint 0 hata |
| v6.7.0 | feature/v6.7.0-bank-transfer | **Havale/EFT ödeme** (hesapsız, hemen aktif) + **sanal POS (iyzico) seam**: `src/billing/bank_transfer.py` (banka detayları env'den) + `bank_store.py` (`bank_orders` tablosu, idempotent confirm/reject) + `service.create/confirm/reject_bank_order` (confirm → `keys.set_tier` + makbuz). `POST /billing/bank-transfer` + status + **admin** list/confirm/reject. `provider.py`: env-seçimli `get_provider` (auto/stripe/iyzico/stub) + `IyzicoProvider` (lazy iyzipay, kredi yoksa graceful stub fallback). `plans.py` `price_try`. Frontend: pricing `BankTransferPanel` + admin `BankOrdersSection` + api.ts. 291 test, openapi 72 path |
| v6.8.0 | feature/v6.8.0-payment-complete | **Ödeme altyapısı tamamlandı**: iyzico callback (`POST/GET /billing/iyzico/callback` → `provider.retrieve` doğrula → idempotent fulfil; Stub `retrieve` dev'de success) → online kart uçtan uca. Para-birimi-bilinçli makbuz (`payment_receipt(...,currency)` — USD `$`, TRY `999 TRY`). `POST /billing/my-orders` (key sahibi kendi siparişleri) + account sayfası "Havale siparişlerim". `PAYMENTS.md` (havale+iyzico+stripe kurulum rehberi). 296 test, openapi 74 path |
| v6.9.0 | feature/v6.9.0-turnkey-deploy | **Turn-key kartsız deploy paketi**: `deploy/huggingface/` (HF Docker Space `Dockerfile` — non-root uid 1000, /app writable, port 7860; Space `README.md` frontmatter; `SETUP.md` adım-adım kartsız kılavuz) + `frontend/vercel.json`. `GO-LIVE.md`'ye "Yol 0 — HF Spaces + Vercel (kartsız)" bölümü. Kod değişmedi (296 test) |
| v6.10.0 | feature/v6.10.0-prod-durability | **KRİTİK durabilite fix + go-live preflight**: `auth.db` + `webhooks.db` kök dizindeydi ama volume `/app/data` mount ediyordu → her deploy'da **müşteri API anahtarları sıfırlanıyordu**. Tüm runtime DB'ler artık `paths.DATA_DIR` (`SHADOWPROMPT_DATA_DIR`, vars. `/app/data`) altında; legacy root DB'leri import'ta otomatik taşınır (WAL/SHM dahil). `scripts/preflight.py` (go/no-go: yazılabilirlik, DB konumu, admin token, CORS, index — blocker'da non-zero). **Üretim modunda gerçek sunucuda uçtan uca smoke kanıtlandı** (register→havale→admin onay→tier yükseltme→idempotent→DB kalıcılığı). 300 test |
| v6.11.0 | feature/v6.11.0-docs-sync | **Doküman senkronu**: README ön kapısı v6.7-v6.10 ile güncellendi — "Ne Yapar" tablosuna 💳 Ödeme (havale/iyzico/Stripe)+📊 Şeffaflık Raporu+📦 SDK satırları; Deployment bölümüne kartsız HF Spaces+Vercel yolu + preflight + DATA_DIR kalıcılık notu; env tablosuna DATA_DIR/BANK/BILLING_PROVIDER/IYZICO/ANN/Sentry; proje-yapısı ağacı (intelligence/reports/sdk/deploy, 300 test); doküman haritasına PAYMENTS.md + HF SETUP. Tüm linkler doğrulandı (kırık link yok). Kod değişmedi |
| v6.12.0 | feature/v6.12.0-roadmap-refresh | **Yol haritası tazeleme**: `docs/ROADMAP.md` v4.5'te donmuştu ve v3.0'ı "planlandı" gösteriyordu. Güncel Durum → v6.12 + tam tema tablosu (v2.0→v6.12); dürüst "Kalan/Opsiyonel" bölümü (canlı deploy, ödeme env, SDK yayını, Postgres+pgvector, widget); yanıltıcı "📋 Planlandı" etiketleri "📚 tarihsel" olarak işaretlendi (kanonik changelog = HANDOFF). Kod değişmedi, 300 test |

Tüm branch'ler main'e merge edildi. Git history temiz.

---

## Mevcut API Endpoint Listesi (v2.0)

```
GET  /health             (liveness)
GET  /ready              (readiness — 503 until index warm)
GET  /metrics            (?format=prometheus)
GET  /prompts/stats
GET  /prompts/
GET  /prompts/{provider}/{filename}
GET  /search/
GET  /diff/
POST /diff/
POST /scan/
GET  /monitor/status
GET  /monitor/history
GET  /feed.xml
GET  /analysis/categories/{provider}/{file}
GET  /analysis/compare
GET  /analysis/profiles
GET  /analysis/trends/{provider}
GET  /community/stats
GET  /community/hall-of-fame
GET  /community/contributors
GET  /community/comments/{file}
POST /community/comments
POST /community/comments/{id}/upvote
GET  /community/verify/{file}
POST /community/verify
GET  /community/proof/{file}
POST /submit/validate
POST /submit/
GET  /submit/{id}
GET  /submit/queue
GET  /submit/queue/stats
GET  /submit/queue       (ADMIN — moderator view)
POST /submit/{id}/approve (ADMIN)
POST /submit/{id}/reject  (ADMIN)
GET  /export/formats
GET  /export/stats
GET  /export/preview
GET  /export/
POST /auth/register
GET  /auth/keys           (ADMIN)
DELETE /auth/keys/{id}    (ADMIN)
POST /auth/keys/{id}/rotate (ADMIN — yeni secret bir kez döner)
GET  /auth/audit          (ADMIN)
GET  /auth/usage          (X-SHADOWPROMPT-KEY gerekli)
GET  /auth/tiers
POST /webhooks/           (ADMIN, SSRF-validated)
GET  /webhooks/           (ADMIN)
GET  /webhooks/events
DELETE /webhooks/{id}     (ADMIN)
GET  /webhooks/{id}/deliveries  (ADMIN)
POST /webhooks/{id}/test  (ADMIN, SSRF-validated)
```

Swagger UI: `http://localhost:8000/docs`

---

## Frontend Sayfaları

| Route | Dosya | Açıklama |
|-------|-------|----------|
| `/` | `app/page.tsx` | Dashboard — stat kartları, provider grid, recent prompts |
| `/search` | `app/search/` | Semantik/fuzzy arama, sidebar filtreler |
| `/providers` | `app/providers/page.tsx` | Tüm provider grid |
| `/providers/[provider]` | `app/providers/[provider]/page.tsx` | Provider detay, kategori barlar, sort |
| `/prompt/[provider]/[...file]` | `app/prompt/.../page.tsx` | Prompt içerik + yorumlar + verify |
| `/diff` | `app/diff/` | İki prompt karşılaştırma |
| `/scan` | `app/scan/` | Injection tarayıcı |
| `/monitor` | `app/monitor/` | Scraper durumu, değişiklik geçmişi |
| `/analysis` | `app/analysis/` | Radar chart, karşılaştırma, trendler |
| `/community` | `app/community/` | Hall of Fame, yorumlar, en çok doğrulananlar |
| `/submit` | `app/submit/` | 4-adım prompt gönderme akışı |
| `/export` | `app/export/` | Format seçimi, filtreler, download |
| `/admin` | `app/admin/` | API key yönetimi (create/list/revoke + usage) + webhook kaydı + delivery log |

---

## Tamamlanan: v2.0 ✅ — Auth + Webhooks + Admin

**Branch:** `feature/v2.0-auth` → main'e entegre edildi. Tüm checkbox'lar dolu.

#### Backend
- [x] `src/auth/{keys,middleware}.py` + `src/api/routes/auth.py` → `/auth/*`
- [x] `src/webhooks/{store,dispatcher}.py` + `src/api/routes/webhooks.py` → `/webhooks/*`
- [x] `src/api/main.py` — auth + webhooks router'ları, version → 2.0.0
- [x] `src/paths.py` — hardcoded path kaldırıldı (bkz. "Path yönetimi")

#### Frontend
- [x] `frontend/app/admin/{page,AdminClient}.tsx` — keys + webhooks + delivery log
- [x] `frontend/lib/api.ts` — auth + webhook metodları & tipleri (DELETE + key-header helper)
- [x] `frontend/components/Nav.tsx` — Admin linki

#### Test & Build
- [x] `tests/test_auth_keys.py` (9) + `tests/test_webhooks_store.py` (8) — monkeypatch ile izole DB
- [x] 63 test geçti · canlı endpoint entegrasyon testi geçti · `next build` temiz

---

## Tamamlanan: v2.1 ✅ — Moderation + Contributors + Hall of Fame

**Konu:** Contributor sistemi + Gelişmiş Hall of Fame (detay → `docs/ROADMAP.md`)

> **v2.0.1:** webhook event tetikleyicileri bağlandı — `monitor/runner.py` → `new_prompt`/
> `updated_prompt`, `routes/scan.py` → `high_threat` (`tests/test_webhook_triggers.py`).
>
> **v2.1.0:** Submission Moderation tamamlandı — `POST /submit/{id}/approve|reject` HTTP API,
> admin panelinde **Submission Queue** bölümü; onayda `writer.approve_submission` dosyayı
> diske yazar + `new_prompt` webhook ateşler (`new_prompt`'un 3. kaynağı). Onay/ret mantığı
> zaten `writer.py`'de vardı (CLI kullanıyordu) — sadece HTTP'ye + webhook'a açıldı.
>
> **v2.1.1:** Contributor System tamamlandı — `src/community/contributors.py` (community.db
> submission/verification/comment + git log aggregation, ağırlıklı skor), `GET /community/contributors`,
> `CONTRIBUTORS.md` üretici (`scripts/contributors.py`), `/community` sayfasında leaderboard tablosu.
>
> **v2.1.2:** Gelişmiş Hall of Fame — `most_commented` / `most_discussed` / `recently_changed`
> kategorileri `build_hall_of_fame`'e eklendi (`_most_discussed`, `_recently_changed` helper'ları,
> `CommentsDB.most_commented`); ölü `generate_contributors()` temizlendi. **v2.1 kapandı.**

---

## Tamamlanan: v2.2.0 ✅ — Productionizasyon

**Branch:** `feature/v2.2.0-productionization` → main'e entegre edildi.

#### Yapılanlar
- [x] `/export` router'ına `dependencies=[Depends(auth_optional)]` eklendi — anonim 10 rpm, free 60, research 600
- [x] `Dockerfile` yeniden yazıldı: `python:3.13-slim`, `pip install -r requirements.txt`, stdlib healthcheck (curl yok slim'de)
- [x] `frontend/Dockerfile`: multi-stage build, `npm ci`, standalone output
- [x] `.dockerignore` + `frontend/.dockerignore` oluşturuldu
- [x] `docker-compose.yml` yeniden yazıldı: `SHADOWPROMPT_ROOT=/app` (eski yanlış `SHADOWPROMPT_DATA_DIR` düzeltildi), `sp_data` named volume, `:2.2.0` tag
- [x] `.github/workflows/ci.yml` yeniden yazıldı: backend (pytest + httpx) + frontend (npm ci + next build) iki ayrı job
- [x] `tests/test_export_ratelimit.py` (5 test) — anonim sliding window, 429, Retry-After header
- [x] `pyproject.toml` + `src/api/main.py` version → **2.2.0**
- [x] 89 test geçti

#### Docker Notu
Colima daemon erişilemez durumdaysa `docker build` başarısız olabilir. Build'i doğrulamak için:
```bash
colima start
docker compose build
docker compose up -d
curl http://localhost:8000/health
```

---

## Tamamlanan: v2.3.0 ✅ — Güvenlik Sertleştirme (NSA katmanı)

**Branch:** `feature/v2.3.0-security-hardening` → main'e entegre edildi.

**Kapatılan açıklar:** Yönetim uçları (key listele/iptal, webhook yönet) tamamen
açıktı → enumerate + DoS + SSRF riski. Hepsi kapatıldı.

#### Backend
- [x] `src/auth/keys.py` — `is_admin` kolonu (ALTER TABLE migrasyonu), `create_key(is_admin)`, `set_admin()`, `has_admin_key()`
- [x] `src/auth/middleware.py` — `admin_required` dependency: `SHADOWPROMPT_ADMIN_TOKEN` (constant-time) **veya** `is_admin` anahtar; 401/403
- [x] `src/webhooks/ssrf.py` — `validate_webhook_url`: scheme + DNS çözümleme + loopback/private/link-local/metadata reddi; prod'da https zorunlu
- [x] `src/auth/audit.py` — `audit_log` tablosu; admin mutasyonları kaydedilir; `GET /auth/audit`
- [x] `routes/auth.py` + `routes/webhooks.py` — admin gate + SSRF + audit bağlandı
- [x] `src/api/main.py` — `SecurityHeadersMiddleware` (CSP/nosniff/frame-deny/HSTS) + CORS (`SHADOWPROMPT_CORS_ORIGINS`)

#### Tooling & Frontend
- [x] `scripts/create_admin.py` — ilk admin anahtarını üret veya mevcut anahtarı `--promote`
- [x] `frontend/lib/api.ts` — admin-aware helper'lar (`getWithKey`/`postWithKey`/`delWithKey`), `AuditEntry` tipi
- [x] `frontend/app/admin/AdminClient.tsx` — admin-key kapısı (localStorage), bölümlere `adminKey` prop'u

#### Test & Build
- [x] `tests/test_admin_auth.py` (10) + `tests/test_ssrf_guard.py` (7)
- [x] 106 test geçti · `next build` temiz
- [x] `SECURITY.md` — threat model + hardening checklist + env değişkenleri

> **v2.3.1:** Submission moderation gate — `/submit/{id}/approve|reject` ve `/submit/queue`
> (moderator view) artık `admin_required` arkasında; approve/reject audit'e yazılıyor.
> Frontend `SubmissionsSection` admin-key kullanıyor. 109 test geçti.

---

## Tamamlanan: v2.4.0 ✅ — Gözlemlenebilirlik (Faz B)

**Branch:** `feature/v2.4.0-observability` → main'e entegre edildi.

#### Yeni modül: `src/observability/`
- [x] `logging.py` — `JsonFormatter` + `configure_logging()` (level: `SHADOWPROMPT_LOG_LEVEL`); her log satırı tek JSON
- [x] `metrics.py` — thread-safe `Metrics` singleton: requests_total, errors_total (5xx), status sınıfları, top paths, latency histogram; JSON + Prometheus exposition
- [x] `middleware.py` — `RequestContextMiddleware`: request-ID (inbound `X-Request-ID`'yi onurlandırır), access log, metrics observe; id'yi `request.state`'e + response header'a koyar

#### `main.py`
- [x] `configure_logging()` import-time çağrısı
- [x] `RequestContextMiddleware` en dışta (son `add_middleware`)
- [x] Global `@app.exception_handler(Exception)` → tutarlı JSON zarfı (`request_id` taşır, traceback sadece sunucu logunda)
- [x] `/health` (liveness) ↔ `/ready` (readiness, index warm değilse 503) ayrımı
- [x] `/metrics` (`?format=prometheus` text exposition)
- [x] Dockerfile + compose healthcheck → `/ready` (start_period 90s)

#### Test
- [x] `tests/test_observability.py` (10) → 119 test geçti

> **v2.5.0 (Faz C — Dokümantasyon):** README baştan yazıldı (badge'ler, özellik
> tablosu, tam endpoint listesi, mimari diyagram, deployment/security linkleri);
> `DEPLOYMENT.md` eklendi (topology, compose prod, admin bootstrap, reverse-proxy
> + TLS, persistence, observability, hardening checklist, çok-worker uyarısı);
> `docs/ARCHITECTURE.md` güncel katmanlarla genişletildi (auth/webhooks/observability
> router tablosu + tasarım kararları); `docs/CONTRIBUTING.md` submit akışı +
> branch workflow + SECURITY referansı ile güncellendi.

---

## Tamamlanan: v3.0.0 ✅ — Ürünleştirme (Faz D)

**Branch:** `feature/v3.0.0-productization` → main'e entegre edildi.
**Plan tamamı kapandı: A=güvenlik ✅ B=gözlemlenebilirlik ✅ C=dokümantasyon ✅ D=ürünleştirme ✅**

#### Frontend
- [x] `app/page.tsx` — landing hero: rozet + değer önermesi + 3 CTA (Search / API / Docs) + 4 value-prop kartı + canlı istatistik şeridi
- [x] `app/developers/page.tsx` (yeni) — self-serve: kademe tablosu, ücretsiz key üretimi (kopyala-bir-kez), curl quickstart, anahtar kullanım sorgulama
- [x] `components/Nav.tsx` — `⚡ API` linki (`/developers`)
- [x] `next build` temiz, 119 backend testi geçti, version → 3.0.0

---

## Tamamlanan: v3.1.0 ✅ — Arama Kalitesi & Performans

**Branch:** `feature/v3.1.0-search-quality` → main'e entegre edildi.

#### Yeni modüller (`src/search/`)
- [x] `backends.py` — `make_embedder()`: `SHADOWPROMPT_EMBEDDER=transformer` ise sentence-transformers (`all-MiniLM-L6-v2`), yoksa LSA. Transformer eksikse **graceful fallback** (app çökmez). `TransformerBackend` model-adıyla picklable.
- [x] `index_cache.py` — warmed index'i diske pickle'lar; corpus+backend+chunker fingerprint'i eşleşirse fit+embed pass atlanır. Atomik yazım, best-effort (bozuksa yeniden kurar). Fitted embedder de cache'lenir (query basis tutarlılığı).
- [x] `chunk_search_engine.py` — `make_embedder()` factory + `similar_entries()` (entry-level mean-pool vektör, cosine).

#### API & Frontend
- [x] `GET /prompts/{p}/{f}/similar` (catch-all'dan önce tanımlı) — benzer promptlar
- [x] `search.py` — cache-aware `build_index()`; `main.py` lifespan onu kullanır (warm-up süresi loglanır)
- [x] Frontend: prompt sayfasında "🧬 Benzer Promptlar" bölümü + `api.similarPrompts`

#### Kritik bulgular (NSA-seviyesi)
- [x] **`_load_entries` / `_all_entries` tüm proje ağacını rglob'luyordu** (node_modules/.git/.venv) → her /prompts ve /search çağrısında. Sadece provider dizinlerini gezecek şekilde düzeltildi → **cold index build 18,729ms → 74ms (~250x)**.
- [x] **Embedder tek-doküman/küçük korpusta çöküyordu** (svds `k < min(shape)`) → filtreli arama tek kısa prompt'a düşerse latent crash. `fit()`/`embed()` degenerate-corpus fallback ile sertleştirildi (raw TF-IDF projeksiyonu).

#### Test & Doğrulama
- [x] `tests/test_backends.py` (7) + `test_index_cache.py` (8) + `test_similar.py` (6) → **140 test geçti**
- [x] `next build` temiz · pyproject `transformer` opsiyonel extra

#### Kalan: canlı deploy (KULLANICI TARAFI)
Deploy için hesap + sunucu + domain gerekir (Fly.io / Railway / VPS). İmaj, compose ve
adımlar hazır → `DEPLOYMENT.md`. Komut: `docker compose up -d --build` + reverse-proxy + TLS.

**Sonraki olası işler (opsiyonel cilalama):**

1. Gerçek transformer embedding (`sentence-transformers`) + caching.
2. Çok-worker doğruluğu: paylaşımlı rate-limit/metrics store (Redis) — bkz. `DEPLOYMENT.md`.
3. Hall of Fame kategori filtresi (dropdown) + aylık "Featured Prompt".
4. `/developers` self-serve key'e captcha/abuse koruması (prod'da public ise).

---

## Sık Karşılaşılan Hatalar

### FastAPI route ordering
`/prompts/stats` gibi sabit endpoint'ler, `/{provider}/{filename}` gibi path parametrelerinden
**ÖNCE** tanımlanmalı. Aksi takdirde FastAPI "stats" string'ini `provider` parametresi olarak yakalar.

### FastAPI trailing-slash (307 redirect)
`@router.post("/")` (prefix `/webhooks`) → gerçek path `/webhooks/` olur. `/webhooks`'a (slash'sız)
POST atılırsa FastAPI **307 redirect** döner; `curl` POST gövdesini takip etmez → boş yanıt sanılır.
Frontend `lib/api.ts` bu yüzden `/webhooks/` (sondaki slash ile) kullanır — `/submit/` ile aynı kural.
Named alt-path'ler (`/auth/register`, `/webhooks/events`) bu sorundan etkilenmez.

### Next.js 16 + useSearchParams
`useSearchParams()` kullanan her client component'in bulunduğu page.tsx'in `<Suspense>` ile
sarmalanması gerekir. Yoksa build hatası.

### Next.js 16 + params
`params` ve `searchParams` artık `Promise<...>` tipinde. Kullanmadan önce `await` gerekli.

### TypeScript build
Her versiyon sonunda frontend build alınır:
```bash
cd frontend && ./node_modules/.bin/next build
```
Build temiz geçmeden commit atılmaz.

---

## Git Worktrees Hakkında

Tüm worktree'ler `.worktrees/` altında, `.gitignore`'da ignore edilmiş.
Başka bilgisayarda çalışırken worktree'ler kopyalanmaz, git clone sonrası yeniden oluşturulur:

```bash
git worktree add .worktrees/v2.0-auth -b feature/v2.0-auth
```

Aktif worktree'leri görmek için:
```bash
git worktree list
```

---

*Son güncelleme: Haziran 2026 — v3.0.0: Ürünleştirme (landing hero + self-serve /developers). **Productionizasyon planının dört fazı da (A güvenlik, B gözlemlenebilirlik, C dokümantasyon, D ürünleştirme) kapandı.** Geriye yalnız kullanıcı-tarafı canlı deploy + opsiyonel cilalama kaldı.*
