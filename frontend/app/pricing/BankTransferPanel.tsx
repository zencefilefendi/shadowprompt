"use client";

import { useState, type CSSProperties } from "react";
import { api, type BankTransferOrder } from "@/lib/api";

const card: CSSProperties = {
  background: "var(--bg-card)", border: "1px solid var(--border)",
  borderRadius: 12, padding: "1.5rem",
};

const row: CSSProperties = {
  display: "flex", justifyContent: "space-between", gap: "1rem",
  padding: "0.5rem 0", borderTop: "1px solid var(--border)", fontSize: "0.84rem",
};

export default function BankTransferPanel() {
  const [apiKey, setApiKey] = useState("");
  const [email, setEmail] = useState("");
  const [order, setOrder] = useState<BankTransferOrder | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start() {
    setError(null);
    setLoading(true);
    try {
      const o = await api.bankTransfer({ api_key: apiKey.trim(), plan: "research", email: email.trim() || undefined });
      setOrder(o);
    } catch {
      setError("Sipariş oluşturulamadı — API anahtarını kontrol et.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ ...card, maxWidth: 620, margin: "0 auto 3rem" }}>
      <h3 style={{ fontSize: "1.05rem", fontWeight: 800, marginBottom: "0.4rem" }}>
        🏦 Havale / EFT ile öde
      </h3>
      <p style={{ fontSize: "0.84rem", color: "var(--text-muted)", lineHeight: 1.6, marginBottom: "1rem" }}>
        Kart gerektirmez. Research kademesi için sipariş oluştur, sana IBAN ve bir referans
        kodu verelim; havaleni yap, onayladığımızda anahtarın yükseltilir.
      </p>

      {!order && (
        <>
          <label style={{ fontSize: "0.78rem", fontWeight: 600, display: "block", marginBottom: "0.3rem" }}>
            API anahtarın (sp_…)
          </label>
          <input
            value={apiKey} onChange={(e) => setApiKey(e.target.value)}
            placeholder="sp_..."
            style={{ width: "100%", padding: "0.55rem 0.7rem", borderRadius: 8, border: "1px solid var(--border)", background: "var(--bg-input)", color: "var(--text)", fontSize: "0.85rem", marginBottom: "0.75rem" }}
          />
          <label style={{ fontSize: "0.78rem", fontWeight: 600, display: "block", marginBottom: "0.3rem" }}>
            E-posta (opsiyonel — makbuz için)
          </label>
          <input
            value={email} onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            style={{ width: "100%", padding: "0.55rem 0.7rem", borderRadius: 8, border: "1px solid var(--border)", background: "var(--bg-input)", color: "var(--text)", fontSize: "0.85rem", marginBottom: "1rem" }}
          />
          <button
            onClick={start} disabled={!apiKey.trim() || loading}
            style={{ width: "100%", padding: "0.65rem", borderRadius: 8, border: "none", background: "var(--accent)", color: "#fff", fontWeight: 700, fontSize: "0.9rem", cursor: apiKey.trim() ? "pointer" : "not-allowed", opacity: apiKey.trim() ? 1 : 0.6 }}
          >
            {loading ? "Oluşturuluyor…" : "Havale siparişi oluştur"}
          </button>
          {error && <p style={{ color: "var(--red)", fontSize: "0.8rem", marginTop: "0.75rem" }}>{error}</p>}
        </>
      )}

      {order && (
        <div>
          <div style={{ background: "var(--bg-input)", borderRadius: 8, padding: "1rem", marginBottom: "1rem" }}>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Tutar</div>
            <div style={{ fontSize: "1.5rem", fontWeight: 900, color: "var(--accent-lt)" }}>
              {order.amount} {order.currency}
            </div>
          </div>
          <div style={{ marginBottom: "1rem" }}>
            <div style={row}><span style={{ color: "var(--text-muted)" }}>Banka</span><span style={{ fontWeight: 600 }}>{order.bank.bank_name}</span></div>
            <div style={row}><span style={{ color: "var(--text-muted)" }}>Hesap sahibi</span><span style={{ fontWeight: 600 }}>{order.bank.account_name}</span></div>
            <div style={row}><span style={{ color: "var(--text-muted)" }}>IBAN</span><span style={{ fontWeight: 700, fontFamily: "monospace" }}>{order.bank.iban}</span></div>
            <div style={row}><span style={{ color: "var(--text-muted)" }}>Referans kodu</span><span style={{ fontWeight: 800, color: "var(--accent-lt)", fontFamily: "monospace" }}>{order.reference}</span></div>
          </div>
          <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", lineHeight: 1.6 }}>
            ⚠️ {order.bank.note} <strong>Referans: {order.reference}</strong>. Ödemen onaylandığında
            anahtarın <strong>{order.tier}</strong> kademesine yükseltilir. Durumu{" "}
            <code>/billing/bank-transfer/{order.reference}</code> ucundan takip edebilirsin.
          </p>
        </div>
      )}
    </div>
  );
}
