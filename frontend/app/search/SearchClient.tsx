"use client";
import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { api, type SearchResult } from "@/lib/api";
import SearchBar from "@/components/SearchBar";

const PROVIDERS = ["OPENAI","ANTHROPIC","XAI","GOOGLE","CURSOR","WINDSURF","DEVIN","REPLIT","META","MOONSHOT","MISTRAL","PERPLEXITY","LOVABLE","MANUS","BOLT","CLINE","CLUELY","DIA","FACTORY","HUME","MINIMAX","MULTION","SAMEDEV","BRAVE"];

function useDebounce<T>(value: T, delay: number): T {
  const [dv, setDv] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDv(value), delay);
    return () => clearTimeout(t);
  }, [value, delay]);
  return dv;
}

export default function SearchClient() {
  const [q, setQ] = useState("");
  const [provider, setProvider] = useState("");
  const [fuzzy, setFuzzy] = useState(false);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  const dq = useDebounce(q, 300);

  const doSearch = useCallback(async () => {
    if (!dq.trim()) { setResults([]); setSearched(false); return; }
    setLoading(true);
    try {
      const res = await api.search({ q: dq, provider: provider || undefined, fuzzy, top_k: 15 });
      setResults(res);
      setSearched(true);
    } catch { setResults([]); }
    finally { setLoading(false); }
  }, [dq, provider, fuzzy]);

  useEffect(() => { doSearch(); }, [doSearch]);

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "1.5rem" }}>Search Prompts</h1>

      <SearchBar value={q} onChange={setQ} placeholder="Search AI system prompts…" autoFocus />

      {/* Filters */}
      <div style={{ display: "flex", gap: "1rem", marginTop: "0.75rem", flexWrap: "wrap", alignItems: "center" }}>
        <select
          value={provider}
          onChange={(e) => setProvider(e.target.value)}
          style={{ background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 6, padding: "0.4rem 0.75rem", color: "var(--text)", fontSize: "0.82rem", fontFamily: "inherit" }}
        >
          <option value="">All Providers</option>
          {PROVIDERS.map(p => <option key={p} value={p}>{p}</option>)}
        </select>

        <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.82rem", color: "var(--text-muted)", cursor: "pointer" }}>
          <input type="checkbox" checked={fuzzy} onChange={(e) => setFuzzy(e.target.checked)} />
          Fuzzy (typo-tolerant)
        </label>

        {loading && <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>Searching…</span>}
      </div>

      {/* Results */}
      <div style={{ marginTop: "1.5rem", display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        {searched && results.length === 0 && (
          <div style={{ color: "var(--text-muted)", textAlign: "center", padding: "2rem" }}>No results found.</div>
        )}
        {results.map((r, i) => {
          const [prov, ...rest] = r.file.split("/");
          const file = rest.join("/");
          return (
            <Link key={i} href={`/prompt/${prov}/${file}`} style={{ textDecoration: "none" }}>
              <div style={{
                background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
                padding: "0.9rem 1.1rem", cursor: "pointer",
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.4rem" }}>
                  <span style={{ fontWeight: 700, fontSize: "0.9rem" }}>{r.model}</span>
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                    <span style={{ fontSize: "0.72rem", color: "var(--accent-lt)", background: "#7c3aed22", border: "1px solid #7c3aed44", borderRadius: 4, padding: "1px 6px" }}>{r.provider}</span>
                    {r.score !== null && (
                      <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>score: {r.score.toFixed(3)}</span>
                    )}
                  </div>
                </div>
                {r.highlight && (
                  <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5, overflow: "hidden", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical" }}>
                    {r.highlight}
                  </p>
                )}
                <div style={{ marginTop: "0.4rem", fontSize: "0.72rem", color: "var(--text-muted)" }}>
                  {r.extracted_date} · {r.match_type} · chunk #{r.chunk_idx ?? 0}
                </div>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
