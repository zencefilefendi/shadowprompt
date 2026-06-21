<div align="center">

# 🕵️ SHADOWPROMPT

### *AI Sistem Prompt Şeffaflık Platformu*

> **"Girdisini bilmeden çıktısına güvenemezsin."**

![version](https://img.shields.io/badge/version-4.3.0-6366f1)
![python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![tests](https://img.shields.io/badge/tests-213%20passing-22c55e)
![frontend](https://img.shields.io/badge/frontend-Next.js%2016-000000)
![license](https://img.shields.io/badge/license-MIT-eab308)

</div>

---

AI şirketleri, modellerinin nasıl davranacağını belirleyen devasa, gizli prompt
scaffold'ları kullanır: neyi söyleyemezler, hangi kısıtlamalar altında
çalışırlar, hangi etik ve politik çerçeveler varsayılan olarak yerleştirilmiştir.

**SHADOWPROMPT**, OpenAI, Anthropic, Google, xAI ve 25 sağlayıcıdan elde edilmiş
sistem promptlarını tek bir yerde toplar — **semantik arama, diff, güvenlik
analizi, topluluk doğrulaması, izleme, export ve kimlik-doğrulamalı bir REST API**
ile birlikte. Üzerinde sıfır harici UI bağımlılığı olan bir Next.js arayüzü çalışır.

---

## ✨ Özellikler

| Alan | Yetenek |
|---|---|
| 🔍 **Arama** | Pluggable embedder (LSA varsayılan, opsiyonel transformer) + chunk-level semantik arama, "benzer promptlar", fuzzy + filtreler, disk-cache'li index |
| 🧬 **Diff** | İki prompt sürümü arası fark + severity skoru |
| 🛡️ **Güvenlik tarama** | Prompt-injection / role-override / leetspeak tespiti (CLI + API) |
| 📊 **Analiz** | 8 kategorili profil, sağlayıcı karşılaştırma, trend, radar chart, **prompt arkeolojisi** (sağlayıcılar arası ortak kalıp) |
| 👥 **Topluluk** | Satır yorumları, extraction proof, verification badge, **Hall of Fame**, contributor leaderboard |
| 📡 **İzleme** | Scraper + değişiklik tespiti, RSS feed, webhook tetikleyiciler |
| 📤 **Export** | json / jsonl / csv / csv_full / markdown — filtrelenebilir, rate-limitli bulk egress |
| 📨 **Webhook** | HMAC-SHA256 imzalı, 3× exponential-backoff retry'lı teslimat |
| 🔐 **Auth** | API key (SHA-256 hash), kademeli rate limit, **admin RBAC**, audit log, SSRF guard, key TTL + rotation, IP-limitli kayıt |
| 📈 **Gözlemlenebilirlik** | Yapısal JSON log, request-ID, `/ready`, `/metrics` (Prometheus) |

---

## 🚀 Hızlı Başlangıç

```bash
# 1. Klonla + bağımlılıklar
git clone https://github.com/zencefilefendi/shadowprompt.git
cd shadowprompt
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. API'yi başlat (ilk açılışta index warm-up: ~5-10 sn)
uvicorn src.api.main:app --reload --port 8000

# 3. Aç
open http://localhost:8000/docs      # Swagger UI
```

Frontend (ayrı terminal):

```bash
cd frontend
npm install
npm run dev                          # http://localhost:3000
```

Ya da her şeyi Docker ile:

```bash
docker compose up --build            # API :8000 + frontend :3000
```

> **Path yönetimi otomatiktir.** `src/paths.py` proje kökünü kendi konumundan
> türetir; klonla-çalıştır yeterli. Farklı kök için `SHADOWPROMPT_ROOT` env'i.

---

## 📦 Kapsam

25 sağlayıcı, ~63 prompt dosyası — OpenAI, Anthropic, Google, xAI, Cursor,
Windsurf, Devin, Replit, Manus, Meta, Moonshot (Kimi), Mistral, Perplexity,
Bolt, Brave Leo, Cline, Cluely, Factory DROID, Hume, MiniMax, MultiOn, SameDev,
Vercel v0, Dia, Lovable.

Her dosya `PROVIDER/Model-MM-DD-YYYY.txt` biçiminde; canlı sayılar
`GET /prompts/stats` ile alınır.

---

## 🌐 REST API

API'yi başlattıktan sonra interaktif dokümanlar: **http://localhost:8000/docs**

### Operasyon
```
GET  /health                 liveness (her zaman 200)
GET  /ready                  readiness (index warm değilse 503)
GET  /metrics                JSON; ?format=prometheus → text exposition
```

### Tarama (açık)
```
GET  /prompts/               indexlenmiş promptlar (meta)
GET  /prompts/stats          sağlayıcı/sayı istatistikleri
GET  /prompts/{provider}/{filename}   tam içerik
GET  /prompts/{provider}/{filename}/similar   benzer promptlar (semantik)
GET  /search/?q=...&top_k=5  semantik arama
GET  /diff/  ·  POST /diff/  sürüm farkı + severity
POST /scan/                  injection analizi
GET  /monitor/status · /monitor/history · /feed.xml
GET  /analysis/categories/{p}/{f} · /compare · /profiles · /trends/{p} · /archaeology
GET  /community/stats · /hall-of-fame · /contributors · /comments/{f} · /verify/{f}
```

### Export (rate-limitli)
```
GET  /export/formats · /stats · /preview · /          anon 10 / free 60 / research 600 rpm
```

### Submission
```
POST /submit/validate · /submit/         (açık — kuyruğa alınır)
GET  /submit/{id}                         (durum takibi)
GET  /submit/queue                        (ADMIN — moderator view)
POST /submit/{id}/approve · /reject       (ADMIN)
```

### Auth & Webhooks
```
POST /auth/register          yeni key (secret bir kez döner, IP-limitli, opsiyonel TTL)
GET  /auth/tiers
GET  /auth/usage             (key gerekli)
GET  /auth/keys · DELETE /auth/keys/{id} · POST /auth/keys/{id}/rotate · GET /auth/audit   (ADMIN)
POST /webhooks/ · GET /webhooks/ · DELETE /webhooks/{id}     (ADMIN, SSRF-validated)
POST /webhooks/{id}/test · GET /webhooks/{id}/deliveries     (ADMIN)
GET  /webhooks/events
```

### Legal / Compliance
```
POST /legal/takedown                  içerik kaldırma talebi (IP-limitli)
GET  /legal/takedowns  ·  POST /legal/takedowns/{id}/resolve   (ADMIN)
```

**Örnek — semantik arama:**

```bash
curl "http://localhost:8000/search/?q=jailbreak+protection&top_k=3"
```

**Örnek — admin işlemi (key ile):**

```bash
curl -H "X-SHADOWPROMPT-KEY: $ADMIN_KEY" http://localhost:8000/auth/keys
```

İlk admin anahtarını üret:

```bash
python3 scripts/create_admin.py "ops-laptop"
```

---

## 🖥️ Frontend

Next.js 16 (App Router, standalone output), TypeScript, sıfır harici UI kütüphanesi.

| Route | Açıklama |
|---|---|
| `/` | Dashboard — istatistikler, sağlayıcı grid, son promptlar |
| `/search` · `/providers` · `/prompt/[...]` | Arama, sağlayıcı detay, prompt + yorum + verify |
| `/diff` · `/scan` · `/monitor` · `/analysis` | Diff, tarama, izleme, analiz (radar chart) |
| `/archaeology` | Prompt arkeolojisi — sağlayıcılar arası ortak kalıplar (min-sağlayıcı eşiği) |
| `/community` · `/submit` · `/export` | Hall of Fame + leaderboard, gönderim akışı, export UI |
| `/developers` | Self-serve API anahtarı, kademe tablosu, curl quickstart, kullanım sorgulama |
| `/pricing` · `/account` | Fiyatlandırma (tier kartları + FAQ) · hesap (plan + kullanım + iptal) |
| `/terms` · `/privacy` · `/legal` | Hizmet şartları · gizlilik · hukuki + takedown |
| `/admin` | Admin paneli — analytics dashboard, key yönetimi, webhook, submission moderation |
| `/legal` | Hukuki bildirim + içerik kaldırma (takedown) talep formu |

---

## 🏗️ Mimari

```
İstemci (Next.js / curl / SDK)
        │
        ▼
┌──────────────────────────────────────────────┐
│  Middleware: RequestContext → Security → CORS │  request-ID, log, metrics, headers
├──────────────────────────────────────────────┤
│  FastAPI routes  (auth_optional / admin_required) │
├───────────┬───────────┬───────────┬──────────┤
│  search   │  diff     │  security │  analysis │  iş mantığı
│  community│  submit   │  export   │  monitor  │
├───────────┴───────────┴───────────┴──────────┤
│  auth (keys/audit) · webhooks (store/dispatch/ssrf) │
├──────────────────────────────────────────────┤
│  parsers + models · LSA embedder + chunker    │  veri katmanı
├──────────────────────────────────────────────┤
│  SQLite: auth · community · monitor · versions · webhooks │
│  Ham prompt dosyaları (PROVIDER/*.txt|md|mkd) │
└──────────────────────────────────────────────┘
```

Detay → [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Tüm path yönetimi
[`src/paths.py`](src/paths.py) tek kaynağından.

---

## 🐳 Deployment

Production deploy rehberi → **[`DEPLOYMENT.md`](DEPLOYMENT.md)** (reverse proxy +
TLS, env değişkenleri, admin bootstrap, persistence). Güvenlik sertleştirme
checklist'i → **[`SECURITY.md`](SECURITY.md)**.

Kritik env değişkenleri:

| Değişken | Amaç |
|---|---|
| `SHADOWPROMPT_ENV=production` | HTTPS-only webhook + HSTS |
| `SHADOWPROMPT_ADMIN_TOKEN` | Break-glass admin kimliği |
| `SHADOWPROMPT_CORS_ORIGINS` | CORS allow-list |
| `SHADOWPROMPT_LOG_LEVEL` | Log ayrıntısı (varsayılan INFO) |

---

## 🧪 Geliştirme

```bash
pytest tests/ -q                     # 119 test
cd frontend && npm run build         # TypeScript + prod build

# CLI injection tarayıcı (CI-friendly exit code)
python3 scripts/scan.py .            # 0 = temiz, 1 = tehdit

# Contributor tablosunu yenile
python3 scripts/contributors.py
```

**Sürüm akışı:** her özellik `feature/vX.Y.Z-*` branch'inde, main'e `--no-ff`
merge ile. CI (`.github/workflows/ci.yml`): backend pytest + frontend build gate.

---

## 🤝 Katkı Sağlama

Yeni bir sistem promptu mı çıkardın? Detay → [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md).

1. Dosyayı `PROVIDER/Model-MM-DD-YYYY.txt` biçiminde ekle **veya** `/submit` akışını kullan.
2. PR öncesi injection tara: `python3 scripts/scan.py .`
3. PR açıklamasına provider / model / extraction date / method / notes ekle.

---

## 🔒 Güvenlik Bildirimi

Bu repodaki dosyalar AI sistemleri için **gizli talimatlar içerebilir**. Bir AI
pipeline'a beslemeden önce mutlaka tara (`python3 scripts/scan.py .`). Açık
bildirimi ve threat model → [`SECURITY.md`](SECURITY.md).

Bu repo yalnızca **araştırma ve şeffaflık** amaçlıdır; içerik ilgili şirketlerin
mülkiyetindedir.

---

## 📄 Lisans

MIT — detaylar için [`LICENSE`](LICENSE).

<div align="center">

*— zencefilefendi 🫚 · 2026*

</div>
