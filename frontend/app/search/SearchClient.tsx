"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { api, type SearchResult } from "@/lib/api";
import { PROVIDER_COLORS } from "@/lib/providerColors";

const PROVIDERS = [
  "OPENAI","ANTHROPIC","XAI","GOOGLE","CURSOR","WINDSURF","DEVIN","REPLIT",
  "META","MOONSHOT","MISTRAL","PERPLEXITY","LOVABLE","MANUS","BOLT","CLINE",
  "CLUELY","DIA","FACTORY","HUME","MINIMAX","MULTION","SAMEDEV","BRAVE",
];

function useDebounce<T>(value: T, delay: number): T {
  const [dv, setDv] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDv(value), delay);
    return () => clearTimeout(t);
  }, [value, delay]);
  return dv;
}

function MatchTypeBadge({ type }: { type: "semantic" | "fuzzy" }) {
  const isSemantic = type === "semantic";
  return (
    <span style={{
      fontSize: "0.65rem",
      padding: "1px 6px",
      borderRadius: 3,
      fontWeight: 700,
      letterSpacing: "0.06em",
      textTransform: "uppercase",
      background: isSemantic ? "#7c3aed22" : "#eab30822",
      color: isSemantic ? "#a78bfa" : "#eab308",
      border: `1px solid ${isSemantic ? "#7c3aed44" : "#eab30844"}`,
    }}>
      {type}
    </span>
  );
}

function ScoreBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
      <div style={{ width: 64, height: 4, borderRadius: 2, background: "var(--border)", overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", background: "var(--accent-lt)", borderRadius: 2 }} />
      </div>
      <span style={{ fontSize: "0.68rem", color: "var(--text-muted)" }}>{pct}%</span>
    </div>
  );
}

function ProviderChip({ provider }: { provider: string }) {
  const color = PROVIDER_COLORS[provider] ?? PROVIDER_COLORS.DEFAULT;
  return (
    <span style={{
      fontSize: "0.68rem",
      padding: "1px 6px",
      borderRadius: 3,
      fontWeight: 600,
      background: `${color}22`,
      color,
      border: `1px solid ${color}44`,
    }}>
      {provider}
    </span>
  );
}

function highlightText(text: string, q: string): React.ReactNode {
  if (!q.trim()) return text;
  const words = q.trim().split(/\s+/).filter(Boolean);
  const regex = new RegExp(`(${words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  const parts = text.split(regex);
  return parts.map((part, i) =>
    regex.test(part)
      ? <mark key={i} style={{ background: "#eab30833", color: "#eab308", borderRadius: 2 }}>{part}</mark>
      : part
  );
}

function SkeletonCard() {
  return (
    <div style={{
      background: "var(--bg-card)",
      border: "1px solid var(--border)",
      borderRadius: 8,
      padding: "0.9rem 1.1rem",
      animation: "pulse 1.5s ease-in-out infinite",
    }}>
      <div style={{ height: 14, background: "var(--border)", borderRadius: 4, width: "60%", marginBottom: 8 }} />
      <div style={{ height: 10, background: "var(--border)", borderRadius: 4, width: "90%", marginBottom: 4 }} />
      <div style={{ height: 10, background: "var(--border)", borderRadius: 4, width: "75%" }} />
    </div>
  );
}

interface Filters {
  q: string;
  provider: string;
  fuzzy: boolean;
  after: string;
  before: string;
  minWords: number;
}

export default function SearchClient() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [filters, setFilters] = useState<Filters>({
    q: searchParams.get("q") ?? "",
    provider: searchParams.get("provider") ?? "",
    fuzzy: searchParams.get("fuzzy") === "true",
    after: searchParams.get("after") ?? "",
    before: searchParams.get("before") ?? "",
    minWords: Number(searchParams.get("min_words") ?? 0),
  });

  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [copied, setCopied] = useState<number | null>(null);

  const debouncedFilters = useDebounce(filters, 350);
  const urlUpdateTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Sync filters → URL
  useEffect(() => {
    if (urlUpdateTimer.current) clearTimeout(urlUpdateTimer.current);
    urlUpdateTimer.current = setTimeout(() => {
      const p = new URLSearchParams();
      if (debouncedFilters.q) p.set("q", debouncedFilters.q);
      if (debouncedFilters.provider) p.set("provider", debouncedFilters.provider);
      if (debouncedFilters.fuzzy) p.set("fuzzy", "true");
      if (debouncedFilters.after) p.set("after", debouncedFilters.after);
      if (debouncedFilters.before) p.set("before", debouncedFilters.before);
      if (debouncedFilters.minWords > 0) p.set("min_words", String(debouncedFilters.minWords));
      router.replace(`/search${p.toString() ? "?" + p.toString() : ""}`, { scroll: false });
    }, 300);
  }, [debouncedFilters, router]);

  const doSearch = useCallback(async () => {
    const { q, provider, fuzzy, after, before, minWords } = debouncedFilters;
    if (!q.trim()) { setResults([]); setSearched(false); return; }
    setLoading(true);
    try {
      const res = await api.search({
        q,
        provider: provider || undefined,
        fuzzy,
        after: after || undefined,
        before: before || undefined,
        min_words: minWords > 0 ? minWords : undefined,
        top_k: 20,
      });
      setResults(res);
      setSearched(true);
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, [debouncedFilters]);

  useEffect(() => { doSearch(); }, [doSearch]);

  function setFilter<K extends keyof Filters>(key: K, val: Filters[K]) {
    setFilters((f) => ({ ...f, [key]: val }));
  }

  function clearFilters() {
    setFilters({ q: filters.q, provider: "", fuzzy: false, after: "", before: "", minWords: 0 });
  }

  async function handleCopy(text: string, idx: number) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(idx);
      setTimeout(() => setCopied(null), 1500);
    } catch {}
  }

  const activeFilterCount = [
    filters.provider, filters.after, filters.before,
    filters.fuzzy ? "fuzzy" : "",
    filters.minWords > 0 ? "words" : "",
  ].filter(Boolean).length;

  const inputStyle: React.CSSProperties = {
    background: "var(--bg-input)",
    border: "1px solid var(--border)",
    borderRadius: 5,
    color: "var(--text)",
    fontSize: "0.82rem",
    padding: "0.4rem 0.65rem",
    width: "100%",
    boxSizing: "border-box",
    fontFamily: "inherit",
  };

  return (
    <>
      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
      `}</style>
      <div style={{ maxWidth: 1100, margin: "0 auto", padding: "2rem 1.5rem" }}>
        <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "1.25rem" }}>Search Prompts</h1>

        {/* Search input */}
        <input
          value={filters.q}
          onChange={(e) => setFilter("q", e.target.value)}
          placeholder="Search AI system prompts…"
          autoFocus
          style={{
            ...inputStyle,
            fontSize: "1rem",
            padding: "0.65rem 1rem",
            borderRadius: 8,
            marginBottom: "1.25rem",
          }}
        />

        <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: "1.5rem", alignItems: "start" }}>
          {/* Sidebar filters */}
          <aside style={{
            background: "var(--bg-card)",
            border: "1px solid var(--border)",
            borderRadius: 8,
            padding: "1rem",
            position: "sticky",
            top: "1rem",
          }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.875rem" }}>
              <span style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Filters
              </span>
              {activeFilterCount > 0 && (
                <button
                  onClick={clearFilters}
                  style={{ fontSize: "0.72rem", color: "var(--accent-lt)", background: "none", border: "none", cursor: "pointer", padding: 0 }}
                >
                  Clear ({activeFilterCount})
                </button>
              )}
            </div>

            {/* Provider */}
            <div style={{ marginBottom: "0.875rem" }}>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 4 }}>Provider</label>
              <select value={filters.provider} onChange={(e) => setFilter("provider", e.target.value)} style={inputStyle}>
                <option value="">All Providers</option>
                {PROVIDERS.map(p => <option key={p} value={p}>{p}</option>)}
              </select>
            </div>

            {/* Date range */}
            <div style={{ marginBottom: "0.875rem" }}>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 4 }}>After</label>
              <input type="date" value={filters.after} onChange={(e) => setFilter("after", e.target.value)} style={inputStyle} />
            </div>
            <div style={{ marginBottom: "0.875rem" }}>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 4 }}>Before</label>
              <input type="date" value={filters.before} onChange={(e) => setFilter("before", e.target.value)} style={inputStyle} />
            </div>

            {/* Min words */}
            <div style={{ marginBottom: "0.875rem" }}>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 4 }}>
                Min Words: {filters.minWords > 0 ? filters.minWords.toLocaleString("en-US") : "Any"}
              </label>
              <input
                type="range" min={0} max={5000} step={100}
                value={filters.minWords}
                onChange={(e) => setFilter("minWords", Number(e.target.value))}
                style={{ width: "100%", accentColor: "var(--accent-lt)" }}
              />
            </div>

            {/* Fuzzy */}
            <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.82rem", color: "var(--text-muted)", cursor: "pointer" }}>
              <input type="checkbox" checked={filters.fuzzy} onChange={(e) => setFilter("fuzzy", e.target.checked)} />
              Fuzzy (typo-tolerant)
            </label>

            {/* Result count */}
            {searched && (
              <div style={{ marginTop: "0.875rem", paddingTop: "0.875rem", borderTop: "1px solid var(--border)", fontSize: "0.75rem", color: "var(--text-muted)" }}>
                {loading ? "Searching…" : `${results.length} result${results.length !== 1 ? "s" : ""}`}
              </div>
            )}
          </aside>

          {/* Results */}
          <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
            {loading && (
              <>
                <SkeletonCard />
                <SkeletonCard />
                <SkeletonCard />
              </>
            )}

            {!loading && searched && results.length === 0 && (
              <div style={{
                background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
                padding: "2.5rem", textAlign: "center",
              }}>
                <div style={{ fontSize: "1.5rem", marginBottom: 8 }}>🔍</div>
                <div style={{ color: "var(--text)", fontWeight: 600, marginBottom: 4 }}>
                  No results for &ldquo;{filters.q}&rdquo;
                </div>
                <div style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>
                  {filters.provider ? `Try removing the ${filters.provider} filter, or ` : "Try "}
                  {filters.fuzzy ? "a different query." : "enabling Fuzzy search for typo-tolerance."}
                </div>
              </div>
            )}

            {!loading && results.map((r, i) => {
              const [prov, ...rest] = r.file.split("/");
              const file = rest.join("/");
              return (
                <div
                  key={i}
                  style={{
                    background: "var(--bg-card)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    padding: "0.875rem 1rem",
                  }}
                >
                  {/* Top row */}
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
                    <div style={{ display: "flex", gap: "0.4rem", alignItems: "center", flexWrap: "wrap" }}>
                      <MatchTypeBadge type={r.match_type} />
                      <ProviderChip provider={r.provider} />
                      <Link href={`/prompt/${prov}/${file}`} style={{ fontWeight: 700, fontSize: "0.9rem", color: "var(--text)", textDecoration: "none" }}>
                        {r.model}
                      </Link>
                    </div>
                    {r.score !== null && <ScoreBar score={r.score} />}
                  </div>

                  {/* Highlight */}
                  {r.highlight && (
                    <p style={{
                      fontSize: "0.8rem", color: "var(--text-muted)", margin: "0 0 6px",
                      lineHeight: 1.55, overflow: "hidden",
                      display: "-webkit-box", WebkitLineClamp: 3, WebkitBoxOrient: "vertical",
                    }}>
                      {highlightText(r.highlight, filters.q)}
                    </p>
                  )}

                  {/* Bottom row */}
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>
                      {r.extracted_date} · chunk #{r.chunk_idx ?? 0}
                    </span>
                    <div style={{ display: "flex", gap: "0.4rem" }}>
                      <button
                        onClick={() => handleCopy(r.highlight || r.file, i)}
                        style={{
                          fontSize: "0.72rem",
                          background: copied === i ? "#22c55e22" : "var(--bg-input)",
                          border: `1px solid ${copied === i ? "#22c55e44" : "var(--border)"}`,
                          borderRadius: 4,
                          color: copied === i ? "#22c55e" : "var(--text-muted)",
                          cursor: "pointer",
                          padding: "2px 8px",
                        }}
                      >
                        {copied === i ? "✓ Copied" : "Copy"}
                      </button>
                      <Link
                        href={`/diff?left=${encodeURIComponent(r.file)}`}
                        style={{
                          fontSize: "0.72rem",
                          background: "var(--bg-input)",
                          border: "1px solid var(--border)",
                          borderRadius: 4,
                          color: "var(--text-muted)",
                          padding: "2px 8px",
                          textDecoration: "none",
                        }}
                      >
                        → Diff
                      </Link>
                    </div>
                  </div>
                </div>
              );
            })}

            {!searched && !loading && (
              <div style={{ color: "var(--text-muted)", fontSize: "0.85rem", textAlign: "center", padding: "2rem" }}>
                Type to search across all {PROVIDERS.length}+ providers…
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
