# Geliştirme Yol Haritası

## Tamamlanan (v1.0)

- [x] PromptEntry veri modeli
- [x] Otomatik dosya parser (provider/model/tarih çıkarımı)
- [x] Diff engine (severity score ile)
- [x] SQLite versiyon takibi
- [x] TF-IDF semantik arama
- [x] Prompt injection dedektörü (leetspeak + role-override)
- [x] Repo-wide tarayıcı CLI
- [x] FastAPI REST API (/prompts, /search, /diff)
- [x] GitHub Actions CI/CD
- [x] Docker Compose

---

## v1.1 — Arama Kalitesi

**Hedef:** Gerçek semantic embedding.

- [ ] Python 3.13 ortamında `sentence-transformers/all-MiniLM-L6-v2` entegrasyonu
- [ ] Chunk-level indexing: büyük promptları parçalara böl, parça bazında ara
- [ ] Fuzzy search: yazım hatalarına toleranslı
- [ ] Filtreler: provider, tarih aralığı, kelime sayısı

---

## v1.2 — Web Arayüzü

**Hedef:** Teknik olmayan kullanıcılar için erişilebilir UI.

- [ ] Next.js frontend
- [ ] Provider kartları (logo, son güncelleme, dosya sayısı)
- [ ] Yan yana diff görünümü (eski versiyon vs. yeni versiyon)
- [ ] Arama kutusu — gerçek zamanlı sonuçlar
- [ ] Prompt içeriği kod vurgulama ile görüntüleme
- [ ] Mobile responsive

---

## v1.3 — Otomatik İzleme

**Hedef:** Değişiklikleri otomatik yakala.

- [ ] Haftalık cron job: provider changelog sayfalarını scrape et
- [ ] Değişiklik tespit edilince otomatik PR aç
- [ ] Email/Discord/Slack webhook bildirimleri
- [ ] RSS feed: yeni promptlar ve güncellemeler için

---

## v2.0 — Gelişmiş Analiz

**Hedef:** Promptları anlamak, sadece saklamak değil.

- [ ] Otomatik kategori tespiti:
  - `safety_restrictions`: şiddet, silah, zararlı içerik
  - `persona_definition`: kimlik ve karakter tanımı
  - `tool_use`: araç çağrısı ve entegrasyon
  - `memory_policy`: konuşma ve bellek yönetimi
  - `output_format`: yanıt formatı ve kısıtlamaları
- [ ] Provider karşılaştırma raporu: "OpenAI vs Anthropic — güvenlik kısıtlamaları farkı"
- [ ] Zaman serisi analizi: kısıtlamalar artıyor mu azalıyor mu?
- [ ] Bias tespiti: hangi konular hangi şirket tarafından daha çok kısıtlanıyor?

---

## v2.1 — Topluluk Özellikleri

- [ ] Satır bazlı yorum sistemi: "Bu satır Kasım 2024'ten beri değişmedi"
- [ ] Extraction proof: her promptun kaynağını hash + zaman damgası ile belgele
- [ ] Hall of Fame: en ilginç/şok edici bulgular (community vote)
- [ ] Contributor rozet sistemi

---

## v2.2 — API ve Entegrasyon

- [ ] API key + rate limiting: halka açık public API
- [ ] MCP server: Claude Code / Cursor'da `shadowprompt://search?q=...`
- [ ] VSCode extension: editörden doğrudan prompt arama
- [ ] Python paketi: `pip install shadowprompt`

---

## v3.0 — Platform

- [ ] Kullanıcı hesapları: kişisel koleksiyon ve bildirimler
- [ ] Özel prompt yükleme: gizli tutulabilen katkılar
- [ ] Araştırmacı API: akademik kullanım için özel erişim
- [ ] Çok dilli destek: Türkçe, Çince, Japonca, Almanca prompts

---

*Önerilerin için Issue aç veya @elder_plinius'a ulaş.*
