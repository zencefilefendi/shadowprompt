import Link from "next/link";
import type { PromptMeta } from "@/lib/api";

interface Props {
  provider: string;
  prompts: PromptMeta[];
}

const PROVIDER_COLORS: Record<string, string> = {
  OPENAI:      "#10a37f",
  ANTHROPIC:   "#c96442",
  GOOGLE:      "#4285f4",
  XAI:         "#ffffff",
  CURSOR:      "#6366f1",
  WINDSURF:    "#06b6d4",
  DEVIN:       "#8b5cf6",
  REPLIT:      "#f97316",
  META:        "#0866ff",
  MOONSHOT:    "#a855f7",
  PERPLEXITY:  "#20b2aa",
  MISTRAL:     "#ff7000",
  LOVABLE:     "#ec4899",
  MANUS:       "#f59e0b",
  DEFAULT:     "#6b7280",
};

export default function ProviderCard({ provider, prompts }: Props) {
  const color = PROVIDER_COLORS[provider] ?? PROVIDER_COLORS.DEFAULT;
  const latest = prompts
    .map((p) => p.extracted_date)
    .filter(Boolean)
    .sort()
    .at(-1) ?? "—";
  const totalWords = prompts.reduce((s, p) => s + p.word_count, 0);

  return (
    <Link href={`/providers/${provider}`} style={{ textDecoration: "none" }}>
      <div style={{
        background: "var(--bg-card)",
        border: "1px solid var(--border)",
        borderTop: `3px solid ${color}`,
        borderRadius: "8px",
        padding: "1rem 1.25rem",
        cursor: "pointer",
        transition: "border-color 0.15s",
      }}
        onMouseEnter={(e) => (e.currentTarget.style.borderColor = color)}
        onMouseLeave={(e) => (e.currentTarget.style.borderColor = "var(--border)")}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
          <span style={{
            width: 10, height: 10, borderRadius: "50%",
            background: color, display: "inline-block", flexShrink: 0,
          }} />
          <span style={{ fontWeight: 700, fontSize: "0.95rem" }}>{provider}</span>
        </div>
        <div style={{ color: "var(--text-muted)", fontSize: "0.78rem", lineHeight: 1.7 }}>
          <div>{prompts.length} file{prompts.length !== 1 ? "s" : ""}</div>
          <div>{totalWords.toLocaleString()} words</div>
          <div>Latest: {latest}</div>
        </div>
      </div>
    </Link>
  );
}
