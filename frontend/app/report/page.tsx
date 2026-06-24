"use client";

import { useEffect, useState } from "react";
import { api, type TransparencyReport } from "@/lib/api";

const CAT_LABEL: Record<string, string> = {
  safety_restrictions: "Güvenlik kısıtları", persona_definition: "Persona tanımı",
  tool_use: "Araç kullanımı", memory_policy: "Bellek politikası",
  output_format: "Çıktı formatı", political_framing: "Politik çerçeve",
  copyright: "Telif", jailbreak_resistance: "Jailbreak direnci",
};

function bar(value: number, max: number) {
  const pct = max > 0 ? Math.min(100, (value / max) * 100) : 0;
  return (
    <div style={{ background: "var(--border)", borderRadius: 4, height: 8, width: "100%", overflow: "hidden" }}>
      <div style={{ background: "var(--accent, #7c3aed)", height: "100%", width: `${pct}%` }} />
    </div>
  );
}

export default function ReportPage() {
  const [report, setReport] = useState<TransparencyReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    api.transparencyReport()
      .then(setReport)
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

  const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  const maxDensity = report?.instruction_density_ranking[0]?.density ?? 1;

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>📊 AI Şeffaflık Raporu</h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem", lineHeight: 1.6, maxWidth: 680 }}>
        Arşivin tek bakışta özeti: hangi sağlayıcılar promptlarına en çok davranış kuralı
        yüklüyor, kategori manzarası ve sağlayıcılar arası ortak iskelet. Otomatik üretilir.
      </p>

      {loading && <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Yükleniyor…</p>}
      {error && <p style={{ color: "var(--red)", fontSize: "0.85rem" }}>API offline — backend&apos;i başlat.</p>}

      {!loading && !error && report && (
        <>
          <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", marginBottom: "2rem" }}>
            {[
              ["Sağlayıcı", report.totals.providers],
              ["Prompt", report.totals.prompts],
              ["Kategori", report.totals.categories],
            ].map(([label, value]) => (
              <div key={label} style={{ flex: "1 1 120px", border: "1px solid var(--border)", borderRadius: 10, padding: "1rem", textAlign: "center" }}>
                <div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{value}</div>
                <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>{label}</div>
              </div>
            ))}
          </div>

          <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.8rem" }}>Talimat yoğunluğu sıralaması</h2>
          <div style={{ border: "1px solid var(--border)", borderRadius: 10, padding: "1rem", marginBottom: "2rem" }}>
            {report.instruction_density_ranking.slice(0, 12).map((r, i) => (
              <div key={r.provider} style={{ display: "grid", gridTemplateColumns: "1.4rem 8rem 1fr 3rem", gap: "0.6rem", alignItems: "center", padding: "0.35rem 0" }}>
                <span style={{ color: "var(--text-muted)", fontSize: "0.78rem", textAlign: "right" }}>{i + 1}</span>
                <span style={{ fontSize: "0.82rem", fontWeight: 700, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.provider}</span>
                {bar(r.density, maxDensity)}
                <span style={{ fontSize: "0.75rem", color: "var(--text-muted)", fontVariantNumeric: "tabular-nums", textAlign: "right" }}>{r.density.toFixed(3)}</span>
              </div>
            ))}
          </div>

          <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.8rem" }}>Kategori manzarası</h2>
          <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: 10, marginBottom: "2rem" }}>
            <table style={{ borderCollapse: "collapse", width: "100%", minWidth: 480 }}>
              <thead>
                <tr style={{ textAlign: "left", color: "var(--text-muted)", fontSize: "0.7rem", textTransform: "uppercase", letterSpacing: "0.04em" }}>
                  <th style={{ padding: "0.6rem 0.8rem" }}>Kategori</th>
                  <th style={{ padding: "0.6rem 0.8rem" }}>Ortalama</th>
                  <th style={{ padding: "0.6rem 0.8rem" }}>Lider</th>
                </tr>
              </thead>
              <tbody>
                {report.category_landscape.map((c) => (
                  <tr key={c.category} style={{ borderTop: "1px solid var(--border)" }}>
                    <td style={{ padding: "0.5rem 0.8rem", fontSize: "0.82rem", fontWeight: 600 }}>{CAT_LABEL[c.category] ?? c.category}</td>
                    <td style={{ padding: "0.5rem 0.8rem", fontSize: "0.8rem", fontVariantNumeric: "tabular-nums" }}>{c.avg.toFixed(3)}</td>
                    <td style={{ padding: "0.5rem 0.8rem", fontSize: "0.8rem" }}>
                      {c.leader} <span style={{ color: "var(--text-muted)" }}>({c.leader_score.toFixed(2)})</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {report.shared_dna.length > 0 && (
            <>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.8rem" }}>Ortak iskelet DNA&apos;sı</h2>
              <ul style={{ border: "1px solid var(--border)", borderRadius: 10, padding: "1rem 1rem 1rem 2rem", marginBottom: "1.5rem" }}>
                {report.shared_dna.map((d, i) => (
                  <li key={i} style={{ fontSize: "0.82rem", lineHeight: 1.6, marginBottom: "0.5rem" }}>
                    <em style={{ color: "var(--text)" }}>{d.pattern}</em>
                    <span style={{ color: "var(--text-muted)" }}> — {d.provider_count} sağlayıcı ({d.providers.join(", ")})</span>
                  </li>
                ))}
              </ul>
            </>
          )}

          <p style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
            Üretim zamanı: {report.generated_at} ·{" "}
            <a href={`${apiBase}/reports/transparency.md`} style={{ color: "var(--accent, #7c3aed)" }}>Markdown indir</a>
          </p>
        </>
      )}
    </div>
  );
}
