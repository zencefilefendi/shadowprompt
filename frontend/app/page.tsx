import { api, type PromptMeta } from "@/lib/api";
import ProviderCard from "@/components/ProviderCard";
import PromptPreview from "@/components/PromptPreview";
import Link from "next/link";

async function getData() {
  try {
    const [prompts, health] = await Promise.all([api.listPrompts(), api.health()]);
    return { prompts, health, error: null };
  } catch {
    return { prompts: [] as PromptMeta[], health: null, error: "API offline — start the backend with: uvicorn src.api.main:app --reload" };
  }
}

export default async function DashboardPage() {
  const { prompts, health, error } = await getData();

  // Group by provider
  const byProvider = prompts.reduce<Record<string, PromptMeta[]>>((acc, p) => {
    (acc[p.provider] ??= []).push(p);
    return acc;
  }, {});

  const totalWords = prompts.reduce((s, p) => s + p.word_count, 0);
  const recent = [...prompts].sort((a, b) => b.extracted_date.localeCompare(a.extracted_date)).slice(0, 8);

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", padding: "2rem 1.5rem" }}>

      {error && (
        <div style={{ background: "#7f1d1d22", border: "1px solid var(--red)", borderRadius: 8, padding: "1rem", marginBottom: "2rem", color: "var(--red)", fontSize: "0.85rem" }}>
          ⚠️ {error}
        </div>
      )}

      {/* Hero */}
      <div style={{ marginBottom: "2.5rem" }}>
        <h1 style={{ fontSize: "1.8rem", fontWeight: 800, marginBottom: "0.5rem", letterSpacing: "-0.02em" }}>
          <span style={{ color: "var(--accent-lt)" }}>SHADOW</span>PROMPT
        </h1>
        <p style={{ color: "var(--text-muted)", maxWidth: 600, lineHeight: 1.6 }}>
          AI şirketlerinin modellerine gizlice verdiği talimatlar burada.
          Search, diff, ve güvenlik analizi — hepsi bir arada.
        </p>
      </div>

      {/* Stats */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "1rem", marginBottom: "2.5rem" }}>
        {[
          { label: "Providers", value: Object.keys(byProvider).length },
          { label: "Prompts", value: prompts.length },
          { label: "Total Words", value: totalWords.toLocaleString() },
          { label: "Chunks Indexed", value: health?.indexed_chunks?.toLocaleString() ?? "—" },
        ].map(({ label, value }) => (
          <div key={label} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "1rem 1.25rem" }}>
            <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--accent-lt)" }}>{value}</div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: 2 }}>{label}</div>
          </div>
        ))}
      </div>

      {/* Provider Grid */}
      <section style={{ marginBottom: "2.5rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Providers
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: "0.75rem" }}>
          {Object.entries(byProvider)
            .sort((a, b) => b[1].length - a[1].length)
            .map(([provider, ps]) => (
              <ProviderCard key={provider} provider={provider} prompts={ps} />
            ))}
        </div>
      </section>

      {/* Recent prompts */}
      <section>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
          <h2 style={{ fontSize: "1rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", margin: 0 }}>
            Recent Prompts
          </h2>
          <Link href="/search" style={{ fontSize: "0.8rem", color: "var(--accent-lt)" }}>Search all →</Link>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {recent.map((p) => <PromptPreview key={p.file_path} meta={p} />)}
        </div>
      </section>
    </div>
  );
}
