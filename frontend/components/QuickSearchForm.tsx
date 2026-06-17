"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function QuickSearchForm() {
  const [q, setQ] = useState("");
  const router = useRouter();

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (q.trim()) router.push(`/search?q=${encodeURIComponent(q.trim())}`);
      }}
      style={{ display: "flex", gap: "0.5rem", marginTop: "0.875rem", maxWidth: 500 }}
    >
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Quick search — e.g. 'jailbreak', 'tool use', 'never reveal'…"
        style={{
          flex: 1,
          background: "var(--bg-input)",
          border: "1px solid var(--border)",
          borderRadius: 6,
          padding: "0.5rem 0.875rem",
          color: "var(--text)",
          fontSize: "0.85rem",
          fontFamily: "inherit",
        }}
      />
      <button
        type="submit"
        style={{
          background: "var(--accent-lt)",
          color: "#fff",
          border: "none",
          borderRadius: 6,
          padding: "0.5rem 1rem",
          cursor: "pointer",
          fontSize: "0.85rem",
          fontWeight: 600,
          whiteSpace: "nowrap",
        }}
      >
        Search →
      </button>
    </form>
  );
}
