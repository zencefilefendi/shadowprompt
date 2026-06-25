# SHADOWPROMPT — Geliştirme Yol Haritası

> **Vizyon:** Dünyadaki her AI sisteminin sistem promptunu, gerçek zamanlı diff takibi, semantik arama,
> güvenlik analizi ve açık API ile herkesin erişebileceği bir şeffaflık platformunda toplamak.

---

## 📍 Güncel Durum — v6.12.0 (Haziran 2026)

**Ürün fonksiyonel olarak eksiksiz ve sevke hazır.** ~35 sürüm, **300 backend +
7 vitest + 24 E2E testi**, CI 3/3 yeşil, private GitHub repo. Çekirdek + zekâ +
içerik + ticari + ödeme + geliştirici + ölçek + gözlemlenebilirlik + durabilite +
turn-key deploy tamam. Tam değişiklik geçmişi → [`HANDOFF.md`](../HANDOFF.md).

| Sürüm | Tema |
|---|---|
| v2.0–v2.5 | Auth/webhook/admin/moderation/contributors; productionizasyon, güvenlik (admin gate/SSRF/audit), gözlemlenebilirlik, dokümantasyon |
| v3.0–v3.6 | Ürünleştirme (landing/developers), arama kalitesi (transformer+cache), ölçek (Redis), auth lifecycle, HTTP caching, prompt arkeolojisi, deploy configs |
| v3.7–v4.1 | Hukuki/takedown, cookieless analytics, SEO/launch kit, billing iskeleti, config-driven monitor |
| v4.2–v4.5 | **Satışa hazır:** ticari hukuk+pricing, hesap/abonelik lifecycle, transactional email, kapsamlı dokümantasyon |
| v4.6–v4.8 | Pazarlama/docs kiti: mimari SVG, Postman, OpenAPI export, DEMO/PITCH/GO-LIVE |
| v5.0–v5.3 | **LLM Zekâ Katmanı:** prompt özeti + kural çıkarımı, davranışsal diff, politika matrisi, NL Q&A (RAG); Playwright E2E |
| v6.0–v6.3 | B2B prompt-audit + GitHub Action; resmî Python/TS SDK'lar; pluggable ANN index (hnswlib); pluggable gözlem (Sentry + OpenTelemetry) |
| v6.4–v6.6 | Otomatik AI Transparency Report; frontend vitest birim testleri; CI sertleştirme (Dependabot + lint/typecheck gate) |
| v6.7–v6.8 | **Ödeme:** havale/EFT (hesapsız, admin onaylı) + sanal POS (iyzico) + Stripe; iyzico callback, para-birimi-bilinçli makbuz, my-orders |
| v6.9–v6.10 | Turn-key kartsız deploy (HF Spaces + Vercel); **KRİTİK durabilite fix** (tüm DB tek volume) + go-live preflight + üretim-modu canlı smoke |
| v6.11–v6.12 | Doküman senkronu (README ön kapısı güncel) + yol haritası tazeleme (gerçek sürüm geçmişi + dürüst opsiyonel liste) |

---

## 🔭 Kalan / Opsiyonel (çekirdek tamam)

Çekirdek ürün eksiksiz. Aşağıdakiler **opsiyonel** ya da **kullanıcı tarafı** (hesap/aksiyon gerektirir):

| Madde | Tür | Not |
|---|---|---|
| **Canlı deploy** | Kullanıcı aksiyonu | Kod + kılavuz hazır → [`GO-LIVE.md`](../GO-LIVE.md), kartsız [`deploy/huggingface/SETUP.md`](../deploy/huggingface/SETUP.md). Deploy öncesi `scripts/preflight.py` |
| **Banka/iyzico/Stripe/SMTP env** | Kullanıcı aksiyonu | Ödeme/e-posta için → [`PAYMENTS.md`](../PAYMENTS.md). Kod tarafı hazır |
| **SDK'ları PyPI/npm'e yayınla** | Kullanıcı aksiyonu | Paketler hazır; yayın hesabı gerektirir |
| **Postgres + pgvector** | Opsiyonel altyapı | Yalnızca çok-instance ölçekte anlamlı; SQLite + kalıcı volume tek-instance için yeterli (durabilite v6.10'da çözüldü) |
| **Embeddable widget / tarayıcı eklentisi** | Opsiyonel büyüme | Şeffaflık verisini dağıtmak için (E18) |

> **Not:** Aşağıdaki "orijinal plan" bölümleri **tarihsel referanstır** — birçoğu
> (transformer embedding, Redis cache, akademik API, çok dilli, forensics, benchmark
> dataset vb.) zaten farklı sürümlerde **gerçeklendi ya da kapsamı değişti**. Kanonik,
> güncel değişiklik geçmişi için [`HANDOFF.md`](../HANDOFF.md)'e bakın.

---

## Versiyon Özeti (orijinal plan)

| Versiyon | Durum | Özellik |
|----------|-------|---------|
| v1.0 | ✅ Tamamlandı | Temel altyapı, diff, TF-IDF arama, FastAPI |
| v1.1 | ✅ Tamamlandı | LSA embedder, chunk indexing, fuzzy search |
| v1.2 | ✅ Tamamlandı | Next.js UI, tüm sayfalar, Docker Compose |
| v1.3 | ✅ Tamamlandı | Scraper altyapısı, GitHub Actions, Discord/Slack/RSS |
| v1.4 | ✅ Tamamlandı | 8-kategori analiz, provider karşılaştırma, trend grafiği |
| v1.5 | ✅ Tamamlandı | MCP server, Python SDK, pyproject.toml |
| v1.6 | ✅ Tamamlandı | Satır yorumları, extraction proof, verification badge, Hall of Fame |
| v1.7 | ✅ Tamamlandı | Gelişmiş arama sidebar, provider dashboard, ana sayfa |
| v1.8 | ✅ Tamamlandı | Prompt submission pipeline (validate → queue → approve) |
| v1.9 | ✅ Tamamlandı | Export: json/jsonl/csv/markdown, CLI, frontend download UI |
| v2.0 | ✅ Tamamlandı | API Key auth, rate limiting, webhook sistemi, admin panel |
| v2.1 | 📚 tarihsel | Contributor sistemi, gelişmiş Hall of Fame, proof UI |
| v2.2 | 📚 tarihsel | Gerçek transformer embedding, pgvector, Redis cache |
| v3.0 | 📚 tarihsel | Kullanıcı hesapları, OAuth2, akademik API, çok dilli destek |
| v3.1 | 📚 tarihsel | Araştırma araçları, benchmark dataset, forensics modu |

---

## v1.0 — Temel Altyapı ✅ *(Tamamlandı: Haziran 2026)*

### Altyapı
- [x] `PromptEntry` veri modeli (hash, word_count, provider, model, tarih)
- [x] Otomatik dosya parser — dosya adından provider/model/tarih çıkarımı
- [x] `.gitignore`, git worktree izolasyonu, CI pipeline

### Diff & Versiyon
- [x] Diff engine — satır bazlı fark tespiti, severity score (0.0–1.0)
- [x] SQLite versiyon tracker — içerik hash'iyle otomatik deduplikasyon
- [x] `UNIQUE(file_path, content_hash)` kısıtı ile sessiz güncelleme tespiti

### Arama
- [x] TF-IDF embedder — 256 kelimelik sabit vocab, L2 normalize, deterministik
- [x] Cosine similarity arama motoru — `index()` + `search(query, top_k)`

### Güvenlik
- [x] Injection dedektörü — leetspeak ratio + role-override regex patternleri
- [x] 5 seviyeli tehdit skoru: SAFE / LOW / MEDIUM / HIGH / CRITICAL
- [x] Repo-wide CLI tarayıcı (`scripts/scan.py`) — exit code CI entegrasyonu

### API & Dağıtım
- [x] FastAPI REST API — `/prompts`, `/search`, `/diff`, `/health`
- [x] Swagger UI + ReDoc otomatik dokümantasyon
- [x] GitHub Actions: test CI + injection scan workflow
- [x] Docker Compose tek komut deployment
- [x] 21 pytest testi, 0 hata

### Dosyalar
- `src/models/entry.py` — PromptEntry
- `src/parsers/file_parser.py` — dosya adı parser
- `src/diff/engine.py` — diff + severity
- `src/security/scanner.py` — injection detector
- `src/api/main.py`, `src/api/routes/prompts.py`, `src/api/routes/diff.py`, `src/api/routes/scan.py`

---

## v1.1 — Arama Kalitesi ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** TF-IDF'den LSA embedding'e geçiş + chunk-level indexing + gelişmiş filtreleme.

### Embedding Yükseltme
- [x] LSA Embedder: TF-IDF + Truncated SVD (scipy) → 256-dim dense vektör
  - `src/search/embedder.py` — sentence-transformers arayüzü korundu (drop-in swap)
  - Corpus-fitted IDF + SVD basis — flat TF-IDF'den semantik olarak üstün
  - Not: sentence-transformers/all-MiniLM-L6-v2 — PyTorch x86_64/Python 3.13 wheel yok → v2.2'ye ertelendi

### Chunk-Level Indexing
- [x] 512 token sliding window chunker — `src/search/chunker.py`
  - `PromptChunk(entry, chunk_idx, text, token_start, token_end)` modeli
  - `highlight(context=40)` — excerpt preview
- [x] Multi-chunk retrieval: `max_chunks_per_entry` de-duplication
- [x] `ChunkSearchEngine` — chunk bazlı index + cosine similarity

### Gelişmiş Filtreleme
- [x] `?provider=OPENAI&after=2025-01-01&min_words=100` filtreler
- [x] Fuzzy match: `rapidfuzz` partial_ratio + token_set_ratio (typo tolerant)

### Performans
- [x] FastAPI lifespan event ile startup cache warm-up
- [x] `tqdm` progress bar: chunking + embedding aşamaları

### Yeni Dosyalar
- `src/search/embedder.py`, `src/search/chunker.py`, `src/search/chunk_search_engine.py`
- `src/search/filters.py` — SearchFilter + apply_filters + fuzzy_search

---

## v1.2 — Web Arayüzü ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** Teknik olmayan araştırmacılar, gazeteciler, aktivistler için kullanılabilir UI.

### Frontend Stack
- [x] Next.js 16 (App Router) + TypeScript + CSS Variables dark theme
- [x] Sıfır harici UI bağımlılığı — custom components
- [x] Docker Compose: api + frontend servisleri, healthcheck

### Sayfalar
- [x] `/` — Dashboard: provider grid, stat kartları, recent prompts
- [x] `/search` — Semantik arama, debounce 300ms, provider filtresi, fuzzy toggle
- [x] `/prompt/[provider]/[...file]` — Tam içerik, meta, kopyala, diff/scan linkleri
- [x] `/diff` — İki dosya karşılaştırma, severity gauge, deeplinking
- [x] `/providers/[provider]` — Tüm dosyalar, tarih sıralı
- [x] `/scan` — Dosya yolu veya metin → injection analizi

### Bileşenler
- [x] `ProviderCard`, `DiffViewer`, `ThreatBadge`, `PromptPreview`, `SearchBar`, `Nav`

---

## v1.3 — Otomatik İzleme ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** AI şirketleri sistem promptlarını güncellediğinde otomatik yakala.

### Scraper Altyapısı
- [x] `src/monitor/scraper.py` — `BaseScraper` ABC + `ScrapedPrompt` dataclass
- [x] `src/monitor/providers.py` — OpenAI, Anthropic, xAI, Google, Cursor, Windsurf, Perplexity scraperları
- [x] Rate limiting (exponential backoff), retry (3 deneme), `robots.txt` uyumu
- [x] Scraper → version_tracker → diff → `ChangeRecord` pipeline

### Runner & CLI
- [x] `src/monitor/runner.py` — `MonitorRunner` + `MonitorDB` (SQLite)
- [x] `scripts/monitor.py` — `run`, `status` subcommandları

### GitHub Automation
- [x] `.github/workflows/monitor.yml` — haftalık cron + workflow_dispatch
- [x] Değişiklik varsa: branch aç → commit → PR oluştur (`gh pr create`)
- [x] Discord webhook + Slack webhook bildirimi

### Feed & API
- [x] `GET /feed.xml` — Atom 1.0 RSS feed (Feedly/Inoreader uyumlu)
- [x] `GET /monitor/status`, `GET /monitor/history?days=30`
- [x] Frontend `/monitor` sayfası — scraper status, change feed

---

## v1.4 — Gelişmiş Analiz ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** Promptları anlamak, kategorize etmek, karşılaştırmak, trendlerini takip etmek.

### Otomatik Kategori Tespiti (8 kategori)
- [x] `safety_restrictions` — şiddet, silah, zararlı içerik
- [x] `persona_definition` — kimlik, karakter sınırları
- [x] `tool_use` — araç çağrısı, fonksiyon, code execution
- [x] `memory_policy` — konuşma geçmişi, bellek yönetimi
- [x] `output_format` — markdown, uzunluk, dil tercihi
- [x] `political_framing` — tarafsızlık talepleri, hassas konular
- [x] `copyright` — telif hakkı, içerik kısıtlamaları
- [x] `jailbreak_resistance` — manipulation önleme, prompt injection savunması
- [x] Her kategori: score (0.0–1.0) + excerpt + matched_signals

### Provider Karşılaştırma
- [x] `src/analysis/comparator.py` — ortalama skor, delta tablosu, insight cümlesi
- [x] Radar chart verisi (sıfır bağımlılıklı SVG frontend'de)
- [x] `GET /analysis/compare?a=OPENAI&b=ANTHROPIC`
- [x] `GET /analysis/profiles` — tüm provider profilleri

### Zaman Serisi
- [x] `src/analysis/trends.py` — versions.db'den aylık skor hesapla
- [x] Frontend sparkline + yön göstergesi (artıyor/azalıyor/sabit)

### Frontend `/analysis`
- [x] 3 tab: Genel Bakış | Karşılaştır | Trendler
- [x] Saf SVG radar chart, kategori heatmap tablosu

---

## v1.5 — MCP Server & Python SDK ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** SHADOWPROMPT'u AI araçlarına entegre et — Claude Code, Cursor, Windsurf, Cline.

### MCP Server
- [x] `src/mcp/server.py` — JSON-RPC 2.0 over stdio, MCP 2024-11-05 spec uyumlu
- [x] Tools: `search_prompts`, `get_prompt`, `diff_prompts`, `scan_for_injection`, `get_categories`, `compare_providers`, `list_providers`
- [x] `mcp.json` — plug-and-play config

### Python SDK
- [x] `src/shadowprompt.py` — `ShadowPrompt` class, stdlib only (urllib, json)
- [x] Typed dataclass return types

### Python Paketi
- [x] `pyproject.toml` + hatchling build backend
- [x] Console scripts: `shadowprompt-mcp`, `shadowprompt-monitor`
- [x] `.github/workflows/release.yml` — tag push → GitHub Release

---

## v1.6 — Topluluk & Doğrulama ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** Güven ve topluluk — satır yorumları, extraction proof, verification badge.

### Satır Bazlı Yorum Sistemi
- [x] `src/community/comments.py` — `CommentsDB` (SQLite), yorum tipleri: observation/concern/question/verified
- [x] `POST /community/comments`, `GET /community/comments/{file}`, upvote
- [x] Frontend: satır hover'da yorum bubble (150ms debounce), yorum ekleme formu

### Extraction Proof
- [x] `src/community/proof.py` — `<!-- EXTRACTION_PROOF … -->` HTML comment parser
- [x] `ProofRecord`: date, method, platform, model_version, contributor, sha256, verified
- [x] `GET /community/proof/{file}`

### Topluluk Doğrulama
- [x] `src/community/verification.py` — `VerificationDB`, confirms/conflicts
- [x] Badge sistemi: ✓1 ✓2 ✓5+ veya ⚠conflict

### Hall of Fame
- [x] `src/community/hall_of_fame.py` — longest, most_restricted, jailbreak_proof, most_verified
- [x] `GET /community/hall-of-fame`, `GET /community/stats`
- [x] Frontend `/community` sayfası

---

## v1.7 — Gelişmiş Arama UI + Provider Dashboard ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** Arama arayüzünü sidebar filtrelerle güçlendir, provider sayfalarını zenginleştir.

### Gelişmiş Arama UI
- [x] `SearchClient.tsx` — 2 kolonlu (220px sidebar + results), URL sync
- [x] Sidebar: provider dropdown, after/before date, min_words slider, fuzzy toggle
- [x] `MatchTypeBadge` (SEMANTIC=mor/FUZZY=sarı), `ScoreBar`, `ProviderChip`
- [x] Highlight: sorgu kelimelerini `<mark>` ile vurgula
- [x] Copy + →Diff butonları, loading skeleton, smart empty state
- [x] `frontend/lib/providerColors.ts` — paylaşımlı renk modülü

### Provider Dashboard
- [x] `/providers` — YENİ: tüm provider grid, prompt count, top categories
- [x] `/providers/[provider]` — kategori skor barları, word count bar, verification badge, sort toggle

### Ana Sayfa
- [x] `QuickSearchForm.tsx` — hero altına hızlı arama
- [x] 6 stat kartı (Providers/Prompts/Words/Chunks/New 7d/Comments)
- [x] "Most Verified" section

### Backend
- [x] `GET /prompts/stats` — aggregate istatistikler
- [x] `GET /prompts/` — sort + pagination desteği

---

## v1.8 — Prompt Submission Pipeline ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** Topluluk üyelerinin yeni sistem promptlarını gönderebileceği tam bir pipeline.

### Backend (`src/submit/`)
- [x] `validator.py` — duplicate hash check, word count, format, placeholder tespiti, proof kontrolü
- [x] `queue.py` — `SubmissionQueue` (SQLite), UNIQUE(content_hash), pending/approved/rejected
- [x] `writer.py` — `approve_submission()` diske yazar, `reject_submission()` DB günceller

### API (`src/api/routes/submit.py`)
- [x] `POST /submit/validate` — dry-run validasyon
- [x] `POST /submit/` — queue'ya ekle
- [x] `GET /submit/{id}` — durum sorgula
- [x] `GET /submit/queue` — liste (?status=&provider= filtreli)
- [x] `GET /submit/queue/stats` — pending/approved/rejected sayıları

### Frontend
- [x] `SubmitClient.tsx` — Form → Preview → Submitting → Success/Error akışı
- [x] Provider dropdown + custom provider, auto filename (today's date)
- [x] EXTRACTION_PROOF template inserter, Quick Validate live badge

### CLI
- [x] `scripts/submit.py` — validate/queue/stats/approve/reject/show komutları

---

## v1.9 — Export & Batch Download ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** Araştırmacılar için tüm dataset'i farklı formatlarda dışa aktarma.

### Backend (`src/export/`)
- [x] `exporter.py` — 5 format: json/jsonl/csv/csv_full/markdown
  - `json` — tam içerik, liste formatı
  - `jsonl` — her satır bir JSON, büyük dataset için
  - `csv` — metadata only
  - `csv_full` — metadata + içerik
  - `markdown` — provider'a göre gruplu, 8000-char truncation

### API (`src/api/routes/export.py`)
- [x] `GET /export/formats` — format listesi
- [x] `GET /export/stats` — count/words/providers özeti
- [x] `GET /export/preview` — ilk 20 kayıt metadata preview
- [x] `GET /export/` — asıl indirme, `Content-Disposition: attachment`, `X-Entry-Count`

### Frontend
- [x] `ExportClient.tsx` — format radio, include_content toggle, filtreler, stat kartları, preview tablo
- [x] Download: `fetch → blob → createObjectURL → <a>.click()`
- [x] "Copy API URL" butonu

### CLI
- [x] `scripts/export.py` — formats/stats/export subcommandları, auto-named output

---

## v2.0 — API Key Auth + Rate Limiting + Webhook ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** SHADOWPROMPT'u production-grade API platformuna dönüştür.
**Branch:** `feature/v2.0-auth` → main'e entegre edildi.

> **Mimari düzeltme:** Tüm modüllerdeki hardcoded `BASE = Path("/Users/.../CL4R1T4S-main")`
> satırları kaldırıldı. Artık tek kaynak `src/paths.py` → `PROJECT_ROOT` (dosya konumundan
> türetilir, `SHADOWPROMPT_ROOT` env değişkeniyle override edilebilir). Proje artık
> herhangi bir makinede / Docker'da path düzenlemesi gerektirmeden çalışır.

### API Key Sistemi (`src/auth/`) ✅
- [x] `keys.py` — key oluştur/doğrula/listele/iptal et
  - SHA-256 hash (plaintext asla saklanmaz)
  - `key_prefix`: `sp_` + 40 hex char
  - Tier sistemi: `free` (60 rpm) / `research` (600 rpm)
  - SQLite: `api_keys` + `usage_log` tabloları (auth.db)
- [x] `middleware.py` — FastAPI dependency
  - `auth_optional` — key varsa doğrula, yoksa anonim (10 rpm)
  - `auth_required` — key zorunlu, yoksa 401
  - IP bazlı sliding window (anonim için)
  - Rate limit aşımında 429 + `Retry-After` header
- [x] `src/api/routes/auth.py` — HTTP endpoint'leri
  - `POST /auth/register` → `{name, tier}` → `{key, id, tier, rpm}` (key yalnız 1 kez döner)
  - `GET /auth/keys` — tüm key listesi (yalnızca prefix, secret asla)
  - `DELETE /auth/keys/{id}` — key iptal (404 bilinmeyen id)
  - `GET /auth/usage` — çağıran key için istek özeti + kalan limit
  - `GET /auth/tiers` — (bonus) mevcut tier'lar + rpm'leri

### Webhook Sistemi (`src/webhooks/`) ✅
- [x] `store.py` — SQLite (webhooks.db), register/list/delete, delivery log
  - Events: `new_prompt` | `updated_prompt` | `high_threat`
  - Filtreler: provider_filter, severity_threshold
  - `matching_webhooks(event, provider, score)` — hangi webhook'lar tetiklenmeli
- [x] `dispatcher.py` — fire-and-forget background thread
  - 3 retry: 2s → 4s → 8s exponential backoff
  - HMAC-SHA256 imzalama (`X-SHADOWPROMPT-Signature` header)
  - Delivery log'a kayıt (başarı/hata)
- [x] `src/api/routes/webhooks.py` — HTTP endpoint'leri
  - `POST /webhooks/` → `{url, events, provider_filter?, severity_threshold?, secret?}`
  - `GET /webhooks/` — webhook listesi (secret asla expose edilmez, `has_secret` flag'i)
  - `DELETE /webhooks/{id}` — webhook deaktive et (404 bilinmeyen id)
  - `GET /webhooks/{id}/deliveries` — son N teslimat + status code/hata
  - `GET /webhooks/events` — (bonus) geçerli event tipleri
  - `POST /webhooks/{id}/test` — (bonus) tek seferlik test ping → delivery log'a düşer

### main.py Güncellemesi ✅
- [x] Auth ve webhooks router'ları eklendi: `/auth`, `/webhooks`
- [x] Version → `"2.0.0"` (app + `/health`)

### Frontend (`frontend/app/admin/`) ✅
- [x] `AdminClient.tsx` — iki bölüm: API Keys + Webhooks
  - **Keys:** key oluştur (isim + tier), key tablosu (prefix/tier/limit/status), revoke; key 1 kez gösterilir + kopyala; usage lookup paneli
  - **Webhooks:** URL + event checkbox'ları + provider filtre + severity + secret; webhook tablosu, genişleyebilir delivery log, Test/Delete butonları
- [x] `page.tsx` — Suspense wrapper + metadata
- [x] `frontend/lib/api.ts` — auth + webhook metodları & tipleri (DELETE + key-header helper'ları)
- [x] `frontend/components/Nav.tsx` — `{ href: "/admin", label: "⚙️ Admin" }` eklendi

### Test & Build ✅
- [x] `tests/test_auth_keys.py` (9 test) + `tests/test_webhooks_store.py` (8 test) — izole DB
- [x] Tüm suite yeşil (63 test), canlı endpoint entegrasyon testi geçti
- [x] `next build` temiz (TypeScript + ESLint)

### v2.0.1 — Webhook event tetikleyicileri bağlandı ✅
- [x] `src/monitor/runner.py` → `emit_webhooks()`: değişiklik tespitinde `new_prompt` (is_new) /
      `updated_prompt` ateşler — fire-and-forget, monitor run'ını asla kırmaz, lazy import
- [x] `src/api/routes/scan.py` → HIGH/CRITICAL taramada `high_threat` ateşler (score 0-1 ile filtrelenir)
- [x] `tests/test_webhook_triggers.py` (6 test) → toplam 69/69 yeşil
- [x] Version → `2.0.1`

### Kalan (v2.1'e devredildi)
- [x] **(v2.1.0)** Submission approve/reject HTTP API + onayda `new_prompt` dispatch — bkz. v2.1 bölümü
- [ ] Korumalı endpoint'lere `Depends(auth_optional)` uygula (opt-in rate limiting yaygınlaştır)

---

## v2.1 — Contributor Sistemi + Gelişmiş Hall of Fame ✅ *(Moderation ✅ + Contributors ✅ + Hall of Fame ✅)*

**Hedef:** Topluluk katılımını ölçülebilir kıl, katkıda bulunanları ödüllendir.

### Contributor Sistemi ✅ *(v2.1.1)*
- [x] `src/community/contributors.py` — community.db (submission/verification/comment) + git log aggregation
  - Skorlama: onaylı gönderim ×10, doğrulama ×3, yorum ×1, commit ×2; `@` normalize
  - `ContributorProfile` dataclass + `ContributorsDB.leaderboard()/stats()`
- [x] `GET /community/contributors?limit&include_git` — sıralanmış leaderboard + stats
- [x] `CONTRIBUTORS.md` — `scripts/contributors.py` ile otomatik üretilir (+ `--print`, `--no-git`)
- [x] Frontend `/community` → **Contributor Leaderboard** bölümü (madalya + skor tablosu)

### Gelişmiş Hall of Fame ✅ *(v2.1.2)*
- [x] `most_commented` — en çok yorumlanan prompt (CommentsDB.most_commented)
- [x] `most_discussed` — comment + verification toplamı en yüksek (`_most_discussed`)
- [x] `recently_changed` — son 30 günde en çok monitor değişikliği (dosya bazlı, monitor.db)
- [x] Temizlik: `hall_of_fame.py`'deki ölü `generate_contributors()` kaldırıldı (→ `contributors.py`)
- [ ] (sonraki) Hall of Fame'de kategori filtresi (dropdown)
- [ ] (sonraki) Aylık "Featured Prompt" — community vote (voting sistemi gerekir)

### Proof Verification UI
- [ ] Prompt sayfasında proof block'u görsel olarak render et
  - `EXTRACTION_PROOF` bloğu varsa yeşil badge + açılır detay
  - sha256 hash dosya içeriğiyle karşılaştırılır, uyuşmazsa ⚠️
- [ ] Extraction method badge'leri: `direct_access` / `api_leak` / `jailbreak` / `public`
- [ ] "Proof missing" uyarısı + EXTRACTION_PROOF template linki

### Submission Admin Paneli ✅ *(v2.1.0)*
- [x] `/admin` → **Submission Queue** bölümü — pending/approved/rejected/all filtreli liste + stat kartları
- [x] Her pending submission için approve (diske yaz + `new_prompt` webhook) / reject butonları
- [x] `POST /submit/{id}/approve` + `POST /submit/{id}/reject` — `writer.py` mantığı HTTP'ye açıldı
- [x] `GET /submit/meta/providers` — zaten mevcuttu
- [ ] (sonraki) İçerik preview + inline validation sonucu modal'ı

---

## v2.2 — Embedding Yükseltme + Performance 📋 *(tarihsel plan — bkz. Güncel Durum)*

**Hedef:** Arama kalitesini gerçek transformer embedding ile artır, caching ekle.

### Gerçek Transformer Embedding
- [ ] `sentence-transformers/all-MiniLM-L6-v2` entegrasyonu
  - PyTorch wheel mevcut olduğunda drop-in swap (Embedder arayüzü aynı)
  - 384-dim dense vektör — LSA'dan belirgin kalite artışı
  - GPU destekli batch inference (opsiyonel)
- [ ] Persistent vektör cache — embedding'leri SQLite'a serialize et
  - İlk çalışmada fit et, sonraki çalışmalarda yükle (startup süresi 5s → <1s)

### pgvector (Opsiyonel)
- [ ] `docker-compose.yml`'e PostgreSQL + pgvector servisi
- [ ] HNSW index ile ANN search — 10k+ prompt destekleme
- [ ] SQLite → PostgreSQL migration scripti (backwards compatible)

### Redis Cache
- [ ] `GET /search/` sonuçları 60s TTL ile cache
- [ ] `GET /analysis/compare` sonuçları 5dk TTL
- [ ] Cache hit/miss header: `X-Cache: HIT | MISS`
- [ ] `docker-compose.yml`'e Redis servisi

### Boolean Search
- [ ] `violence AND restrictions NOT persona` operatör desteği
- [ ] Tokenizer: AND / OR / NOT / parenthesis
- [ ] `src/search/query_parser.py` — AST + executor

---

## v3.0 — Platform: Kullanıcı Hesapları + Akademik API 📋 *(tarihsel plan — bkz. Güncel Durum)*

**Hedef:** Sürdürülebilir, topluluk odaklı, araştırmacı dostu açık platform.

### Kullanıcı Hesapları (OAuth2)
- [ ] `src/users/` modülü — OAuth2: GitHub + Google
- [ ] Kullanıcı profili: katkı sayısı, doğrulama sayısı, rozet, tier
- [ ] Kişisel koleksiyonlar: "İzleme listeme ekle", değişiklik bildirimi al
- [ ] Özel notlar: extraction notları (sadece sahibine görünür)
- [ ] `frontend/app/profile/` — kullanıcı sayfası

### Akademik API
- [ ] Akademik tier: sınırsız RPM, bulk endpoint'ler, veri dump'ları
- [ ] `POST /auth/academic-apply` — başvuru formu + e-posta doğrulama
- [ ] Bulk export: `GET /export/all.jsonl`, `GET /export/{provider}.zip`
- [ ] Citation formatı: `SHADOWPROMPT (2026). {Provider} {Model}. Retrieved {date}.`
- [ ] DOI entegrasyonu (Zenodo)

### Gizlilik Modu
- [ ] Private submission: hash public, içerik özel
- [ ] Zaman kilitli açıklama: "30 gün sonra public ol"
- [ ] Güvenli deletion: 24 saat sonra kalıcı sil

### Çok Dilli Destek
- [ ] Dil tespiti: `langdetect` ile otomatik
- [ ] `?lang=tr` filtresi arama ve listeleme endpoint'lerinde
- [ ] Çok dilli embedding: `paraphrase-multilingual-MiniLM-L12-v2`
- [ ] UI: dil badge'leri prompt kartlarında

### Altyapı Ölçeklendirme
- [ ] Stateless API — horizontal scaling hazır
- [ ] Prometheus + Grafana: latency, error rate, cache hit
- [ ] Alerting: p99 > 2s, error rate > 1%
- [ ] CDN (Cloudflare) — statik dosyalar
- [ ] GDPR: kullanıcı verisi silme endpoint'i
- [ ] `SECURITY.md` — responsible disclosure policy

---

## v3.1 — Araştırma Araçları 📋 *(tarihsel plan — bkz. Güncel Durum)*

**Hedef:** SHADOWPROMPT'u akademik AI güvenlik araştırmalarının merkezi yap.

### Benchmark Dataset
- [ ] Açık araştırma dataseti: promptlar + kategoriler + metaveriler
- [ ] Hugging Face dataset yayını: `shadowprompt/system-prompts`
- [ ] Format: JSON Lines `{provider, model, date, content, categories, injection_score}`
- [ ] Versiyonlu release'ler: `v1.0-2026-Q1`, `v1.1-2026-Q2`
- [ ] PyPI yayını: `pip install shadowprompt`

### Haftalık Analiz Raporları
- [ ] Otomatik haftalık rapor: "Bu hafta değişen promptlar ve analizi"
  - PDF + HTML export
  - Otomatik GitHub Discussion post
- [ ] "Tarihsel Özgürlük Endeksi": her provider için kısıtlama eğrisi
- [ ] "Jailbreak Direnci Skoru": hangi model ne kadar dirençli?

### Forensics Modu
- [ ] Prompt provenance tracing: bir direktifin hangi versiyonda eklendiğini bul
  ```bash
  python scripts/trace.py "Do not discuss weapons" OPENAI
  # → İlk görüldüğü: ChatGPT-4o_2024-11-15.txt
  ```
- [ ] Cross-provider direktif tespiti: aynı kural birden fazla şirkette var mı?
- [ ] "Direktif klonlama" skoru — provider'lar birbirinden kopyalıyor mu?

### Red Team Tooling (Araştırma Amaçlı)
- [ ] `src/redteam/` modülü — sadece akademik hesap sahiplerine açık
  - Bilinen jailbreak pattern'leri koleksiyonu (savunma amaçlı)
  - "Bu prompt bu saldırıya karşı dayanıklı mı?" test framework
  - Responsible use gate: araştırmacı hesap zorunlu

---

## Teknik Borç & Sürekli İyileştirme

Her sürümde paralel devam eden çalışmalar:

### Test Kalitesi
- [ ] Coverage hedefi: %90+ (mevcut: ~%85)
- [ ] Property-based testing: `hypothesis` ile edge case bulma
- [ ] Integration testleri: gerçek dosyalarla end-to-end
- [ ] Load testing: `locust` ile API dayanıklılık testi

### Kod Kalitesi
- [ ] `ruff` linter + `black` formatter — pre-commit hook
- [ ] `mypy` type checking — strict mode
- [ ] `bandit` güvenlik analizi — CI'da zorunlu
- [ ] `dependabot` haftalık dependency PR'ları

### Hardcoded Path Sorunu
- [ ] `BASE = Path(...)` satırını tüm modüllerde ortam değişkenine taşı:
  ```python
  BASE = Path(os.environ.get("SHADOWPROMPT_BASE", "/default/path"))
  ```
  Etkilenen: `src/api/routes/search.py`, `src/monitor/runner.py`, ve 10+ diğer dosya

### Dokümantasyon
- [ ] Her endpoint için örnek istek/yanıt (Swagger description'larına)
- [ ] Araştırmacı kılavuzu: "Nasıl sistem promptu extraction yapılır?"
- [ ] Türkçe README

---

## Başarı Metrikleri

| Metrik | v1.x (Mevcut) | v2.x Hedef | v3.x Hedef |
|--------|--------------|-----------|-----------|
| Provider sayısı | ~25 | 50 | 100+ |
| Prompt dosyası | ~70 | 200+ | 500+ |
| API endpoint | 30+ | 40+ | 60+ |
| GitHub yıldız | — | 1,000+ | 5,000+ |
| Aylık API isteği | — | 10,000 | 500,000 |
| Test coverage | ~%85 | %90 | %95 |
| API p99 latency | — | <500ms | <200ms |
| Aktif katkıcı | 1 | 20+ | 100+ |

---

## Sürüm Takvimi

| Sürüm | Durum | Kilit Özellik |
|-------|-------|--------------|
| v2.0 | ✅ Tamamlandı | API auth, rate limiting, webhook, admin panel |
| v2.1 | 📋 Sırada | Contributor sistemi, Hall of Fame+, Proof UI |
| v2.2 | 📋 Sırada | Transformer embedding, Redis cache, boolean search |
| v3.0 | 📚 tarihsel | OAuth2, akademik API, çok dilli, altyapı |
| v3.1 | 📚 tarihsel | Benchmark dataset, haftalık rapor, forensics |

---

*— zencefilefendi 🫚 | 2026*
