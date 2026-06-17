"use client";
import { useState } from "react";

export default function CopyButton({ content }: { content: string }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    await navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <button
      onClick={copy}
      style={{
        background: copied ? "#16a34a22" : "var(--bg-input)",
        border: `1px solid ${copied ? "#16a34a66" : "var(--border)"}`,
        borderRadius: 6,
        padding: "0.4rem 0.85rem",
        fontSize: "0.8rem",
        color: copied ? "#4ade80" : "var(--text)",
        cursor: "pointer",
        transition: "all 0.15s",
      }}
    >
      {copied ? "✓ Copied" : "Copy"}
    </button>
  );
}
