"use client";
import { useState } from "react";
import { api, type ScanResult } from "@/lib/api";
import ThreatBadge from "@/components/ThreatBadge";

export default function ScanClient() {
  const [mode, setMode] = useState<"file" | "text">("file");
  const [filePath, setFilePath] = useState("");
  const [text, setText] = useState("");
  const [result, setResult] = useState<ScanResult | null>(null);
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
    fontFamily: "monospace",
    outline: "none",
    boxSizing: "border-box" as const,
  };

  const scan = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      let scanText = text;
      if (mode === "file") {
        // File path format: "PROVIDER/filename.txt" → fetch content via API
        const parts = filePath.trim().split("/");
        const provider = parts[0];
        const filename = parts.slice(1).join("/");
        const detail = await api.getPrompt(provider, filename);
        scanText = detail.content;
      }
      const res = await api.scan({ content: scanText });
      setResult(res);
    } catch {
      setError("Scan failed. Ensure the API is running and the file path is valid (e.g. OPENAI/chatgpt-01-01-2025.txt).");
    } finally {
      setLoading(false);
    }
  };

  const canScan = mode === "file" ? filePath.trim().length > 0 : text.trim().length > 0;

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.4rem" }}>
        🛡 Injection Scanner
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", marginBottom: "1.75rem" }}>
        Analyze AI system prompts for prompt injection attacks, role-override attempts, and encoded threats.
      </p>

      {/* Mode tabs */}
      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.25rem" }}>
        {(["file", "text"] as const).map((m) => (
          <button
            key={m}
            onClick={() => { setMode(m); setResult(null); setError(null); }}
            style={{
              background: mode === m ? "var(--accent)" : "var(--bg-input)",
              border: `1px solid ${mode === m ? "var(--accent)" : "var(--border)"}`,
              borderRadius: 6,
              padding: "0.35rem 0.9rem",
              fontSize: "0.82rem",
              color: mode === m ? "#fff" : "var(--text-muted)",
              cursor: "pointer",
              fontFamily: "inherit",
              fontWeight: mode === m ? 700 : 400,
            }}
          >
            {m === "file" ? "File Path" : "Paste Text"}
          </button>
        ))}
      </div>

      {mode === "file" ? (
        <div style={{ marginBottom: "0.75rem" }}>
          <label style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "block", marginBottom: "0.3rem" }}>
            Relative file path (from repo root)
          </label>
          <input
            style={inputStyle}
            value={filePath}
            onChange={(e) => setFilePath(e.target.value)}
            placeholder="e.g. OPENAI/chatgpt-01-01-2025.txt"
            onFocus={(e) => (e.currentTarget.style.borderColor = "var(--accent-lt)")}
            onBlur={(e) => (e.currentTarget.style.borderColor = "var(--border)")}
          />
        </div>
      ) : (
        <div style={{ marginBottom: "0.75rem" }}>
          <label style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "block", marginBottom: "0.3rem" }}>
            Paste prompt content
          </label>
          <textarea
            style={{ ...inputStyle, minHeight: 180, resize: "vertical", lineHeight: 1.6 }}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste the system prompt text you want to scan…"
            onFocus={(e) => (e.currentTarget.style.borderColor = "var(--accent-lt)")}
            onBlur={(e) => (e.currentTarget.style.borderColor = "var(--border)")}
          />
        </div>
      )}

      <button
        onClick={scan}
        disabled={loading || !canScan}
        style={{
          background: "var(--orange)", color: "#fff", border: "none", borderRadius: 6,
          padding: "0.5rem 1.25rem", fontSize: "0.85rem", fontWeight: 700,
          cursor: loading || !canScan ? "not-allowed" : "pointer",
          opacity: loading || !canScan ? 0.6 : 1,
          fontFamily: "inherit",
        }}
      >
        {loading ? "Scanning…" : "🛡 Run Scan"}
      </button>

      {error && (
        <p style={{ color: "var(--red)", fontSize: "0.85rem", marginTop: "1rem" }}>{error}</p>
      )}

      {result && (
        <div style={{ marginTop: "2rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
          {/* Threat level */}
          <div style={{
            background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
            padding: "1.25rem 1.5rem", display: "flex", alignItems: "center", gap: "1.5rem",
          }}>
            <ThreatBadge level={result.threat_level} />
            <div>
              <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: 2 }}>Threat Score</div>
              <div style={{ fontSize: "1.4rem", fontWeight: 800, color: "var(--accent-lt)" }}>
                {result.score.toFixed(2)}
              </div>
            </div>
            <div>
              <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: 2 }}>Signals</div>
              <div style={{ fontSize: "1.4rem", fontWeight: 800 }}>{result.reasons.length}</div>
            </div>
          </div>

          {/* Reasons / Flags */}
          {result.reasons.length > 0 && (
            <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "1rem 1.25rem" }}>
              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: "0.6rem", textTransform: "uppercase", letterSpacing: "0.08em" }}>
                Detected Signals
              </div>
              <ul style={{ margin: 0, padding: "0 0 0 1.25rem", display: "flex", flexDirection: "column", gap: "0.3rem" }}>
                {result.reasons.map((r, i) => (
                  <li key={i} style={{ fontSize: "0.85rem", color: "var(--text)", fontFamily: "monospace" }}>{r}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
