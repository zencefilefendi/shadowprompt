# Mimari Belgesi

## Genel Bakış

SHADOWPROMPT, beş katmanlı bir mimariye sahiptir:

```
┌─────────────────────────────────────────┐
│              REST API (FastAPI)          │  ← Dış erişim
├─────────────────────────────────────────┤
│   Search   │   Diff   │   Security      │  ← İş mantığı
├─────────────────────────────────────────┤
│         Parser + Models                  │  ← Veri katmanı
├─────────────────────────────────────────┤
│    Ham dosyalar (*.txt *.md *.mkd)       │  ← Veri kaynağı
└─────────────────────────────────────────┘
```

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

FastAPI. Üç router:

| Router | Prefix | İşlev |
|--------|--------|-------|
| `prompts.py` | `/prompts` | Listeleme ve içerik okuma |
| `search.py` | `/search` | Semantik sorgulama |
| `diff.py` | `/diff` | İki metin karşılaştırma |

Search engine, ilk istekte lazy initialize olur ve memory'de cache'lenir (`_engine` global).

## Tasarım Kararları

**Neden SQLite?** Dağıtık DB gerektirmiyor, dosya tabanlı — repo ile birlikte taşınabilir.

**Neden TF-IDF, transformers değil?** Python 3.14 uyumluluğu + sıfır bağımlılık. sentence-transformers için tek satır yorum kaldırma yeterli.

**Neden sabit vocabulary?** Corpus gerektirmiyor, deterministik, test edilebilir.

**Neden FastAPI?** Otomatik Swagger UI, Pydantic validation, async desteği.
