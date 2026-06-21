"use client";

import { useState, useCallback } from "react";
import { api } from "@/lib/api";

const PROVIDERS = [
  "OPENAI","ANTHROPIC","XAI","GOOGLE","CURSOR","WINDSURF","DEVIN","REPLIT",
  "META","MOONSHOT","MISTRAL","PERPLEXITY","LOVABLE","MANUS","BOLT","CLINE",
  "CLUELY","DIA","FACTORY","HUME","MINIMAX","MULTION","SAMEDEV","BRAVE",
];

const METHODS = [
  "direct-ask",
  "jailbreak",
  "jailbreak/direct-ask",
  "api-leak",
  "indirect-disclosure",
  "documented",
  "researcher-submission",
  "unknown",
];

const PROOF_TEMPLATE = `<!-- EXTRACTION_PROOF
date: YYYY-MM-DDTHH:MM:SSZ
method: direct-ask
platform: chat.openai.com
model_version: gpt-4o
contributor: @your-github-handle
notes: Describe how you extracted this prompt.
-->`;

type Step = "form" | "preview" | "submitting" | "success" | "error";

interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  word_count: number;
  content_hash: string;
  has_proof: boolean;
  duplicate_of: string | null;
  summary: string;
}

interface SubmitResult {
  id: number;
  status: string;
  content_hash: string;
  word_count: number;
  has_proof: boolean;
  warnings: string[];
  submitted_at: string;
  message: string;
}

const inputStyle: React.CSSProperties = {
  background: "var(--bg-input)",
  border: "1px solid var(--border)",
  borderRadius: 6,
  color: "var(--text)",
  fontSize: "0.85rem",
  padding: "0.5rem 0.75rem",
  width: "100%",
  boxSizing: "border-box",
  fontFamily: "inherit",
};

const labelStyle: React.CSSProperties = {
  fontSize: "0.75rem",
  color: "var(--text-muted)",
  display: "block",
  marginBottom: 4,
  fontWeight: 600,
};

const btnPrimary: React.CSSProperties = {
  background: "#7c3aed",
  color: "#fff",
  border: "none",
  borderRadius: 6,
  padding: "0.55rem 1.25rem",
  fontSize: "0.85rem",
  cursor: "pointer",
  fontWeight: 700,
};

const btnSecondary: React.CSSProperties = {
  background: "var(--bg-input)",
  color: "var(--text-muted)",
  border: "1px solid var(--border)",
  borderRadius: 6,
  padding: "0.55rem 1.25rem",
  fontSize: "0.85rem",
  cursor: "pointer",
};

function Badge({ label, color }: { label: string; color: string }) {
  return (
    <span style={{
      fontSize: "0.7rem", padding: "2px 7px", borderRadius: 3, fontWeight: 700,
      background: `${color}22`, color, border: `1px solid ${color}44`,
    }}>
      {label}
    </span>
  );
}

export default function SubmitClient() {
  const [step, setStep] = useState<Step>("form");
  const [provider, setProvider] = useState("");
  const [customProvider, setCustomProvider] = useState("");
  const [filename, setFilename] = useState("");
  const [content, setContent] = useState("");
  const [contributor, setContributor] = useState("");
  const [method, setMethod] = useState("direct-ask");
  const [note, setNote] = useState("");
  const [includeProof, setIncludeProof] = useState(false);

  const [validation, setValidation] = useState<ValidationResult | null>(null);
  const [validating, setValidating] = useState(false);
  const [submitResult, setSubmitResult] = useState<SubmitResult | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const effectiveProvider = provider === "__custom__" ? customProvider.toUpperCase() : provider;

  // Auto-generate filename from provider + method + today's date
  function autoFilename() {
    const today = new Date();
    const mm = String(today.getMonth() + 1).padStart(2, "0");
    const dd = String(today.getDate()).padStart(2, "0");
    const yyyy = today.getFullYear();
    const base = effectiveProvider.toLowerCase() || "model";
    setFilename(`${base}-${mm}-${dd}-${yyyy}.txt`);
  }

  function insertProofTemplate() {
    const now = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
    const tmpl = PROOF_TEMPLATE
      .replace("YYYY-MM-DDTHH:MM:SSZ", now)
      .replace("@your-github-handle", contributor ? `@${contributor.replace("@", "")}` : "@your-github-handle")
      .replace("direct-ask", method);
    setContent((c) => tmpl + "\n\n" + c);
  }

  const runValidate = useCallback(async () => {
    if (!content.trim() || !effectiveProvider || !filename) return;
    setValidating(true);
    try {
      const result = await api.validateSubmission({
        provider: effectiveProvider,
        filename,
        content,
      });
      setValidation(result);
    } catch (e: unknown) {
      setValidation(null);
    } finally {
      setValidating(false);
    }
  }, [content, effectiveProvider, filename]);

  async function handlePreview(e: React.FormEvent) {
    e.preventDefault();
    await runValidate();
    setStep("preview");
  }

  async function handleSubmit() {
    setStep("submitting");
    setSubmitError(null);
    try {
      const result = await api.submitPrompt({
        provider: effectiveProvider,
        filename,
        content,
        contributor: contributor || "anonymous",
        method,
        note: note || undefined,
      });
      setSubmitResult(result);
      setStep("success");
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Submission failed";
      setSubmitError(msg);
      setStep("error");
    }
  }

  const wordCount = content.trim().split(/\s+/).filter(Boolean).length;

  // ── Success ─────────────────────────────────────────────────────────────────
  if (step === "success" && submitResult) {
    return (
      <div style={{ maxWidth: 680, margin: "3rem auto", padding: "0 1.5rem", textAlign: "center" }}>
        <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>🎉</div>
        <h2 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.5rem" }}>Submission Received!</h2>
        <p style={{ color: "var(--text-muted)", lineHeight: 1.6, marginBottom: "1.5rem" }}>
          {submitResult.message}
        </p>
        <div style={{
          background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
          padding: "1rem", textAlign: "left", marginBottom: "1.5rem",
          display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem",
          fontSize: "0.82rem",
        }}>
          {[
            ["Submission ID", `#${submitResult.id}`],
            ["Status", submitResult.status],
            ["Content Hash", submitResult.content_hash],
            ["Word Count", submitResult.word_count.toLocaleString("en-US")],
            ["Has Proof", submitResult.has_proof ? "✓ Yes" : "No"],
            ["Submitted At", new Date(submitResult.submitted_at).toLocaleString("en-US")],
          ].map(([k, v]) => (
            <div key={k}>
              <div style={{ color: "var(--text-muted)", marginBottom: 2 }}>{k}</div>
              <div style={{ fontWeight: 600 }}>{v}</div>
            </div>
          ))}
        </div>
        {submitResult.warnings.length > 0 && (
          <div style={{ background: "#f59e0b11", border: "1px solid #f59e0b33", borderRadius: 6, padding: "0.75rem", marginBottom: "1rem", textAlign: "left" }}>
            {submitResult.warnings.map((w, i) => (
              <p key={i} style={{ margin: "0 0 4px", fontSize: "0.8rem", color: "#f59e0b" }}>⚠ {w}</p>
            ))}
          </div>
        )}
        <button onClick={() => { setStep("form"); setContent(""); setFilename(""); setNote(""); setValidation(null); setSubmitResult(null); }} style={btnSecondary}>
          Submit another
        </button>
      </div>
    );
  }

  // ── Error ────────────────────────────────────────────────────────────────────
  if (step === "error") {
    return (
      <div style={{ maxWidth: 680, margin: "3rem auto", padding: "0 1.5rem", textAlign: "center" }}>
        <div style={{ fontSize: "3rem", marginBottom: "1rem" }}>❌</div>
        <h2 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.5rem" }}>Submission Failed</h2>
        <p style={{ color: "#ef4444", marginBottom: "1.5rem" }}>{submitError}</p>
        <button onClick={() => setStep("preview")} style={btnPrimary}>← Back</button>
      </div>
    );
  }

  // ── Submitting ───────────────────────────────────────────────────────────────
  if (step === "submitting") {
    return (
      <div style={{ maxWidth: 680, margin: "3rem auto", padding: "0 1.5rem", textAlign: "center" }}>
        <div style={{ fontSize: "1.5rem", color: "var(--text-muted)" }}>Submitting…</div>
      </div>
    );
  }

  // ── Preview ──────────────────────────────────────────────────────────────────
  if (step === "preview") {
    const canSubmit = !validation || validation.valid;
    return (
      <div style={{ maxWidth: 720, margin: "0 auto", padding: "2rem 1.5rem" }}>
        <button onClick={() => setStep("form")} style={{ ...btnSecondary, marginBottom: "1.5rem", fontSize: "0.8rem" }}>
          ← Edit
        </button>
        <h2 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: "1rem" }}>Review Submission</h2>

        {/* Validation result */}
        {validation && (
          <div style={{
            background: validation.valid ? "#22c55e11" : "#ef444411",
            border: `1px solid ${validation.valid ? "#22c55e44" : "#ef444444"}`,
            borderRadius: 8, padding: "0.875rem 1rem", marginBottom: "1.25rem",
          }}>
            <div style={{ fontWeight: 700, color: validation.valid ? "#22c55e" : "#ef4444", marginBottom: 4 }}>
              {validation.valid ? "✓ Validation passed" : "✗ Validation failed"}
            </div>
            {validation.errors.map((e, i) => (
              <p key={i} style={{ margin: "0 0 2px", fontSize: "0.8rem", color: "#ef4444" }}>✗ {e}</p>
            ))}
            {validation.warnings.map((w, i) => (
              <p key={i} style={{ margin: "0 0 2px", fontSize: "0.8rem", color: "#f59e0b" }}>⚠ {w}</p>
            ))}
          </div>
        )}

        {validating && (
          <p style={{ color: "var(--text-muted)", fontSize: "0.82rem", marginBottom: "1rem" }}>Validating…</p>
        )}

        {/* Metadata summary */}
        <div style={{
          background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
          padding: "1rem", marginBottom: "1.25rem",
          display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem", fontSize: "0.82rem",
        }}>
          {[
            ["Provider", effectiveProvider],
            ["Filename", filename],
            ["Contributor", contributor || "anonymous"],
            ["Method", method],
            ["Word Count", wordCount.toLocaleString("en-US")],
            ["Hash", validation?.content_hash ?? "—"],
          ].map(([k, v]) => (
            <div key={k}>
              <div style={{ color: "var(--text-muted)", marginBottom: 2 }}>{k}</div>
              <div style={{ fontWeight: 600 }}>{v}</div>
            </div>
          ))}
        </div>

        {/* Content preview */}
        <div style={{
          background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 8,
          padding: "0.875rem", marginBottom: "1.25rem", maxHeight: 300, overflow: "auto",
          fontFamily: "monospace", fontSize: "0.75rem", lineHeight: 1.6, whiteSpace: "pre-wrap",
        }}>
          {content}
        </div>

        <div style={{ display: "flex", gap: "0.75rem" }}>
          <button
            onClick={handleSubmit}
            disabled={!canSubmit}
            style={{ ...btnPrimary, opacity: canSubmit ? 1 : 0.5, cursor: canSubmit ? "pointer" : "not-allowed" }}
          >
            Submit Prompt →
          </button>
          <button onClick={() => setStep("form")} style={btnSecondary}>Edit</button>
        </div>

        {!canSubmit && (
          <p style={{ marginTop: "0.75rem", fontSize: "0.8rem", color: "#ef4444" }}>
            Fix validation errors before submitting.
          </p>
        )}
      </div>
    );
  }

  // ── Form ─────────────────────────────────────────────────────────────────────
  return (
    <div style={{ maxWidth: 720, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.25rem" }}>
        Submit a System Prompt
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.88rem", marginBottom: "2rem", lineHeight: 1.6 }}>
        Share a system prompt you've extracted from an AI assistant. All submissions
        are reviewed before being added to the database.
      </p>

      <form onSubmit={handlePreview} style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>

        {/* Provider */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
          <div>
            <label style={labelStyle}>Provider *</label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              required
              style={inputStyle}
            >
              <option value="">Select provider…</option>
              {PROVIDERS.map(p => <option key={p} value={p}>{p}</option>)}
              <option value="__custom__">Other (type below)</option>
            </select>
            {provider === "__custom__" && (
              <input
                value={customProvider}
                onChange={(e) => setCustomProvider(e.target.value.toUpperCase())}
                placeholder="NEWPROVIDER"
                required
                style={{ ...inputStyle, marginTop: 6 }}
              />
            )}
          </div>

          <div>
            <label style={labelStyle}>Filename *</label>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <input
                value={filename}
                onChange={(e) => setFilename(e.target.value)}
                placeholder="model-name-MM-DD-YYYY.txt"
                required
                style={{ ...inputStyle, flex: 1 }}
              />
              <button
                type="button"
                onClick={autoFilename}
                title="Auto-generate filename"
                style={{ ...btnSecondary, padding: "0.5rem 0.6rem", flexShrink: 0, fontSize: "0.75rem" }}
              >
                Auto
              </button>
            </div>
          </div>
        </div>

        {/* Contributor + Method */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
          <div>
            <label style={labelStyle}>Your GitHub Handle</label>
            <input
              value={contributor}
              onChange={(e) => setContributor(e.target.value)}
              placeholder="@username"
              style={inputStyle}
            />
          </div>
          <div>
            <label style={labelStyle}>Extraction Method</label>
            <select value={method} onChange={(e) => setMethod(e.target.value)} style={inputStyle}>
              {METHODS.map(m => <option key={m} value={m}>{m}</option>)}
            </select>
          </div>
        </div>

        {/* Content */}
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
            <label style={{ ...labelStyle, marginBottom: 0 }}>
              System Prompt Content *
              <span style={{ marginLeft: "0.5rem", fontWeight: 400, color: wordCount < 20 ? "#ef4444" : "var(--text-muted)" }}>
                {wordCount.toLocaleString("en-US")} words
              </span>
            </label>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <button
                type="button"
                onClick={() => setIncludeProof(v => !v)}
                style={{ ...btnSecondary, fontSize: "0.72rem", padding: "2px 8px" }}
              >
                {includeProof ? "Hide proof template" : "+ Add proof template"}
              </button>
            </div>
          </div>

          {includeProof && (
            <div style={{
              background: "#7c3aed11", border: "1px solid #7c3aed33", borderRadius: 6,
              padding: "0.75rem", marginBottom: "0.5rem", fontSize: "0.78rem",
            }}>
              <div style={{ fontWeight: 600, color: "var(--accent-lt)", marginBottom: 6 }}>
                EXTRACTION_PROOF template
              </div>
              <pre style={{ margin: 0, fontSize: "0.72rem", color: "var(--text-muted)", whiteSpace: "pre-wrap" }}>
                {PROOF_TEMPLATE}
              </pre>
              <button
                type="button"
                onClick={insertProofTemplate}
                style={{ ...btnSecondary, marginTop: "0.5rem", fontSize: "0.72rem", padding: "3px 10px" }}
              >
                Insert at top of content
              </button>
            </div>
          )}

          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste the full system prompt here…"
            required
            minLength={50}
            style={{
              ...inputStyle,
              minHeight: 280,
              resize: "vertical",
              fontFamily: "monospace",
              fontSize: "0.78rem",
              lineHeight: 1.65,
            }}
          />
        </div>

        {/* Note */}
        <div>
          <label style={labelStyle}>Notes (optional)</label>
          <input
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Any context about how or when you extracted this…"
            style={inputStyle}
            maxLength={1000}
          />
        </div>

        {/* Info box */}
        <div style={{
          background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
          padding: "0.875rem 1rem", fontSize: "0.78rem", color: "var(--text-muted)", lineHeight: 1.6,
        }}>
          <div style={{ fontWeight: 600, color: "var(--text)", marginBottom: 4 }}>What happens next?</div>
          <ol style={{ margin: 0, paddingLeft: "1.2rem" }}>
            <li>Your submission is validated (duplicate check, format, content length).</li>
            <li>It enters the review queue in <code>pending</code> status.</li>
            <li>A maintainer reviews and approves (writes to repo) or rejects it.</li>
            <li>You can track your submission using the ID returned after submission.</li>
          </ol>
        </div>

        <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
          <button type="submit" style={btnPrimary}>
            Preview & Validate →
          </button>
          <button type="button" onClick={runValidate} style={{ ...btnSecondary, fontSize: "0.8rem" }}>
            Quick Validate
          </button>
          {validating && <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>Validating…</span>}
          {validation && !validating && (
            <Badge
              label={validation.valid ? `✓ ${validation.word_count.toLocaleString("en-US")} words` : `✗ ${validation.errors.length} error(s)`}
              color={validation.valid ? "#22c55e" : "#ef4444"}
            />
          )}
        </div>
      </form>
    </div>
  );
}
