<div align="center">

# 🕵️ SHADOWPROMPT

### *AI Sistem Prompt Şeffaflık Platformu*

> **"Girdisini bilmeden çıktısına güvenemezsin."**

![version](https://img.shields.io/badge/version-6.11.0-6366f1)
![python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![tests](https://img.shields.io/badge/tests-300%20passing-22c55e)
![frontend](https://img.shields.io/badge/frontend-Next.js%2016-000000)
![license](https://img.shields.io/badge/license-MIT-eab308)

[Amaç](#-amaç-neden-var) · [Ne Yapar](#-ne-yapar) · [Topology](#-topology-dağıtım-mimarisi) · [Mimari](#️-sistem-mimarisi) · [Hızlı Başlangıç](#-hızlı-başlangıç) · [Kullanım](#-kullanım) · [Dokümantasyon](#-dokümantasyon-haritası)

</div>

---

## 🎯 Amaç: Neden Var?

Kullandığın her büyük AI modeli, davranışını belirleyen devasa, **gizli bir sistem
promptuyla** çalışır. Bu prompt; neyi söyleyemeyeceğini, hangi kısıtlamalar altında
olduğunu, hangi etik ve politik çerçevelerin varsayılan olarak yerleştirildiğini tanımlar.
Bunlar genelde kullanıcıdan saklanır.

**SHADOWPROMPT**, OpenAI, Anthropic, Google, xAI ve **25 sağlayıcıdan** elde edilmiş
sistem promptlarını tek bir yerde toplar; bunları aranabilir, karşılaştırılabilir ve
analiz edilebilir hâle getirir. Amacı **şeffaflık ve araştırma**: akademik çalışma,
güvenlik araştırması ve kamunun "AI'a perde arkasında ne söyleniyor?" sorusuna yanıt
bulması.

Bu yalnızca bir arşiv değil; üzerine **semantik arama, sürüm diff'i, güvenlik taraması,
topluluk doğrulaması, kimlik-doğrulamalı REST API ve ticari abonelik katmanı** kurulmuş
tam bir üründür.

---

## ✨ Ne Yapar

| Alan | Yetenek |
|---|---|
| 🔍 **Arama** | Pluggable embedder (LSA varsayılan, opsiyonel transformer) + chunk-level semantik arama, "benzer promptlar", fuzzy + filtreler, disk-cache'li index |
| 🧬 **Diff** | İki prompt sürümü arası fark + severity skoru |
| 🛡️ **Güvenlik tarama** | Prompt-injection / role-override / leetspeak tespiti (CLI + API) |
| 📊 **Analiz** | 8 kategorili profil, sağlayıcı karşılaştırma, trend, radar chart, **prompt arkeolojisi** (sağlayıcılar arası ortak kalıp) |
| 🧠 **Zekâ (LLM)** | "Bu prompt ne yaptırıyor?" özeti + yapısal kural çıkarımı (refusal/tool/persona/format); **davranışsal diff** (sürümler arası hangi davranış değişti); Claude (opsiyonel) ya da sezgisel fallback, cache'li |
| 🗺️ **Politika Matrisi** | Sağlayıcı × kategori ısı haritası — "kim neyi ne kadar kısıtlıyor" |
| 👥 **Topluluk** | Satır yorumları, extraction proof, verification badge, **Hall of Fame**, contributor leaderboard |
| 📡 **İzleme** | Scraper + değişiklik tespiti, RSS feed, webhook tetikleyiciler, config-driven kaynaklar |
| 📤 **Export** | json / jsonl / csv / csv_full / markdown — filtrelenebilir, rate-limitli bulk egress |
| 📨 **Webhook** | HMAC-SHA256 imzalı, 3× exponential-backoff retry'lı teslimat |
| 🔐 **Auth** | API key (SHA-256 hash), kademeli rate limit, **admin RBAC**, audit log, SSRF guard, key TTL + rotation, IP-limitli kayıt |
| 📈 **Gözlemlenebilirlik** | Yapısal JSON log, request-ID, `/ready`, `/metrics` (Prometheus), opsiyonel Sentry + OpenTelemetry |
| 💳 **Ödeme** | **Havale/EFT** (hesapsız, admin onaylı, hemen aktif) + **sanal POS** (iyzico, ready-to-activate) + Stripe (opsiyonel); kademe yükseltme/iptal, fiyat + hesap sayfası, para-birimi-bilinçli makbuz → **[PAYMENTS.md](PAYMENTS.md)** |
| 📊 **Şeffaflık Raporu** | Otomatik AI Transparency Report (`/reports/transparency`(.md), `/report` sayfası, haftalık workflow) |
| 📦 **SDK** | Resmî [Python](sdk/python) (zero-dep) + [TypeScript](sdk/typescript) (tipli) client'lar |
| ⚖️ **Hukuki** | İçerik kaldırma (takedown) sistemi, ToS/Privacy, cookieless analytics |
| 🏢 **B2B / CI** | Kendi promptlarını tara: `scripts/prompt_audit.py` + GitHub Action (PR'da injection scan, fail-on threshold) |

---

## 🌐 Topology (Dağıtım Mimarisi)

Production'da iki servis bir reverse-proxy arkasında çalışır; runtime durumu kalıcı bir
volume'da tutulur. İsteğe bağlı Redis (çok-worker rate-limit) ve Stripe/SMTP entegre olur.

```
                          ┌──────────────────┐
        Internet ────────▶│  Reverse Proxy   │  TLS sonlandırma, egress kontrol
                          │  (Caddy / Nginx) │
                          └───────┬──────────┘
                       https      │ (private network)
              ┌────────────────────┴───────────────────┐
              ▼                                          ▼
     ┌──────────────────┐                      ┌──────────────────┐
     │  frontend :3000  │  NEXT_PUBLIC_API_URL │   api :8000      │
     │  (Next.js SSR)   │─────────────────────▶│  (FastAPI/uvicorn)│
     └──────────────────┘                      └────────┬─────────┘
                                                        │
                    ┌───────────────────────────────────┼──────────────────┐
                    ▼                   ▼                ▼                  ▼
              ┌──────────┐      ┌─────────────┐   ┌───────────┐    ┌──────────────┐
              │ sp_data  │      │  Redis (ops)│   │  Stripe   │    │ SMTP (ops)   │
              │  volume  │      │ rate-limit  │   │  billing  │    │ receipt mail │
              │ (SQLite) │      └─────────────┘   └───────────┘    └──────────────┘
              └──────────┘
       auth · community · monitor · versions · webhooks · billing · legal · analytics
```

- **API imajı** sağlayıcı prompt dosyalarını içine gömer; yalnız runtime SQLite'lar volume gerektirir.
- **`/ready`** healthcheck — arama indeksi warm olana dek 503 → orchestrator erken trafik yönlendirmez.
- Tek-tık deploy dosyaları hazır: [`fly.toml`](fly.toml), [`render.yaml`](render.yaml), [`docker-compose.yml`](docker-compose.yml).

---

## 🏗️ Sistem Mimarisi

<div align="center">

![SHADOWPROMPT mimari](docs/assets/architecture.svg)

</div>

Katmanlı tasarım. Her istek middleware zincirinden geçer; iş mantığı router'lara,
çapraz-kesen servisler (auth/webhooks/billing) alta, veri katmanı en dibe oturur.

```
İstemci (Next.js / curl / SDK / MCP)
        │
        ▼
┌──────────────────────────────────────────────────────────────┐
│ Middleware: RequestContext → ETag → Analytics → CORS → Security│  id·log·metrics·cache·header
├──────────────────────────────────────────────────────────────┤
│ FastAPI routes  —  auth_optional / admin_required gate          │  ← Dış erişim
├───────────┬───────────┬───────────┬───────────┬────────────────┤
│  search   │   diff    │  security │  analysis │   community     │  ← İş mantığı
│  submit   │  export   │  monitor  │  legal    │   analytics     │
├───────────┴───────────┴───────────┴───────────┴────────────────┤
│ auth(keys/audit) · webhooks(store/dispatch/ssrf) · billing · email │  ← Çapraz-kesen
├──────────────────────────────────────────────────────────────┤
│ parsers + models · LSA/transformer embedder + chunker · index cache│  ← Veri katmanı
├──────────────────────────────────────────────────────────────┤
│ SQLite: auth · community · monitor · versions · webhooks ·      │
│         billing · legal · analytics    +   Ham prompt dosyaları  │  ← Veri kaynağı
└──────────────────────────────────────────────────────────────┘
```

Tüm path yönetimi tek kaynaktan: [`src/paths.py`](src/paths.py) → `PROJECT_ROOT`
(`__file__`'den türetilir, `SHADOWPROMPT_ROOT` ile override). Derin mimari →
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 🧰 Teknoloji Yığını

| Katman | Teknoloji |
|---|---|
| **Backend** | Python 3.11+ · FastAPI · uvicorn · SQLite (WAL) |
| **Arama** | LSA (TF-IDF + SVD via scipy) · opsiyonel sentence-transformers |
| **Frontend** | Next.js 16 (App Router, standalone) · TypeScript · sıfır harici UI kütüphanesi |
| **Altyapı** | Docker (multi-stage) · GitHub Actions CI · opsiyonel Redis / Stripe / SMTP |
| **Bağımlılık felsefesi** | Çekirdek sıfır-ağır-bağımlılık; transformer/redis/stripe hepsi **opsiyonel, graceful fallback** |

---

## 🚀 Hızlı Başlangıç

```bash
# 1. Klonla + bağımlılıklar
git clone https://github.com/zencefilefendi/shadowprompt.git
cd shadowprompt
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. API'yi başlat (ilk açılışta index warm-up; sonraki açılışlar disk-cache'ten hızlı)
uvicorn src.api.main:app --reload --port 8000
open http://localhost:8000/docs        # Swagger UI

# 3. Frontend (ayrı terminal)
cd frontend && npm install && npm run dev   # http://localhost:3000

# 4. İlk admin anahtarını üret
python3 scripts/create_admin.py "ops-laptop"
```

Ya da her şeyi Docker ile: `docker compose up --build` (API :8000 + frontend :3000).

> **Path yönetimi otomatik** — `src/paths.py` proje kökünü kendi konumundan türetir;
> klonla-çalıştır yeterli.

---

## 📖 Kullanım

### REST API
Swagger: `http://localhost:8000/docs` · ReDoc: `/redoc` · **Postman/Insomnia
koleksiyonu:** [`postman_collection.json`](postman_collection.json) (10 klasör, 38 istek) ·
**OpenAPI spec:** [`openapi.json`](openapi.json) (60 path — SDK üretimi/import için;
`python3 scripts/export_openapi.py` ile yenilenir)

```bash
# Semantik arama (anahtarsız da çalışır)
curl "http://localhost:8000/search/?q=jailbreak+protection&top_k=3"

# Benzer promptlar
curl "http://localhost:8000/prompts/OPENAI/ChatGPT5.txt/similar"

# Prompt arkeolojisi — sağlayıcılar arası ortak kalıplar
curl "http://localhost:8000/analysis/archaeology?min_providers=3"

# Anahtarla (yüksek rate limit + kullanım takibi)
curl -H "X-SHADOWPROMPT-KEY: sp_xxx" "http://localhost:8000/export/?fmt=jsonl"
```

### Frontend (Next.js)
| Route | Açıklama |
|---|---|
| `/` | Dashboard — hero, istatistik, provider grid |
| `/search` · `/providers` · `/prompt/[...]` | Arama, sağlayıcı detay, prompt + yorum + benzerler |
| `/ask` · `/matrix` | Arşive doğal-dil soru-cevap (RAG) · sağlayıcı politika ısı haritası |
| `/diff` · `/scan` · `/monitor` · `/analysis` · `/archaeology` | Diff (+davranışsal), tarama, izleme, analiz, prompt arkeolojisi |
| `/community` · `/submit` · `/export` | Hall of Fame + leaderboard, gönderim, export |
| `/developers` · `/pricing` · `/account` | Self-serve API key, fiyatlandırma, hesap/abonelik |
| `/terms` · `/privacy` · `/legal` | Şartlar, gizlilik, hukuki + takedown |
| `/admin` | Analytics dashboard, key/webhook/submission yönetimi |

### CLI & SDK
```bash
python3 scripts/scan.py .            # CLI injection tarayıcı (0=temiz, 1=tehdit)
python3 scripts/contributors.py      # CONTRIBUTORS.md yenile
python3 scripts/create_admin.py "x"  # admin anahtarı bootstrap
```
Modüller doğrudan import edilebilir (`src.parsers.file_parser`, `src.diff.prompt_diff`,
`src.search.chunk_search_engine`, …) — ayrıca **MCP server** (`src/mcp/`) IDE entegrasyonu için.

**Resmî SDK'lar:** Python ([`sdk/python`](sdk/python)) ve TypeScript ([`sdk/typescript`](sdk/typescript)) — sıfır/hafif bağımlılık, tipli client.

### Tam Endpoint Referansı
```
Operasyon:  GET /health · /ready · /metrics
Tarama:     GET /prompts/ · /prompts/stats · /prompts/{p}/{f} · /{p}/{f}/similar
            GET /search/ · /diff/ · POST /diff/ · POST /scan/
            GET /monitor/status · /feed.xml · /analysis/* · /analysis/archaeology
            GET /community/* (stats · hall-of-fame · contributors · comments · verify)
Export:     GET /export/formats · /stats · /preview · /  (rate-limitli)
Submission: POST /submit/ · /validate · GET /submit/{id} · queue+approve/reject (ADMIN)
Auth:       POST /auth/register (IP-limitli, TTL) · GET /auth/tiers · /auth/usage
            GET /auth/keys · DELETE /auth/keys/{id} · POST /auth/keys/{id}/rotate · GET /auth/audit (ADMIN)
Webhooks:   POST/GET/DELETE /webhooks/* (ADMIN, SSRF) · GET /webhooks/events
Billing:    GET /billing/plans · POST /billing/checkout · /cancel · /webhook
Legal:      POST /legal/takedown · GET/POST /legal/takedowns* (ADMIN)
Analytics:  GET /analytics/summary (ADMIN)
Zekâ:       GET /intelligence/{p}/{f} · /rules?type= · /stats · /ask?q= (NL soru-cevap) · POST /intelligence/diff
Matris:     GET /analysis/policy-matrix (sağlayıcı × kategori)
```

---

## 🗂️ Proje Yapısı

```
shadowprompt/
├── src/
│   ├── api/            # FastAPI app + routes + caching middleware
│   ├── auth/           # API key store, RBAC middleware, audit, rate-limit
│   ├── search/         # embedder backends, chunker, engine, index cache
│   ├── analysis/       # kategoriler, karşılaştırma, trend, archaeology
│   ├── analytics/      # cookieless tracker + middleware
│   ├── intelligence/   # LLM özet/kural, davranışsal diff, NL Q&A (Claude/sezgisel)
│   ├── billing/        # plans, pluggable provider (Stripe/iyzico/stub), havale store, service
│   ├── reports/        # otomatik AI Transparency Report (build + markdown)
│   ├── email/          # pluggable mailer (SMTP/Console/Stub) + templates
│   ├── legal/          # takedown store
│   ├── community/      # comments, verify, hall of fame, contributors
│   ├── monitor/        # scraper framework + config sources + runner
│   ├── observability/  # JSON log, metrics, request-context, Sentry+OTel tracing
│   ├── webhooks/       # store, dispatcher, SSRF guard
│   ├── diff/ · security/ · submit/ · export/ · parsers/ · models/ · mcp/
│   └── paths.py        # tek-kaynak PROJECT_ROOT + DATA_DIR (kalıcılık)
├── frontend/           # Next.js 16 app (App Router) + vitest birim testleri
├── sdk/                # resmî Python (zero-dep) + TypeScript client SDK'ları
├── deploy/huggingface/ # kartsız HF Spaces Docker Space (Dockerfile + SETUP)
├── tests/              # 300 pytest (backend)
├── frontend/e2e/       # Playwright E2E (API+frontend, 24 smoke testi)
├── scripts/            # scan, contributors, create_admin, prompt_audit, preflight, generate_report
├── <PROVIDER>/         # 25 sağlayıcı, ~62 ham prompt dosyası
├── .github/            # workflows (ci · monitor · scan · report) + dependabot.yml
└── Dockerfile · docker-compose.yml · fly.toml · render.yaml · PAYMENTS.md
```

---

## 📚 Dokümantasyon Haritası

| Belge | İçerik |
|---|---|
| [README.md](README.md) | Bu belge — genel bakış, topology, mimari, kullanım |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Katman-katman mimari + tasarım kararları |
| [GO-LIVE.md](GO-LIVE.md) | **Adım-adım yayına alma runbook'u** (Yol 0: kartsız HF Spaces+Vercel · Yol A: Fly.io · domain → ödeme → SMTP → launch) |
| [PAYMENTS.md](PAYMENTS.md) | **Ödeme kurulumu**: havale/EFT + iyzico (sanal POS) + Stripe — env + işleyiş |
| [deploy/huggingface/SETUP.md](deploy/huggingface/SETUP.md) | Kartsız ücretsiz deploy (HF Spaces + Vercel) adım-adım |
| [B2B.md](B2B.md) · [action.yml](action.yml) | Kendi promptlarında kullanım + GitHub Action (Prompt Audit) |
| [sdk/python](sdk/python) · [sdk/typescript](sdk/typescript) | Resmî Python + TypeScript client SDK'ları |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Production deploy: Docker/Fly/Render, reverse-proxy+TLS, persistence, observability |
| [SECURITY.md](SECURITY.md) | Threat model, kontroller, hardening checklist, env değişkenleri |
| [LAUNCH.md](LAUNCH.md) | Launch kiti: positioning, HN/Reddit/X kopyaları, demo, strateji |
| [LEGAL.md](LEGAL.md) · [TERMS.md](TERMS.md) · [PRIVACY.md](PRIVACY.md) | İçerik politikası · hizmet şartları · gizlilik |
| [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) | Katkı rehberi (prompt ekleme + kod) |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Sürüm geçmişi + yol haritası |
| [HANDOFF.md](HANDOFF.md) · [STATUS.md](STATUS.md) | Devir-teslim belgesi · anlık durum |
| [CONTRIBUTORS.md](CONTRIBUTORS.md) | Otomatik üretilen katkıcı leaderboard'u |
| [.env.example](.env.example) | Tüm ortam değişkenleri |
| [docs/assets/architecture.svg](docs/assets/architecture.svg) | Görsel sistem mimarisi şeması |
| [postman_collection.json](postman_collection.json) · [openapi.json](openapi.json) | İçe aktarılabilir API koleksiyonu · OpenAPI 3.1 spec |
| [DEMO.md](DEMO.md) · [PITCH.md](PITCH.md) | Demo kayıt senaryosu · pitch deck taslağı |

---

## 🚢 Deployment

Production rehberi → **[DEPLOYMENT.md](DEPLOYMENT.md)** · yayına alma → **[GO-LIVE.md](GO-LIVE.md)**.
Yollar: **kartsız** HF Spaces + Vercel ([SETUP](deploy/huggingface/SETUP.md)), **Fly.io**
(`fly deploy`), **Render** (Blueprint), **Docker Compose** (self-host).

> **Deploy öncesi:** `python3 scripts/preflight.py` → go/no-go (veri dizini
> yazılabilir, tüm DB kalıcı dizinde, admin token, CORS, index). Blocker'da non-zero.
>
> **Kalıcılık:** Tüm runtime DB'leri `SHADOWPROMPT_DATA_DIR` (vars. `/app/data`)
> altındadır — kalıcı volume'u **buraya** mount et, yoksa anahtarlar deploy'da sıfırlanır.

Kritik env değişkenleri (tam liste `.env.example` · ödeme → [PAYMENTS.md](PAYMENTS.md)):

| Değişken | Amaç |
|---|---|
| `SHADOWPROMPT_ENV=production` | HTTPS-only webhook + HSTS |
| `SHADOWPROMPT_DATA_DIR=/app/data` | **Tüm runtime DB'leri** — kalıcı volume buraya mount edilir |
| `SHADOWPROMPT_ADMIN_TOKEN` | Break-glass admin kimliği (havale onayı dahil) |
| `SHADOWPROMPT_CORS_ORIGINS` | CORS allow-list |
| `SHADOWPROMPT_BANK_NAME / _IBAN / _ACCOUNT_NAME` | Havale/EFT ödeme bilgileri |
| `SHADOWPROMPT_BILLING_PROVIDER` | Online ödeme: `auto`/`stripe`/`iyzico`/`stub` |
| `IYZICO_API_KEY` / `IYZICO_SECRET` | iyzico sanal POS (opsiyonel) |
| `STRIPE_SECRET_KEY` / `STRIPE_PRICE_RESEARCH` | Stripe kart ödemesi (opsiyonel) |
| `SHADOWPROMPT_REDIS_URL` | Çok-worker paylaşımlı rate-limit (opsiyonel) |
| `SHADOWPROMPT_EMBEDDER=transformer` · `SHADOWPROMPT_ANN=hnsw` | Yüksek kaliteli arama · ANN index (opsiyonel) |
| `SENTRY_DSN` · `SHADOWPROMPT_OTEL=1` | Hata takibi · tracing (opsiyonel) |
| `SHADOWPROMPT_SMTP_*` | Makbuz e-postası (opsiyonel) |

---

## 🔒 Güvenlik & Hukuki

NSA-seviyesi güvenlik: admin RBAC + break-glass token, SSRF guard, audit log, security
headers, CORS, paylaşımlı rate-limit, abuse-limitli kayıt, key TTL + rotation. Detay →
[SECURITY.md](SECURITY.md). Açık bildirimi orada.

Bu repodaki dosyalar AI sistemleri için gizli talimatlar içerebilir — bir pipeline'a
beslemeden önce tara (`python3 scripts/scan.py .`). İçerik ilgili şirketlerin
mülkiyetindedir; kaldırma talebi → [LEGAL.md](LEGAL.md) / `/legal`.

---

## 🤝 Katkı

Yeni bir sistem promptu mı çıkardın? → [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).
Dosyayı `PROVIDER/Model-MM-DD-YYYY.txt` biçiminde ekle **veya** `/submit` akışını kullan;
PR öncesi `python3 scripts/scan.py .` ile tara. Her özellik `feature/vX.Y.Z-*` branch'inde,
main'e `--no-ff` merge ile.

---

## 📄 Lisans

MIT — yazılım için. Arşivlenen prompt içeriği ilgili sağlayıcılara aittir. Detay:
[`LICENSE`](LICENSE).

<div align="center">

*— zencefilefendi 🫚 · 2026 · AI transparency, one prompt at a time.*

</div>
