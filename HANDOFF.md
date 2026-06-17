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

### 5. Kritik hardcoded path
`src/` altındaki tüm Python modüllerinde şu satır var:
```python
BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")
```
**Yeni bilgisayarda bu path'i güncelle!** Etkilenen dosyalar:
```
src/api/routes/search.py
src/monitor/runner.py
src/analysis/categorizer.py
src/analysis/comparator.py
src/analysis/trends.py
src/community/comments.py
src/community/proof.py
src/community/verification.py
src/community/hall_of_fame.py
src/submit/validator.py
src/submit/queue.py
src/submit/writer.py
src/export/exporter.py
```
Hepsini tek seferde değiştirmek için:
```bash
grep -rl 'CL4R1T4S-main' src/ | xargs sed -i '' 's|/Users/dizdarnet/Desktop/CL4R1T4S-main|/YENİ/PATH/BURAYA|g'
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

Tüm branch'ler main'e merge edildi. Git history temiz.

---

## Mevcut API Endpoint Listesi (v1.9)

```
GET  /health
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
GET  /export/formats
GET  /export/stats
GET  /export/preview
GET  /export/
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

---

## Bir Sonraki Versiyon: v2.0

**Konu:** API Key Auth + Rate Limiting + Webhook sistemi + Admin Panel

**Worktree:** `.worktrees/v2.0-auth/` (**HENÜZ TAMAMLANMADI**)
**Branch:** `feature/v2.0-auth` (açıldı ama commit yok)

### v2.0 için yapılacaklar:

#### Backend (src/auth/ — KISMEN YAZILDI)
- [x] `src/auth/__init__.py`
- [x] `src/auth/keys.py` — API key oluştur/doğrula/listele/iptal et, SHA-256 hash, tier sistemi
- [x] `src/auth/middleware.py` — FastAPI dependency, rate limiting (anon: 10rpm, free: 60rpm, research: 600rpm)
- [ ] `src/api/routes/auth.py` — `POST /auth/register`, `GET /auth/keys`, `DELETE /auth/keys/{id}`, `GET /auth/usage`

#### Webhook (src/webhooks/ — KISMEN YAZILDI)
- [x] `src/webhooks/__init__.py`
- [x] `src/webhooks/store.py` — SQLite, register/list/delete, delivery log
- [x] `src/webhooks/dispatcher.py` — background thread, 3 retry exponential backoff, HMAC imzalama
- [ ] `src/api/routes/webhooks.py` — `POST /webhooks`, `GET /webhooks`, `DELETE /webhooks/{id}`, `GET /webhooks/{id}/deliveries`

#### main.py güncellemesi
- [ ] Auth ve webhooks router'larını ekle
- [ ] Version → "2.0.0"

#### Frontend
- [ ] `frontend/app/admin/page.tsx` — API key yönetimi (create/list/revoke), webhook kayıt
- [ ] `frontend/lib/api.ts` — auth ve webhook endpoint'leri
- [ ] `frontend/components/Nav.tsx` — `{ href: "/admin", label: "⚙️ Admin" }` ekle

#### ROADMAP.md
- [ ] v2.0 bölümünü detaylandır ve checkbox'ları doldur

### v2.0 Başlangıç Noktası (worktree'de yarım kalan dosyalar):

**`.worktrees/v2.0-auth/src/auth/keys.py`** — Tamamlandı:
- `create_key(name, tier)` → `(raw_key, ApiKey)`
- `verify_key(raw)` → `Optional[ApiKey]`
- `list_keys()`, `revoke_key(key_id)`, `usage_stats(key_id)`, `log_request(key_id, endpoint)`
- SQLite: `api_keys` + `usage_log` tabloları (auth.db)

**`.worktrees/v2.0-auth/src/auth/middleware.py`** — Tamamlandı:
- `auth_optional` dependency → rate limit uygular, Optional[ApiKey] döner
- `auth_required` dependency → 401 fırlatır eğer key yoksa
- Anonim için IP bazlı in-memory sliding window

**`.worktrees/v2.0-auth/src/webhooks/store.py`** — Tamamlandı:
- `register(url, events, provider_filter, severity_threshold, secret, key_id)`
- `matching_webhooks(event, provider, score)` — hangi webhook'lar tetiklenmeli
- `get_deliveries(webhook_id)` — delivery geçmişi
- SQLite: `webhooks` + `deliveries` tabloları (webhooks.db)

**`.worktrees/v2.0-auth/src/webhooks/dispatcher.py`** — Tamamlandı:
- `dispatch_event(event, payload, provider, score)` — background thread'de fire-and-forget
- 3 retry: 2s, 4s, 8s exponential backoff
- HMAC-SHA256 imzalama (secret varsa `X-SHADOWPROMPT-Signature` header)

---

## Sık Karşılaşılan Hatalar

### FastAPI route ordering
`/prompts/stats` gibi sabit endpoint'ler, `/{provider}/{filename}` gibi path parametrelerinden
**ÖNCE** tanımlanmalı. Aksi takdirde FastAPI "stats" string'ini `provider` parametresi olarak yakalar.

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

*Son güncelleme: Haziran 2026 — v1.9 tamamlandı, v2.0 başladı.*
