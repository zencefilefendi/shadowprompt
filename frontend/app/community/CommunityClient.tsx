"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, CommunityStats, HallEntry, ContributorProfile } from "@/lib/api";

const CATEGORY_ICONS: Record<string, string> = {
  longest: "📏",
  most_restricted: "🔒",
  jailbreak_proof: "🛡",
  most_verified: "✓",
  most_commented: "💬",
  most_discussed: "🔥",
  recently_changed: "🔄",
};

function Badge({ badge }: { badge: string }) {
  const color =
    badge.startsWith("⚠") ? "var(--accent-danger, #ef4444)"
    : badge.startsWith("✓5") ? "#22c55e"
    : badge.startsWith("✓") ? "#3b82f6"
    : "var(--text-muted)";
  return (
    <span style={{
      fontSize: "0.75rem",
      padding: "2px 6px",
      borderRadius: "4px",
      background: `${color}22`,
      color,
      fontWeight: 600,
      border: `1px solid ${color}44`,
    }}>
      {badge}
    </span>
  );
}

function StatCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div style={{
      background: "var(--bg-card)",
      border: "1px solid var(--border)",
      borderRadius: "8px",
      padding: "1rem 1.5rem",
      minWidth: 120,
      textAlign: "center",
    }}>
      <div style={{ fontSize: "1.75rem", fontWeight: 700, color: "var(--accent-lt)" }}>
        {typeof value === "number" ? value.toLocaleString("en-US") : value}
      </div>
      <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: 4 }}>{label}</div>
    </div>
  );
}

function TypePill({ type }: { type: string }) {
  const colors: Record<string, string> = {
    observation: "#6366f1",
    concern: "#ef4444",
    question: "#f59e0b",
    verified: "#22c55e",
  };
  const c = colors[type] ?? "var(--text-muted)";
  return (
    <span style={{
      fontSize: "0.65rem",
      padding: "1px 5px",
      borderRadius: 3,
      background: `${c}22`,
      color: c,
      border: `1px solid ${c}44`,
      textTransform: "uppercase",
      fontWeight: 600,
      letterSpacing: "0.04em",
    }}>
      {type}
    </span>
  );
}

function HallSection({ entries }: { entries: HallEntry[] }) {
  if (!entries.length) return null;

  // group by category
  const groups: Record<string, HallEntry[]> = {};
  for (const e of entries) {
    if (!groups[e.category]) groups[e.category] = [];
    groups[e.category].push(e);
  }

  return (
    <section>
      <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text)" }}>
        🏆 Hall of Fame
      </h2>
      {Object.entries(groups).map(([cat, items]) => (
        <div key={cat} style={{ marginBottom: "1.5rem" }}>
          <h3 style={{ fontSize: "0.85rem", fontWeight: 600, color: "var(--text-muted)", marginBottom: "0.5rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>
            {CATEGORY_ICONS[cat] ?? "🏅"} {items[0].category_label}
          </h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {items.map((item, i) => (
              <Link
                key={i}
                href={`/prompt/${item.provider}/${item.file_path.split("/").slice(1).join("/")}`}
                style={{
                  background: "var(--bg-card)",
                  border: "1px solid var(--border)",
                  borderRadius: "8px",
                  padding: "0.75rem 1rem",
                  display: "block",
                  textDecoration: "none",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                  <span style={{ fontWeight: 600, color: "var(--text)", fontSize: "0.9rem" }}>
                    [{item.provider}] {item.model}
                  </span>
                  <span style={{ fontSize: "0.8rem", color: "var(--accent-lt)", fontWeight: 600 }}>
                    {item.value_label}
                  </span>
                </div>
                {item.excerpt && (
                  <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.4, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {item.excerpt}
                  </p>
                )}
              </Link>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

const cellCenter: React.CSSProperties = {
  padding: "0.45rem 0.75rem", textAlign: "center", color: "var(--text-muted)",
};

function medal(i: number): string {
  return ["🥇", "🥈", "🥉"][i] ?? String(i + 1);
}

function Leaderboard({ contributors }: { contributors: ContributorProfile[] }) {
  if (!contributors.length) return null;
  const headers = ["#", "Contributor", "Approved", "Verified", "Comments", "Commits", "Score"];
  return (
    <section style={{ marginBottom: "2.5rem" }}>
      <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text)" }}>
        🥇 Contributor Leaderboard
      </h2>
      <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.8rem" }}>
          <thead>
            <tr style={{ background: "var(--bg-input)" }}>
              {headers.map((h, i) => (
                <th key={h} style={{
                  textAlign: i < 2 ? "left" : "center",
                  padding: "0.5rem 0.75rem", color: "var(--text-muted)", fontWeight: 600,
                  fontSize: "0.66rem", textTransform: "uppercase", letterSpacing: "0.04em",
                }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {contributors.map((p, i) => (
              <tr key={p.handle} style={{ borderTop: "1px solid var(--border)" }}>
                <td style={{ padding: "0.45rem 0.75rem", fontWeight: 700, color: "var(--text-muted)" }}>{medal(i)}</td>
                <td style={{ padding: "0.45rem 0.75rem", fontWeight: 600, color: "var(--text)" }}>@{p.handle}</td>
                <td style={cellCenter}>{p.approved_submissions}</td>
                <td style={cellCenter}>{p.verifications}</td>
                <td style={cellCenter}>{p.comments}</td>
                <td style={cellCenter}>{p.commits}</td>
                <td style={{ ...cellCenter, color: "var(--accent-lt)", fontWeight: 800 }}>{p.score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default function CommunityClient() {
  const [stats, setStats] = useState<CommunityStats | null>(null);
  const [hall, setHall] = useState<HallEntry[]>([]);
  const [contributors, setContributors] = useState<ContributorProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.communityStats(), api.hallOfFame(), api.contributors(15)])
      .then(([s, h, c]) => {
        setStats(s);
        setHall(h.entries);
        setContributors(c.contributors);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>
        Loading community data…
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: "3rem", textAlign: "center", color: "var(--accent-danger, #ef4444)" }}>
        Error: {error}
      </div>
    );
  }

  return (
    <main style={{ maxWidth: 1000, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 800, marginBottom: "0.25rem", color: "var(--text)" }}>
        Community
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "2rem" }}>
        Comments, verifications, and Hall of Fame for SHADOWPROMPT prompts.
      </p>

      {/* Stats */}
      {stats && (
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", marginBottom: "2.5rem" }}>
          <StatCard label="Total Comments" value={stats.comments.total_comments} />
          <StatCard label="Files Commented" value={stats.comments.files_with_comments} />
          <StatCard label="Contributors" value={stats.comments.unique_authors} />
          {stats.most_verified.length > 0 && (
            <StatCard label="Most Verified" value={stats.most_verified[0].confirms + " confirms"} />
          )}
        </div>
      )}

      {/* Contributor Leaderboard */}
      <Leaderboard contributors={contributors} />

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "2rem" }}>
        {/* Hall of Fame */}
        <HallSection entries={hall} />

        {/* Recent Comments */}
        <section>
          <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", color: "var(--text)" }}>
            💬 Recent Comments
          </h2>
          {stats && stats.recent_comments.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              {stats.recent_comments.map((c, i) => (
                <Link
                  key={i}
                  href={`/prompt/${c.file_path.split("/")[0]}/${c.file_path.split("/").slice(1).join("/")}`}
                  style={{
                    background: "var(--bg-card)",
                    border: "1px solid var(--border)",
                    borderRadius: "8px",
                    padding: "0.75rem 1rem",
                    display: "block",
                    textDecoration: "none",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                    <span style={{ fontWeight: 600, fontSize: "0.82rem", color: "var(--text)" }}>
                      @{c.author}
                    </span>
                    <TypePill type={c.type} />
                  </div>
                  <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", margin: "0 0 4px", lineHeight: 1.4 }}>
                    {c.preview}
                  </p>
                  <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>
                    {c.file_path} · {new Date(c.created_at).toLocaleDateString()}
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>No comments yet.</p>
          )}

          {/* Most Verified */}
          {stats && stats.most_verified.length > 0 && (
            <>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700, margin: "2rem 0 1rem", color: "var(--text)" }}>
                ✓ Most Verified Prompts
              </h2>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                {stats.most_verified.map((v, i) => (
                  <Link
                    key={i}
                    href={`/prompt/${v.file_path.split("/")[0]}/${v.file_path.split("/").slice(1).join("/")}`}
                    style={{
                      background: "var(--bg-card)",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      padding: "0.65rem 1rem",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      textDecoration: "none",
                    }}
                  >
                    <span style={{ fontSize: "0.82rem", color: "var(--text)" }}>{v.file_path}</span>
                    <Badge badge={`✓${v.confirms}`} />
                  </Link>
                ))}
              </div>
            </>
          )}
        </section>
      </div>
    </main>
  );
}
