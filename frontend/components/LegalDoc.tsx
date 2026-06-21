import type { ReactNode } from "react";

export default function LegalDoc({ title, updated, children }: {
  title: string; updated: string; children: ReactNode;
}) {
  return (
    <div style={{ maxWidth: 760, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.25rem" }}>{title}</h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.75rem", marginBottom: "1.75rem" }}>
        Son güncelleme: {updated}
      </p>
      <div style={{ color: "var(--text)", fontSize: "0.88rem", lineHeight: 1.7 }}>
        {children}
      </div>
      <p style={{ color: "var(--text-muted)", fontSize: "0.78rem", marginTop: "2rem", borderTop: "1px solid var(--border)", paddingTop: "1rem" }}>
        Bu özet bilgilendirme amaçlıdır; tam metin repodaki ilgili <code>.md</code> dosyasındadır.
      </p>
    </div>
  );
}

export function Section({ heading, children }: { heading: string; children: ReactNode }) {
  return (
    <section style={{ marginBottom: "1.5rem" }}>
      <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.5rem", color: "var(--accent-lt)" }}>
        {heading}
      </h2>
      <div style={{ color: "var(--text-muted)" }}>{children}</div>
    </section>
  );
}
