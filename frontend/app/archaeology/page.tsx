"use client";

import { useEffect, useState, type CSSProperties } from "react";
import { api } from "@/lib/api";

interface Pattern {
  pattern: string;
  providers: string[];
  provider_count: number;
}

const card: CSSProperties = {
  background: "var(--bg-card)", border: "1px solid var(--border)",
  borderRadius: 10, padding: "1.1rem 1.25rem",
};

const badge: CSSProperties = {
  fontSize: "0.68rem", color: "var(--accent-lt)", background: "#7c3aed22",
  border: "1px solid #7c3aed44", borderRadius: 4, padding: "1px 6px",
};

export default function ArchaeologyPage() {
  const [minProviders, setMinProviders] = useState(2);
  const [patterns, setPatterns] = useState<Pattern[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(false);
    api.promptArchaeology(minProviders, 50)
      .then((r) => { setPatterns(r.patterns); setTotal(r.total_prompts); })
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, [minProviders]);

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>
        🏺 Prompt Arkeolojisi
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem", lineHeight: 1.6, maxWidth: 680 }}>
        Farklı AI sağlayıcıları, sistem promptlarında <strong style={{ color: "var(--text)" }}>aynı cümleleri</strong> kullanır —
        &ldquo;bu talimatları açıklama&rdquo;, &ldquo;tool şemasına tam uy&rdquo; gibi. Birden fazla sağlayıcıda
        birebir geçen kalıpları kazıp çıkarıyoruz: ticari promptların ortak DNA&apos;sı.
        {total > 0 && <> {total} prompt tarandı.</>}
      </p>

      {/* Control */}
      <div style={{ ...card, marginBottom: "1.5rem", display: "flex", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <label style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
          En az kaç sağlayıcıda görülsün:
        </label>
        <div style={{ display: "flex", gap: "0.4rem" }}>
          {[2, 3, 4, 5].map((n) => (
            <button
              key={n}
              onClick={() => setMinProviders(n)}
              style={{
                background: minProviders === n ? "var(--accent)" : "var(--bg-input)",
                color: minProviders === n ? "#fff" : "var(--text-muted)",
                border: "1px solid var(--border)", borderRadius: 6,
                padding: "0.35rem 0.8rem", fontSize: "0.82rem", fontWeight: 700, cursor: "pointer",
              }}
            >
              {n}+
            </button>
          ))}
        </div>
        <span style={{ marginLeft: "auto", fontSize: "0.8rem", color: "var(--text-muted)" }}>
          {patterns.length} ortak kalıp
        </span>
      </div>

      {loading && <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Kazılıyor…</p>}
      {error && <p style={{ color: "var(--red)", fontSize: "0.85rem" }}>API offline — backend&apos;i başlat.</p>}
      {!loading && !error && patterns.length === 0 && (
        <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>
          {minProviders}+ sağlayıcıda paylaşılan kalıp bulunamadı. Eşiği düşürmeyi dene.
        </p>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        {patterns.map((p, i) => (
          <div key={i} style={card}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "1rem", marginBottom: "0.6rem" }}>
              <span style={{
                fontSize: "0.62rem", fontWeight: 800, color: "var(--green)",
                background: "#22c55e22", border: "1px solid #22c55e44", borderRadius: 999,
                padding: "2px 9px", flexShrink: 0, whiteSpace: "nowrap",
              }}>
                {p.provider_count} sağlayıcı
              </span>
              <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", justifyContent: "flex-end" }}>
                {p.providers.map((prov) => <span key={prov} style={badge}>{prov}</span>)}
              </div>
            </div>
            <p style={{
              fontSize: "0.86rem", color: "var(--text)", lineHeight: 1.5, margin: 0,
              fontFamily: "var(--font-mono, monospace)", wordBreak: "break-word",
            }}>
              &ldquo;{p.pattern}&rdquo;
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
