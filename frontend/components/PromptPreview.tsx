import Link from "next/link";
import type { PromptMeta } from "@/lib/api";

export default function PromptPreview({ meta }: { meta: PromptMeta }) {
  const [provider, ...rest] = meta.file_path.split("/");
  const file = rest.join("/");
  return (
    <Link href={`/prompt/${provider}/${file}`} style={{ textDecoration: "none" }}>
      <div style={{
        background: "var(--bg-card)",
        border: "1px solid var(--border)",
        borderRadius: "6px",
        padding: "0.75rem 1rem",
        display: "flex",
        justifyContent: "space-between",
        alignItems: "flex-start",
        gap: "1rem",
        cursor: "pointer",
      }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontWeight: 600, fontSize: "0.88rem", marginBottom: "0.2rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
            {meta.model || file}
          </div>
          <div style={{ color: "var(--text-muted)", fontSize: "0.75rem" }}>
            {meta.provider} · {meta.extracted_date || "date unknown"} · {meta.word_count.toLocaleString("en-US")} words
          </div>
        </div>
        <code style={{ fontSize: "0.7rem", color: "var(--text-muted)", flexShrink: 0 }}>
          #{meta.hash}
        </code>
      </div>
    </Link>
  );
}
