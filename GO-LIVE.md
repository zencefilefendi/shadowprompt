# 🚀 Yayına Alma Kılavuzu (Go-Live Runbook)

Kod ve dokümantasyon hazır. Bu kılavuz, **senin hesaplarınla** ürünü canlıya
almanın adım-adım yoludur. Sırayı koru — her adım bir öncekine dayanır.

**Toplam süre:** ~1–2 saat · **Maliyet:** domain ~$10/yıl + sunucu ~$5–10/ay
(Stripe/SMTP başlangıçta ücretsiz kademeli).

> **Preflight (deploy öncesi go/no-go):** ortam değişkenlerini ayarladıktan
> sonra sunucuda `python3 scripts/preflight.py` çalıştır. Veri dizini
> yazılabilirliği, tüm DB'lerin kalıcı dizinde olması, admin token, CORS ve
> index ısınmasını denetler; **blocker varsa non-zero döner** (CI/CD'ye takılır).
>
> **Kalıcılık kritik:** Tüm runtime veritabanları `SHADOWPROMPT_DATA_DIR`
> (varsayılan `/app/data`) altındadır. Kalıcı volume'u **buraya** mount et —
> aksi halde API anahtarları ve siparişler her deploy'da sıfırlanır.

```
[1] Domain al ──▶ [2] Deploy (API+frontend) ──▶ [3] Domain'i bağla
                                                       │
[6] Launch ◀── [5] SMTP (email) ◀── [4] Stripe (ödeme) ◀┘
```

---

## 1. Domain al  (~10 dk)

Bir alan adı sağlayıcısından (Namecheap, Cloudflare, Porkbun) domain al.
Örnek: `shadowprompt.io`. **Öneri:** DNS'i Cloudflare'de yönet (ücretsiz, kolay).

Planlanan alt alanlar:
- `shadowprompt.io` → frontend
- `api.shadowprompt.io` → API

---

## 2. Deploy  (~30 dk)

Üç yol var — **0 (Kartsız/ücretsiz, en hızlı başlangıç)**, **A (Fly.io)** ya da
**B (Render, CLI yok)**.

### Yol 0 — Hugging Face Spaces (API) + Vercel (frontend) — KARTSIZ ⭐

Kredi kartı gerektirmez, ücretsiz başlar. Adım-adım kılavuz:
**[`deploy/huggingface/SETUP.md`](deploy/huggingface/SETUP.md)**.

- Backend → HF Docker Space (`deploy/huggingface/Dockerfile` + Space `README.md`).
- Frontend → Vercel (root dir `frontend`, `NEXT_PUBLIC_API_URL` = Space URL'i).
- Domain ve ödeme sonra eklenebilir; çekirdek ürün dakikalar içinde canlı.

> Uyarı: Ücretsiz Space boştayken uyur ve SQLite verisi kalıcı değildir
> (kayıtlar restart'ta sıfırlanır). Üretim kalıcılığı için Fly.io (Yol A) ya da
> HF Persistent Storage / Postgres önerilir.

### Yol A — Fly.io (API) + Vercel (frontend)

```bash
# 2A.1 — Fly CLI kur (macOS)
brew install flyctl
fly auth login                       # tarayıcıda giriş

# 2A.2 — API app + kalıcı volume (fly.toml zaten hazır)
fly apps create shadowprompt
fly volumes create sp_data --size 1 --region fra   # kendi bölgene göre

# 2A.3 — Secrets üret + ayarla
fly secrets set SHADOWPROMPT_ADMIN_TOKEN=$(python3 -c "import secrets;print(secrets.token_urlsafe(32))")
fly secrets set SHADOWPROMPT_CORS_ORIGINS=https://shadowprompt.io

# 2A.4 — Deploy
fly deploy
# → https://shadowprompt.fly.dev (geçici URL; sonra domain bağlanacak)
```

**Frontend → Vercel** (Next.js için en doğal ev):
1. [vercel.com](https://vercel.com) → **Add New → Project** → repoyu içe aktar
2. **Root Directory:** `frontend`
3. **Environment Variable:** `NEXT_PUBLIC_API_URL = https://api.shadowprompt.io`
4. **Deploy** → `https://...vercel.app`

### Yol B — Render (tek panel, CLI yok)

1. [render.com](https://render.com) → **New → Blueprint** → repoyu bağla
2. Render `render.yaml`'ı okur → **api** (disk'li) + **frontend** servislerini kurar
3. Dashboard'da ayarla:
   - api → `SHADOWPROMPT_CORS_ORIGINS = https://shadowprompt.io`
   - frontend → `NEXT_PUBLIC_API_URL = https://<api-servisi>.onrender.com`
4. `SHADOWPROMPT_ADMIN_TOKEN` Render tarafından otomatik üretilir (Blueprint'te `generateValue`).

---

## 3. Domain'i bağla  (~15 dk + DNS yayılma)

### Fly (API)
```bash
fly certs add api.shadowprompt.io
fly certs show api.shadowprompt.io     # gereken DNS kaydını gösterir
```
DNS sağlayıcında (Cloudflare) gösterilen **CNAME/A** kaydını ekle.

### Vercel (frontend)
Vercel projesi → **Settings → Domains** → `shadowprompt.io` ekle → istenen DNS
kaydını gir.

> Domain bağlandıktan sonra adım 2'deki `SHADOWPROMPT_CORS_ORIGINS` ve
> `NEXT_PUBLIC_API_URL` değerlerinin **gerçek domain'lerle** eşleştiğinden emin
> ol; gerekiyorsa güncelle + yeniden deploy et.

---

## 4. Stripe — gerçek ödeme  (~20 dk)

Kod stub'dan **otomatik** gerçek Stripe'a geçer; sadece 3 secret gerekir.

1. [stripe.com](https://stripe.com) → hesap aç (önce **Test mode**'da dene).
2. **Products → Add product:**
   - Ad: `SHADOWPROMPT Research`
   - Fiyat: **Recurring**, `$29 / month` → kaydet → **Price ID**'yi kopyala (`price_...`).
3. **Developers → API keys** → **Secret key** (`sk_live_...` ya da test'te `sk_test_...`).
4. **Developers → Webhooks → Add endpoint:**
   - URL: `https://api.shadowprompt.io/billing/webhook`
   - Events: `checkout.session.completed`, `customer.subscription.deleted`, `customer.subscription.updated`
   - **Signing secret**'i kopyala (`whsec_...`).
5. Secret'ları ayarla (Fly örneği; Render'da dashboard'dan gir):
```bash
fly secrets set \
  STRIPE_SECRET_KEY=sk_live_xxx \
  STRIPE_PRICE_RESEARCH=price_xxx \
  STRIPE_WEBHOOK_SECRET=whsec_xxx
```
6. `GET /billing/plans` artık `"provider":"stripe"` döner. Bir test aboneliğiyle
   uçtan uca dene (Stripe test kartı `4242 4242 4242 4242`).

> Fiyatı değiştirmek istersen: kodda `src/billing/plans.py` (görünen `price_usd`)
> + Stripe'taki price. İkisi tutmalı.

---

## 5. SMTP — makbuz e-postası  (~15 dk)

Bir e-posta sağlayıcısı seç (SendGrid / Postmark / Resend — hepsinde ücretsiz
kademe var), bir API key al, domain'ini doğrula (SPF/DKIM).

**SendGrid örneği** (Fly):
```bash
fly secrets set \
  SHADOWPROMPT_SMTP_HOST=smtp.sendgrid.net \
  SHADOWPROMPT_SMTP_PORT=587 \
  SHADOWPROMPT_SMTP_USER=apikey \
  SHADOWPROMPT_SMTP_PASS=SG.xxxxx \
  "SHADOWPROMPT_EMAIL_FROM=SHADOWPROMPT <no-reply@shadowprompt.io>"
```
SMTP ayarlanmazsa kod sessizce e-posta göndermez (ürün yine çalışır).

---

## 6. İlk admin + smoke test + launch  (~10 dk)

```bash
# İlk kalıcı admin anahtarını üret (break-glass token yerine)
fly ssh console -C "python3 scripts/create_admin.py ops"   # secret'i kaydet
# Render'da: dashboard → Shell → aynı komut

# Sağlık kontrolü
curl https://api.shadowprompt.io/ready          # {"ready": true ...}
curl https://api.shadowprompt.io/billing/plans  # "provider": "stripe"
```

Tarayıcıda smoke test: `/` · `/search` · `/archaeology` · `/developers` ·
`/pricing` · `/account`. `https://shadowprompt.io/sitemap.xml` ve `/robots.txt`
çözülmeli.

**Launch:** [`LAUNCH.md`](LAUNCH.md)'deki HN/Reddit/X kopyalarını + [`DEMO.md`](DEMO.md)
senaryosunu kullan. Yatırımcı/B2B için [`PITCH.md`](PITCH.md).

---

## ✅ Go-Live Checklist

- [ ] Domain alındı, DNS Cloudflare'de
- [ ] API deploy edildi (Fly/Render), `/ready` 200 dönüyor
- [ ] Frontend deploy edildi (Vercel/Render), API'ye bağlı
- [ ] `api.` ve kök domain bağlandı, TLS aktif
- [ ] `SHADOWPROMPT_ENV=production` + güçlü `SHADOWPROMPT_ADMIN_TOKEN` + doğru `CORS_ORIGINS`
- [ ] Stripe product/price/webhook + 3 secret; test aboneliği geçti
- [ ] SMTP secret'ları; bir makbuz e-postası ulaştı
- [ ] İlk admin anahtarı üretildi; break-glass token kaldırıldı (opsiyonel)
- [ ] `sitemap.xml` + `robots.txt` çözülüyor
- [ ] `LEGAL.md` operatör checklist'i tamam (public yapacaksan iletişim/DMCA)
- [ ] Launch kopyaları + demo hazır

---

## ⚠️ Hukuki hatırlatma

Public bir arşiv olarak yayınlamak, üçüncü-taraf prompt içeriği nedeniyle IP
riski taşır ([`LEGAL.md`](LEGAL.md)). En düşük-riskli para kazanma yolu **B2B
pivot**: aynı motoru şirketlerin **kendi** promptları için sat. Karar vermeden
önce `LEGAL.md` operatör checklist'ini tamamla.
