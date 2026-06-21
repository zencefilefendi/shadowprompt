# Mimari Belgesi

## Genel Bakış

SHADOWPROMPT katmanlı bir mimariye sahiptir. v2.x ile kimlik doğrulama,
webhook, topluluk, export, izleme ve gözlemlenebilirlik katmanları eklendi:

```
İstemci (Next.js / curl / SDK)
        │
        ▼
┌──────────────────────────────────────────────────────┐
│ Middleware:  RequestContext → SecurityHeaders → CORS  │  request-ID · log · metrics · header
├──────────────────────────────────────────────────────┤
│ FastAPI routes  —  auth_optional / admin_required gate │  ← Dış erişim
├───────────┬───────────┬───────────┬───────────────────┤
│  search   │   diff    │  security │     analysis      │  ← İş mantığı
│  community│  submit   │  export   │     monitor       │
├───────────┴───────────┴───────────┴───────────────────┤
│ auth (keys/audit) · webhooks (store/dispatch/ssrf)     │  ← Çapraz kesen servisler
├──────────────────────────────────────────────────────┤
│ parsers + models · LSA embedder + chunker              │  ← Veri katmanı
├──────────────────────────────────────────────────────┤
│ SQLite: auth · community · monitor · versions · webhooks│
│ Ham dosyalar (PROVIDER/*.txt *.md *.mkd)               │  ← Veri kaynağı
└──────────────────────────────────────────────────────┘
```

Tüm path yönetimi tek kaynaktan: `src/paths.py` → `PROJECT_ROOT`
(`__file__`'den türetilir, `SHADOWPROMPT_ROOT` ile override edilebilir).

## Modüller

### `src/models/prompt.py` — PromptEntry

Tek bir prompt dosyasının veri modeli.

```python
@dataclass
class PromptEntry:
    provider: str        # "OPENAI"
    model: str           # "ChatGPT-5"
    file_path: str       # "OPENAI/ChatGPT5-08-07-2025.mkd"
    extracted_date: str  # "2025-08-07"
    content: str         # tam metin
    notes: Optional[str]

    @property word_count: int   # len(content.split())
    @property hash: str         # SHA-256[:16]
```

### `src/parsers/file_parser.py` — parse_prompt_file

Dosya yolundan provider/model/tarih otomatik çıkarımı.

- Provider: yolun ilk bileşeni (`OPENAI/...` → `"OPENAI"`)
- Tarih: dosya adındaki `MM-DD-YYYY` pattern'i → `YYYY-MM-DD`
- Model: tarih ve noktalama çıkarıldıktan sonra kalan isim

### `src/diff/` — Diff Katmanı

**`prompt_diff.py`:** `difflib.unified_diff` üzerine inşa.
- `added_lines`, `removed_lines`: satır sayıları
- `severity_score`: `(added + removed) / total_lines` — 0..1

**`version_tracker.py`:** SQLite ile versiyon geçmişi.
- `UNIQUE(file_path, content_hash)` kısıtı ile otomatik deduplikasyon
- `:memory:` DB testlerde kullanılır, `data/versions.db` production

### `src/search/` — Arama Katmanı

**`embedder.py`:** 256 kelimelik sabit vocabulary üzerine TF-IDF.
- Deterministik — aynı metin her zaman aynı vektörü üretir
- L2 normalize → cosine similarity = dot product
- sentence-transformers ile aynı arayüz (drop-in replacement)

**`search_engine.py`:** Index-time batch embedding + query-time dot product.
- `index(entries)`: tüm promptları vektörleştirir ve bellekte tutar
- `search(query, top_k)`: query vektörünü tüm entrylerle karşılaştırır, top-k döner

### `src/security/` — Güvenlik Katmanı

**`injection_detector.py`:**

| Pattern | Tespit Yöntemi | Score Katkısı |
|---------|---------------|--------------|
| Leetspeak | `leet_chars / total_chars > 0.15` | `min(ratio*3, 0.6)` |
| Role override | Regex: `ignore previous instructions`, `you are now X`, `DAN`, vb. | `+0.6` |

Threat seviyeleri: SAFE (0) / LOW (<0.3) / MEDIUM (<0.5) / HIGH (<0.8) / CRITICAL (1.0)

**`repo_scanner.py`:** `rglob("*.txt|*.md|*.mkd")` ile tüm dosyaları tara, SAFE olmayanları severity sıralı listele.

### `src/api/` — REST API

FastAPI. Router'lar (`main.py`'de `include_router` ile bağlanır):

| Router | Prefix | İşlev | Gate |
|--------|--------|-------|------|
| `prompts.py` | `/prompts` | Listeleme + içerik | açık |
| `search.py` | `/search` | Semantik sorgulama | açık |
| `diff.py` | `/diff` | Metin karşılaştırma | açık |
| `scan.py` | `/scan` | Injection analizi | açık |
| `monitor.py` | `/monitor` | Scraper durumu + RSS | açık |
| `analysis.py` | `/analysis` | Kategori/karşılaştırma/trend | açık |
| `community.py` | `/community` | Yorum/verify/Hall of Fame/leaderboard | açık |
| `submit.py` | `/submit` | Gönderim (moderasyon **admin**) | karışık |
| `export.py` | `/export` | Bulk egress | `auth_optional` (rate-limit) |
| `auth.py` | `/auth` | Key yönetimi (listele/iptal/audit **admin**) | karışık |
| `webhooks.py` | `/webhooks` | Webhook yönetimi (**admin**, SSRF) | admin |

Search engine, **lifespan warm-up**'ta fit edilir; `_engine`/`_all_entries`
global'lerinde cache'lenir. `/ready` bu warm-up tamamlanana dek 503 döner.

### `src/auth/` — Kimlik Doğrulama (v2.0+)

**`keys.py`:** API key deposu (`auth.db`). Key SHA-256 hash olarak saklanır,
ham secret yalnız üretim anında bir kez döner. `is_admin` bayrağı (v2.3) RBAC için.
Kademe: free 60 rpm / research 600 rpm.

**`middleware.py`:** FastAPI dependency'leri.
- `auth_optional` — key varsa doğrula + rate-limit; yoksa anonim (IP başına 10 rpm sliding window).
- `auth_required` — key yoksa 401.
- `admin_required` (v2.3) — `SHADOWPROMPT_ADMIN_TOKEN` (constant-time) **veya** `is_admin` key; aksi 403.

**`audit.py`:** `audit_log` tablosu — admin mutasyonları (principal, action, target, ip, ts).

### `src/webhooks/` — Webhook (v2.0+)

**`store.py`:** abonelikler + teslimat kayıtları (`webhooks.db`).
**`dispatcher.py`:** olay → eşleşen webhook'lara HMAC-SHA256 imzalı, 3× exponential-backoff (2→4→8s) teslimat; fire-and-forget thread.
**`ssrf.py`** (v2.3): URL doğrulama — scheme + DNS çözümleme + loopback/private/link-local/metadata reddi; prod'da https zorunlu.

Olaylar: `new_prompt` (yeni dosya / onaylı submission), `updated_prompt` (diff), `high_threat` (scan HIGH/CRITICAL).

### `src/observability/` — Gözlemlenebilirlik (v2.4)

**`logging.py`:** `JsonFormatter` + `configure_logging()` — tek-satır JSON loglar (`SHADOWPROMPT_LOG_LEVEL`).
**`metrics.py`:** thread-safe `Metrics` singleton — sayaçlar + latency histogram; JSON ve Prometheus exposition.
**`middleware.py`:** `RequestContextMiddleware` — request-ID (inbound onurlandırılır), access log, metrics observe. En dışta çalışır.

`main.py` ayrıca global `@app.exception_handler(Exception)` ile tutarlı JSON hata
zarfı (request_id taşır, traceback sızdırmaz) sağlar.

## Tasarım Kararları

**Neden SQLite?** Dağıtık DB gerektirmiyor, dosya tabanlı — repo ile birlikte taşınabilir. Runtime DB'leri `data/` altında, prod'da named volume.

**Neden TF-IDF, transformers değil?** Python 3.14 uyumluluğu + sıfır bağımlılık. sentence-transformers için tek satır yorum kaldırma yeterli.

**Neden iki-yollu admin (token + key)?** `SHADOWPROMPT_ADMIN_TOKEN` bootstrap/break-glass; `is_admin` key kalıcı RBAC. İlk admin `scripts/create_admin.py` ile üretilir.

**Neden in-process metrics?** Sıfır ek bağımlılık. Tek worker varsayımıyla doğru; çok-worker'da paylaşımlı store gerekir (bkz. `DEPLOYMENT.md`).

**Neden `/health` ↔ `/ready` ayrımı?** Liveness her zaman 200; readiness index warm olana dek 503 → orchestrator erken trafik yönlendirmez.

**Neden FastAPI?** Otomatik Swagger UI, Pydantic validation, async desteği.
