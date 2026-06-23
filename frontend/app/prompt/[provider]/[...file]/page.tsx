import { api } from "@/lib/api";
import Link from "next/link";
import CopyButton from "./CopyButton";
import PromptComments from "./PromptComments";

interface Props {
  params: Promise<{ provider: string; file: string[] }>;
}

export default async function PromptPage({ params }: Props) {
  const { provider, file } = await params;
  const filename = file.join("/");

  let detail;
  try {
    detail = await api.getPrompt(provider, filename);
  } catch {
    return (
      <div style={{ maxWidth: 900, margin: "2rem auto", padding: "0 1.5rem" }}>
        <p style={{ color: "var(--red)" }}>Prompt not found or API offline.</p>
        <Link href="/">← Back</Link>
      </div>
    );
  }

  const { content, meta } = detail;
  const filePath = `${provider}/${filename}`;

  // Semantic "similar prompts" — best-effort; never block the page on it.
  let similar: Array<{ file_path: string; provider: string; model: string; score: number }> = [];
  try {
    similar = (await api.similarPrompts(provider, filename, 5)).similar;
  } catch {
    similar = [];
  }

  // LLM intelligence — "what does this prompt make the model do?" (best-effort).
  let intel: { summary: string; rules: Array<{ type: string; text: string }>; categories: string[]; backend: string } | null = null;
  try {
    const r = await api.promptIntelligence(provider, filename);
    intel = { summary: r.summary, rules: r.rules, categories: r.categories, backend: r.backend };
  } catch {
    intel = null;
  }

  const ruleColors: Record<string, string> = {
    refusal: "var(--red)", safety: "var(--orange)", tool_use: "var(--accent-lt)",
    persona: "var(--green)", formatting: "var(--yellow)", knowledge: "#60a5fa", other: "var(--text-muted)",
  };

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2rem 1.5rem" }}>
      {/* Breadcrumb */}
      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
        <Link href="/">Dashboard</Link>
        {" / "}
        <Link href={`/providers/${provider}`}>{provider}</Link>
        {" / "}
        <span style={{ color: "var(--text)" }}>{filename}</span>
      </div>

      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "1.5rem", gap: "1rem", flexWrap: "wrap" }}>
        <div>
          <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.25rem" }}>{meta.model}</h1>
          <span style={{ fontSize: "0.8rem", color: "var(--accent-lt)", background: "#7c3aed22", border: "1px solid #7c3aed44", borderRadius: 4, padding: "2px 8px" }}>
            {meta.provider}
          </span>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <CopyButton content={content} />
          <a
            href={`data:text/plain;charset=utf-8,${encodeURIComponent(content)}`}
            download={filename.split("/").at(-1)}
            style={{
              background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 6,
              padding: "0.4rem 0.85rem", fontSize: "0.8rem", color: "var(--text)", cursor: "pointer",
            }}
          >
            ↓ Download
          </a>
        </div>
      </div>

      {/* Meta */}
      <div style={{
        background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
        padding: "0.85rem 1rem", marginBottom: "1.5rem",
        display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "0.5rem",
        fontSize: "0.78rem",
      }}>
        {[
          ["Extraction Date", meta.extracted_date || "unknown"],
          ["Word Count", meta.word_count.toLocaleString("en-US")],
          ["Hash", `#${meta.hash}`],
          ["File", meta.file_path],
        ].map(([label, val]) => (
          <div key={label}>
            <div style={{ color: "var(--text-muted)", marginBottom: 2 }}>{label}</div>
            <div style={{ fontWeight: 600, wordBreak: "break-all" }}>{val}</div>
          </div>
        ))}
      </div>

      {/* Actions */}
      <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1.25rem" }}>
        <Link href={`/diff?left=${encodeURIComponent(meta.file_path)}`} style={{ fontSize: "0.8rem", color: "var(--accent-lt)", background: "#7c3aed11", border: "1px solid #7c3aed33", borderRadius: 6, padding: "0.35rem 0.75rem" }}>
          ⇄ Compare in Diff
        </Link>
        <Link href={`/scan`} style={{ fontSize: "0.8rem", color: "var(--orange)", background: "#f9731611", border: "1px solid #f9731633", borderRadius: 6, padding: "0.35rem 0.75rem" }}>
          🛡 Scan for Injection
        </Link>
      </div>

      {/* LLM intelligence — what this prompt makes the model do */}
      {intel && (
        <section style={{
          marginBottom: "1.5rem", background: "var(--bg-card)",
          border: "1px solid var(--border)", borderRadius: 10, padding: "1.25rem",
        }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.6rem", flexWrap: "wrap", gap: "0.5rem" }}>
            <h2 style={{ fontSize: "0.95rem", fontWeight: 700, margin: 0 }}>🧠 Bu prompt ne yapıyor?</h2>
            <span style={{ fontSize: "0.62rem", color: "var(--text-muted)", border: "1px solid var(--border)", borderRadius: 999, padding: "1px 8px" }}>
              {intel.backend === "heuristic" ? "sezgisel" : "LLM"}
            </span>
          </div>
          <p style={{ fontSize: "0.9rem", color: "var(--text)", lineHeight: 1.6, margin: "0 0 1rem" }}>
            {intel.summary}
          </p>
          {intel.rules.length > 0 && (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              {intel.rules.slice(0, 8).map((rule, i) => (
                <div key={i} style={{ display: "flex", gap: "0.6rem", alignItems: "flex-start" }}>
                  <span style={{
                    flexShrink: 0, fontSize: "0.6rem", fontWeight: 800, textTransform: "uppercase",
                    letterSpacing: "0.04em", color: ruleColors[rule.type] ?? "var(--text-muted)",
                    border: `1px solid ${ruleColors[rule.type] ?? "var(--border)"}55`,
                    borderRadius: 4, padding: "2px 6px", marginTop: 2, minWidth: 64, textAlign: "center",
                  }}>
                    {rule.type}
                  </span>
                  <span style={{ fontSize: "0.82rem", color: "var(--text-muted)", lineHeight: 1.5 }}>{rule.text}</span>
                </div>
              ))}
            </div>
          )}
          {intel.backend === "heuristic" && (
            <p style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: "0.85rem", marginBottom: 0 }}>
              Bu özet sezgisel (regex) yöntemle üretildi. <code>ANTHROPIC_API_KEY</code> ayarlandığında LLM ile çok daha zengin analiz yapılır.
            </p>
          )}
        </section>
      )}

      {/* Content + Community */}
      <PromptComments filePath={filePath} content={content} />

      {/* Similar prompts (semantic) */}
      {similar.length > 0 && (
        <section style={{ marginTop: "2rem" }}>
          <h2 style={{ fontSize: "0.95rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.85rem" }}>
            🧬 Benzer Promptlar
          </h2>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {similar.map((s) => (
              <Link
                key={s.file_path}
                href={`/prompt/${s.file_path}`}
                style={{
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                  background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
                  padding: "0.6rem 0.9rem", textDecoration: "none", gap: "1rem",
                }}
              >
                <span style={{ display: "flex", gap: "0.6rem", alignItems: "center", minWidth: 0 }}>
                  <span style={{ fontSize: "0.72rem", color: "var(--accent-lt)", background: "#7c3aed22", border: "1px solid #7c3aed44", borderRadius: 4, padding: "1px 6px", flexShrink: 0 }}>
                    {s.provider}
                  </span>
                  <span style={{ fontSize: "0.84rem", color: "var(--text)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {s.model}
                  </span>
                </span>
                <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", flexShrink: 0 }}>
                  {(s.score * 100).toFixed(0)}% benzer
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
