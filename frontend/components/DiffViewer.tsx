"use client";

interface Props {
  unified_diff: string;
  severity_score: number;
  added_lines: number;
  removed_lines: number;
}

export default function DiffViewer({ unified_diff, severity_score, added_lines, removed_lines }: Props) {
  const lines = unified_diff.split("\n");
  const pct = Math.round(severity_score * 100);
  const barColor = pct < 30 ? "var(--green)" : pct < 60 ? "var(--yellow)" : "var(--red)";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      {/* Severity bar */}
      <div>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px", fontSize: "0.8rem", color: "var(--text-muted)" }}>
          <span>Severity</span>
          <span style={{ color: barColor, fontWeight: 700 }}>{pct}%</span>
        </div>
        <div style={{ background: "var(--border)", borderRadius: "4px", height: "8px", overflow: "hidden" }}>
          <div style={{ width: `${pct}%`, background: barColor, height: "100%", transition: "width 0.4s" }} />
        </div>
        <div style={{ marginTop: "4px", fontSize: "0.75rem", color: "var(--text-muted)" }}>
          <span style={{ color: "var(--green)" }}>+{added_lines}</span>
          {" / "}
          <span style={{ color: "var(--red)" }}>-{removed_lines}</span>
          {" lines changed"}
        </div>
      </div>

      {/* Unified diff */}
      <div style={{
        background: "var(--bg-input)",
        border: "1px solid var(--border)",
        borderRadius: "6px",
        overflow: "auto",
        maxHeight: "480px",
        fontSize: "0.78rem",
        fontFamily: "monospace",
        lineHeight: 1.6,
      }}>
        {lines.map((line, i) => {
          const bg = line.startsWith("+") && !line.startsWith("+++")
            ? "#14532d33"
            : line.startsWith("-") && !line.startsWith("---")
            ? "#7f1d1d33"
            : line.startsWith("@@")
            ? "#1e3a5f55"
            : "transparent";
          const color = line.startsWith("+") && !line.startsWith("+++")
            ? "#4ade80"
            : line.startsWith("-") && !line.startsWith("---")
            ? "#f87171"
            : line.startsWith("@@")
            ? "#93c5fd"
            : "var(--text)";
          return (
            <div key={i} style={{ background: bg, color, padding: "0 1rem", whiteSpace: "pre-wrap", wordBreak: "break-all" }}>
              {line || " "}
            </div>
          );
        })}
      </div>
    </div>
  );
}
