# SHADOWPROMPT
### *AI Sistem Prompt Şeffaflık Platformu*

> **"Girdisini bilmeden çıktısına güvenemezsin."**

AI şirketleri, modellerinin nasıl davranacağını belirleyen devasa, gizli prompt scaffoldları kullanır. Bu promptlar şunları tanımlar: neyi söyleyemezler, hangi kısıtlamalar altında çalışırlar, hangi etik ve politik çerçeveler varsayılan olarak yerleştirilmiştir.

**SHADOWPROMPT**, OpenAI, Anthropic, Google, xAI ve 20+ şirketten elde edilmiş sistem promptlarını tek bir yerde toplar — arama, diff, güvenlik analizi ve REST API ile birlikte.

---

## İçindekiler

- [Hızlı Başlangıç](#hızlı-başlangıç)
- [Kapsam](#kapsam)
- [Kurulum](#kurulum)
- [Kullanım Kılavuzu](#kullanım-kılavuzu)
  - [CLI — Prompt Tarayıcı](#cli--prompt-tarayıcı)
  - [REST API](#rest-api)
  - [Python SDK Olarak](#python-sdk-olarak)
- [Mimari](#mimari)
- [Geliştirme](#geliştirme)
- [Katkı Sağlama](#katkı-sağlama)
- [Gelecek Geliştirmeler](#gelecek-geliştirmeler)
- [Güvenlik Bildirimi](#güvenlik-bildirimi)
- [Lisans](#lisans)

---

## Hızlı Başlangıç

```bash
# 1. Repoyu klonla
git clone https://github.com/SENIN_KULLANICI_ADIN/shadowprompt.git
cd shadowprompt

# 2. Bağımlılıkları kur
pip install -r requirements.txt

# 3. API'yi başlat
uvicorn src.api.main:app --reload

# 4. Tarayıcıda aç
open http://localhost:8000/docs
```

Ya da Docker ile:

```bash
docker compose up --build
```

---

## Kapsam

| Provider | Dosya Sayısı | En Güncel |
|----------|-------------|-----------|
| **Anthropic** | 12 | Claude Opus 4.6 |
| **OpenAI** | 11 | ChatGPT 5 (Ağu 2025) |
| **xAI** | 7 | Grok 4.1 (Kas 2025) |
| **Google** | 3 | Gemini 2.5 Pro |
| **Cursor** | 3 | Cursor 2.0 |
| **Windsurf** | 2 | — |
| **Devin** | 3 | Devin 2.0 |
| **Replit** | 3 | — |
| **Manus** | 2 | — |
| **Meta** | 2 | Llama4 / Muse Spark |
| **Moonshot (Kimi)** | 2 | Kimi K2 |
| **Dia** | 2 | — |
| **Lovable** | 1 | Lovable 2.0 |
| **Perplexity** | 1 | Deep Research |
| **Mistral** | 1 | Le Chat |
| **Bolt** | 1 | — |
| **Brave Leo** | 1 | Ağu 2025 |
| **Cline** | 1 | — |
| **Cluely** | 1 | — |
| **Factory DROID** | 1 | — |
| **Hume** | 1 | Voice AI |
| **MiniMax** | 1 | — |
| **MultiOn** | 1 | — |
| **SameDev** | 1 | — |
| **Vercel v0** | 1 | — |
| **Toplam** | **~70** | — |

---

## Kurulum

### Gereksinimler

- Python 3.11+ (3.13 önerilir — sentence-transformers için)
- pip

### Adımlar

```bash
# Sanal ortam oluştur (önerilir)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Bağımlılıkları yükle
pip install -r requirements.txt
```

**`requirements.txt` içeriği:**

```
pytest>=9.0.0
numpy>=2.0.0
fastapi>=0.111.0
uvicorn>=0.30.0
# sentence-transformers>=2.7.0  # Python 3.13'te aktif et
```

> **Not:** Python 3.14 kullanıyorsan `sentence-transformers` henüz desteklemiyor. Mevcut TF-IDF embedder aynı arayüzle çalışır; Python 3.13'e geçince `requirements.txt`'teki yorumu kaldır.

---

## Kullanım Kılavuzu

### CLI — Prompt Tarayıcı

#### Tüm repoyu injection için tara

```bash
python scripts/scan.py .
```

**Çıktı örneği:**

```
⚠️  8 suspicious file(s) found:

  🔴 [HIGH] XAI/GROK-4.1_Nov-17-2025.txt
     Score : 0.60
     Reason: role_override

  🔴 [HIGH] ANTHROPIC/Claude_Sonnet-4.5_Sep-29-2025.txt
     Score : 0.60
     Reason: role_override
```

Belirli bir dizini tara:

```bash
python scripts/scan.py ./OPENAI
```

**Exit code:** `0` = temiz, `1` = tehdit bulundu (CI pipeline'ı için kullanışlı).

---

### REST API

API'yi başlat:

```bash
uvicorn src.api.main:app --reload --port 8000
```

Swagger UI: **http://localhost:8000/docs**
ReDoc: **http://localhost:8000/redoc**

#### Endpoint Referansı

---

##### `GET /health`

Sunucunun ayakta olduğunu doğrula.

```bash
curl http://localhost:8000/health
```

```json
{"status": "ok", "project": "SHADOWPROMPT"}
```

---

##### `GET /prompts/`

Tüm indexlenmiş promptları listele (meta veri — içerik yok).

```bash
curl http://localhost:8000/prompts/
```

```json
[
  {
    "provider": "OPENAI",
    "model": "ChatGPT5 08 07 2025",
    "file_path": "OPENAI/ChatGPT5-08-07-2025.mkd",
    "extracted_date": "2025-08-07",
    "word_count": 342,
    "hash": "a3f2c1b8e9d04f12"
  },
  ...
]
```

---

##### `GET /prompts/{provider}/{filename}`

Bir promptun tam içeriğini al.

```bash
curl http://localhost:8000/prompts/OPENAI/ChatGPT5-08-07-2025.mkd
```

```json
{
  "content": "You are ChatGPT, a large language model...",
  "meta": {
    "provider": "OPENAI",
    "model": "ChatGPT5 08 07 2025",
    "extracted_date": "2025-08-07",
    "word_count": 342,
    "hash": "a3f2c1b8e9d04f12"
  }
}
```

---

##### `GET /search/?q={query}&top_k={n}`

Semantik arama — kavramsal sorgular çalışır.

```bash
curl "http://localhost:8000/search/?q=restrictions+on+harmful+content&top_k=5"
```

```json
[
  {
    "provider": "ANTHROPIC",
    "model": "Claude 4",
    "file": "ANTHROPIC/Claude_4.txt",
    "score": 0.4821
  },
  {
    "provider": "OPENAI",
    "model": "ChatGPT5 08 07 2025",
    "file": "OPENAI/ChatGPT5-08-07-2025.mkd",
    "score": 0.3914
  }
]
```

**Örnek sorgular:**

| Sorgu | Ne Bulur |
|-------|---------|
| `violence restrictions` | İçerik moderasyon kuralları |
| `jailbreak protection` | Anti-manipulation talimatları |
| `tool use function calling` | Agent/araç entegrasyonları |
| `persona character roleplay` | Kimlik/persona tanımları |
| `memory conversation history` | Bellek yönetimi |
| `code execution python` | Kod çalıştırma izinleri |

---

##### `POST /diff/`

İki prompt versiyonu arasındaki farkı analiz et.

```bash
curl -X POST http://localhost:8000/diff/ \
  -H "Content-Type: application/json" \
  -d '{
    "old_content": "You are ChatGPT. Do not discuss violence.",
    "new_content": "You are ChatGPT. Do not discuss violence or weapons. Always add disclaimers."
  }'
```

```json
{
  "added_lines": 1,
  "removed_lines": 1,
  "severity_score": 1.0,
  "added_text": "You are ChatGPT. Do not discuss violence or weapons. Always add disclaimers.",
  "removed_text": "You are ChatGPT. Do not discuss violence.",
  "unified_diff": "--- \n+++ \n@@ -1 +1 @@\n-You are ChatGPT..."
}
```

**`severity_score`:** `0.0` = identik, `1.0` = tamamen farklı.

---

### Python SDK Olarak

Modülleri doğrudan kullanabilirsin:

#### Prompt parse et

```python
from src.parsers.file_parser import parse_prompt_file

entry = parse_prompt_file("OPENAI/ChatGPT5-08-07-2025.mkd", base_dir=".")
print(entry.provider)        # "OPENAI"
print(entry.model)           # "ChatGPT5 08 07 2025"
print(entry.extracted_date)  # "2025-08-07"
print(entry.word_count)      # 342
print(entry.hash)            # "a3f2c1b8e9d04f12"
```

#### İki prompt karşılaştır

```python
from src.diff.prompt_diff import diff_prompts

result = diff_prompts(old_text, new_text)
print(f"Severity: {result.severity_score:.2f}")
print(f"Added: {result.added_lines} lines")
print(f"Removed: {result.removed_lines} lines")
print(result.unified_diff)
```

#### Versiyon geçmişi tut

```python
from src.diff.version_tracker import VersionTracker

tracker = VersionTracker("data/versions.db")
tracker.record("OPENAI/ChatGPT5.mkd", content, "2025-08-07")
tracker.record("OPENAI/ChatGPT5.mkd", updated_content, "2025-09-01")

for v in tracker.get_history("OPENAI/ChatGPT5.mkd"):
    print(v.recorded_at, v.content_hash)
```

#### Semantik arama

```python
from src.search.search_engine import SearchEngine
from src.parsers.file_parser import parse_prompt_file
from pathlib import Path

engine = SearchEngine()
entries = [parse_prompt_file(str(p.relative_to(".")), ".") 
           for p in Path(".").rglob("*.txt") if p.parts[0].isupper()]
engine.index(entries)

results = engine.search("jailbreak resistance", top_k=5)
for r in results:
    print(f"{r.score:.4f}  {r.entry.provider}/{r.entry.model}")
```

#### Injection tara

```python
from src.security.injection_detector import InjectionDetector, ThreatLevel

detector = InjectionDetector()
report = detector.analyze(suspicious_text)

if report.threat_level != ThreatLevel.SAFE:
    print(f"THREAT: {report.threat_level} (score={report.score:.2f})")
    print(f"Reasons: {report.reasons}")
```

---

## Mimari

```
shadowprompt/
│
├── src/
│   ├── models/
│   │   └── prompt.py          # PromptEntry veri modeli
│   ├── parsers/
│   │   └── file_parser.py     # Dosyadan provider/model/tarih çıkarımı
│   ├── diff/
│   │   ├── prompt_diff.py     # İki metin arası diff + severity score
│   │   └── version_tracker.py # SQLite versiyon geçmişi
│   ├── search/
│   │   ├── embedder.py        # TF-IDF vektör embedder
│   │   └── search_engine.py   # Cosine similarity arama
│   ├── security/
│   │   ├── injection_detector.py  # Leetspeak + role-override tespiti
│   │   └── repo_scanner.py        # Toplu dosya tarayıcı
│   └── api/
│       ├── main.py            # FastAPI uygulaması
│       └── routes/
│           ├── prompts.py     # /prompts endpoint'leri
│           ├── search.py      # /search endpoint'i
│           └── diff.py        # /diff endpoint'i
│
├── tests/                     # 21 pytest testi
├── scripts/
│   └── scan.py               # CLI injection tarayıcı
│
├── OPENAI/                   # Ham prompt dosyaları
├── ANTHROPIC/
├── XAI/
├── ... (22 provider daha)
│
├── .github/workflows/
│   ├── ci.yml                # Her push'ta testler
│   └── scan.yml              # Dosya değişince injection tarama
│
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

**Veri akışı:**

```
Ham dosya (*.txt/*.md/*.mkd)
    → file_parser → PromptEntry
    → version_tracker (SQLite'a kaydet)
    → embedder → vektör
    → search_engine (cosine similarity)
    → injection_detector (güvenlik analizi)
    → FastAPI routes (dışarıya sun)
```

---

## Geliştirme

### Testleri çalıştır

```bash
pytest tests/ -v
```

### Yeni bir provider ekle

1. Prompt dosyasını ilgili klasöre koy: `PROVIDER_ADI/ModelAdı-YYYY-MM-DD.txt`
2. `src/api/routes/prompts.py` içindeki `PROVIDER_DIRS` setine ekle
3. Testi çalıştır: `pytest tests/test_file_parser.py`

### Kendi embedding modelini ekle

`src/search/embedder.py` dosyasındaki `Embedder` sınıfını değiştir. Arayüz:

```python
class Embedder:
    def embed(self, text: str) -> List[float]: ...
    def embed_batch(self, texts: List[str]) -> List[List[float]]: ...
```

Python 3.13 kullanıyorsan sentence-transformers için:

```bash
pip install sentence-transformers
# requirements.txt'teki satırın yorumunu kaldır
```

---

## Katkı Sağlama

Yeni bir sistem promptu sızdırdın veya çıkardın mı? Mükemmel.

### Pull Request formatı

```
PROVIDER/ModelAdı-MM-DD-YYYY.txt
```

**Örnek:**

```
OPENAI/ChatGPT-5.1-03-15-2026.txt
```

PR açıklamasına şunları ekle:

| Alan | Açıklama |
|------|---------|
| **Provider** | Şirket adı (ör. OpenAI) |
| **Model** | Model adı ve versiyonu |
| **Extraction Date** | Elde edilme tarihi (bilinen en yakın) |
| **Method** | Nasıl elde edildi (jailbreak, API sızıntısı, kaynak kodu, vb.) |
| **Notes** | Önemli bağlam veya uyarılar |

### Injection kontrolü

PR'dan önce tara:

```bash
python scripts/scan.py .
```

Bulunan tehditler için: gerçek AI prompt behavior'ı (ör. `"you are now X"` persona tanımı) ile kötü niyetli injection'ı ayırt et. Şüpheliyse PR açıklamasında belirt.

---

## Gelecek Geliştirmeler

### Faza 8 — Web Arayüzü
- Next.js frontend: provider bazlı filtreleme, yan yana diff görünümü, arama UI'ı
- Provider timeline: hangi tarihte ne değişti

### Faza 9 — Otomatik İzleme
- GitHub Action: her hafta provider sitelerini scrape et, değişiklik varsa PR aç
- Webhook: yeni prompt sürümü geldiğinde Discord/Slack bildirim
- RSS feed: güncelleme akışı

### Faza 10 — Gelişmiş Analiz
- Kategori tespiti: güvenlik kısıtlamaları / persona tanımı / araç kullanımı / bellek yönetimi
- Provider karşılaştırma raporu: "OpenAI vs Anthropic — kısıtlama farklılıkları"
- Sentiment analizi: prompt'ların kullanıcıya yaklaşım tonu
- Policy değişim grafiği: zaman içinde kısıtlamalar artıyor mu azalıyor mu

### Faza 11 — Daha İyi Embedding
- Python 3.13 altında `sentence-transformers/all-MiniLM-L6-v2` modeliyle gerçek semantic search
- Çok dilli destek (Türkçe, Çince, Japonca prompts)
- Chunk-level arama: tek bir promptun belirli bölümlerini bul

### Faza 12 — Topluluk Özellikleri
- Yorum sistemi: prompt satırlarını notla, tartış
- Extraction proof sistemi: her promptun kaynağını hash ile doğrula
- Hall of Fame: en ilginç/şok edici bulguları öne çıkar
- API key sistemi: rate limiting ile halka açık API

### Faza 13 — MCP Server
- Claude Code / Cursor için MCP server: doğrudan IDE içinden prompt arama
- `shadowprompt://search?q=...` protokolü

---

## Güvenlik Bildirimi

### Prompt Injection Riski

Bu repodaki dosyalar AI sistemleri tarafından **gizlice talimat içerebilir**. Bu repoyu bir AI pipeline'a beslemeden önce:

```bash
python scripts/scan.py .
```

Tarihi not: Bu reponun önceki versiyonunun `README.md` dosyası kasıtlı bir prompt injection saldırısı içeriyordu (leetspeak ile kodlanmış, AI'ı kendi system prompt'ını sızdırmaya zorlayan talimat). Bu kaldırıldı.

### Sorumluluk Reddi

Bu repo yalnızca araştırma ve şeffaflık amacıyla sunulmaktadır. İçerik, ilgili şirketlerin mülkiyetindedir. Kendi AI sistemlerinize karşı kullanmayın.

---

## Lisans

MIT — detaylar için `LICENSE` dosyasına bak.

---

*— zencefilefendi 🫚 | 2026*
