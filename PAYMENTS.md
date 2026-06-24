# Ödeme Altyapısı — Kurulum & İşleyiş

SHADOWPROMPT iki ödeme rayını destekler. İkisi de kodda **hazırdır**; canlıya
almak için yalnızca ortam değişkenlerini doldurmak gerekir. Hiçbir kademe ödeme
olmadan da çalışır (anonim/free), ödeme yalnızca **Research** kademesine yükseltme
içindir.

| Ray | Hesap gerekir mi? | Otomatik mi? | Ne zaman? |
|---|---|---|---|
| **Havale / EFT** | Hayır (sadece banka hesabın) | Admin onayı (tek tık) | **Hemen** |
| **Online kart / sanal POS (iyzico)** | Evet (iyzico) | Tam otomatik (callback) | Hesap açınca |
| Stripe (kart, global) | Evet (Stripe) | Tam otomatik (webhook) | Hesap açınca |

---

## 1) Havale / EFT — hesapsız, bugün aktif

**Kurulum.** Sunucu ortamına banka bilgilerini gir:

```bash
SHADOWPROMPT_BANK_NAME="Ziraat Bankası"
SHADOWPROMPT_BANK_ACCOUNT_NAME="Ad Soyad / Şirket Ünvanı"
SHADOWPROMPT_BANK_IBAN="TR.. .... .... .... .... .... .."
SHADOWPROMPT_BANK_CURRENCY="TRY"
SHADOWPROMPT_BANK_NOTE="Açıklama kısmına referans kodunu yazın."
SHADOWPROMPT_ADMIN_TOKEN="<uzun-rastgele-değer>"   # admin onayı için
```

Tutar `src/billing/plans.py` içindeki `price_try` (varsayılan 999 TL/ay).

**İşleyiş.**
1. Müşteri `/pricing` sayfasındaki **Havale/EFT** panelinde API anahtarını girip
   sipariş oluşturur → IBAN + benzersiz **referans kodu** alır (`SP-XXXXXXXX`).
2. Müşteri kendi bankasından transferi yapar, açıklamaya referans kodunu yazar.
3. Sen `/admin` → **Havale/EFT Siparişleri**'nde transferi görüp **Onayla**'ya
   basarsın → anahtar Research'e yükselir, makbuz e-postası gider.
4. Müşteri durumu `/account` sayfasında veya
   `GET /billing/bank-transfer/{referans}` ucundan takip eder.

Onay **idempotent**'tir: çift tık bir kez yükseltir.

**API.**
- `POST /billing/bank-transfer` `{api_key, plan, email?}` → sipariş + banka detay
- `GET  /billing/bank-transfer/{ref}` → durum
- `POST /billing/my-orders` `{api_key}` → kullanıcının kendi siparişleri
- `GET  /billing/bank-transfer` *(admin)* → bekleyenler
- `POST /billing/bank-transfer/{ref}/confirm` *(admin)* → onay + yükseltme
- `POST /billing/bank-transfer/{ref}/reject` *(admin)*

---

## 2) Online kart / sanal POS — iyzico (Türkiye)

Türkiye için sanal POS rayı. iyzico hesabını açtığında:

```bash
SHADOWPROMPT_BILLING_PROVIDER=iyzico
IYZICO_API_KEY=...
IYZICO_SECRET=...
IYZICO_BASE_URL=https://sandbox-api.iyzipay.com   # prod: https://api.iyzipay.com
pip install iyzipay
```

**İşleyiş.**
1. Checkout başlatılır (`POST /billing/checkout`, `success_url` = API'nin
   `…/billing/iyzico/callback` ucu). iyzico Checkout Form URL'i döner.
2. Müşteri iyzico sayfasında kartıyla öder.
3. iyzico ödeme sonrası `token`'ı **callback** ucumuza gönderir.
4. `POST/GET /billing/iyzico/callback` token'ı iyzico'dan **doğrular**
   (`retrieve`) ve eşleşen oturumu **idempotent** olarak fulfil eder → yükseltme.

Kimlik bilgileri yoksa sağlayıcı **stub**'a düşer (çökmez); stub modunda callback
herhangi bir token'ı "başarılı" kabul eder, böylece akış geliştirme/demo'da uçtan
uca denenebilir.

---

## 3) Stripe (kart, global) — opsiyonel

```bash
SHADOWPROMPT_BILLING_PROVIDER=stripe   # veya auto (key varsa Stripe seçer)
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_RESEARCH=price_...
pip install stripe
```

Fulfilment `POST /billing/webhook` (`checkout.session.completed`) ile; iptal/past-due
abonelik webhook'larıyla otomatik düşürme yapılır.

---

## Sağlayıcı seçimi

`SHADOWPROMPT_BILLING_PROVIDER`: `auto` (varsayılan — `STRIPE_SECRET_KEY` varsa
Stripe, yoksa stub) · `stripe` · `iyzico` · `stub`. Yanlış/eksik konfigürasyon
her zaman **stub**'a düşer; havale rayı bundan bağımsız her zaman çalışır.

## Makbuz

`src/email/templates.py` → `payment_receipt` para birimine duyarlıdır
(USD `$29`, TRY `999 TRY`). E-posta sağlayıcısı `src/email/provider.py`
(SMTP/konsol/stub) ile gönderilir; yapılandırılmamışsa sessizce atlanır.
