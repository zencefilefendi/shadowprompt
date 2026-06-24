# Kartsız (Ücretsiz) Deploy — Hugging Face Spaces + Vercel

Kredi kartı **gerektirmeyen** yayına alma yolu. Backend → Hugging Face Spaces
(ücretsiz Docker Space), frontend → Vercel (ücretsiz Hobby). Toplam ~20–30 dk.

```
[HF Space: API]  ◀── NEXT_PUBLIC_API_URL ──  [Vercel: frontend]
 https://<user>-shadowprompt.hf.space        https://<proje>.vercel.app
```

---

## 1) Backend → Hugging Face Spaces  (~15 dk)

1. https://huggingface.co → ücretsiz hesap aç (kart yok).
2. **New Space** → Owner seç, isim: `shadowprompt`, **SDK: Docker**, **Blank**,
   visibility: Public (ücretsiz) → Create.
3. Space repo'suna şu iki dosyayı koy:
   - Bu klasördeki **`Dockerfile`** → Space köküne `Dockerfile` olarak.
   - Bu klasördeki **`README.md`** (frontmatter'lı) → Space köküne `README.md`.
   - Ve **uygulama kaynağını** (bu repo'nun içeriği) Space'e ekle.

   En kolayı: bu repo'yu Space remote'una pushlamak:
   ```bash
   # Space'i remote olarak ekle (HF kullanıcı adın + space adın)
   git remote add space https://huggingface.co/spaces/<user>/shadowprompt
   # HF, README'yi Space kökünde bekler. Dockerfile da kökte olmalı:
   cp deploy/huggingface/Dockerfile ./Dockerfile.hf-space   # opsiyonel referans
   # Space, kökteki Dockerfile'ı kullanır — bu repo'nun kök Dockerfile'ı 8000'e
   # bağlanır; HF için 7860'a bağlanan deploy/huggingface/Dockerfile'ı kök
   # Dockerfile yapmak gerekir. Bkz. aşağıdaki "Tek-kök Dockerfile" notu.
   ```

   **Tek-kök Dockerfile (önerilen, en az sürtünme):** Space ayrı bir repo
   olduğundan, o repo'da kök `Dockerfile` = `deploy/huggingface/Dockerfile`
   içeriği ve kök `README.md` = `deploy/huggingface/README.md` içeriği olsun;
   geri kalan uygulama dosyalarını da ekle. HF push'ta image'ı kurar.

4. **Settings → Variables and secrets**'tan ortam değişkenlerini gir:
   ```
   SHADOWPROMPT_ENV=production
   SHADOWPROMPT_ADMIN_TOKEN=<uzun-rastgele>
   SHADOWPROMPT_CORS_ORIGINS=https://<proje>.vercel.app
   # Ödeme (opsiyonel, sonra):
   SHADOWPROMPT_BANK_NAME=...   SHADOWPROMPT_BANK_IBAN=...
   ```
5. Space otomatik build olur; **`https://<user>-shadowprompt.hf.space/health`**
   `{"status":"ok"}` dönünce hazır. (İlk istek index ısınması için ~birkaç sn.)

> Not: Ücretsiz Space CPU'dur ve boştayken uyur; ilk istek onu uyandırır.
> SQLite verisi kalıcı değildir (ücretsiz) — prompt korpusu image'a gömülüdür,
> kayıtlar (anahtarlar/siparişler) restart'ta sıfırlanır. Kalıcılık için HF
> Persistent Storage (ücretli) ya da Postgres'e geçilir.

---

## 2) Frontend → Vercel  (~10 dk)

1. https://vercel.com → GitHub ile giriş (kart yok, Hobby plan ücretsiz).
2. **Add New → Project** → bu repo'yu içe aktar.
3. **Root Directory: `frontend`** seç (Next.js otomatik algılanır).
4. **Environment Variables**:
   ```
   NEXT_PUBLIC_API_URL = https://<user>-shadowprompt.hf.space
   ```
5. **Deploy.** Bitince `https://<proje>.vercel.app` yayında.
6. HF Space'teki `SHADOWPROMPT_CORS_ORIGINS`'i bu Vercel URL'iyle güncelle
   (yukarıda 1.4) ve Space'i yeniden başlat.

---

## 3) Doğrulama

- `https://<user>-shadowprompt.hf.space/docs` → Swagger açılıyor.
- `https://<proje>.vercel.app` → arama/sayfa geçişleri çalışıyor.
- `/pricing` → Havale paneli sipariş oluşturuyor; `/admin` → admin token ile
  giriş + siparişi onaylama çalışıyor.

## 4) (Opsiyonel) Özel domain

Vercel ve HF Spaces, Settings'ten özel domain bağlamayı destekler. DNS'i
Cloudflare'de yönetmen önerilir. Ayrıntı: [`../../GO-LIVE.md`](../../GO-LIVE.md).
