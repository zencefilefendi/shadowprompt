# Katkı Sağlama Rehberi

SHADOWPROMPT topluluk katkısıyla büyür. Bu belge nasıl katkı sağlayabileceğini anlatır.

## Yeni Bir Prompt Eklemek

### Dosya adlandırma kuralı

```
PROVIDER/ModelAdı-MM-DD-YYYY.ext
```

**Örnekler:**
- `OPENAI/ChatGPT-5.1-03-15-2026.txt`
- `ANTHROPIC/Claude-Opus-5-01-20-2026.md`
- `XAI/Grok-5-12-01-2025.txt`

**İzin verilen uzantılar:** `.txt`, `.md`, `.mkd`

### İki yol

**A. Pull Request** (kalıcı katkı):
1. Fork'la ve branch aç: `git checkout -b add/openai-gpt5-march-2026`
2. Dosyayı ilgili klasöre koy
3. Injection taraması yap: `python3 scripts/scan.py PROVIDER/`
4. PR aç

**B. `/submit` akışı** (UI/API üzerinden, moderasyona düşer):
- Frontend `/submit` sayfası ya da `POST /submit/` ile gönder; `POST /submit/validate`
  ile önce dry-run doğrula. Bir moderatör (admin) onaylayınca dosya diske yazılır
  ve `new_prompt` webhook'u tetiklenir.

### PR şablonu

```markdown
## Provider
OpenAI

## Model
GPT-5.1

## Extraction Date
2026-03-15

## Method
<!-- Nasıl elde edildi? -->
- [ ] Jailbreak / sistem prompt sızdırma
- [ ] API yanıt başlığından
- [ ] Kaynak kod incelemesi
- [ ] Başka (açıkla):

## Notes
<!-- Önemli bağlam, uyarılar, eksik kısımlar -->

## Injection Scan
<!-- `python scripts/scan.py .` çıktısını buraya yapıştır -->
```

---

## Yeni Provider Klasörü Eklemek

1. `PROVIDER_ADI/` klasörü oluştur (büyük harf)
2. `src/api/routes/prompts.py` ve `src/api/routes/search.py` içindeki `PROVIDER_DIRS` setine ekle
3. Testleri çalıştır: `pytest tests/ -v`

---

## Hata Bildirmek

- Yanlış extraction → Issue aç, doğru versiyonu ekle
- Parser hatası → `tests/test_file_parser.py`'a test ekle, PR aç
- Güvenlik açığı → Önce özel olarak bildir (Issue değil, doğrudan DM)

---

## Kod Katkısı

- TDD: önce test yaz, sonra kod
- **Sürüm akışı:** her özellik `feature/vX.Y.Z-*` branch'inde geliştirilir, main'e
  `git merge --no-ff` ile alınır. Doğrudan main'e commit edilmez.
- Her PR için `pytest tests/ -q` geçmeli (şu an 119 test)
- Frontend dokunuşlarında `cd frontend && npm run build` temiz geçmeli
- `python3 scripts/scan.py .` temiz çıkmalı (ya da açıklama içermeli)
- CI (`.github/workflows/ci.yml`) backend + frontend gate'ini koşar

## Güvenlik Açığı Bildirimi

Güvenlik açıklarını **public Issue açmadan** bildir — süreç ve threat model
için → [`SECURITY.md`](../SECURITY.md).
