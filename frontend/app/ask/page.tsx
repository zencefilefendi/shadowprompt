"use client";

import { useState, type CSSProperties } from "react";
import Link from "next/link";
import { api } from "@/lib/api";

interface Source { provider: string; model: string; file_path: string; excerpt: string; score: number; }

const card: CSSProperties = {
  background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 10, padding: "1.25rem",
};

const EXAMPLES = [
  "Hangi modeller zararlı içeriği reddediyor?",
  "Tool/fonksiyon kullanımına dair kurallar neler?",
  "Hangi promptlar talimatların gizli tutulmasını istiyor?",
];

export default function AskPage() {
  const [q, setQ] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [backend, setBackend] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(question?: string) {
    const text = (question ?? q).trim();
    if (text.length < 3) return;
    if (question) setQ(question);
    setBusy(true); setError(null); setAnswer(null); setSources([]);
    try {
      const r = await api.ask(text, 6);
      setAnswer(r.answer); setSources(r.sources); setBackend(r.backend);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Sorgu başarısız");
    } finally { setBusy(false); }
  }

  return (
    <div style={{ maxWidth: 820, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>💬 Arşive Sor</h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem", lineHeight: 1.6, maxWidth: 660 }}>
        Doğal dille sor; arşivdeki en alakalı promptlar bulunup yanıtlanır. LLM ayarlıysa
        sentezlenmiş + kaynaklı yanıt, değilse en alakalı kesitler döner.
      </p>

      <div style={{ ...card, marginBottom: "1.25rem" }}>
        <textarea
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) run(); }}
          placeholder="ör. Hangi modeller tıbbi tavsiyeyi reddediyor?"
          style={{
            width: "100%", minHeight: 70, resize: "vertical", background: "var(--bg-input)",
            border: "1px solid var(--border)", borderRadius: 8, color: "var(--text)",
            fontSize: "0.9rem", padding: "0.7rem 0.85rem", fontFamily: "inherit", boxSizing: "border-box",
          }}
        />
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.6rem", flexWrap: "wrap", gap: "0.5rem" }}>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {EXAMPLES.map((ex) => (
              <button key={ex} onClick={() => run(ex)}
                style={{ background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 999, padding: "3px 10px", fontSize: "0.7rem", color: "var(--text-muted)", cursor: "pointer" }}>
                {ex}
              </button>
            ))}
          </div>
          <button onClick={() => run()} disabled={busy || q.trim().length < 3}
            style={{ background: busy ? "var(--border)" : "var(--accent)", color: "#fff", border: "none", borderRadius: 8, padding: "0.55rem 1.1rem", fontSize: "0.85rem", fontWeight: 700, cursor: busy ? "not-allowed" : "pointer" }}>
            {busy ? "Aranıyor…" : "Sor (⌘↵)"}
          </button>
        </div>
      </div>

      {error && <p style={{ color: "var(--red)", fontSize: "0.85rem" }}>{error}</p>}

      {answer && (
        <div style={{ ...card, marginBottom: "1.25rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.6rem" }}>
            <span style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.05em" }}>Yanıt</span>
            <span style={{ fontSize: "0.62rem", color: "var(--text-muted)", border: "1px solid var(--border)", borderRadius: 999, padding: "1px 8px" }}>
              {backend === "heuristic" ? "retrieval" : "LLM"}
            </span>
          </div>
          <p style={{ fontSize: "0.9rem", color: "var(--text)", lineHeight: 1.65, whiteSpace: "pre-wrap", margin: 0 }}>{answer}</p>
        </div>
      )}

      {sources.length > 0 && (
        <div>
          <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "0.6rem" }}>Kaynaklar</div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {sources.map((s, i) => (
              <Link key={i} href={`/prompt/${s.file_path}`} style={{ ...card, padding: "0.7rem 0.9rem", textDecoration: "none", display: "block" }}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                  <span style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--accent-lt)" }}>{s.provider} · {s.model}</span>
                  <span style={{ fontSize: "0.68rem", color: "var(--text-muted)" }}>{(s.score * 100).toFixed(0)}%</span>
                </div>
                <p style={{ fontSize: "0.76rem", color: "var(--text-muted)", margin: "0.25rem 0 0", lineHeight: 1.5 }}>{s.excerpt.slice(0, 160)}</p>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
