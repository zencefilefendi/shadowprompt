import type { Metadata } from "next";
import LegalDoc, { Section } from "@/components/LegalDoc";

export const metadata: Metadata = {
  title: "Gizlilik Politikası",
  description: "SHADOWPROMPT gizlilik politikası — çerez yok, ham IP saklanmaz, cookieless analytics.",
};

export default function PrivacyPage() {
  return (
    <LegalDoc title="Gizlilik Politikası" updated="21 Haziran 2026">
      <Section heading="Özet">
        SHADOWPROMPT gizlilik-öncelikli tasarlandı. <strong style={{ color: "var(--text)" }}>
        Takip çerezi kullanmıyoruz ve ham IP adresi saklamıyoruz.</strong> Analytics toplu ve
        çerezsizdir.
      </Section>
      <Section heading="Topladıklarımız">
        <ul style={{ paddingLeft: "1.1rem", margin: 0 }}>
          <li><strong>API anahtarları:</strong> yalnız SHA-256 hash olarak saklanır; ham secret
            bir kez gösterilir, geri alınamaz. Rate limit + kullanım paneli için sayaç/zaman tutulur.</li>
          <li><strong>Cookieless analytics:</strong> her görüntülenmede path ve <em>günlük,
            geri-döndürülemez ziyaretçi hash&apos;i</em> (tarih + sunucu salt + IP + user-agent)
            saklanır. Tarih karıştığı için hash her gün döner; bireye günler arası bağlanamaz.
            Ham IP asla saklanmaz. Arama sorguları toplu olarak tutulur.</li>
          <li><strong>Ödeme:</strong> işlemci (Stripe) üzerinden. Kart numarası saklamayız;
            plan + checkout durumu kaydedilir.</li>
          <li><strong>Kaldırma/iletişim talepleri:</strong> talebi işlemek için verdiğiniz
            iletişim bilgisi saklanır.</li>
        </ul>
      </Section>
      <Section heading="Yapmadıklarımız">
        Takip çerezi yok, reklam pikseli yok, siteler-arası takip yok. Kişisel veri satışı/kiralaması
        yok. Ham IP veya kart bilgisi saklama yok.
      </Section>
      <Section heading="Haklarınız">
        API anahtarınıza veya bir iletişim talebine bağlı verilere erişim/silme talebini
        <code>/legal</code> adresinden iletebilirsiniz. Analytics takma-adlı ve günlük rotasyonlu
        olduğundan bireysel olarak size bağlanamaz.
      </Section>
      <Section heading="Üçüncü Taraflar">
        Stripe (ödeme), hosting/CDN (sunum; altyapı düzeyinde standart sunucu logları olabilir).
      </Section>
    </LegalDoc>
  );
}
