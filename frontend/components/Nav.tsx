"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/",          label: "Dashboard" },
  { href: "/search",    label: "Search" },
  { href: "/ask",       label: "💬 Ask" },
  { href: "/providers", label: "Providers" },
  { href: "/diff",      label: "Diff" },
  { href: "/scan",      label: "Scan" },
  { href: "/monitor",   label: "📡 Monitor" },
  { href: "/analysis",  label: "🔬 Analysis" },
  { href: "/archaeology", label: "🏺 Archaeology" },
  { href: "/matrix",    label: "🗺️ Matrix" },
  { href: "/report",    label: "📊 Report" },
  { href: "/community", label: "🏆 Community" },
  { href: "/submit",    label: "📤 Submit" },
  { href: "/export",    label: "📦 Export" },
  { href: "/developers", label: "⚡ API" },
  { href: "/pricing",   label: "💎 Pricing" },
  { href: "/account",   label: "👤 Account" },
  { href: "/admin",     label: "⚙️ Admin" },
];

export default function Nav() {
  const path = usePathname();
  return (
    <nav style={{
      background: "var(--bg-card)",
      borderBottom: "1px solid var(--border)",
      padding: "0 1.5rem",
      display: "flex",
      alignItems: "center",
      gap: "2rem",
      height: "52px",
    }}>
      <Link href="/" style={{ fontWeight: 700, fontSize: "1rem", letterSpacing: "0.05em", color: "var(--accent-lt)" }}>
        SHADOW<span style={{ color: "var(--text-muted)" }}>PROMPT</span>
      </Link>
      <div style={{ display: "flex", gap: "1.5rem", marginLeft: "auto" }}>
        {links.map(({ href, label }) => (
          <Link
            key={href}
            href={href}
            style={{
              fontSize: "0.85rem",
              color: path === href ? "var(--accent-lt)" : "var(--text-muted)",
              borderBottom: path === href ? "2px solid var(--accent-lt)" : "2px solid transparent",
              paddingBottom: "2px",
            }}
          >
            {label}
          </Link>
        ))}
      </div>
    </nav>
  );
}
