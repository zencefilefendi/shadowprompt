"use client";

import { useEffect, useState, type CSSProperties } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import BankTransferPanel from "./BankTransferPanel";

interface PlanCard {
  id: string;
  label: string;
  price: string;
  rpm: number;
  highlight?: boolean;
  cta: string;
  href: string;
  features: string[];
}

const card: CSSProperties = {
  background: "var(--bg-card)", border: "1px solid var(--border)",
  borderRadius: 12, padding: "1.5rem", display: "flex", flexDirection: "column",
};

export default function PricingPage() {
  const [researchPrice, setResearchPrice] = useState(29);
  const [researchRpm, setResearchRpm] = useState(600);

  useEffect(() => {
    api.billingPlans()
      .then((r) => {
        const research = r.plans.find((p) => p.id === "research");
        if (research) { setResearchPrice(research.price_usd); setResearchRpm(research.rpm); }
      })
      .catch(() => {});
  }, []);

  const plans: PlanCard[] = [
    {
      id: "anon", label: "Anonim", price: "$0", rpm: 10, cta: "Hemen kullan", href: "/search",
      features: ["Dakikada 10 istek (IP başına)", "Tüm tarama uçları", "Anahtar gerekmez"],
    },
    {
      id: "free", label: "Free", price: "$0", rpm: 60, cta: "Ücretsiz anahtar al", href: "/developers",
      features: ["Dakikada 60 istek", "Kullanım takibi", "Export erişimi", "Self-serve anahtar"],
    },
    {
      id: "research", label: "Research", price: `$${researchPrice}`, rpm: researchRpm, highlight: true,
      cta: "Yükselt", href: "/developers",
      features: [`Dakikada ${researchRpm} istek`, "Öncelikli rate limit", "Bulk export", "Webhook erişimi", "E-posta desteği"],
    },
  ];

  const faqs = [
    ["Anahtarsız kullanabilir miyim?", "Evet — anonim kademe dakikada 10 istekle çalışır. Daha yüksek limit için ücretsiz bir anahtar al."],
    ["Nasıl ödeme alıyorsunuz?", "İki yöntem: (1) Havale/EFT — kart gerektirmez, IBAN'a transfer + referans kodu, onayınca yükseltilir. (2) Online kart/sanal POS — aktif olduğunda anında. Kart bilgisi bizde saklanmaz."],
    ["İstediğim an iptal edebilir miyim?", "Evet. İptal sonrası erişim mevcut dönemin sonuna kadar sürer, sonra Free kademeye düşer."],
    ["Verilerimi nasıl kullanıyorsunuz?", "Çerez yok, ham IP saklamıyoruz. Detay için Gizlilik Politikası."],
  ];

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2.5rem 1.5rem" }}>
      <div style={{ textAlign: "center", marginBottom: "2.5rem" }}>
        <h1 style={{ fontSize: "2rem", fontWeight: 900, marginBottom: "0.5rem", letterSpacing: "-0.02em" }}>
          Basit, şeffaf fiyatlandırma
        </h1>
        <p style={{ color: "var(--text-muted)", fontSize: "1rem", maxWidth: 540, margin: "0 auto", lineHeight: 1.6 }}>
          Anonim başla, ihtiyacın büyüdükçe yükselt. Gizli ücret yok, istediğin an iptal.
        </p>
      </div>

      {/* Plan cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "1.25rem", marginBottom: "3rem" }}>
        {plans.map((p) => (
          <div key={p.id} style={{ ...card, ...(p.highlight ? { borderColor: "var(--accent)", boxShadow: "0 0 0 1px var(--accent)" } : {}) }}>
            {p.highlight && (
              <span style={{ alignSelf: "flex-start", fontSize: "0.62rem", fontWeight: 800, textTransform: "uppercase", letterSpacing: "0.08em", color: "#fff", background: "var(--accent)", borderRadius: 999, padding: "2px 9px", marginBottom: "0.75rem" }}>
                En popüler
              </span>
            )}
            <div style={{ fontSize: "1.05rem", fontWeight: 700 }}>{p.label}</div>
            <div style={{ margin: "0.4rem 0 0.2rem" }}>
              <span style={{ fontSize: "2rem", fontWeight: 900, color: "var(--accent-lt)" }}>{p.price}</span>
              {p.price !== "$0" && <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>/ay</span>}
            </div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "1rem" }}>{p.rpm} istek/dakika</div>
            <ul style={{ listStyle: "none", padding: 0, margin: "0 0 1.25rem", display: "flex", flexDirection: "column", gap: "0.45rem", flex: 1 }}>
              {p.features.map((f) => (
                <li key={f} style={{ fontSize: "0.82rem", color: "var(--text)", display: "flex", gap: "0.5rem" }}>
                  <span style={{ color: "var(--green)" }}>✓</span> {f}
                </li>
              ))}
            </ul>
            <Link href={p.href} style={{
              textAlign: "center", textDecoration: "none", borderRadius: 8, padding: "0.6rem 1rem",
              fontSize: "0.88rem", fontWeight: 700,
              background: p.highlight ? "var(--accent)" : "var(--bg-input)",
              color: p.highlight ? "#fff" : "var(--text)",
              border: p.highlight ? "none" : "1px solid var(--border)",
            }}>
              {p.cta}
            </Link>
          </div>
        ))}
      </div>

      {/* Bank transfer / havale-EFT */}
      <BankTransferPanel />

      {/* FAQ */}
      <h2 style={{ fontSize: "1.1rem", fontWeight: 800, marginBottom: "1rem", textAlign: "center" }}>
        Sık sorulanlar
      </h2>
      <div style={{ display: "grid", gap: "0.75rem", maxWidth: 720, margin: "0 auto" }}>
        {faqs.map(([q, a]) => (
          <div key={q} style={{ ...card, padding: "1rem 1.25rem" }}>
            <div style={{ fontWeight: 700, fontSize: "0.9rem", marginBottom: "0.3rem" }}>{q}</div>
            <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", lineHeight: 1.6 }}>{a}</div>
          </div>
        ))}
      </div>

      <p style={{ textAlign: "center", color: "var(--text-muted)", fontSize: "0.78rem", marginTop: "2rem" }}>
        Devam ederek <Link href="/terms" style={{ color: "var(--accent-lt)" }}>Hizmet Şartları</Link> ve{" "}
        <Link href="/privacy" style={{ color: "var(--accent-lt)" }}>Gizlilik Politikası</Link>&apos;nı kabul edersin.
      </p>
    </div>
  );
}
