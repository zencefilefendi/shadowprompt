"use client";
import { useState } from "react";
import { api, type DiffResult } from "@/lib/api";
import DiffViewer from "@/components/DiffViewer";

export default function DiffClient({ left }: { left?: string }) {
  const [fileA, setFileA] = useState(left ?? "");
  const [fileB, setFileB] = useState("");
  const [result, setResult] = useState<DiffResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const inputStyle = {
    width: "100%",
    background: "var(--bg-input)",
    border: "1px solid var(--border)",
    borderRadius: 6,
    padding: "0.55rem 0.85rem",
    color: "var(--text)",
    fontSize: "0.85rem",
    fontFamily: "inherit",
    outline: "none",
  };

  const fetchContent = async (path: string): Promise<string> => {
    const parts = path.trim().split("/");
    const provider = parts[0];
    const filename = parts.slice(1).join("/");
    const detail = await api.getPrompt(provider, filename);
    return detail.content;
  };

  const compare = async () => {
    if (!fileA.trim() || !fileB.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const [contentA, contentB] = await Promise.all([fetchContent(fileA), fetchContent(fileB)]);
      const res = await api.diff(contentA, contentB);
      setResult(res);
    } catch {
      setError("Could not compare. Check file paths (e.g. OPENAI/chatgpt-01-01-2025.txt) or ensure the API is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.4rem" }}>Prompt Diff</h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", marginBottom: "1.75rem" }}>
        Compare two system prompt files side-by-side and see what changed.
      </p>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem", marginBottom: "0.75rem" }}>
        <div>
          <label style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "block", marginBottom: "0.3rem" }}>File A (left)</label>
          <input
            style={inputStyle}
            value={fileA}
            onChange={(e) => setFileA(e.target.value)}
            placeholder="e.g. OPENAI/chatgpt-01-01-2025.txt"
            onFocus={(e) => (e.currentTarget.style.borderColor = "var(--accent-lt)")}
            onBlur={(e) => (e.currentTarget.style.borderColor = "var(--border)")}
          />
        </div>
        <div>
          <label style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "block", marginBottom: "0.3rem" }}>File B (right)</label>
          <input
            style={inputStyle}
            value={fileB}
            onChange={(e) => setFileB(e.target.value)}
            placeholder="e.g. OPENAI/chatgpt-03-15-2025.txt"
            onFocus={(e) => (e.currentTarget.style.borderColor = "var(--accent-lt)")}
            onBlur={(e) => (e.currentTarget.style.borderColor = "var(--border)")}
          />
        </div>
      </div>

      <button
        onClick={compare}
        disabled={loading || !fileA.trim() || !fileB.trim()}
        style={{
          background: "var(--accent)", color: "#fff", border: "none", borderRadius: 6,
          padding: "0.5rem 1.25rem", fontSize: "0.85rem", fontWeight: 700,
          cursor: loading ? "not-allowed" : "pointer", opacity: loading ? 0.6 : 1,
          fontFamily: "inherit",
        }}
      >
        {loading ? "Comparing…" : "⇄ Compare"}
      </button>

      {error && (
        <p style={{ color: "var(--red)", fontSize: "0.85rem", marginTop: "1rem" }}>{error}</p>
      )}

      {result && (
        <div style={{ marginTop: "2rem" }}>
          <DiffViewer
            unified_diff={result.unified_diff}
            severity_score={result.severity_score}
            added_lines={result.added_lines}
            removed_lines={result.removed_lines}
          />
        </div>
      )}
    </div>
  );
}
