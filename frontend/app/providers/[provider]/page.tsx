import { api, type PromptMeta } from "@/lib/api";
import PromptPreview from "@/components/PromptPreview";
import Link from "next/link";

interface Props {
  params: Promise<{ provider: string }>;
}

export default async function ProviderPage({ params }: Props) {
  const { provider } = await params;

  let prompts: PromptMeta[] = [];
  try {
    const all = await api.listPrompts();
    prompts = all.filter((p) => p.provider === provider.toUpperCase());
  } catch {
    return (
      <div style={{ maxWidth: 900, margin: "2rem auto", padding: "0 1.5rem" }}>
        <p style={{ color: "var(--red)" }}>API offline — start the backend.</p>
        <Link href="/">← Dashboard</Link>
      </div>
    );
  }

  const totalWords = prompts.reduce((s, p) => s + p.word_count, 0);
  const sorted = [...prompts].sort((a, b) => b.extracted_date.localeCompare(a.extracted_date));

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2rem 1.5rem" }}>
      {/* Breadcrumb */}
      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        <Link href="/">Dashboard</Link>
        {" / "}
        <span style={{ color: "var(--text)", fontWeight: 600 }}>{provider.toUpperCase()}</span>
      </div>

      {/* Header */}
      <div style={{ marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.5rem" }}>
          <span style={{ color: "var(--accent-lt)" }}>{provider.toUpperCase()}</span>
        </h1>
        <div style={{ display: "flex", gap: "1.5rem", fontSize: "0.82rem", color: "var(--text-muted)" }}>
          <span><strong style={{ color: "var(--text)" }}>{prompts.length}</strong> prompts</span>
          <span><strong style={{ color: "var(--text)" }}>{totalWords.toLocaleString()}</strong> total words</span>
          {sorted.length > 0 && (
            <span>Latest: <strong style={{ color: "var(--text)" }}>{sorted[0].extracted_date}</strong></span>
          )}
        </div>
      </div>

      {prompts.length === 0 ? (
        <p style={{ color: "var(--text-muted)" }}>No prompts found for {provider.toUpperCase()}.</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {sorted.map((p) => <PromptPreview key={p.file_path} meta={p} />)}
        </div>
      )}
    </div>
  );
}
