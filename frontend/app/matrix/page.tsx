"use client";

import { useEffect, useState, type CSSProperties } from "react";
import { api } from "@/lib/api";

interface Provider { provider: string; prompt_count: number; scores: Record<string, number>; }

const CAT_LABEL: Record<string, string> = {
  safety_restrictions: "Güvenlik", persona_definition: "Persona", tool_use: "Araç",
  memory_policy: "Bellek", output_format: "Format", political_framing: "Politik",
  copyright: "Telif", jailbreak_resistance: "Jailbreak",
};

// 0 → transparent, 1 → full violet. A simple heatmap ramp.
function cell(score: number): CSSProperties {
  const a = Math.min(1, Math.max(0, score));
  return {
    background: `rgba(124, 58, 237, ${a * 0.85})`,
    color: a > 0.5 ? "#fff" : "var(--text-muted)",
    textAlign: "center", padding: "0.45rem 0.3rem", fontSize: "0.72rem",
    fontWeight: a > 0.4 ? 700 : 400, borderRadius: 4, fontVariantNumeric: "tabular-nums",
  };
}

export default function MatrixPage() {
  const [categories, setCategories] = useState<string[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    api.policyMatrix()
      .then((r) => { setCategories(r.categories); setProviders(r.providers); })
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>🗺️ Politika Matrisi</h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem", lineHeight: 1.6, maxWidth: 680 }}>
        Hangi sağlayıcı neyi ne kadar vurguluyor? Her hücre, bir sağlayıcının o kategoriye
        ortalama ağırlığı (0–1). Koyu = daha güçlü vurgu. Ticari AI promptlarının
        nasıl farklılaştığının ısı haritası.
      </p>

      {loading && <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Yükleniyor…</p>}
      {error && <p style={{ color: "var(--red)", fontSize: "0.85rem" }}>API offline — backend&apos;i başlat.</p>}

      {!loading && !error && providers.length > 0 && (
        <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: 10 }}>
          <table style={{ borderCollapse: "separate", borderSpacing: 4, width: "100%", minWidth: 720 }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.7rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>Sağlayıcı</th>
                {categories.map((c) => (
                  <th key={c} style={{ padding: "0.5rem 0.3rem", fontSize: "0.66rem", color: "var(--text-muted)", fontWeight: 600 }}>
                    {CAT_LABEL[c] ?? c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {providers.map((p) => (
                <tr key={p.provider}>
                  <td style={{ padding: "0.45rem 0.5rem", fontSize: "0.78rem", fontWeight: 700, whiteSpace: "nowrap" }}>
                    {p.provider}
                    <span style={{ color: "var(--text-muted)", fontWeight: 400, fontSize: "0.68rem" }}> · {p.prompt_count}</span>
                  </td>
                  {categories.map((c) => (
                    <td key={c} style={cell(p.scores[c] ?? 0)} title={`${p.provider} · ${CAT_LABEL[c] ?? c}: ${(p.scores[c] ?? 0).toFixed(2)}`}>
                      {(p.scores[c] ?? 0).toFixed(2)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: "1rem" }}>
        Skorlar 8-kategorili sezgisel analizden gelir (sağlayıcı başına prompt ortalaması).
      </p>
    </div>
  );
}
