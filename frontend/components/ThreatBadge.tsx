const COLORS: Record<string, { bg: string; text: string; label: string }> = {
  safe:     { bg: "#14532d22", text: "#22c55e", label: "SAFE" },
  low:      { bg: "#ca8a0422", text: "#eab308", label: "LOW" },
  medium:   { bg: "#ea580c22", text: "#f97316", label: "MEDIUM" },
  high:     { bg: "#b91c1c22", text: "#ef4444", label: "HIGH" },
  critical: { bg: "#7f1d1d44", text: "#dc2626", label: "CRITICAL 🚨" },
};

export default function ThreatBadge({ level }: { level: string }) {
  const c = COLORS[level] ?? COLORS.safe;
  return (
    <span style={{
      background: c.bg,
      color: c.text,
      border: `1px solid ${c.text}44`,
      borderRadius: "4px",
      padding: "2px 8px",
      fontSize: "0.75rem",
      fontWeight: 700,
      letterSpacing: "0.05em",
    }}>
      {c.label}
    </span>
  );
}
