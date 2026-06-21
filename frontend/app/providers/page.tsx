import { api, type PromptMeta, type ProviderProfile } from "@/lib/api";
import Link from "next/link";
import { PROVIDER_COLORS } from "@/lib/providerColors";

export const metadata = { title: "Providers — SHADOWPROMPT" };

const CATEGORY_LABELS: Record<string, string> = {
  safety_restrictions:   "Safety",
  persona_definition:    "Persona",
  tool_use:              "Tool Use",
  confidentiality:       "Confidential",
  jailbreak_resistance:  "Jailbreak Resist",
  instruction_following: "Instructions",
  knowledge_cutoff:      "Knowledge",
  output_formatting:     "Formatting",
};

export default async function ProvidersPage() {
  let prompts: PromptMeta[] = [];
  let profiles: ProviderProfile[] = [];

  try {
    [prompts, profiles] = await Promise.all([
      api.listPrompts(),
      api.allProfiles().catch(() => [] as ProviderProfile[]),
    ]);
  } catch {
    return (
      <div style={{ maxWidth: 1100, margin: "2rem auto", padding: "0 1.5rem" }}>
        <p style={{ color: "var(--red)" }}>API offline — start the backend.</p>
        <Link href="/">← Dashboard</Link>
      </div>
    );
  }

  // Group by provider
  const byProvider = prompts.reduce<Record<string, PromptMeta[]>>((acc, p) => {
    (acc[p.provider] ??= []).push(p);
    return acc;
  }, {});

  const profileMap = new Map(profiles.map(p => [p.provider, p]));

  const providers = Object.entries(byProvider).sort((a, b) => b[1].length - a[1].length);

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", padding: "2rem 1.5rem" }}>
      {/* Breadcrumb */}
      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        <Link href="/">Dashboard</Link>
        {" / "}
        <span style={{ color: "var(--text)", fontWeight: 600 }}>Providers</span>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: "1.5rem" }}>
        <h1 style={{ fontSize: "1.4rem", fontWeight: 800 }}>All Providers</h1>
        <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
          {providers.length} providers · {prompts.length} total prompts
        </span>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))", gap: "0.875rem" }}>
        {providers.map(([provider, ps]) => {
          const color = PROVIDER_COLORS[provider] ?? PROVIDER_COLORS.DEFAULT;
          const profile = profileMap.get(provider);
          const totalWords = ps.reduce((s, p) => s + p.word_count, 0);
          const latest = [...ps].sort((a, b) => b.extracted_date.localeCompare(a.extracted_date))[0]?.extracted_date;
          const topCats = profile
            ? Object.entries(profile.scores).sort(([, a], [, b]) => b - a).slice(0, 2).map(([k]) => k)
            : [];

          return (
            <Link key={provider} href={`/providers/${provider}`} style={{ textDecoration: "none" }}>
              <div style={{
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderTop: `3px solid ${color}`,
                borderRadius: 8,
                padding: "1rem 1.125rem",
                height: "100%",
                boxSizing: "border-box",
              }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.625rem" }}>
                  <span style={{
                    width: 10, height: 10, borderRadius: "50%",
                    background: color, display: "inline-block", flexShrink: 0,
                  }} />
                  <span style={{ fontWeight: 700, fontSize: "0.95rem", color: "var(--text)" }}>{provider}</span>
                </div>

                <div style={{ color: "var(--text-muted)", fontSize: "0.78rem", lineHeight: 1.8 }}>
                  <div>
                    <strong style={{ color: "var(--text)" }}>{ps.length}</strong> prompt{ps.length !== 1 ? "s" : ""}
                    <span style={{ marginLeft: "0.5rem", color: "var(--text-muted)" }}>
                      · {totalWords.toLocaleString("en-US")} words
                    </span>
                  </div>
                  {latest && <div>Latest: {latest}</div>}
                </div>

                {topCats.length > 0 && (
                  <div style={{ marginTop: "0.625rem", display: "flex", gap: "0.3rem", flexWrap: "wrap" }}>
                    {topCats.map(k => (
                      <span key={k} style={{
                        fontSize: "0.65rem", padding: "1px 5px", borderRadius: 3,
                        background: `${color}22`, color, border: `1px solid ${color}44`,
                        fontWeight: 600,
                      }}>
                        {CATEGORY_LABELS[k] ?? k}
                      </span>
                    ))}
                  </div>
                )}

                <div style={{
                  marginTop: "0.75rem",
                  fontSize: "0.75rem",
                  color,
                  fontWeight: 600,
                }}>
                  View →
                </div>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
