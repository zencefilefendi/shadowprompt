import { api, type PromptMeta, type ProviderProfile } from "@/lib/api";
import Link from "next/link";
import { PROVIDER_COLORS } from "@/lib/providerColors";

interface Props {
  params: Promise<{ provider: string }>;
  searchParams: Promise<{ sort?: string; order?: string }>;
}

const CATEGORY_LABELS: Record<string, string> = {
  safety_restrictions:   "Safety",
  persona_definition:    "Persona",
  tool_use:              "Tool Use",
  confidentiality:       "Confidentiality",
  jailbreak_resistance:  "Jailbreak Resist",
  instruction_following: "Instructions",
  knowledge_cutoff:      "Knowledge",
  output_formatting:     "Formatting",
};

function CategoryBar({ label, score }: { label: string; score: number }) {
  const pct = Math.round(score * 100);
  return (
    <div style={{ display: "grid", gridTemplateColumns: "140px 1fr 36px", alignItems: "center", gap: "0.5rem", marginBottom: 6 }}>
      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>{label}</span>
      <div style={{ height: 6, borderRadius: 3, background: "var(--border)", overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", background: "var(--accent-lt)", borderRadius: 3 }} />
      </div>
      <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", textAlign: "right" }}>{pct}%</span>
    </div>
  );
}

export default async function ProviderPage({ params, searchParams }: Props) {
  const { provider } = await params;
  const { sort = "date", order = "desc" } = await searchParams;
  const prov = provider.toUpperCase();
  const color = PROVIDER_COLORS[prov] ?? PROVIDER_COLORS.DEFAULT;

  let prompts: PromptMeta[] = [];
  let profile: ProviderProfile | null = null;
  let mostVerified: Array<{ file_path: string; confirms: number }> = [];

  try {
    const [all, profiles, communityData] = await Promise.all([
      api.listPrompts(),
      api.allProfiles().catch(() => [] as ProviderProfile[]),
      api.communityStats().catch(() => null),
    ]);
    prompts = all.filter((p) => p.provider === prov);
    profile = profiles.find((p) => p.provider === prov) ?? null;
    mostVerified = communityData?.most_verified ?? [];
  } catch {
    return (
      <div style={{ maxWidth: 900, margin: "2rem auto", padding: "0 1.5rem" }}>
        <p style={{ color: "var(--red)" }}>API offline — start the backend.</p>
        <Link href="/">← Dashboard</Link>
      </div>
    );
  }

  const totalWords = prompts.reduce((s, p) => s + p.word_count, 0);
  const avgWords = prompts.length ? Math.round(totalWords / prompts.length) : 0;
  const maxWords = prompts.length ? Math.max(...prompts.map(p => p.word_count)) : 1;

  // Sort
  const sorted = [...prompts].sort((a, b) => {
    let cmp = 0;
    if (sort === "words") cmp = a.word_count - b.word_count;
    else cmp = a.extracted_date.localeCompare(b.extracted_date);
    return order === "asc" ? cmp : -cmp;
  });

  // Verification lookup
  const verifiedMap = new Map(mostVerified.map(v => [v.file_path, v.confirms]));

  const topCategories = profile
    ? Object.entries(profile.scores).sort(([, a], [, b]) => b - a).slice(0, 3).map(([k]) => k)
    : [];

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2rem 1.5rem" }}>
      {/* Breadcrumb */}
      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        <Link href="/">Dashboard</Link>
        {" / "}
        <Link href="/providers" style={{ color: "var(--text-muted)" }}>Providers</Link>
        {" / "}
        <span style={{ color: "var(--text)", fontWeight: 600 }}>{prov}</span>
      </div>

      {/* Header */}
      <div style={{ borderLeft: `4px solid ${color}`, paddingLeft: "1rem", marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.8rem", fontWeight: 800, marginBottom: "0.5rem", color }}>
          {prov}
        </h1>
        <div style={{ display: "flex", gap: "1.5rem", fontSize: "0.82rem", color: "var(--text-muted)", flexWrap: "wrap" }}>
          <span><strong style={{ color: "var(--text)" }}>{prompts.length}</strong> prompts</span>
          <span><strong style={{ color: "var(--text)" }}>{totalWords.toLocaleString("en-US")}</strong> total words</span>
          <span>avg <strong style={{ color: "var(--text)" }}>{avgWords.toLocaleString("en-US")}</strong> words</span>
          {sorted.length > 0 && (
            <span>Latest: <strong style={{ color: "var(--text)" }}>{sorted[0].extracted_date}</strong></span>
          )}
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: profile ? "1fr 280px" : "1fr", gap: "2rem", alignItems: "start" }}>
        {/* Prompt list */}
        <div>
          {/* Sort controls */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
            <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
              {prompts.length} prompt{prompts.length !== 1 ? "s" : ""}
            </span>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              {[
                { label: "Newest", s: "date", o: "desc" },
                { label: "Oldest", s: "date", o: "asc" },
                { label: "Most Words", s: "words", o: "desc" },
              ].map(({ label, s, o }) => {
                const active = sort === s && order === o;
                return (
                  <Link
                    key={label}
                    href={`/providers/${provider}?sort=${s}&order=${o}`}
                    style={{
                      fontSize: "0.72rem",
                      padding: "2px 8px",
                      borderRadius: 4,
                      background: active ? "#7c3aed22" : "var(--bg-input)",
                      border: `1px solid ${active ? "#7c3aed44" : "var(--border)"}`,
                      color: active ? "var(--accent-lt)" : "var(--text-muted)",
                      textDecoration: "none",
                    }}
                  >
                    {label}
                  </Link>
                );
              })}
            </div>
          </div>

          {prompts.length === 0 ? (
            <p style={{ color: "var(--text-muted)" }}>No prompts found for {prov}.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              {sorted.map((p) => {
                const confirms = verifiedMap.get(p.file_path) ?? 0;
                const wordPct = Math.round((p.word_count / maxWords) * 100);
                return (
                  <div key={p.file_path} style={{
                    background: "var(--bg-card)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    overflow: "hidden",
                  }}>
                    {/* Word count bar */}
                    <div style={{ height: 3, background: "var(--border)" }}>
                      <div style={{ width: `${wordPct}%`, height: "100%", background: color, opacity: 0.6 }} />
                    </div>
                    <Link
                      href={`/prompt/${p.provider}/${p.file_path.split("/").slice(1).join("/")}`}
                      style={{ padding: "0.65rem 0.875rem", display: "flex", justifyContent: "space-between", alignItems: "center", textDecoration: "none" }}
                    >
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ fontWeight: 600, fontSize: "0.88rem", marginBottom: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", color: "var(--text)" }}>
                          {p.model || p.file_path}
                        </div>
                        <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                          {p.extracted_date || "date unknown"} · {p.word_count.toLocaleString("en-US")} words
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: "0.4rem", alignItems: "center", flexShrink: 0, marginLeft: "0.5rem" }}>
                        {confirms > 0 && (
                          <span style={{
                            fontSize: "0.65rem", padding: "1px 5px", borderRadius: 3,
                            background: "#22c55e22", color: "#22c55e", border: "1px solid #22c55e44",
                            fontWeight: 700,
                          }}>
                            ✓{confirms}
                          </span>
                        )}
                        <code style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>#{p.hash}</code>
                      </div>
                    </Link>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Sidebar: category scores */}
        {profile && (
          <aside style={{
            background: "var(--bg-card)",
            border: "1px solid var(--border)",
            borderRadius: 8,
            padding: "1rem",
            position: "sticky",
            top: "1rem",
          }}>
            <h3 style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "0.875rem" }}>
              Category Scores
            </h3>
            {Object.entries(profile.scores)
              .sort(([, a], [, b]) => b - a)
              .map(([key, score]) => (
                <CategoryBar
                  key={key}
                  label={CATEGORY_LABELS[key] ?? key}
                  score={score}
                />
              ))}

            {topCategories.length > 0 && (
              <div style={{ marginTop: "0.875rem", paddingTop: "0.875rem", borderTop: "1px solid var(--border)" }}>
                <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginBottom: 4 }}>Top Focus Areas</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.3rem" }}>
                  {topCategories.map(k => (
                    <span key={k} style={{
                      fontSize: "0.68rem", padding: "1px 6px", borderRadius: 3,
                      background: `${color}22`, color, border: `1px solid ${color}44`,
                    }}>
                      {CATEGORY_LABELS[k] ?? k}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div style={{ marginTop: "0.875rem", paddingTop: "0.875rem", borderTop: "1px solid var(--border)" }}>
              <Link
                href={`/analysis?compare=${prov}`}
                style={{
                  display: "block", textAlign: "center", fontSize: "0.78rem",
                  background: "#7c3aed22", border: "1px solid #7c3aed44",
                  borderRadius: 6, padding: "0.4rem", color: "var(--accent-lt)",
                  textDecoration: "none", fontWeight: 600,
                }}
              >
                ⇄ Compare with another provider
              </Link>
            </div>
          </aside>
        )}
      </div>
    </div>
  );
}
