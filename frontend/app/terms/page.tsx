import type { Metadata } from "next";
import LegalDoc, { Section } from "@/components/LegalDoc";

export const metadata: Metadata = {
  title: "Hizmet Şartları",
  description: "SHADOWPROMPT hizmet şartları — kullanım, API anahtarları, ödeme ve sorumluluk.",
};

export default function TermsPage() {
  return (
    <LegalDoc title="Hizmet Şartları" updated="21 Haziran 2026">
      <Section heading="1. Sözleşme">
        SHADOWPROMPT web sitesi veya API&apos;sini (&ldquo;Hizmet&rdquo;) kullanarak bu şartları
        kabul edersiniz. Bir kurum adına kullanıyorsanız, kurum adına kabul etmiş olursunuz.
      </Section>
      <Section heading="2. Hizmet">
        AI sistem promptları için araştırma/şeffaflık platformu: arama, karşılaştırma, analiz
        ve REST API. Erişim kademeleri (anonim, Free, Research) Fiyatlandırma sayfasındaki
        dakika-başı rate limitlerine tabidir.
      </Section>
      <Section heading="3. API Anahtarları">
        Anahtarınızı gizli tutmaktan ve anahtarınızla yapılan tüm etkinlikten siz sorumlusunuz.
        Kötüye kullanım, ödememe veya ihlal durumunda anahtarları sınırlayabilir veya iptal
        edebiliriz.
      </Section>
      <Section heading="4. Kabul Edilebilir Kullanım">
        Rate limitleri aşmama/atlatmama, anahtar paylaşıp limit delmeme, yetkisiz toplu erişim
        satışı yapmama, platforma saldırmama/aşırı yüklememe konusunda anlaşırsınız. Arşiv içeriği
        üçüncü tarafların haklarını ihlal edecek şekilde kullanılamaz (bkz. <code>LEGAL.md</code>).
      </Section>
      <Section heading="5. Ücretli Planlar & Ödeme">
        Ücretli kademeler, ödeme işlemcisi (Stripe) üzerinden peşin ve yinelenen olarak
        faturalandırılır. İstediğiniz an iptal edebilirsiniz; erişim mevcut fatura döneminin
        sonuna kadar sürer. Ödenmiş ücretler, yasa gerektirmedikçe iade edilmez. Başarısız ödeme
        Free kademeye düşürmeye yol açabilir.
      </Section>
      <Section heading="6. İçerik & Fikri Mülkiyet">
        Hizmet yazılımı MIT lisanslıdır. Arşivlenen prompt içeriği ilgili sağlayıcılara aittir;
        kaldırma süreci <code>/legal</code> sayfasındadır.
      </Section>
      <Section heading="7. Erişilebilirlik & Sorumluluk Reddi">
        Hizmet &ldquo;olduğu gibi&rdquo;, hiçbir garanti olmaksızın sunulur. Kesintisiz erişim
        garanti edilmez. Yasaların izin verdiği azami ölçüde dolaylı zararlardan sorumlu değiliz;
        toplam sorumluluğumuz son 12 ayda ödediğiniz ücretle sınırlıdır.
      </Section>
      <Section heading="8. Değişiklikler">
        Bu şartları güncelleyebiliriz; önemli değişiklikler sitede duyurulur. Sonraki kullanım
        kabul anlamına gelir.
      </Section>
    </LegalDoc>
  );
}
