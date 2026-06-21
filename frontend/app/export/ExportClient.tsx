"use client";

import { useState, useEffect, useCallback } from "react";
import { api } from "@/lib/api";

const PROVIDERS = [
  "OPENAI","ANTHROPIC","XAI","GOOGLE","CURSOR","WINDSURF","DEVIN","REPLIT",
  "META","MOONSHOT","MISTRAL","PERPLEXITY","LOVABLE","MANUS","BOLT","CLINE",
  "CLUELY","DIA","FACTORY","HUME","MINIMAX","MULTION","SAMEDEV","BRAVE",
];

const FORMATS = [
  { id: "json",     label: "JSON",          desc: "JSON array with full content",                ext: "json",  badge: "application/json"       },
  { id: "jsonl",    label: "JSONL",         desc: "Newline-delimited JSON (streaming-friendly)",  ext: "jsonl", badge: "application/x-ndjson"   },
  { id: "csv",      label: "CSV (metadata)", desc: "CSV without content column",                 ext: "csv",   badge: "text/csv"               },
  { id: "csv_full", label: "CSV (full)",    desc: "CSV with full prompt content",                ext: "csv",   badge: "text/csv"               },
  { id: "markdown", label: "Markdown",      desc: "Structured Markdown, grouped by provider",    ext: "md",    badge: "text/markdown"          },
];

interface ExportStats {
  count: number;
  providers: string[];
  by_provider: Record<string, number>;
  total_words: number;
  avg_words: number;
  date_range: { earliest: string; latest: string } | null;
}

interface PreviewEntry {
  provider: string;
  model: string;
  file_path: string;
  extracted_date: string;
  word_count: number;
  hash: string;
}

const inputStyle: React.CSSProperties = {
  background: "var(--bg-input)",
  border: "1px solid var(--border)",
  borderRadius: 6,
  color: "var(--text)",
  fontSize: "0.82rem",
  padding: "0.45rem 0.7rem",
  width: "100%",
  boxSizing: "border-box",
  fontFamily: "inherit",
};

const labelStyle: React.CSSProperties = {
  fontSize: "0.72rem",
  color: "var(--text-muted)",
  display: "block",
  marginBottom: 4,
  fontWeight: 600,
  textTransform: "uppercase",
  letterSpacing: "0.04em",
};

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div style={{
      background: "var(--bg-card)", border: "1px solid var(--border)",
      borderRadius: 8, padding: "0.75rem 1rem", textAlign: "center",
    }}>
      <div style={{ fontSize: "1.4rem", fontWeight: 800, color: "var(--accent-lt)" }}>{typeof value === "number" ? value.toLocaleString("en-US") : value}</div>
      <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: 2 }}>{label}</div>
    </div>
  );
}

export default function ExportClient() {
  const [fmt, setFmt] = useState("json");
  const [provider, setProvider] = useState("");
  const [after, setAfter] = useState("");
  const [before, setBefore] = useState("");
  const [minWords, setMinWords] = useState("");
  const [maxWords, setMaxWords] = useState("");
  const [includeContent, setIncludeContent] = useState(true);

  const [stats, setStats] = useState<ExportStats | null>(null);
  const [statsLoading, setStatsLoading] = useState(false);
  const [preview, setPreview] = useState<PreviewEntry[]>([]);
  const [previewTotal, setPreviewTotal] = useState(0);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [downloadMsg, setDownloadMsg] = useState<string | null>(null);

  const buildParams = useCallback(() => ({
    provider: provider || undefined,
    after: after || undefined,
    before: before || undefined,
    min_words: minWords ? Number(minWords) : undefined,
    max_words: maxWords ? Number(maxWords) : undefined,
  }), [provider, after, before, minWords, maxWords]);

  const loadStats = useCallback(async () => {
    setStatsLoading(true);
    try {
      const s = await api.exportStats(buildParams());
      setStats(s);
    } catch {
      setStats(null);
    } finally {
      setStatsLoading(false);
    }
  }, [buildParams]);

  const loadPreview = useCallback(async () => {
    setPreviewLoading(true);
    try {
      const p = await api.exportPreview({ ...buildParams(), limit: 10 });
      setPreview(p.entries);
      setPreviewTotal(p.total);
    } catch {
      setPreview([]);
    } finally {
      setPreviewLoading(false);
    }
  }, [buildParams]);

  useEffect(() => {
    loadStats();
    loadPreview();
  }, [loadStats, loadPreview]);

  async function handleDownload() {
    setDownloading(true);
    setDownloadMsg(null);
    try {
      const params = new URLSearchParams({ fmt, download: "true" });
      if (provider) params.set("provider", provider);
      if (after) params.set("after", after);
      if (before) params.set("before", before);
      if (minWords) params.set("min_words", minWords);
      if (maxWords) params.set("max_words", maxWords);
      if (!includeContent) params.set("include_content", "false");

      const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
      const res = await fetch(`${BASE_URL}/export/?${params}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`Export failed: ${res.status}`);

      const blob = await res.blob();
      const fmtInfo = FORMATS.find(f => f.id === fmt)!;
      const parts = ["shadowprompt"];
      if (provider) parts.push(provider.toLowerCase());
      parts.push(fmt);
      const filename = `${parts.join("-")}.${fmtInfo.ext}`;

      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      setDownloadMsg(`✓ Downloaded ${filename}`);
    } catch (e: unknown) {
      setDownloadMsg(`✗ ${e instanceof Error ? e.message : "Download failed"}`);
    } finally {
      setDownloading(false);
    }
  }

  async function handleCopyUrl() {
    const params = new URLSearchParams({ fmt });
    if (provider) params.set("provider", provider);
    if (after) params.set("after", after);
    if (before) params.set("before", before);
    if (minWords) params.set("min_words", minWords);
    if (maxWords) params.set("max_words", maxWords);
    if (!includeContent) params.set("include_content", "false");
    const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const url = `${BASE_URL}/export/?${params}`;
    await navigator.clipboard.writeText(url).catch(() => {});
    setDownloadMsg("✓ API URL copied to clipboard");
  }

  const fmtInfo = FORMATS.find(f => f.id === fmt)!;
  const showContentToggle = fmt === "json" || fmt === "jsonl";

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.25rem" }}>
        Export & Batch Download
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.88rem", marginBottom: "2rem", lineHeight: 1.6 }}>
        Download the full SHADOWPROMPT dataset in your preferred format. Use filters to narrow the export.
      </p>

      <div style={{ display: "grid", gridTemplateColumns: "280px 1fr", gap: "1.5rem", alignItems: "start" }}>
        {/* Filters sidebar */}
        <aside style={{
          background: "var(--bg-card)", border: "1px solid var(--border)",
          borderRadius: 8, padding: "1.25rem", position: "sticky", top: "1rem",
        }}>
          <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "1rem" }}>
            Export Options
          </div>

          {/* Format */}
          <div style={{ marginBottom: "1rem" }}>
            <label style={labelStyle}>Format</label>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
              {FORMATS.map(f => (
                <label key={f.id} style={{ display: "flex", alignItems: "flex-start", gap: "0.5rem", cursor: "pointer", padding: "0.4rem 0.5rem", borderRadius: 5, background: fmt === f.id ? "#7c3aed18" : "transparent", border: `1px solid ${fmt === f.id ? "#7c3aed44" : "transparent"}` }}>
                  <input
                    type="radio"
                    name="fmt"
                    value={f.id}
                    checked={fmt === f.id}
                    onChange={() => setFmt(f.id)}
                    style={{ marginTop: 2, accentColor: "#7c3aed" }}
                  />
                  <div>
                    <div style={{ fontSize: "0.82rem", fontWeight: fmt === f.id ? 700 : 400, color: fmt === f.id ? "var(--accent-lt)" : "var(--text)" }}>{f.label}</div>
                    <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>{f.desc}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* Content toggle (JSON/JSONL only) */}
          {showContentToggle && (
            <div style={{ marginBottom: "1rem" }}>
              <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", cursor: "pointer", fontSize: "0.82rem" }}>
                <input type="checkbox" checked={includeContent} onChange={e => setIncludeContent(e.target.checked)} style={{ accentColor: "#7c3aed" }} />
                Include full content
              </label>
              {!includeContent && (
                <p style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: 4 }}>Metadata only — much smaller file.</p>
              )}
            </div>
          )}

          <div style={{ borderTop: "1px solid var(--border)", paddingTop: "1rem", marginBottom: "1rem" }}>
            <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.75rem" }}>
              Filters
            </div>

            {/* Provider */}
            <div style={{ marginBottom: "0.75rem" }}>
              <label style={labelStyle}>Provider</label>
              <select value={provider} onChange={e => setProvider(e.target.value)} style={inputStyle}>
                <option value="">All Providers</option>
                {PROVIDERS.map(p => <option key={p} value={p}>{p}</option>)}
              </select>
            </div>

            {/* Date range */}
            <div style={{ marginBottom: "0.75rem" }}>
              <label style={labelStyle}>After (YYYY-MM-DD)</label>
              <input type="date" value={after} onChange={e => setAfter(e.target.value)} style={inputStyle} />
            </div>
            <div style={{ marginBottom: "0.75rem" }}>
              <label style={labelStyle}>Before (YYYY-MM-DD)</label>
              <input type="date" value={before} onChange={e => setBefore(e.target.value)} style={inputStyle} />
            </div>

            {/* Word count */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem", marginBottom: "0.75rem" }}>
              <div>
                <label style={labelStyle}>Min Words</label>
                <input type="number" min={0} value={minWords} onChange={e => setMinWords(e.target.value)} placeholder="0" style={inputStyle} />
              </div>
              <div>
                <label style={labelStyle}>Max Words</label>
                <input type="number" min={0} value={maxWords} onChange={e => setMaxWords(e.target.value)} placeholder="∞" style={inputStyle} />
              </div>
            </div>
          </div>

          {/* Download button */}
          <button
            onClick={handleDownload}
            disabled={downloading || (stats?.count === 0)}
            style={{
              width: "100%",
              background: downloading || stats?.count === 0 ? "var(--border)" : "#7c3aed",
              color: downloading || stats?.count === 0 ? "var(--text-muted)" : "#fff",
              border: "none",
              borderRadius: 6,
              padding: "0.6rem",
              fontSize: "0.85rem",
              fontWeight: 700,
              cursor: downloading || stats?.count === 0 ? "not-allowed" : "pointer",
              marginBottom: "0.5rem",
            }}
          >
            {downloading ? "Downloading…" : `↓ Download ${fmtInfo.label}`}
          </button>

          <button
            onClick={handleCopyUrl}
            style={{
              width: "100%",
              background: "var(--bg-input)",
              color: "var(--text-muted)",
              border: "1px solid var(--border)",
              borderRadius: 6,
              padding: "0.45rem",
              fontSize: "0.78rem",
              cursor: "pointer",
            }}
          >
            Copy API URL
          </button>

          {downloadMsg && (
            <p style={{
              marginTop: "0.5rem", fontSize: "0.75rem",
              color: downloadMsg.startsWith("✓") ? "#22c55e" : "#ef4444",
              textAlign: "center",
            }}>
              {downloadMsg}
            </p>
          )}
        </aside>

        {/* Right: stats + preview */}
        <div>
          {/* Stats */}
          <div style={{ marginBottom: "1.5rem" }}>
            <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.75rem" }}>
              Export Preview
            </div>
            {statsLoading ? (
              <div style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>Loading stats…</div>
            ) : stats ? (
              <>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "0.75rem", marginBottom: "1rem" }}>
                  <StatCard label="Prompts" value={stats.count} />
                  <StatCard label="Providers" value={stats.providers.length} />
                  <StatCard label="Total Words" value={stats.total_words} />
                  <StatCard label="Avg Words" value={stats.avg_words} />
                </div>
                {stats.date_range && (
                  <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.75rem" }}>
                    Date range: <strong style={{ color: "var(--text)" }}>{stats.date_range.earliest}</strong> — <strong style={{ color: "var(--text)" }}>{stats.date_range.latest}</strong>
                  </p>
                )}
                {stats.count === 0 && (
                  <div style={{ background: "#f59e0b11", border: "1px solid #f59e0b33", borderRadius: 6, padding: "0.75rem", fontSize: "0.82rem", color: "#f59e0b" }}>
                    ⚠ No prompts match the current filters.
                  </div>
                )}

                {/* By-provider breakdown */}
                {Object.keys(stats.by_provider).length > 0 && (
                  <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "0.875rem 1rem", marginBottom: "1rem" }}>
                    <div style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em", marginBottom: "0.5rem" }}>By Provider</div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                      {Object.entries(stats.by_provider)
                        .sort(([, a], [, b]) => b - a)
                        .map(([prov, count]) => (
                          <span key={prov} style={{
                            fontSize: "0.72rem", padding: "2px 7px", borderRadius: 3,
                            background: "var(--bg-input)", border: "1px solid var(--border)",
                            color: "var(--text-muted)",
                          }}>
                            {prov} <strong style={{ color: "var(--text)" }}>{count}</strong>
                          </span>
                        ))}
                    </div>
                  </div>
                )}
              </>
            ) : null}
          </div>

          {/* Preview table */}
          <div>
            <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.75rem" }}>
              Sample Entries {previewTotal > 0 && <span style={{ fontWeight: 400 }}>({previewTotal} total, showing {preview.length})</span>}
            </div>
            {previewLoading ? (
              <div style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>Loading…</div>
            ) : preview.length > 0 ? (
              <div style={{
                background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, overflow: "hidden",
              }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.78rem" }}>
                  <thead>
                    <tr style={{ borderBottom: "1px solid var(--border)", background: "var(--bg-input)" }}>
                      {["Provider", "Model", "Date", "Words", "Hash"].map(h => (
                        <th key={h} style={{ textAlign: "left", padding: "0.5rem 0.75rem", color: "var(--text-muted)", fontWeight: 600, fontSize: "0.68rem", textTransform: "uppercase", letterSpacing: "0.04em" }}>
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.map((e, i) => (
                      <tr key={i} style={{ borderBottom: i < preview.length - 1 ? "1px solid var(--border)" : "none" }}>
                        <td style={{ padding: "0.5rem 0.75rem", color: "var(--accent-lt)", fontWeight: 600 }}>{e.provider}</td>
                        <td style={{ padding: "0.5rem 0.75rem", color: "var(--text)", maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{e.model}</td>
                        <td style={{ padding: "0.5rem 0.75rem", color: "var(--text-muted)" }}>{e.extracted_date || "—"}</td>
                        <td style={{ padding: "0.5rem 0.75rem", color: "var(--text-muted)" }}>{e.word_count.toLocaleString("en-US")}</td>
                        <td style={{ padding: "0.5rem 0.75rem", fontFamily: "monospace", color: "var(--text-muted)", fontSize: "0.7rem" }}>#{e.hash}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>No entries to preview.</div>
            )}
          </div>

          {/* Format info */}
          <div style={{
            marginTop: "1.5rem", background: "var(--bg-card)", border: "1px solid var(--border)",
            borderRadius: 8, padding: "0.875rem 1rem", fontSize: "0.78rem",
          }}>
            <div style={{ fontWeight: 700, color: "var(--text)", marginBottom: 6 }}>
              API Endpoint
            </div>
            <code style={{ color: "var(--accent-lt)", display: "block", marginBottom: 6 }}>
              GET /export/?fmt={fmt}{provider ? `&provider=${provider}` : ""}{after ? `&after=${after}` : ""}{before ? `&before=${before}` : ""}{minWords ? `&min_words=${minWords}` : ""}&download=true
            </code>
            <p style={{ color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
              Response: <code>{fmtInfo.badge}</code> · X-Entry-Count header shows total entries.
              Use <code>&include_content=false</code> for metadata-only JSON/JSONL.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
