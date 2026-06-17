import { api } from "@/lib/api";
import Link from "next/link";
import CopyButton from "./CopyButton";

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
  const lines = content.split("\n");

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
          ["Word Count", meta.word_count.toLocaleString()],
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

      {/* Content */}
      <div style={{
        background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 8,
        overflow: "auto", maxHeight: "70vh",
        fontFamily: "monospace", fontSize: "0.78rem", lineHeight: 1.65,
      }}>
        {lines.map((line, i) => (
          <div key={i} style={{ display: "flex", gap: "1rem", padding: "0 0.75rem" }}>
            <span style={{ color: "var(--text-muted)", userSelect: "none", minWidth: "2.5rem", textAlign: "right", flexShrink: 0 }}>
              {i + 1}
            </span>
            <span style={{ whiteSpace: "pre-wrap", wordBreak: "break-all" }}>{line || " "}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
