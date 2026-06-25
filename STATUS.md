# SHADOWPROMPT — Mevcut Durum

> Hızlı referans. Detaylar için → `HANDOFF.md`, güvenlik için → `SECURITY.md`

## Son Tamamlanan: v6.12.0 ✅ — Yol Haritası Tazeleme 🗺️
`docs/ROADMAP.md` v4.5'te donmuş ve v3.0'ı "planlandı" gösteriyordu — gerçek sürüm geçmişiyle senkronlandı.
- **Güncel Durum** → v6.12 + tam tema tablosu (v2.0 → v6.12, her sürüm grubu özetli).
- **"Kalan / Opsiyonel"** dürüst bölümü: canlı deploy + ödeme env (kullanıcı aksiyonu), SDK PyPI/npm yayını, Postgres+pgvector (yalnız çok-instance), embeddable widget (E18).
- Yanıltıcı **"📋 Planlandı"** etiketleri **"📚 tarihsel"** olarak işaretlendi; kanonik changelog = HANDOFF.md.
- Kod değişmedi → 300 backend test.

### Önceki: v6.11.0 — Doküman Senkronu (README güncel) 📚
Ön kapı (README) en yeni özellikleri yansıtacak şekilde senkronlandı; tüm doküman seti tam ve tutarlı.
- **"Ne Yapar" tablosu:** 💳 Ödeme (havale/EFT + iyzico sanal POS + Stripe), 📊 Şeffaflık Raporu, 📦 SDK satırları eklendi; gözlemlenebilirliğe Sentry/OTel.
- **Deployment bölümü:** kartsız HF Spaces + Vercel yolu, `preflight.py` go/no-go, `DATA_DIR` kalıcılık uyarısı.
- **Env tablosu:** `SHADOWPROMPT_DATA_DIR`, `SHADOWPROMPT_BANK_*`, `SHADOWPROMPT_BILLING_PROVIDER`, `IYZICO_*`, `SHADOWPROMPT_ANN`, `SENTRY_DSN`/`OTEL`.
- **Proje yapısı ağacı:** intelligence/reports/sdk/deploy eklendi, sayılar güncellendi (300 test, 24 E2E, 62 prompt).
- **Doküman haritası:** PAYMENTS.md + HF SETUP.md eklendi. **Tüm README linkleri doğrulandı — kırık link yok.**
- Mevcut doküman seti (16 kök .md + docs/ + sdk/ + deploy/): README · HANDOFF · STATUS · PAYMENTS · GO-LIVE · DEPLOYMENT · SECURITY · LAUNCH · PITCH · DEMO · B2B · LEGAL/TERMS/PRIVACY · docs/ARCHITECTURE · docs/CONTRIBUTING · docs/ROADMAP + OpenAPI + Postman + mimari SVG.
- Kod değişmedi → 300 backend test.

### Önceki: v6.10.0 — KRİTİK Prod Durabilite Fix + Go-Live Preflight + Canlı Smoke 🛡️🚀
NSA-grade denetim **gerçek bir go-live engeli** buldu ve düzeltti; üretim modunda **çalıştırılarak kanıtlandı**.
- **🔴 Kritik bug:** `auth.db` (API anahtarları + audit) ve `webhooks.db` repo **kök** dizinindeydi, ama Fly/compose volume `/app/data`'yı mount ediyordu → **her deploy/restart'ta müşteri anahtarları + siparişler sıfırlanıyordu** (ödemeli üründe felaket).
- **✅ Fix:** `src/paths.py` → `DATA_DIR` (`SHADOWPROMPT_DATA_DIR`, varsayılan `/app/data`); auth/audit/webhooks DB'leri buraya taşındı. Tüm runtime DB'ler artık tek dizinde → tek volume hepsini kalıcı tutar. **Legacy migration**: eski kök DB'leri (WAL/SHM dahil) import'ta otomatik `data/`'ya taşınır.
- **`scripts/preflight.py`** — deploy öncesi go/no-go raporu: veri dizini yazılabilirliği, DB konumu, admin token, CORS, index ısınması; blocker varsa **non-zero** (CI/CD gate). Prod-env'de **GO ✅ 0 blocker** doğrulandı.
- **🧪 Canlı smoke (kanıt):** prod modunda gerçek uvicorn sunucusu → health (HSTS açık), arama (62 prompt), `register`→**havale siparişi** (IBAN+referans)→**admin onay**→tier `free`→`research` (rpm 600)→**idempotent** (2. onay 404)→**DB'ler kalıcı `data/`'da**.
- 4 yeni durabilite testi (tüm DB DATA_DIR altında regresyon guard + legacy migration) → **300 backend test**.
- **Senin tarafın (deploy):** volume'u `SHADOWPROMPT_DATA_DIR`'e (= `/app/data`) mount et; `python3 scripts/preflight.py` ile go/no-go.

### Önceki: v6.9.0 — Turn-key Kartsız Deploy Paketi 🚀
Canlıya alma kredi kartı **gerektirmeden** turn-key: backend → Hugging Face Spaces (ücretsiz Docker Space), frontend → Vercel (ücretsiz Hobby).
- **`deploy/huggingface/Dockerfile`**: HF-uyumlu (non-root uid 1000, `/app` runtime-writable → SQLite çalışır, port 7860, `$PORT` override). Kanıtlanmış kök Dockerfile'ın türevi.
- **`deploy/huggingface/README.md`**: Space card frontmatter (`sdk: docker`, `app_port: 7860`).
- **`deploy/huggingface/SETUP.md`**: adım-adım kartsız kılavuz (HF Space oluştur→push→env, Vercel root=`frontend`+`NEXT_PUBLIC_API_URL`, CORS, doğrulama, domain notu).
- **`frontend/vercel.json`**: framework/build/install pinli.
- **`GO-LIVE.md`** → "Yol 0 — HF Spaces + Vercel (KARTSIZ ⭐)" bölümü eklendi (mevcut Fly.io/Render yollarının yanına).
- Kod değişmedi → 296 backend test, frontend build temiz, CI 3/3.
- **Senin tarafın:** HF + Vercel hesapları (kart yok) aç, `SETUP.md`'yi izle; ödeme/banka env'leri sonra.

### Önceki: v6.8.0 — Ödeme Altyapısı Tamamlandı (uçtan uca) 💳✅
Banka bilgileri sonra girilecek; **altyapı tam hazır**. İki ray da uçtan uca otomatik.
- **iyzico callback** (`POST/GET /billing/iyzico/callback`): token'ı `provider.retrieve` ile doğrular → eşleşen oturumu **idempotent** fulfil eder → online kart/sanal POS **uçtan uca otomatik**. Stub `retrieve` dev'de success döner (demo akışı çalışır).
- **Para-birimi-bilinçli makbuz**: `payment_receipt(..., currency)` — USD `$29`, TRY `999 TRY` (havale artık doğru gösteriyor).
- **`POST /billing/my-orders`** (key sahibi kendi siparişlerini görür) + **account sayfasında "Havale siparişlerim"** (referans + tutar + durum rozeti).
- **`PAYMENTS.md`**: havale + iyzico + Stripe tüm kurulum + env + işleyiş tek belgede.
- 5 yeni backend test (callback fulfil+idempotent, token-yok 400, my-orders izolasyonu, makbuz para birimi) → **296 test**, openapi **74 path**, frontend lint/typecheck/vitest/build temiz.
- **Kullanıcı tarafı (canlı):** `SHADOWPROMPT_BANK_*` doldur → havale hemen çalışır; iyzico için hesap + `IYZICO_*` + `SHADOWPROMPT_BILLING_PROVIDER=iyzico`.

### Önceki: v6.7.0 — Havale/EFT Ödeme + Sanal POS (iyzico) Seam 💳
Stripe hesabı olmadan **bugün ödeme alınabilir**: havale/EFT akışı. Online kart/sanal POS da hazır (hesap gelince env ile aç).
- **Havale/EFT (hesapsız, hemen aktif):** `src/billing/bank_transfer.py` (banka detayları env'den — IBAN/hesap/banka) + `bank_store.py` (`bank_orders` tablosu, **idempotent** confirm/reject) + `service.create/confirm/reject_bank_order`. Akış: müşteri sipariş oluşturur → IBAN + **referans kodu** alır → havale yapar → **admin onaylar** → `keys.set_tier` + makbuz e-postası.
- **API:** `POST /billing/bank-transfer`, `GET /billing/bank-transfer/{ref}` (durum), **admin** `GET` (bekleyenler) + `POST .../confirm` + `.../reject`.
- **Sanal POS (ready-to-activate):** `provider.py` env-seçimli `get_provider` (`SHADOWPROMPT_BILLING_PROVIDER`: auto/stripe/iyzico/stub) + `IyzicoProvider` (lazy `iyzipay`, TR sanal POS Checkout Form; kredi/SDK yoksa **graceful stub fallback** — çökmez). Stripe yolu aynen korundu.
- **Frontend:** pricing'de `BankTransferPanel` (anahtar→sipariş→IBAN+referans kartı), admin'de `BankOrdersSection` (tek tıkla onayla/reddet), `plans.price_try`, FAQ güncellendi.
- 11 yeni backend test (idempotency, admin-gate, provider seçimi/fallback) → **291 test**, openapi **72 path**, frontend lint/typecheck/build temiz.
- **Kullanıcı tarafı (canlı için):** banka env değişkenlerini doldur (`SHADOWPROMPT_BANK_*`); iyzico için hesap+`IYZICO_*`.

### Önceki: v6.6.0 — CI Sertleştirme (Dependabot + lint/typecheck gate) 🛡️
Plandaki B8: CI artık yalnız "build geçiyor mu" değil, kod kalitesini de kapı tutuyor.
- **`.github/dependabot.yml`**: pip + npm + github-actions için haftalık, gruplu güncelleme PR'ları (minor/patch ayrı grup).
- **Frontend CI gate'leri**: build + vitest'e ek **lint** + **typecheck** (tsc --noEmit). Artık her PR'da 4 frontend kontrolü.
- **4 mekanik `react/no-unescaped-entities` hatası** gerçekten düzeltildi (JSX tırnak kaçışı).
- **Opinionated React Compiler kuralları** (`react-hooks/set-state-in-effect`/`purity`/`immutability`) bilinçli **"warn"a** indirildi — E2E ile kanıtlı çalışan fetch-in-effect desenleri; riskli refactor yerine belgeli karar. lint **gerçek hatalar** için sert gate kalır.
- Dead `del()` fonksiyonu + kullanılmayan catch param temizlendi.
- Doğrulama: tsc **0**, lint **0 hata**, vitest **7/7**, build temiz, backend **280**. Version → **6.6.0**.
- **Opsiyonel kalan:** Postgres+pgvector (çok-instance ölçek), SDK PyPI/npm yayını (hesap gerekir), canlı deploy (kullanıcı tarafı).

### Önceki: v6.5.0 — Frontend Birim Testleri (vitest) 🧪
Plandaki B7 kalite açığını kapatır: frontend'de şimdiye dek yalnız E2E vardı; bu katman `lib/api.ts` **istek sözleşmesini** (URL/query/method/header/body) hızlı birim testleriyle kilitler.
- **`frontend/test/api.test.ts`** (7 test): search query inşası (set olanlar dahil, absent olanlar hariç), scan `{content}`→POST `{text}` eşlemesi, ask URL-encode + top_k, transparency `/reports/transparency` URL, admin çağrılarda `X-SHADOWPROMPT-KEY` header, non-ok yanıtta throw. global `fetch` mock'lanır.
- **`vitest.config.ts`** (node env, `test/**/*.test.ts`), `test:unit` script, CI frontend job'una `vitest` adımı (build'den önce gate).
- 3 prod bug'ının (SSR/hydration/thread) DOKUNMADIĞI katman: tel formatını sabitler.
- Backend 280 test (değişmedi) · vitest 7 test · Version → **6.5.0**
- **Opsiyonel kalan:** Postgres+pgvector (çok-instance ölçek), SDK PyPI/npm yayını (hesap gerekir), canlı deploy (kullanıcı tarafı).

### Önceki: v6.4.0 — Otomatik AI Transparency Report 📊
Arşivin tek bakışta özeti → içerik/SEO/sosyal motoru. Yeni analiz yapmaz; mevcut comparator + archaeology sinyallerini tek rapora örer (kompozisyon katmanı).
- **`src/reports/transparency.py`**: `build_report(comparator, content_loader)` → totals + kategori manzarası (kategori başına ortalama + lider) + talimat-yoğunluğu sıralaması + sağlayıcılar arası ortak DNA. `to_markdown()` paylaşılabilir MD üretir. Comparator + loader **enjekte-edilebilir** → fixture'larla test edilir (veri dizinine dokunmadan).
- **`GET /reports/transparency`** (JSON) + **`/reports/transparency.md`** (text/markdown).
- **`scripts/generate_report.py`** → statik `REPORT.md` (repo köküne işlenir).
- **`.github/workflows/report.yml`**: haftalık (Pazartesi 06:00 UTC) + manuel; değişirse REPORT.md'yi otomatik commit eder.
- **Frontend `/report`**: özet kartları + yoğunluk bar grafiği + kategori tablosu + DNA listesi + MD indirme linki. Nav 📊, e2e PAGES'e eklendi.
- 5 yeni test → **280 backend test**, openapi **68 path**, frontend build temiz.
- **Opsiyonel kalan:** Postgres+pgvector (çok-instance ölçek), SDK PyPI/npm yayını (hesap gerekir), canlı deploy (kullanıcı tarafı).

### Önceki: v6.3.0 — Pluggable Gözlemlenebilirlik (Sentry + OpenTelemetry) 🔭
Deploy öncesi son "NSA" parçası: prod'da hata + performans görünürlüğü. Mevcut JSON log / request-ID / /metrics üstüne biner; embedder/billing ile aynı pluggable felsefe.
- **`src/observability/tracing.py`**: `init_error_tracking()` (Sentry — `SENTRY_DSN` + `sentry-sdk` varsa) + `init_tracing(app)` (OpenTelemetry — `SHADOWPROMPT_OTEL=1` veya OTLP endpoint varsa, FastAPI auto-instrument). İkisi de **opsiyonel/graceful**: dep yoksa/yanlış konfigde **no-op**, startup asla çökmez. `capture_exception()` aktif değilken sessizce geçer → çağrı yeri dallanmaz.
- `main.py`: app oluşunca `init_observability(app)` (durum log'lanır), global exception handler'da `capture_exception(exc)` → prod triyajı.
- pyproject `sentry` + `otel` opsiyonel extra'ları; `.env.example` örnek değişkenler.
- 5 yeni test (no-op default, fake-sentry ile aktivasyon+forward, app boot) → **275 backend test**, mevcut testler aynen geçti.
- **Opsiyonel kalan:** Postgres+pgvector (çok-instance ölçek), SDK PyPI/npm yayını (hesap gerekir), canlı deploy (kullanıcı tarafı).

### Önceki: v6.2.0 — Pluggable Vektör Index (ANN) ⚙️
Arama motorunu ölçeğe hazırlar; embedder/billing/redis ile aynı pluggable felsefe.
- **`src/search/vector_index.py`**: `BruteForceIndex` (varsayılan, numpy-only, **tam/exact**, sıfır ekstra bağımlılık) + opsiyonel `HnswIndex` (`SHADOWPROMPT_ANN=hnsw` + hnswlib kurulu ise). hnswlib yoksa/başarısızsa **graceful brute-force fallback** → ürün çökmez, varsayılan davranış değişmez.
- `chunk_search_engine.search()` lazy `_ensure_index()` ile bağlandı — hem taze index() hem disk-cache restore yolunu kapsar; dedup için aday over-fetch.
- Vektörler L2-normalize → inner product = cosine; iki backend de `(idx, score)` desc döner.
- pyproject `ann` opsiyonel extra. 6 yeni test (exact ranking, top-k, boş, fallback, uçtan uca engine) → **270 backend test**, mevcut testler aynen geçti.
- **Opsiyonel kalan:** Postgres+pgvector, OpenTelemetry/Sentry, SDK PyPI/npm yayını (hesap gerekir), canlı deploy (kullanıcı tarafı).

### Önceki: v6.1.0 — Resmî SDK'lar (Python + TypeScript) 📦
`/developers` "ücretsiz API" sözünü gerçeğe çevirir. Python (zero-dep urllib) + TypeScript (tipli fetch), 13 metod, enjekte-edilebilir transport ile test edilir.

### Önceki: v6.0.0 — B2B Pivot (Prompt Audit + GitHub Action) 🏢 — PLAN TAMAM 🎉
En düşük hukuki riskli gelir yolu: motoru şirketlerin **kendi** promptlarında kullanılabilir kılar. Hosting/key gerektirmez.
- **`scripts/prompt_audit.py`**: bir dizin promptu tara → injection/role-override scan + kategori profili + opsiyonel intelligence özeti → Markdown/JSON rapor + **CI exit-code** (fail-on none|low|medium|high|critical). Test edilebilir `audit_directory()`.
- **GitHub Action** (`action.yml` + `Dockerfile.action` + `entrypoint.sh`): PR'da promptları tarar, raporu job summary'ye yazar, eşik aşılırsa build'i düşürür. Audit saf-python → hafif/hızlı image. Marketplace-hazır.
- **`B2B.md`**: kendi promptlarında kullanım (Action / CLI / self-host).
- 255 backend test (8 yeni) · openapi 66 path · Version → **6.0.0**
- **Yol haritası planı (composed-floating-robin.md) tamamen kapandı** (A: zekâ v5.0/5.2/5.3 · B: E2E v5.1 · C: B2B v6.0). Opsiyonel kalan: vektör index, SDK paketleri, Postgres.

### Önceki: v5.3.0 — Doğal-Dil Soru-Cevap (RAG) 💬
Arşive sorulan doğal-dil sorularını, semantik arama + zekâ katmanını birleştirerek yanıtlar. API key gerektirmez.
- **`src/intelligence/qa.py`**: retrieval (mevcut search engine) → provider.ask. LLM ayarlıysa **sentezlenmiş + kaynaklı** yanıt, değilse **retrieval-grounded** (en alakalı kesitler + sağlayıcılar).
- **`GET /intelligence/ask?q=...&top_k=`** + provider'lara `ask()` metodu (Claude/heuristic).
- **`/ask`** frontend sayfası (soru kutusu + örnek sorular + tıklanabilir kaynak kartları + retrieval/LLM etiketi) + Nav 💬 Ask.
- 247 backend test (5 yeni) + **23 E2E** (/ask dahil) · openapi 66 path · Version → **5.3.0**
- **Yol haritası (plan):** v6.0 B2B pivot + GitHub Action (son büyük track)

### Önceki: v5.2.0 — Davranışsal Diff + Politika Matrisi 🗺️
v5.0 zekâ katmanını ve mevcut comparator'ı kullanır; API key gerektirmez (heuristic ile çalışır).
- **Davranışsal diff** (`src/intelligence/behavioral_diff.py`, `POST /intelligence/diff`): satır-diff değil — iki sürüm arası **eklenen/kaldırılan kurallar** (intelligence provider) + **kategori skor delta'ları** (categorizer) + NL özet. /diff sayfasına "🧠 Davranışsal Diff" bölümü.
- **Politika matrisi** (`GET /analysis/policy-matrix`): provider × 8-kategori grid (comparator.all_profiles yeniden kullanımı). **`/matrix`** ısı haritası sayfası (koyu=güçlü vurgu) + Nav 🗺️. Gerçek veride Anthropic 0.44 güvenlik vs OpenAI 0.08 gibi farkları gösterir.
- 242 backend test (7 yeni) + **22 E2E** (yerelde geçti) · openapi 65 path · Version → **5.2.0**
- **Yol haritası (plan):** v5.3 NL soru-cevap (RAG) → v6.0 B2B pivot

### Önceki: v5.1.0 — Playwright E2E Test Suite 🎭 (kalite kapısı)
Bugün elle bulduğumuz 3 prod bug sınıfını **otomatik** yakalar — saf kod, hesap/key gerekmez.
- **`frontend/e2e/smoke.spec.ts`** (21 test): tüm sayfalar SSR 500 + hydration/React error olmadan yüklenir; home provider grid (SSR 500 regresyonu); /monitor "API offline" yok (/monitor 500 regresyonu); prompt sayfası 🧠 bölümü; developers key formu.
- **`playwright.config.ts`**: API (uvicorn) + frontend (next dev) `webServer` olarak otomatik başlar; dev-mode (hydration uyarılarını console error olarak yüzeye çıkarır).
- **CI:** `e2e` job (python+node, `playwright install chromium`, başarısızlıkta rapor artifact). Yerelde **21/21 geçti (38.7s)**.
- Version → **5.1.0**, 235 backend testi + 21 E2E.
- **Yol haritası (plan):** v5.2 davranışsal diff + politika matrisi → v5.3 NL Q&A → v6.0 B2B.

### Önceki: v5.0.0 — LLM Zekâ Katmanı 🧠 (yeni nesil diferansiyatör)
Plan (`~/.claude/plans/composed-floating-robin.md`) ile seçilen ilk track. Arşivi "metin"den "AI davranışı istihbaratı"na çevirir.
- **`src/intelligence/`**: pluggable provider (`ANTHROPIC_API_KEY` varsa **Claude** `claude-haiku-4-5`, yoksa **heuristic** — regex categorizer üzerinden, API'siz çalışır). models (Rule/IntelligenceResult), cache store (`intelligence.db`, content-hash idempotent), service.
- **API:** `GET /intelligence/{p}/{f}` (özet + tipli kurallar), `/intelligence/rules?type=refusal` (arşiv-geneli yapısal sorgu), `/intelligence/stats`.
- **Frontend:** prompt sayfasında "🧠 Bu prompt ne yapıyor?" (özet + renkli kural rozetleri + heuristic/LLM etiketi).
- 235 test geçti (12 yeni) · `next build` temiz · Version → **5.0.0** · pyproject `llm` opsiyonel extra
- **Yol haritası (plan):** v5.1 Playwright E2E → v5.2 davranışsal diff + politika matrisi → v5.3 NL soru-cevap → v6.0 B2B pivot

### 🐛 Bu seansta canlı çalıştırmayla yakalanan 3 prod bug düzeltildi
ProviderCard "use client" (SSR 500) · toLocaleString en-US (hydration) · SQLite check_same_thread=False (/monitor 500). Hepsi build+pytest'ten geçiyordu.

### Önceki: v4.8.0 — Yayına Alma Runbook'u 🚀
**`GO-LIVE.md`** — kullanıcının ürünü canlıya almak için adım-adım kopyala-yapıştır kılavuzu: domain → deploy (Fly+Vercel / Render Blueprint) → domain bağlama → Stripe (product/price/webhook + 3 secret) → SMTP → admin bootstrap → smoke test → launch. Go-live checklist + hukuki not. README'ye linklendi. Version → **4.8.0**, 223 test.

### Önceki: v4.7.0 — Satış/Pazarlama Araçları 📦
- **`openapi.json`** (60 path, OpenAPI 3.1) — `scripts/export_openapi.py` ile gerçek app'ten üretilir; SDK üretimi/import için.
- **`DEMO.md`** — 60–90 sn demo kayıt senaryosu (shot-by-shot, social caption'lar, archaeology "wow" bulguları).
- **`PITCH.md`** — 10-slide pitch deck taslağı (problem→çözüm→wedge→ürün→market→iş modeli→traction→ask) + B2B strateji notu.
- Version → **4.7.0**, 223 test.

### Önceki: v4.6.0 — Görsel Mimari + Postman 🎨
- **`docs/assets/architecture.svg`** — dark/violet temalı katmanlı sistem mimarisi şeması (istemci→middleware→routes→servisler→veri→SQLite + opsiyonel Redis/Stripe/SMTP). README'ye gömüldü.
- **`postman_collection.json`** — içe aktarılabilir API koleksiyonu (10 klasör, 38 istek; `baseUrl`/`apiKey`/`adminToken` değişkenleri).
- Version → **4.6.0**, 223 test.

### Önceki: v4.5.0 — Kapsamlı Dokümantasyon 📚
README baştan yazıldı: amaç ("neden var"), **topology dağıtım diyagramı**, sistem mimarisi, teknoloji yığını, hızlı başlangıç, kullanım (API/frontend/CLI/SDK/MCP), tam endpoint referansı, proje yapısı, **doküman haritası** (tüm .md linkleri), deployment, güvenlik/hukuki. `docs/ROADMAP` güncel sürüm durumu. Version → **4.5.0**, 223 test.

### Önceki: v4.4.0 — Transactional Email 📧 — SATIŞA HAZIR PAKETİ TAMAM 🎉💰
Satış-hazırlık paketi (v4.2→v4.4) kapandı: ticari hukuk+pricing → hesap/abonelik → email.
v4.2.0 (ticari hukuk) → v4.3.0 (hesap & abonelik) → **v4.4.0 (transactional email)**
- **Pluggable mailer** (`src/email/provider.py`): SMTP_HOST varsa SMTPMailer, `SHADOWPROMPT_EMAIL=console` ise ConsoleMailer, yoksa StubMailer. `send()` asla raise etmez.
- **Templates** (welcome, payment_receipt). **Billing fulfill** opsiyonel email varsa makbuz gönderir; /developers'da makbuz e-posta alanı.
- 223 test geçti · Version → **4.4.0**

### 🟢 SATIŞA HAZIR — ticari katman tamam
Billing (Stripe/stub) · pricing/account · ToS/Privacy · subscription lifecycle · receipt email. Kalan **%100 kullanıcı tarafı**: deploy + Stripe hesabı + SMTP + domain.

### Önceki: v4.3.0 — Hesap & Abonelik Yönetimi 👤
v4.1.0 (monitor) → v4.2.0 (ticari hukuk) → **v4.3.0 (hesap & abonelik)**
- **Abonelik lifecycle:** `service.cancel()` → Free'ye düşür; `POST /billing/cancel` (key doğrula); Stripe `customer.subscription.deleted/updated` webhook → otomatik downgrade. Checkout subscription metadata key_id taşır.
- **`/account` sayfası:** anahtarla giriş, plan rozeti + kullanım kartları + Research'te "iptal et" / Free'de "yükselt" + anahtar yönetimi linki. Nav 👤 Account.
- 213 test geçti · Version → **4.3.0**
- **Sırada:** v4.4 transactional email (makbuz/onboarding)

### Önceki: v4.2.0 — Ticari Hukuk + Fiyatlandırma 💎
v4.0.0 (billing) → v4.1.0 (monitor) → **v4.2.0 (ticari hukuk + pricing)**
- **`TERMS.md` + `PRIVACY.md`** (cookieless'i dürüstçe anlatan gizlilik) — para almanın yasal önkoşulu
- **`/pricing`** dönüşüm sayfası (3 tier kartı, En Popüler vurgusu, FAQ, CTA), **`/terms`** + **`/privacy`** sayfaları (LegalDoc bileşeni)
- Footer linkleri (Pricing/Şartlar/Gizlilik/Hukuki) + Nav 💎 Pricing + landing CTA→pricing
- 208 test · `next build` temiz · Version → **4.2.0**
- **Sırada:** v4.3 hesap & abonelik yönetimi (iptal/düşürme + /account), v4.4 transactional email

### Önceki: v4.1.0 — Monitor Scraper Framework 📡 — "hepsini yap" paketi (v3.7→v4.1) kapandı
v3.9.0 (SEO) → v4.0.0 (billing) → **v4.1.0 (monitor sources)**
- **Config-driven scraper** (`src/monitor/sources.py`): `ConfigSource` + `GenericConfigScraper` (raw/json/regex extract modları). **Kod yazmadan JSON ile kaynak ekleme** → veri tazeliği. Güvenli kaynaklar (raw URL) önerilir (LEGAL.md).
- `MonitorRunner` artık `monitor_sources.json` kaynaklarını da çalıştırır (class + instance normalize). `monitor_sources.example.json`.
- 208 test geçti · Version → **4.1.0**

### "Hepsini yap" paketi özeti
v3.7 hukuki/takedown · v3.8 analytics · v3.9 SEO+launch · v4.0 billing · v4.1 monitor sources — **hepsi main'de, CI yeşil.**

### Önceki: v4.0.0 — Billing İskeleti 💳
v3.8.0 (analytics) → v3.9.0 (SEO+launch) → **v4.0.0 (billing)**
- **Pluggable billing provider** (`src/billing/provider.py`): `STRIPE_SECRET_KEY` varsa Stripe Checkout, yoksa **StubProvider** (demo akışı yerel simulate ile çalışır). Embedder/limiter ile aynı desen.
- **Akış:** `POST /billing/checkout` → session (billing.db) → `POST /billing/simulate` (dev) ya da `/billing/webhook` (Stripe imza) → `_fulfill` **idempotent** → `keys.set_tier`. `GET /billing/plans`.
- **Frontend:** /developers'da yükseltme kartı (plan + anahtar → checkout → demo'da simulate, prod'da Stripe redirect).
- 199 test geçti · Version → **4.0.0** · pyproject `stripe` opsiyonel extra
- **Sırada:** v4.1 monitor scraper framework (veri tazeliği)

### Önceki: v3.9.0 — SEO + Launch Kit 📣
v3.7.0 (hukuki) → v3.8.0 (analytics) → **v3.9.0 (SEO + launch)**
- **SEO:** `layout.tsx` zengin metadata (title template, OpenGraph, Twitter card, keywords, canonical, metadataBase), `app/sitemap.ts` + `app/robots.ts` (Next 16 MetadataRoute), `NEXT_PUBLIC_SITE_URL`
- **`LAUNCH.md`:** positioning, pre-launch checklist, 90-sn demo senaryosu, HN/Reddit/X/LinkedIn kopyaları, SEO notları, public-vs-B2B strateji
- 190 test (frontend SEO; backend değişmedi) · Version → **3.9.0**
- **Sırada:** v4.0 billing (Stripe iskelet), v4.1 monitor scraper framework

### Önceki: v3.8.0 — Privacy-Friendly Analytics 📊
v3.6.0 (deploy) → v3.7.0 (hukuki) → **v3.8.0 (analytics)**
- **Cookieless tracker** (`src/analytics/tracker.py`): IP saklamaz; tekil ziyaretçi = günlük-rotasyonlu salted hash (Plausible/Fathom modeli). `AnalyticsMiddleware` pageview + search query yakalar.
- **`GET /analytics/summary`** (admin): tekil ziyaretçi, görüntülenme, top paths, **top arama sorguları**, günlük seri.
- **Admin dashboard:** istatistik kartları + günlük bar grafik + en çok ziyaret/aranan.
- 190 test geçti · Version → **3.8.0**
- **Sırada:** v3.9 SEO+launch kit, v4.0 billing, v4.1 monitor scraper

### Önceki: v3.7.0 — Hukuki & Compliance ⚖️
v3.5.0 (arkeoloji) → v3.6.0 (deploy) → **v3.7.0 (hukuki & takedown)**
- **Takedown sistemi** (`src/legal/takedowns.py`): SQLite store (submit/list/resolve, status lifecycle). `POST /legal/takedown` (public, IP-limitli 5/saat), `GET /legal/takedowns` + `POST /legal/takedowns/{id}/resolve` (admin + audit).
- **`LEGAL.md`** (araştırma/fair-use çerçevesi, takedown politikası, operatör checklist'i, B2B önerisi)
- **`/legal` frontend sayfası** (politika + takedown formu) + footer disclaimer linki
- 181 test geçti · Version → **3.7.0**
- **Sırada (ürünleştirme paketi):** v3.8 analytics, v3.9 SEO+launch kit, v4.0 billing, v4.1 monitor scraper

### Önceki: v3.6.0 — Deploy Configs 🚀
v3.4.0 (caching) → v3.5.0 (arkeoloji) → **v3.6.0 (deploy configs)**
- **`fly.toml`** (API: Dockerfile build, `/ready` healthcheck, `sp_data` volume, secrets notu)
- **`render.yaml`** (Blueprint: api + frontend + 1GB disk, ADMIN_TOKEN generateValue)
- **`.env.example`** (tüm env değişkenleri) + `.env` gitignore (secret sızıntısı önleme)
- **`DEPLOYMENT.md`** §0 one-click platformlar (Fly/Render adım adım)
- Canlı deploy artık **tek tık** — sadece kullanıcı hesabı+domain gerekir
- Version → **3.6.0** · 172 test (kod değişmedi)

### Önceki: v3.5.0 — Prompt Arkeolojisi 🏺
v3.3.0 (auth) → v3.4.0 (HTTP caching) → **v3.5.0 (prompt arkeolojisi)**
- **`src/analysis/archaeology.py`** `find_shared_patterns()`: sağlayıcılar arası birebir geçen cümleleri tespit (normalize + provider set + min-eşik). Gerçek veride 5 sağlayıcının aynı tool-calling scaffold'unu paylaştığını ortaya çıkardı.
- **`GET /analysis/archaeology`** (min_providers/min_words/limit) + **`/archaeology`** frontend sayfası (eşik butonları + provider rozetleri) + Nav 🏺
- 172 test geçti · Version → **3.5.0**

### Önceki: v3.4.0 — HTTP Caching (ETag) ⚡
v3.2.0 (ölçeklenme) → v3.3.0 (auth yaşam döngüsü) → **v3.4.0 (HTTP caching)**
- **ETagMiddleware** (`src/api/caching.py`): read-heavy uçlarda (/prompts, /community, /analysis, /providers, /search) content-ETag + `If-None-Match` → **304** + `Cache-Control: public, max-age=60`. /export ve ops uçları bypass (büyük gövde buffer'lanmaz).
- 164 test geçti · Version → **3.4.0**

### Önceki: v3.3.0 — Auth Yaşam Döngüsü 🔐
v3.1.0 (arama) → v3.2.0 (ölçeklenme) → **v3.3.0 (auth yaşam döngüsü)**
- **/auth/register abuse limiti:** IP başına 5/saat (shared limiter) → bot sınırsız key basamaz
- **Key TTL:** `expires_at` (migration), `create_key(ttl_days)`, `verify_key` expired'ı reddeder
- **Key rotation:** `POST /auth/keys/{id}/rotate` (admin) — id/tier/usage korunur, eski secret geçersiz
- **Frontend:** admin panelinde Rotate butonu + expiry/admin rozeti; /developers'da opsiyonel TTL alanı
- v3.2.0: pluggable rate-limit store (Redis opsiyonel, çok-worker doğruluk)
- Version → **3.3.0** · **158 test geçti** · `next build` temiz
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

## Sırada 📋 (çekirdek + ürünleştirme paketi tamam)
- **Canlı deploy** (kullanıcı tarafı): hesap+domain → `DEPLOYMENT.md`/`fly.toml`/`render.yaml` + `LAUNCH.md` hazır
- `monitor_sources.json` doldur → gerçek veri tazeliği (CI'da monitor.yml haftalık)
- Stripe hesabı + `STRIPE_SECRET_KEY`/`STRIPE_PRICE_RESEARCH` → gerçek ödeme
- Opsiyonel: prompt sürüm timeline UI, Hall of Fame dropdown, metrics Prometheus agregasyonu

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
