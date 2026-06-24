"use client";

import { useState, type CSSProperties } from "react";
import Link from "next/link";
import { api, type KeyUsage } from "@/lib/api";

const card: CSSProperties = {
  background: "var(--bg-card)", border: "1px solid var(--border)",
  borderRadius: 10, padding: "1.5rem",
};
const input: CSSProperties = {
  background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 6,
  color: "var(--text)", fontSize: "0.85rem", padding: "0.5rem 0.7rem", width: "100%",
  boxSizing: "border-box", fontFamily: "inherit",
};

interface MyOrder {
  reference: string; status: string; plan: string; tier: string;
  amount: number; currency: string; created_at: number; resolved_at: number | null;
}

export default function AccountPage() {
  const [key, setKey] = useState("");
  const [usage, setUsage] = useState<KeyUsage | null>(null);
  const [orders, setOrders] = useState<MyOrder[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load(k?: string) {
    const theKey = (k ?? key).trim();
    if (!theKey) return;
    setMsg(null);
    try {
      setUsage(await api.keyUsage(theKey));
      try { setOrders((await api.myOrders(theKey)).orders); } catch { setOrders([]); }
    } catch (e: unknown) {
      setUsage(null);
      setOrders([]);
      setMsg(`✗ ${e instanceof Error ? e.message : "Geçersiz anahtar"}`);
    }
  }

  function orderColor(status: string): string {
    if (status === "confirmed") return "var(--green)";
    if (status === "rejected") return "var(--red)";
    return "var(--yellow)";
  }

  async function cancel() {
    if (!window.confirm("Aboneliği iptal et ve Free kademeye düş?")) return;
    setBusy(true); setMsg(null);
    try {
      await api.billingCancel(key.trim());
      setMsg("✓ Abonelik iptal edildi — Free kademeye düşürüldü.");
      await load();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "İptal başarısız"}`);
    } finally { setBusy(false); }
  }

  return (
    <div style={{ maxWidth: 720, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>👤 Hesabım</h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "1.5rem", lineHeight: 1.6 }}>
        API anahtarınla giriş yap; planını, kullanımını gör ve aboneliğini yönet.
      </p>

      <div style={{ ...card, marginBottom: "1.5rem", display: "flex", gap: "0.5rem", alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ flex: 1, minWidth: 240 }}>
          <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 4, fontWeight: 600 }}>
            API anahtarı
          </label>
          <input style={input} type="password" value={key} placeholder="sp_…"
                 onChange={(e) => setKey(e.target.value)}
                 onKeyDown={(e) => e.key === "Enter" && load()} />
        </div>
        <button onClick={() => load()} disabled={!key.trim()}
          style={{ background: "var(--accent)", color: "#fff", border: "none", borderRadius: 6, padding: "0.55rem 1.1rem", fontSize: "0.85rem", fontWeight: 700, cursor: "pointer" }}>
          Giriş
        </button>
      </div>

      {msg && <p style={{ fontSize: "0.82rem", color: msg.startsWith("✓") ? "var(--green)" : "var(--red)", marginBottom: "1rem" }}>{msg}</p>}

      {usage && (
        <div style={{ ...card }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem", flexWrap: "wrap", gap: "0.5rem" }}>
            <div>
              <div style={{ fontWeight: 700, fontSize: "1rem" }}>{usage.key.name}</div>
              <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{usage.key.key_prefix}</div>
            </div>
            <span style={{
              fontSize: "0.72rem", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em",
              color: usage.key.tier === "research" ? "var(--accent-lt)" : "var(--text-muted)",
              background: usage.key.tier === "research" ? "#7c3aed22" : "var(--bg-input)",
              border: "1px solid var(--border)", borderRadius: 999, padding: "3px 12px",
            }}>
              {usage.key.tier} planı
            </span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(110px, 1fr))", gap: "0.6rem", marginBottom: "1.25rem" }}>
            {[
              { l: "Bu dakika", v: `${usage.current_minute}/${usage.rpm_limit}` },
              { l: "Kalan", v: usage.remaining },
              { l: "Son 1 saat", v: usage.last_hour },
              { l: "Toplam istek", v: usage.total_requests },
            ].map((s) => (
              <div key={s.l} style={{ background: "var(--bg-input)", borderRadius: 6, padding: "0.6rem 0.75rem" }}>
                <div style={{ fontSize: "1.1rem", fontWeight: 800, color: "var(--accent-lt)" }}>{s.v}</div>
                <div style={{ fontSize: "0.68rem", color: "var(--text-muted)" }}>{s.l}</div>
              </div>
            ))}
          </div>

          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            {usage.key.tier === "research" ? (
              <button onClick={cancel} disabled={busy}
                style={{ background: "transparent", color: "var(--red)", border: "1px solid #ef444455", borderRadius: 6, padding: "0.5rem 1rem", fontSize: "0.82rem", cursor: "pointer" }}>
                {busy ? "…" : "Aboneliği iptal et"}
              </button>
            ) : (
              <Link href="/pricing" style={{ background: "var(--accent)", color: "#fff", textDecoration: "none", borderRadius: 6, padding: "0.5rem 1rem", fontSize: "0.82rem", fontWeight: 700 }}>
                Research&apos;e yükselt
              </Link>
            )}
            <Link href="/developers" style={{ background: "var(--bg-input)", color: "var(--text)", textDecoration: "none", border: "1px solid var(--border)", borderRadius: 6, padding: "0.5rem 1rem", fontSize: "0.82rem" }}>
              Anahtar yönetimi
            </Link>
          </div>
        </div>
      )}

      {usage && orders.length > 0 && (
        <div style={{ ...card, marginTop: "1.5rem" }}>
          <div style={{ fontWeight: 700, fontSize: "0.95rem", marginBottom: "0.75rem" }}>🏦 Havale / EFT siparişlerim</div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {orders.map((o) => (
              <div key={o.reference} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.75rem", background: "var(--bg-input)", borderRadius: 6, padding: "0.6rem 0.8rem", flexWrap: "wrap" }}>
                <span style={{ fontFamily: "monospace", fontWeight: 700, fontSize: "0.82rem" }}>{o.reference}</span>
                <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>{o.amount} {o.currency}</span>
                <span style={{ fontSize: "0.74rem", fontWeight: 700, color: orderColor(o.status), textTransform: "uppercase" }}>
                  {o.status === "pending" ? "ödeme bekleniyor" : o.status === "confirmed" ? "onaylandı" : "reddedildi"}
                </span>
              </div>
            ))}
          </div>
          <p style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: "0.75rem" }}>
            Havalen onaylandığında anahtarın otomatik yükseltilir.
          </p>
        </div>
      )}
    </div>
  );
}
