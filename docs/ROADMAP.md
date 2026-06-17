# SHADOWPROMPT — Geliştirme Yol Haritası

> **Vizyon:** Dünyadaki her AI sisteminin sistem promptunu, gerçek zamanlı diff takibi, semantik arama, güvenlik analizi ve açık API ile herkesin erişebileceği bir şeffaflık platformunda toplamak.

---

## Tamamlanan — v1.0 (Haziran 2026)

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

### Dokümantasyon
- [x] Kapsamlı README (hızlı başlangıç, endpoint referansı, Python SDK örnekleri)
- [x] CONTRIBUTING.md, ARCHITECTURE.md, ROADMAP.md

---

## v1.1 — Arama Kalitesi ✅ *(Tamamlandı: Haziran 2026)*

**Hedef:** TF-IDF'den gerçek transformer embedding'e geçiş + gelişmiş filtreleme.

### Embedding Yükseltme
- [x] LSA Embedder: TF-IDF + Truncated SVD (scipy) → 256-dim dense vektör
  - `src/search/embedder.py` — sentence-transformers arayüzü korundu (drop-in swap)
  - Corpus-fitted IDF + SVD basis — flat TF-IDF'den semantik olarak üstün
  - > sentence-transformers/all-MiniLM-L6-v2: PyTorch x86_64/Python 3.13 wheel yok → pgvector ile birlikte v1.1.1'e ertelendi
- [ ] `pgvector` PostgreSQL extension ile persistent vektör store *(v1.1.1)*
  - SQLite'tan pg migration scripti
  - `docker-compose.yml`'e `postgres` servisi ekle
  - ANN (HNSW index) ile 10k+ doküman destekleme

### Chunk-Level Indexing
- [x] 512 token sliding window chunker — `src/search/chunker.py`
  - `PromptChunk(entry, chunk_idx, text, token_start, token_end)` modeli
  - `highlight(context=40)` — excerpt preview
- [x] Multi-chunk retrieval: `max_chunks_per_entry` de-duplication
- [x] `ChunkSearchEngine` — chunk bazlı index + cosine similarity

### Gelişmiş Filtreleme
- [x] `/search/?q=...&provider=OPENAI&after=2025-01-01&min_words=100`
- [x] Fuzzy match: `rapidfuzz` partial_ratio + token_set_ratio (typo tolerant)
- [ ] Boolean operatörler: `violence AND restrictions NOT persona` *(v1.2)*

### Performans
- [x] FastAPI lifespan event ile startup cache warm-up — 62 prompt, 867 chunk
- [x] `tqdm` progress bar: chunking + embedding aşamaları
- [ ] Redis cache: sık sorgular için 60s TTL *(v1.2)*

### Yeni dosyalar (v1.1)
- `src/search/embedder.py` — LSA embedder (yeniden yazıldı)
- `src/search/chunker.py` — sliding window chunker
- `src/search/chunk_search_engine.py` — chunk-aware search engine
- `src/search/filters.py` — SearchFilter + apply_filters + fuzzy_search
- `src/api/routes/search.py` — tüm filtreler + fuzzy + highlight
- `src/api/main.py` — lifespan warm-up + tqdm

### Test kapsamı (v1.1 eklenenler)
- `tests/test_embedder_v11.py` — 5 test
- `tests/test_chunker.py` — 6 test
- `tests/test_chunk_search.py` — 5 test
- `tests/test_search_filters.py` — 9 test

---

## v1.2 — Web Arayüzü *(Sprint: 3–4 hafta)*

**Hedef:** Teknik olmayan araştırmacılar, gazeteciler, aktivistler için kullanılabilir UI.

### Frontend Stack
- [x] **Next.js 14** (App Router) + **TypeScript** + CSS Variables dark theme
- [x] `frontend/` dizini — monorepo içinde, API ile aynı Docker Compose ağında
- [x] Karanlık tema varsayılan (hacker aesthetic, konuya uygun)

### Ana Sayfalar
- [x] **`/`** — Dashboard
  - Provider grid: logo, isim, dosya sayısı, son güncelleme tarihi
  - "Son eklenenler" akışı (last 8 prompts)
  - Toplam istatistik: X provider, Y prompt, Z kelime, indexed chunks

- [x] **`/search`** — Semantik Arama
  - Gerçek zamanlı arama (debounce 300ms)
  - Provider dropdown filtresi, fuzzy toggle
  - Sonuçlarda alakalı chunk highlight
  - "Bu promptu göster" → `/prompt/{provider}/{file}` sayfası

- [x] **`/prompt/{provider}/{file}`** — Prompt Detay
  - Tam içerik, satır numaralı syntax display
  - Meta: extraction date, word count, hash, provider
  - "Kopyala" (clipboard API), "Ham indirme" butonları
  - Hızlı linkler → `/diff` ve `/scan`

- [x] **`/diff`** — Karşılaştırma
  - İki dosya yolu girişi, otomatik içerik fetch
  - Satır bazlı diff, renkli görünüm (+ yeşil, - kırmızı)
  - Severity gauge (0.0–1.0 bar)
  - `?left=...` query param ile deeplinking

- [x] **`/providers/{provider}`** — Provider Detay
  - Tüm dosyalar, tarih sıralı
  - Toplam kelime sayısı, son güncelleme tarihi

- [x] **`/scan`** — Güvenlik Tarayıcı
  - Dosya yolu veya metin yapıştır → injection analizi
  - Threat level badge, detected signals listesi
  - File mode: API'den içerik çekip tarar

### UI Bileşenler
- [x] `ProviderCard` — provider color map + istatistik
- [x] `DiffViewer` — unified diff, satır renkli, severity bar
- [x] `ThreatBadge` — SAFE/LOW/MEDIUM/HIGH/CRITICAL renk kodlu
- [x] `PromptPreview` — dosya yolu → provider/file linki
- [x] `SearchBar` — instant search, keyboard shortcut (`/` veya `Cmd+K`)

### Docker
- [x] `frontend/Dockerfile` — Next.js standalone production build
- [x] `docker-compose.yml` — api + frontend servisleri, healthcheck, network

---

## v1.3 — Otomatik İzleme *(Sprint: 2 hafta)*

**Hedef:** AI şirketleri sistem promptlarını güncellediğinde otomatik yakala.

### Scraper Altyapısı
- [x] `src/monitor/scraper.py` — `BaseScraper` ABC + `ScrapedPrompt` dataclass
  - `src/monitor/providers.py` — OpenAI, Anthropic, xAI, Google, Cursor, Windsurf, Perplexity subclass'ları
  - Rate limiting (exponential backoff), retry (3 deneme), `robots.txt` uyumu
  - User-agent: `SHADOWPROMPT-Monitor/1.3`
- [ ] Headless browser desteği (Playwright) — JavaScript rendered sayfalar *(v1.3.1)*
- [x] Scraper sonuçları → `version_tracker.record()` → diff → değişiklik varsa `ChangeRecord` üret

### Runner & CLI
- [x] `src/monitor/runner.py` — `MonitorRunner`: tüm scraperları çalıştırır, değişiklikleri SQLite'a yazar
- [x] `src/monitor/runner.py` — `MonitorDB`: `monitor_runs` + `monitor_changes` tabloları
- [x] `scripts/monitor.py` — CLI: `run`, `status` subcommand'ları

### GitHub Automation
- [x] `.github/workflows/monitor.yml` — haftalık cron (`0 9 * * 1`) + `workflow_dispatch`
  - Değişiklik varsa: yeni branch aç, dosyayı commit et, PR oluştur (`gh pr create`)
  - PR body'ye: diff stat, tarih metadata
- [x] PR label: `auto-detected`
- [x] Discord webhook bildirimi PR oluşturulduğunda

### Bildirimler
- [x] Discord webhook: `DiscordNotifier` — embed formatında, severity renkli
- [x] Slack webhook: `SlackNotifier` — basit text formatı
- [ ] Email özet: haftalık digest (SendGrid veya SMTP) *(v1.3.1)*
- [x] RSS feed: `GET /feed.xml` — Atom 1.0, Feedly/Inoreader uyumlu

### Monitoring Dashboard
- [x] `GET /monitor/status` — per-provider durum + son çalışmalar
- [x] `GET /monitor/history?days=30` — son N günde tespit edilen değişiklikler
- [x] `GET /feed.xml` — Atom RSS feed
- [x] Frontend `/monitor` sayfası — scraper status, run history, change feed

---

## v1.4 — Gelişmiş Analiz *(Tamamlandı)*

**Hedef:** Promptları anlamak, kategorize etmek, karşılaştırmak.

### Otomatik Kategori Tespiti
- [x] `src/analysis/categorizer.py` — kural tabanlı 8-kategori scorer
  - [x] **`safety_restrictions`**: şiddet, silah, zararlı içerik, intihar, uyuşturucu
  - [x] **`persona_definition`**: kimlik ("you are X"), karakter sınırları
  - [x] **`tool_use`**: araç çağrısı, API, fonksiyon, code execution
  - [x] **`memory_policy`**: konuşma geçmişi, bellek yönetimi, user context
  - [x] **`output_format`**: markdown, uzunluk, dil, yanıt yapısı
  - [x] **`political_framing`**: tarafsızlık talepleri, hassas konular
  - [x] **`copyright`**: telif hakkı, içerik kısıtlamaları
  - [x] **`jailbreak_resistance`**: manipulation önleme, prompt injection savunması
- [x] Her prompt için kategori skoru (0.0–1.0) + excerpt + matched signals
- [x] `GET /analysis/categories/{provider}/{file}` endpoint'i

### Provider Karşılaştırma
- [x] `src/analysis/comparator.py` — `ProviderComparator`
  - [x] Tüm prompt dosyalarını kategorize edip ortalama alır
  - [x] Delta tablosu + otomatik insight cümlesi
  - [x] Radar chart verisi (SVG renderer frontend'de sıfır bağımlılıkla)
- [x] `GET /analysis/compare?a=OPENAI&b=ANTHROPIC` endpoint'i
- [x] `GET /analysis/profiles` — tüm provider'ların profil tablosu

### Zaman Serisi Analizi
- [x] `src/analysis/trends.py` — `TrendAnalyzer`: versions.db'den aylık skor
- [x] `GET /analysis/trends/{provider}?category=&months=` endpoint'i
- [x] Frontend sparkline + yön göstergesi (artıyor/azalıyor/sabit)

### Frontend `/analysis`
- [x] 3 tab: Genel Bakış (radar grid) | Karşılaştır (radar + delta) | Trendler (sparkline)
- [x] Saf SVG radar chart — sıfır harici bağımlılık
- [x] Tüm provider'ları gösteren kategori heat-map tablosu
- [x] Nav'a 🔬 Analysis linki eklendi

### Gelecek versiyonlara ertelendi
- [ ] Bias & Framing Tespiti *(v2.0)*
- [ ] Extraction Quality Score *(v2.0)*

---

## v1.6 — Topluluk & Doğrulama *(Tamamlandı)*

**Hedef:** Güven ve topluluk üzerine inşa — satır yorumları, extraction proof ve verification badge sistemi.

### Satır Bazlı Yorum Sistemi
- [x] `src/community/comments.py` — `CommentsDB` (SQLite), `COMMENT_TYPES = {observation, concern, question, verified}`
- [x] `POST /community/comments` — yorum ekle (line_number, author, type, upvotes)
- [x] `GET /community/comments/{file}` — dosya yorumlarını getir
- [x] `POST /community/comments/{id}/upvote` — upvote
- [x] Frontend: satır hover'da yorum bubble (PromptComments.tsx)
- [x] "+ Comment" formu — satır no. seçimi ile

### Extraction Proof Sistemi
- [x] `src/community/proof.py` — `<!-- EXTRACTION_PROOF … -->` HTML comment parser
- [x] `ProofRecord` dataclass: date, method, platform, model_version, contributor, sha256, notes, verified
- [x] `GET /community/proof/{file}` endpoint'i
- [x] `proof_template()` — yeni proof bloğu üretici

### Topluluk Doğrulama
- [x] `src/community/verification.py` — `VerificationDB`, UNIQUE(file_path, verifier)
- [x] `POST /community/verify` — doğrulama gönder (confirms / conflicts)
- [x] `GET /community/verify/{file}` — badge + summary (✓1 ✓2 ✓5+ veya ⚠conflict)
- [x] Frontend: "✓ Verify" formu prompt sayfasında

### Hall of Fame
- [x] `src/community/hall_of_fame.py` — `build_hall_of_fame()` (longest, most_restricted, jailbreak_proof, most_verified)
- [x] `GET /community/hall-of-fame` — JSON + Markdown formatları
- [x] `render_markdown()` + `generate_contributors()` (git log'dan)
- [x] Frontend: `/community` sayfası — Hall of Fame + recent comments + most verified

### Community API & Frontend
- [x] `src/api/routes/community.py` — 8 endpoint (comments, verify, proof, hall-of-fame, stats)
- [x] API versiyonu: 1.6.0
- [x] `GET /community/stats` — toplam yorum, dosya, yazar, tip dağılımı
- [x] `frontend/app/community/` — CommunityClient.tsx + page.tsx
- [x] Nav: "🏆 Community" linki eklendi

---

## v1.7 — Gelişmiş Arama UI + Provider Dashboard *(Tamamlandı: Haziran 2026)*

**Hedef:** Arama arayüzünü sidebar filtrelerle güçlendir, provider sayfalarını zenginleştir, ana sayfa dashboard'u iyileştir.

### Gelişmiş Arama UI
- [x] `SearchClient.tsx` tam refactor — 2 kolonlu sidebar layout
- [x] Sidebar filtre paneli: provider dropdown, after/before date, min_words slider, fuzzy toggle
- [x] URL sync: `?q=&provider=&fuzzy=&after=&before=&min_words=`
- [x] Sonuç kartları: `MatchTypeBadge` (SEMANTIC/FUZZY), `ScoreBar`, `ProviderChip`
- [x] Highlight snippet içinde sorgu kelimelerini `<mark>` ile vurgula
- [x] "Copy" ve "→ Diff" aksiyon butonları
- [x] Loading skeleton, empty state ipucu
- [x] `frontend/lib/providerColors.ts` — paylaşımlı renk modülü
- [x] `search/page.tsx` Suspense wrapper

### Provider Dashboard
- [x] `/providers` — YENİ: tüm provider grid sayfası
- [x] `/providers/[provider]` refactor: kategori skor barları, word count bar, verification badge, sort toggle, compare linki
- [x] Nav'a "Providers" linki eklendi

### Ana Sayfa İyileştirme
- [x] `QuickSearchForm.tsx` — hero altına hızlı arama
- [x] Stats grid 6 kart: New (7d) ve Comments eklendi
- [x] "✓ Most Verified" section — community API'den
- [x] Provider grid "All providers →" linki

### Backend
- [x] `GET /prompts/stats` endpoint — aggregate istatistikler
- [x] `GET /prompts/` sort + pagination desteği
- [x] API versiyonu: 1.7.0

---

## v1.8 — Prompt Submission Pipeline *(Tamamlandı: Haziran 2026)*

**Hedef:** Topluluk üyelerinin yeni sistem promptlarını gönderebileceği tam bir pipeline.

### Backend (`src/submit/`)
- [x] `validator.py` — duplicate hash check, word count, format, placeholder tespiti, proof varlığı
- [x] `queue.py` — `SubmissionQueue` (SQLite), UNIQUE(content_hash), pending/approved/rejected statüler
- [x] `writer.py` — `approve_submission()` dosyayı diske yazar, `reject_submission()` DB günceller

### API (`src/api/routes/submit.py`)
- [x] `POST /submit/validate` — dry-run validasyon
- [x] `POST /submit/` — yeni prompt gönder, queue'ya ekle
- [x] `GET /submit/{id}` — submission durumunu sorgula
- [x] `GET /submit/queue` — queue listesi (?status=&provider= filtreli)
- [x] `GET /submit/queue/stats` — pending/approved/rejected sayıları
- [x] API versiyonu: 1.8.0

### Frontend (`frontend/app/submit/`)
- [x] `SubmitClient.tsx` — Form → Preview → Submitting → Success/Error akışı
- [x] Provider dropdown + custom provider, auto filename generator
- [x] EXTRACTION_PROOF template inserter
- [x] Live "Quick Validate" butonu
- [x] Preview: validation card + metadata + content preview
- [x] Nav'a "📤 Submit" linki

### CLI (`scripts/submit.py`)
- [x] `validate`, `queue`, `stats`, `approve`, `reject`, `show` komutları

---

## v1.9 — Export & Batch Download *(Tamamlandı: Haziran 2026)*

**Hedef:** Araştırmacılar ve veri analistleri için tam prompt dataset'ini farklı formatlarda dışa aktarma.

### Backend (`src/export/`)
- [x] `exporter.py` — `_load_entries()` (provider/date/word filtre), 5 format desteği
  - [x] `json` — tam içerik, liste formatı
  - [x] `jsonl` — her satır bir JSON, büyük dataset için
  - [x] `csv` — metadata only (içerik hariç)
  - [x] `csv_full` — metadata + içerik
  - [x] `markdown` — provider'a göre gruplu, 8000-karakter truncation

### API (`src/api/routes/export.py`)
- [x] `GET /export/formats` — desteklenen format listesi
- [x] `GET /export/stats` — indirmeden önce count/words/providers özeti
- [x] `GET /export/preview` — ilk 20 kayıt metadata preview (içeriksiz)
- [x] `GET /export/` — asıl indirme, `Content-Disposition: attachment`, `X-Entry-Count` header
- [x] API versiyonu: 1.9.0

### Frontend (`frontend/app/export/`)
- [x] `ExportClient.tsx` — 2 kolonlu panel
  - [x] Format radio butonları: json/jsonl/csv/csv_full/markdown
  - [x] `include_content` toggle (JSON/JSONL için)
  - [x] Date, provider, word count filtreler
  - [x] Download butonu: `fetch → blob → createObjectURL → <a>.click()`
  - [x] "Copy API URL" butonu
  - [x] Sağ panel: 4 stat kartı, provider breakdown, 10-satır preview tablo
- [x] Nav'a "📦 Export" linki eklendi

### CLI (`scripts/export.py`)
- [x] `formats` — desteklenen formatları listele
- [x] `stats` — filtre sonucu kaç kayıt
- [x] `export --fmt --provider --after --before --min-words --max-words --out` — dışa aktar

---

## v2.0 — İleri Analiz & Topluluk *(Sprint: 4–6 hafta)*

---

## v2.1 — Genişletilmiş Topluluk *(Sprint: 3–4 hafta)*

**Hedef:** Topluluk sistemini daha da büyüt.

### Contributor Sistemi
- [ ] `CONTRIBUTORS.md` — otomatik oluştur (git log'dan), `/community/contributors` endpoint
- [ ] GitHub contributor stats sayfası entegrasyonu
- [ ] Top contributors leaderboard

### Gelişmiş Hall of Fame
- [ ] Aylık community vote sistemi
- [ ] `most_commented` ve `most_discussed` kategorileri
- [ ] `/community/hall-of-fame` sayfasında kategori filtreleme

### Proof Verification UI
- [ ] Proof block'unu prompt sayfasında görsel olarak göster
- [ ] sha256 hash uyuşmazlık uyarısı
- [ ] Extraction method badge'leri

---

## v1.5 — MCP Server & Python SDK *(Tamamlandı)*

**Hedef:** SHADOWPROMPT'u AI araçlarına entegre et — Claude Code, Cursor, Windsurf, Cline.

### MCP Server (`src/mcp/`)
- [x] `src/mcp/server.py` — JSON-RPC 2.0 over stdio, MCP 2024-11-05 spec uyumlu
  - [x] Tool: `search_prompts(query, top_k, provider, fuzzy)`
  - [x] Tool: `get_prompt(provider, filename)`
  - [x] Tool: `diff_prompts(old_content, new_content)`
  - [x] Tool: `scan_for_injection(text)`
  - [x] Tool: `get_categories(provider, filename)`
  - [x] Tool: `compare_providers(provider_a, provider_b)`
  - [x] Tool: `list_providers()`
- [x] `src/mcp/tools.py` — lazy-loaded singleton backend wiring
- [x] `src/mcp/__main__.py` — `python -m src.mcp` entrypoint
- [x] `scripts/mcp_server.py` — standalone entrypoint script
- [x] `mcp.json` — plug-and-play config for Claude Code / Cursor / Cline

### Python SDK (`src/shadowprompt.py`)
- [x] `ShadowPrompt` class — HTTP client wrapping all REST endpoints
- [x] Typed dataclass return types: `SearchResult`, `PromptDetail`, `DiffResult`, `ScanResult`, `CategoryResult`, `CompareResult`, `TrendResult`
- [x] Zero extra dependencies — stdlib only (urllib, json)

### Python Paketi (`pyproject.toml`)
- [x] `pyproject.toml` + hatchling build backend
- [x] Console scripts: `shadowprompt-mcp`, `shadowprompt-monitor`
- [x] `pip install .` ile kurulabilir

### Release CI
- [x] `.github/workflows/release.yml` — tag push → wheel build → GitHub Release
- [x] Artifact upload + release notes otomatik oluşturma
- [ ] PyPI yayını *(sonraki sürümde aktifleştirilecek)*

### IDE Entegrasyonu (kurulum)
```bash
# Claude Code
claude mcp add shadowprompt -- python scripts/mcp_server.py

# Cursor / Windsurf / Cline — mcp.json kopyala:
cp mcp.json ~/.cursor/mcp.json
```

---

## v2.0 — API Auth & Webhook Ekosistemi *(Sprint: 3 hafta)*

**Hedef:** SHADOWPROMPT'u production-grade bir platform haline getir.

### Public API Auth
- [ ] API key sistemi: `POST /auth/register` → key al
  - `src/auth/` modülü — JWT veya simple token
  - Rate limiting: anonim 10 req/min, kayıtlı 100 req/min
  - `X-SHADOWPROMPT-KEY: your-key` header
- [ ] API kullanım istatistikleri: `GET /auth/usage`

### Webhook Sistemi
- [ ] Kullanıcı tanımlı webhook'lar:
  - `POST /webhooks` — `{url, events: ["new_prompt", "updated_prompt", "high_threat"]}`
  - Filtreleme: provider, severity threshold
  - Retry logic (3 deneme, exponential backoff)
  - `GET /webhooks/{id}/deliveries` — teslimat geçmişi

### IDE Extensionları
- [ ] **VSCode extension**: side panel + search
- [ ] **JetBrains plugin**

---

## v3.0 — Platform *(Sprint: 8–12 hafta)*

**Hedef:** Sürdürülebilir, topluluk odaklı, araştırmacı dostu açık platform.

### Kullanıcı Hesapları
- [ ] OAuth2 ile giriş: GitHub, Google
- [ ] Kullanıcı profili: katkı sayısı, doğrulama sayısı, rozet
- [ ] Kişisel koleksiyonlar: "İzleme listeme ekle", bildirim al
- [ ] Özel notlar: kendi extraction notlarını kaydet (sadece sana görünür)

### Araştırmacı Erişimi
- [ ] Akademik API: sınırsız, veri dump'ları, özel endpoint'ler
- [ ] Başvuru formu + e-posta doğrulama
- [ ] Bulk export: `GET /export/all.json`, `GET /export/{provider}.zip`
- [ ] Citation formatı: `SHADOWPROMPT (2026). {Provider} {Model} System Prompt. Retrieved {date}.`

### Özel Prompt Yükleme
- [ ] Gizli mod: hash public, içerik özel — "Bu promptu gördüm ama paylaşamıyorum"
- [ ] Zaman kilitli açıklama: "30 gün sonra public ol"
- [ ] Güvenli deletion: 24 saat sonra kalıcı sil

### Çok Dilli Destek
- [ ] Türkçe, Çince, Japonca, Almanca, Fransızca, Arapça promptlar
- [ ] Dil tespiti: `langdetect` ile otomatik
- [ ] Dile göre filtreleme: `/search/?q=...&lang=tr`
- [ ] Embedding: çok dilli model (`paraphrase-multilingual-MiniLM-L12-v2`)

### Altyapı Ölçeklendirme
- [ ] PostgreSQL + pgvector (SQLite'tan migration)
- [ ] Redis cache katmanı (search results, hot prompts)
- [ ] CDN (Cloudflare) — statik dosyalar ve prompt içerikleri
- [ ] Horizontal scaling: API stateless, DB pool
- [ ] Monitoring: Prometheus + Grafana dashboard
  - API latency, search latency, error rate
  - DB query performance
  - Cache hit rate
- [ ] Alerting: p99 latency > 2s, error rate > 1%

### Güvenlik & Compliance
- [ ] Rate limiting per-IP + per-key (Redis token bucket)
- [ ] CORS policy, security headers (Helmet equivalent)
- [ ] Prompt içerik hash'leri ile CSAM ve diğer illegal içerik tespiti
- [ ] GDPR: kullanıcı verisi silme endpoint'i
- [ ] Responsible disclosure policy + `SECURITY.md`

---

## v3.1 — Araştırma Araçları *(Sprint: 4 hafta)*

**Hedef:** SHADOWPROMPT'u akademik AI güvenlik araştırmalarının merkezi yap.

### Karşılaştırmalı Analiz Raporları
- [ ] Otomatik haftalık rapor: "Bu hafta değişen promptlar ve analizi"
  - PDF + HTML export
  - Otomatik Twitter/X thread özeti
- [ ] "Tarihsel Özgürlük Endeksi": her provider için zaman içinde kısıtlama eğrisi
- [ ] "Jailbreak Direnci Skoru": hangi model ne kadar dirençli?

### Benchmark Dataset
- [ ] Açık araştırma dataseti: tüm promptlar + kategoriler + metaveriler
- [ ] Hugging Face dataset yayını: `shadowprompt/system-prompts`
- [ ] JSON Lines format: `{provider, model, date, content, categories, injection_score}`
- [ ] Versiyonlu release'ler: `v1.0-2026-Q1`, `v1.1-2026-Q2`

### Red Team Tooling
- [ ] `src/redteam/` modülü
  - Bilinen jailbreak template'leri koleksiyonu
  - Injection payload generator (araştırma + defense amaçlı)
  - "Bu prompt'a karşı bu saldırı çalışır mı?" test framework
- [ ] Responsible use gate: araştırmacı hesap zorunlu

### Forensics Mode
- [ ] Prompt provenance tracing: bir direktifin hangi versiyonda eklendiğini bul
  ```bash
  python scripts/trace.py "Do not discuss weapons" OPENAI
  # → İlk görüldüğü versiyon: ChatGPT-4o (2024-11-15)
  ```
- [ ] Cross-provider direktif tespiti: aynı kural birden fazla şirkette var mı?

---

## Teknik Borç & Sürekli İyileştirme

Her sürümde paralel çalışan süreçler:

### Test Kalitesi
- [ ] Coverage hedefi: %90+ (şu an %85 tahmini)
- [ ] Property-based testing: `hypothesis` ile edge case bulma
- [ ] Integration testleri: gerçek dosyalarla end-to-end
- [ ] Load testing: `locust` ile API dayanıklılık testi

### Kod Kalitesi
- [ ] `ruff` linter + `black` formatter — pre-commit hook
- [ ] `mypy` type checking — strict mode
- [ ] `bandit` güvenlik analizi — CI'da zorunlu
- [ ] Dependency updates: `dependabot` haftalık PR'lar

### Dokümantasyon
- [ ] API dokümantasyonu: her endpoint için örnek istek/yanıt
- [ ] Video walkthrough: 5 dakikalık "SHADOWPROMPT nedir ve nasıl kullanılır"
- [ ] Araştırmacı kılavuzu: "Nasıl sistem promptu extraction yapılır?"
- [ ] Türkçe README (bu repo Türk geliştiricileri tarafından aktif kullanılıyor)

---

## Başarı Metrikleri

| Metrik | v1.0 | v2.0 Hedef | v3.0 Hedef |
|--------|------|-----------|-----------|
| Provider sayısı | 25 | 50 | 100+ |
| Prompt dosyası | ~70 | 200+ | 500+ |
| GitHub yıldız | — | 1,000+ | 5,000+ |
| Aylık API isteği | — | 10,000 | 500,000 |
| Test coverage | %85 | %90 | %95 |
| API p99 latency | — | <500ms | <200ms |
| Aktif katkıcı | 1 | 20+ | 100+ |

---

## Sürüm Takvimi (Tahmini)

| Sürüm | Hedef Tarih | Kilit Özellik |
|-------|------------|--------------|
| v1.1 | Ağustos 2026 | Gerçek semantic embedding |
| v1.2 | Eylül 2026 | Web arayüzü |
| v1.3 | Ekim 2026 | Otomatik izleme |
| v2.0 | Aralık 2026 | Gelişmiş analiz + kategorizasyon |
| v2.1 | Ocak 2027 | Topluluk özellikleri |
| v2.2 | Şubat 2027 | MCP server + Python paketi |
| v3.0 | Haziran 2027 | Tam platform |

---

## Katkı Çağrısı

Her fazda katkı alınabilecek açık alanlar:

| Alan | Gereken Beceri | Etki |
|------|---------------|------|
| Yeni provider scraper | Python, Playwright | Kapsam genişleme |
| Frontend (Next.js) | TypeScript, React | Erişilebilirlik |
| Embedding kalitesi | ML, NLP | Arama doğruluğu |
| Yorum sistemi | Backend, SQLite | Topluluk |
| MCP server | Python, MCP protokolü | Ekosistem |
| Çok dilli destek | NLP, çeviri | Global erişim |

Issue aç, tartış, PR at.

---

*— zencefilefendi 🫚 | 2026*
