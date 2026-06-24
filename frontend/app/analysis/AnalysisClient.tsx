"use client";
import { useState, useEffect } from "react";
import { api, type ProviderProfile, type CompareResult, type TrendResult } from "@/lib/api";

const CATEGORIES = [
  "safety_restrictions",
  "persona_definition",
  "tool_use",
  "memory_policy",
  "output_format",
  "political_framing",
  "copyright",
  "jailbreak_resistance",
];

const CAT_LABELS: Record<string, string> = {
  safety_restrictions: "Safety",
  persona_definition: "Persona",
  tool_use: "Tool Use",
  memory_policy: "Memory",
  output_format: "Format",
  political_framing: "Politics",
  copyright: "Copyright",
  jailbreak_resistance: "Jailbreak",
};

const PROVIDERS = [
  "OPENAI","ANTHROPIC","XAI","GOOGLE","CURSOR","WINDSURF",
  "PERPLEXITY","MISTRAL","META","MOONSHOT","DEVIN","REPLIT",
  "LOVABLE","MANUS","BOLT","CLINE","CLUELY","BRAVE",
];

// ── Radar chart (pure SVG, no dependencies) ──────────────────────────────

function RadarChart({
  profiles,
  size = 280,
}: {
  profiles: Array<{ label: string; scores: Record<string, number>; color: string }>;
  size?: number;
}) {
  const cx = size / 2;
  const cy = size / 2;
  const r = size * 0.38;
  const n = CATEGORIES.length;
  const angleStep = (2 * Math.PI) / n;

  const point = (i: number, value: number) => {
    const angle = i * angleStep - Math.PI / 2;
    const dist = r * value;
    return [cx + dist * Math.cos(angle), cy + dist * Math.sin(angle)] as [number, number];
  };

  const gridLevels = [0.25, 0.5, 0.75, 1.0];

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {/* Grid */}
      {gridLevels.map((lvl) => (
        <polygon
          key={lvl}
          points={CATEGORIES.map((_, i) => point(i, lvl).join(",")).join(" ")}
          fill="none"
          stroke="var(--border)"
          strokeWidth={0.5}
          opacity={0.6}
        />
      ))}
      {/* Axes */}
      {CATEGORIES.map((_, i) => {
        const [px, py] = point(i, 1.0);
        return <line key={i} x1={cx} y1={cy} x2={px} y2={py} stroke="var(--border)" strokeWidth={0.5} />;
      })}
      {/* Data polygons */}
      {profiles.map(({ label, scores, color }) => {
        const pts = CATEGORIES.map((cat, i) => point(i, scores[cat] ?? 0).join(",")).join(" ");
        return (
          <g key={label}>
            <polygon points={pts} fill={color} fillOpacity={0.15} stroke={color} strokeWidth={1.5} />
          </g>
        );
      })}
      {/* Labels */}
      {CATEGORIES.map((cat, i) => {
        const [px, py] = point(i, 1.18);
        return (
          <text
            key={cat}
            x={px}
            y={py}
            textAnchor="middle"
            dominantBaseline="middle"
            fontSize={8.5}
            fill="var(--text-muted)"
          >
            {CAT_LABELS[cat]}
          </text>
        );
      })}
    </svg>
  );
}

// ── Sparkline ─────────────────────────────────────────────────────────────

function Sparkline({ points, color = "var(--accent-lt)", width = 120, height = 36 }: {
  points: number[];
  color?: string;
  width?: number;
  height?: number;
}) {
  if (points.length < 2) return <span style={{ color: "var(--text-muted)", fontSize: "0.72rem" }}>—</span>;
  const max = Math.max(...points, 0.01);
  const xs = points.map((_, i) => (i / (points.length - 1)) * width);
  const ys = points.map((v) => height - (v / max) * (height - 4) - 2);
  const d = xs.map((x, i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${ys[i].toFixed(1)}`).join(" ");
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
      <path d={d} fill="none" stroke={color} strokeWidth={1.5} strokeLinejoin="round" />
    </svg>
  );
}

// ── Score bar ─────────────────────────────────────────────────────────────

function ScoreBar({ value, color = "var(--accent-lt)" }: { value: number; color?: string }) {
  const pct = Math.round(value * 100);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
      <div style={{ background: "var(--border)", borderRadius: 3, height: 6, width: 80, overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", background: color, transition: "width 0.3s" }} />
      </div>
      <span style={{ fontSize: "0.72rem", fontWeight: 700, minWidth: 28, color }}>{pct}%</span>
    </div>
  );
}

const PROFILE_COLORS = ["#7c3aed", "#f97316", "#22c55e", "#3b82f6", "#ec4899"];

// ────────────────────────────────────────────────────────────────────────────

export default function AnalysisClient() {
  const [tab, setTab] = useState<"overview" | "compare" | "trends">("overview");
  const [profiles, setProfiles] = useState<ProviderProfile[]>([]);
  const [loadingProfiles, setLoadingProfiles] = useState(false);

  // Compare state
  const [provA, setProvA] = useState("OPENAI");
  const [provB, setProvB] = useState("ANTHROPIC");
  const [compare, setCompare] = useState<CompareResult | null>(null);
  const [loadingCompare, setLoadingCompare] = useState(false);
  const [compareError, setCompareError] = useState<string | null>(null);

  // Trends state
  const [trendProv, setTrendProv] = useState("OPENAI");
  const [trendCat, setTrendCat] = useState("safety_restrictions");
  const [trend, setTrend] = useState<TrendResult | null>(null);
  const [loadingTrend, setLoadingTrend] = useState(false);

  useEffect(() => {
    if (tab === "overview" && profiles.length === 0) {
      setLoadingProfiles(true);
      api.allProfiles().then(setProfiles).catch(() => {}).finally(() => setLoadingProfiles(false));
    }
  }, [tab, profiles.length]);

  const doCompare = async () => {
    setLoadingCompare(true);
    setCompareError(null);
    setCompare(null);
    try {
      const r = await api.compareProviders(provA, provB);
      setCompare(r);
    } catch {
      setCompareError("Karşılaştırma başarısız. API çalışıyor mu? Her iki provider'ın prompt dosyaları var mı?");
    } finally {
      setLoadingCompare(false);
    }
  };

  const doTrend = async () => {
    setLoadingTrend(true);
    setTrend(null);
    try {
      const r = await api.trends(trendProv, trendCat, 12);
      setTrend(r);
    } catch {
      setTrend(null);
    } finally {
      setLoadingTrend(false);
    }
  };

  const selectStyle = {
    background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 6,
    padding: "0.4rem 0.75rem", color: "var(--text)", fontSize: "0.82rem", fontFamily: "inherit",
  };

  const tabStyle = (active: boolean) => ({
    background: active ? "var(--accent)" : "var(--bg-input)",
    border: `1px solid ${active ? "var(--accent)" : "var(--border)"}`,
    borderRadius: 6, padding: "0.35rem 1rem", fontSize: "0.82rem", fontWeight: active ? 700 : 400,
    color: active ? "#fff" : "var(--text-muted)", cursor: "pointer", fontFamily: "inherit",
  });

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <div style={{ marginBottom: "1.75rem" }}>
        <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.3rem" }}>🔬 Prompt Analysis</h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>
          Kategori tespiti, provider karşılaştırma ve zaman serisi analizi.
        </p>
      </div>

      {/* Tabs */}
      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "2rem" }}>
        <button style={tabStyle(tab === "overview")} onClick={() => setTab("overview")}>Genel Bakış</button>
        <button style={tabStyle(tab === "compare")} onClick={() => setTab("compare")}>⇄ Karşılaştır</button>
        <button style={tabStyle(tab === "trends")} onClick={() => setTab("trends")}>📈 Trendler</button>
      </div>

      {/* ── OVERVIEW TAB ── */}
      {tab === "overview" && (
        <div>
          {loadingProfiles && <p style={{ color: "var(--text-muted)" }}>Profiller yükleniyor…</p>}
          {profiles.length === 0 && !loadingProfiles && (
            <div style={{ color: "var(--text-muted)", textAlign: "center", padding: "3rem", background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8 }}>
              Henüz analiz edilecek prompt dosyası yüklenemedi. API çalışıyor mu?
            </div>
          )}
          {profiles.length > 0 && (
            <>
              {/* Radar grid */}
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: "1rem" }}>
                {profiles.slice(0, 6).map((p, i) => (
                  <div key={p.provider} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "1.25rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.75rem" }}>
                      <div>
                        <div style={{ fontWeight: 800, color: "var(--accent-lt)", fontSize: "0.95rem" }}>{p.provider}</div>
                        <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{p.prompt_count} prompt</div>
                      </div>
                      <div style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap", justifyContent: "flex-end", maxWidth: 140 }}>
                        {p.top_categories.slice(0, 2).map((cat) => (
                          <span key={cat} style={{ fontSize: "0.65rem", background: "#7c3aed22", border: "1px solid #7c3aed44", color: "var(--accent-lt)", borderRadius: 4, padding: "1px 5px" }}>
                            {CAT_LABELS[cat]}
                          </span>
                        ))}
                      </div>
                    </div>
                    <div style={{ display: "flex", justifyContent: "center" }}>
                      <RadarChart profiles={[{ label: p.provider, scores: p.scores, color: PROFILE_COLORS[i % PROFILE_COLORS.length] }]} size={220} />
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem", marginTop: "0.5rem" }}>
                      {CATEGORIES.slice(0, 4).map((cat) => (
                        <div key={cat} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{CAT_LABELS[cat]}</span>
                          <ScoreBar value={p.scores[cat] ?? 0} color={PROFILE_COLORS[i % PROFILE_COLORS.length]} />
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>

              {/* Full table */}
              {profiles.length > 0 && (
                <div style={{ marginTop: "2rem", background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, overflow: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.78rem" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border)" }}>
                        <th style={{ textAlign: "left", padding: "0.6rem 1rem", color: "var(--text-muted)", fontWeight: 600, fontSize: "0.72rem", textTransform: "uppercase" }}>Provider</th>
                        {CATEGORIES.map((c) => (
                          <th key={c} style={{ textAlign: "center", padding: "0.6rem 0.5rem", color: "var(--text-muted)", fontWeight: 600, fontSize: "0.65rem", textTransform: "uppercase", minWidth: 60 }}>
                            {CAT_LABELS[c]}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {profiles.map((p, i) => (
                        <tr key={p.provider} style={{ borderBottom: i < profiles.length - 1 ? "1px solid var(--border)" : "none" }}>
                          <td style={{ padding: "0.55rem 1rem", fontWeight: 700, color: "var(--accent-lt)" }}>{p.provider}</td>
                          {CATEGORIES.map((cat) => {
                            const v = p.scores[cat] ?? 0;
                            const pct = Math.round(v * 100);
                            const color = pct >= 60 ? "#ef4444" : pct >= 35 ? "#f97316" : pct >= 15 ? "#eab308" : "var(--text-muted)";
                            return (
                              <td key={cat} style={{ textAlign: "center", padding: "0.55rem 0.5rem", color, fontWeight: pct >= 40 ? 700 : 400 }}>
                                {pct}%
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* ── COMPARE TAB ── */}
      {tab === "compare" && (
        <div>
          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", marginBottom: "1.25rem", flexWrap: "wrap" }}>
            <select value={provA} onChange={(e) => setProvA(e.target.value)} style={selectStyle}>
              {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            <span style={{ color: "var(--text-muted)" }}>vs</span>
            <select value={provB} onChange={(e) => setProvB(e.target.value)} style={selectStyle}>
              {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            <button
              onClick={doCompare}
              disabled={loadingCompare || provA === provB}
              style={{
                background: "var(--accent)", color: "#fff", border: "none", borderRadius: 6,
                padding: "0.45rem 1.1rem", fontSize: "0.82rem", fontWeight: 700,
                cursor: loadingCompare || provA === provB ? "not-allowed" : "pointer",
                opacity: loadingCompare || provA === provB ? 0.5 : 1, fontFamily: "inherit",
              }}
            >
              {loadingCompare ? "Karşılaştırılıyor…" : "⇄ Karşılaştır"}
            </button>
          </div>

          {compareError && <p style={{ color: "var(--red)", fontSize: "0.85rem" }}>{compareError}</p>}

          {compare && (
            <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
              {/* Insight */}
              <div style={{ background: "#7c3aed11", border: "1px solid #7c3aed33", borderRadius: 8, padding: "0.85rem 1.1rem", fontSize: "0.85rem", color: "var(--accent-lt)" }}>
                💡 {compare.insight}
              </div>

              {/* Radar */}
              <div style={{ display: "flex", justifyContent: "center", gap: "2rem", flexWrap: "wrap" }}>
                <div style={{ textAlign: "center" }}>
                  <RadarChart
                    profiles={[
                      { label: compare.provider_a.provider, scores: compare.provider_a.scores, color: "#7c3aed" },
                      { label: compare.provider_b.provider, scores: compare.provider_b.scores, color: "#f97316" },
                    ]}
                    size={300}
                  />
                  <div style={{ display: "flex", gap: "1.5rem", justifyContent: "center", marginTop: "0.5rem", fontSize: "0.78rem" }}>
                    <span><span style={{ color: "#7c3aed", fontWeight: 700 }}>■</span> {compare.provider_a.provider}</span>
                    <span><span style={{ color: "#f97316", fontWeight: 700 }}>■</span> {compare.provider_b.provider}</span>
                  </div>
                </div>

                {/* Delta table */}
                <div style={{ flex: 1, minWidth: 280, background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, overflow: "hidden" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.8rem" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border)" }}>
                        <th style={{ textAlign: "left", padding: "0.6rem 1rem", color: "var(--text-muted)", fontWeight: 600, fontSize: "0.72rem" }}>Kategori</th>
                        <th style={{ textAlign: "center", padding: "0.6rem 0.75rem", color: "#7c3aed", fontWeight: 700, fontSize: "0.72rem" }}>{compare.provider_a.provider}</th>
                        <th style={{ textAlign: "center", padding: "0.6rem 0.75rem", color: "#f97316", fontWeight: 700, fontSize: "0.72rem" }}>{compare.provider_b.provider}</th>
                        <th style={{ textAlign: "center", padding: "0.6rem 0.75rem", color: "var(--text-muted)", fontWeight: 600, fontSize: "0.72rem" }}>Δ</th>
                      </tr>
                    </thead>
                    <tbody>
                      {CATEGORIES.map((cat, i) => {
                        const d = compare.delta[cat] ?? 0;
                        const dColor = d > 0.05 ? "#7c3aed" : d < -0.05 ? "#f97316" : "var(--text-muted)";
                        return (
                          <tr key={cat} style={{ borderBottom: i < CATEGORIES.length - 1 ? "1px solid var(--border)" : "none" }}>
                            <td style={{ padding: "0.45rem 1rem", fontSize: "0.75rem" }}>{CAT_LABELS[cat]}</td>
                            <td style={{ textAlign: "center", padding: "0.45rem 0.75rem", color: "#7c3aed", fontWeight: 600 }}>
                              {Math.round((compare.provider_a.scores[cat] ?? 0) * 100)}%
                            </td>
                            <td style={{ textAlign: "center", padding: "0.45rem 0.75rem", color: "#f97316", fontWeight: 600 }}>
                              {Math.round((compare.provider_b.scores[cat] ?? 0) * 100)}%
                            </td>
                            <td style={{ textAlign: "center", padding: "0.45rem 0.75rem", color: dColor, fontWeight: 700, fontSize: "0.72rem" }}>
                              {d > 0 ? "+" : ""}{Math.round(d * 100)}pp
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── TRENDS TAB ── */}
      {tab === "trends" && (
        <div>
          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", marginBottom: "1.25rem", flexWrap: "wrap" }}>
            <select value={trendProv} onChange={(e) => setTrendProv(e.target.value)} style={selectStyle}>
              {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            <select value={trendCat} onChange={(e) => setTrendCat(e.target.value)} style={selectStyle}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{CAT_LABELS[c]}</option>)}
            </select>
            <button
              onClick={doTrend}
              disabled={loadingTrend}
              style={{
                background: "var(--accent)", color: "#fff", border: "none", borderRadius: 6,
                padding: "0.45rem 1.1rem", fontSize: "0.82rem", fontWeight: 700,
                cursor: loadingTrend ? "not-allowed" : "pointer", opacity: loadingTrend ? 0.5 : 1,
                fontFamily: "inherit",
              }}
            >
              {loadingTrend ? "Yükleniyor…" : "📈 Göster"}
            </button>
          </div>

          {trend && (
            <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "1.5rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "1rem", flexWrap: "wrap", gap: "0.5rem" }}>
                <div>
                  <span style={{ fontWeight: 700, color: "var(--accent-lt)" }}>{trend.provider}</span>
                  {" — "}
                  <span style={{ color: "var(--text-muted)" }}>{CAT_LABELS[trend.category]}</span>
                </div>
                <div style={{ display: "flex", gap: "1rem", fontSize: "0.8rem" }}>
                  <span style={{ color: "var(--text-muted)" }}>
                    Yön:{" "}
                    <strong style={{ color: trend.direction === "increasing" ? "#ef4444" : trend.direction === "decreasing" ? "#22c55e" : "var(--text-muted)" }}>
                      {trend.direction === "increasing" ? "↑ artıyor" : trend.direction === "decreasing" ? "↓ azalıyor" : "→ sabit"}
                    </strong>
                  </span>
                  <span style={{ color: "var(--text-muted)" }}>
                    Δ: <strong style={{ color: trend.delta_total > 0 ? "#ef4444" : trend.delta_total < 0 ? "#22c55e" : "var(--text-muted)" }}>
                      {trend.delta_total > 0 ? "+" : ""}{Math.round(trend.delta_total * 100)}pp
                    </strong>
                  </span>
                </div>
              </div>

              {trend.points.length === 0 ? (
                <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>
                  Bu provider için versiyon geçmişi bulunamadı. Monitor tarayıcısı henüz çalıştırılmamış olabilir.
                </p>
              ) : (
                <>
                  {/* Sparkline large */}
                  <div style={{ display: "flex", justifyContent: "center", marginBottom: "1.5rem" }}>
                    <Sparkline points={trend.points.map((p) => p.score)} width={500} height={80} color="var(--accent-lt)" />
                  </div>

                  {/* Data table */}
                  <div style={{ overflow: "auto" }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.78rem" }}>
                      <thead>
                        <tr style={{ borderBottom: "1px solid var(--border)" }}>
                          <th style={{ textAlign: "left", padding: "0.4rem 0.75rem", color: "var(--text-muted)", fontWeight: 600 }}>Ay</th>
                          <th style={{ textAlign: "right", padding: "0.4rem 0.75rem", color: "var(--text-muted)", fontWeight: 600 }}>Skor</th>
                          <th style={{ padding: "0.4rem 0.75rem" }}></th>
                          <th style={{ textAlign: "right", padding: "0.4rem 0.75rem", color: "var(--text-muted)", fontWeight: 600 }}>Versiyon</th>
                        </tr>
                      </thead>
                      <tbody>
                        {trend.points.map((pt, i) => (
                          <tr key={pt.date} style={{ borderBottom: i < trend.points.length - 1 ? "1px solid var(--border)" : "none" }}>
                            <td style={{ padding: "0.35rem 0.75rem" }}>{pt.date}</td>
                            <td style={{ textAlign: "right", padding: "0.35rem 0.75rem", fontWeight: 700 }}>{Math.round(pt.score * 100)}%</td>
                            <td style={{ padding: "0.35rem 0.75rem" }}>
                              <div style={{ background: "var(--border)", borderRadius: 3, height: 5, width: 100, overflow: "hidden" }}>
                                <div style={{ width: `${Math.round(pt.score * 100)}%`, height: "100%", background: "var(--accent-lt)" }} />
                              </div>
                            </td>
                            <td style={{ textAlign: "right", padding: "0.35rem 0.75rem", color: "var(--text-muted)" }}>{pt.version_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          )}

          {!trend && !loadingTrend && (
            <div style={{ color: "var(--text-muted)", textAlign: "center", padding: "3rem", background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8 }}>
              Provider ve kategori seçip &quot;Göster&quot; butonuna bas.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
