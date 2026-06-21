"use client";

import { useEffect, useState, type CSSProperties } from "react";
import { api, type Tier, type NewKeyResult, type KeyUsage } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const card: CSSProperties = {
  background: "var(--bg-card)", border: "1px solid var(--border)",
  borderRadius: 10, padding: "1.5rem",
};
const label: CSSProperties = {
  fontSize: "0.72rem", color: "var(--text-muted)", display: "block",
  marginBottom: 4, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em",
};
const input: CSSProperties = {
  background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 6,
  color: "var(--text)", fontSize: "0.85rem", padding: "0.5rem 0.7rem", width: "100%",
  boxSizing: "border-box", fontFamily: "inherit",
};
const sectionTitle: CSSProperties = {
  fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)",
  textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: "1rem",
};
function btn(disabled: boolean): CSSProperties {
  return {
    background: disabled ? "var(--border)" : "var(--accent)",
    color: disabled ? "var(--text-muted)" : "#fff",
    border: "none", borderRadius: 6, padding: "0.55rem 1rem",
    fontSize: "0.85rem", fontWeight: 700, cursor: disabled ? "not-allowed" : "pointer",
  };
}

function CodeBlock({ children }: { children: string }) {
  return (
    <pre style={{
      background: "#0a0a0a", border: "1px solid var(--border)", borderRadius: 8,
      padding: "0.9rem 1rem", overflowX: "auto", fontSize: "0.78rem",
      color: "#cbd5e1", margin: 0, lineHeight: 1.5,
    }}>
      <code>{children}</code>
    </pre>
  );
}

export default function DevelopersPage() {
  const [tiers, setTiers] = useState<Tier[]>([]);
  const [name, setName] = useState("");
  const [tier, setTier] = useState("free");
  const [ttl, setTtl] = useState("");
  const [busy, setBusy] = useState(false);
  const [newKey, setNewKey] = useState<NewKeyResult | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  // Usage lookup
  const [lookupKey, setLookupKey] = useState("");
  const [usage, setUsage] = useState<KeyUsage | null>(null);
  const [usageMsg, setUsageMsg] = useState<string | null>(null);

  // Upgrade (billing)
  const [plans, setPlans] = useState<Array<{ id: string; label: string; price_usd: number; rpm: number }>>([]);
  const [upgradeKey, setUpgradeKey] = useState("");
  const [upgradeEmail, setUpgradeEmail] = useState("");
  const [upgradeMsg, setUpgradeMsg] = useState<string | null>(null);
  const [upgradeBusy, setUpgradeBusy] = useState(false);

  useEffect(() => {
    api.authTiers().then((r) => setTiers(r.tiers)).catch(() => setTiers([]));
    api.billingPlans().then((r) => setPlans(r.plans)).catch(() => setPlans([]));
  }, []);

  async function handleUpgrade(planId: string) {
    if (!upgradeKey.trim()) { setUpgradeMsg("✗ Yükseltilecek anahtarı girin."); return; }
    setUpgradeBusy(true); setUpgradeMsg(null);
    try {
      const co = await api.billingCheckout({
        api_key: upgradeKey.trim(), plan: planId,
        email: upgradeEmail.trim() || undefined,
      });
      if (co.provider === "stub") {
        // No payment provider configured — complete the demo flow locally.
        const done = await api.billingSimulate(co.session_id);
        setUpgradeMsg(`✓ Anahtar '${done.upgraded_to}' kademesine yükseltildi (demo modu).`);
      } else {
        window.location.href = co.url;  // real Stripe checkout
      }
    } catch (e: unknown) {
      setUpgradeMsg(`✗ ${e instanceof Error ? e.message : "Yükseltme başarısız"}`);
    } finally { setUpgradeBusy(false); }
  }

  async function handleCreate() {
    if (name.trim().length < 2) { setMsg("✗ İsim en az 2 karakter olmalı."); return; }
    setBusy(true); setMsg(null); setNewKey(null); setCopied(false);
    try {
      const ttlDays = ttl.trim() ? Math.max(1, parseInt(ttl, 10)) : undefined;
      const k = await api.registerKey({ name: name.trim(), tier, ttl_days: ttlDays });
      setNewKey(k);
      setName("");
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Anahtar oluşturulamadı"}`);
    } finally { setBusy(false); }
  }

  async function handleLookup() {
    setUsageMsg(null); setUsage(null);
    if (!lookupKey.trim()) return;
    try {
      setUsage(await api.keyUsage(lookupKey.trim()));
    } catch (e: unknown) {
      setUsageMsg(`✗ ${e instanceof Error ? e.message : "Geçersiz anahtar"}`);
    }
  }

  function copyKey() {
    if (!newKey) return;
    navigator.clipboard?.writeText(newKey.key).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  return (
    <div style={{ maxWidth: 860, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>
        ⚡ Geliştiriciler
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginBottom: "2rem", lineHeight: 1.6 }}>
        SHADOWPROMPT API açık ve ücretsizdir. Anonim kullanım dakikada 10 istekle sınırlıdır;
        ücretsiz bir anahtarla 60&apos;a, araştırma kademesiyle 600&apos;e çıkarsın.
      </p>

      {/* Tier table */}
      <div style={{ ...card, marginBottom: "2rem" }}>
        <div style={sectionTitle}>Kademeler</div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
          <thead>
            <tr style={{ color: "var(--text-muted)", textAlign: "left" }}>
              <th style={{ padding: "0.4rem 0.5rem", fontWeight: 600 }}>Kademe</th>
              <th style={{ padding: "0.4rem 0.5rem", fontWeight: 600 }}>Rate limit</th>
              <th style={{ padding: "0.4rem 0.5rem", fontWeight: 600 }}>Kimlik</th>
            </tr>
          </thead>
          <tbody>
            <tr style={{ borderTop: "1px solid var(--border)" }}>
              <td style={{ padding: "0.5rem" }}>Anonim</td>
              <td style={{ padding: "0.5rem", color: "var(--text-muted)" }}>10 / dk (IP başına)</td>
              <td style={{ padding: "0.5rem", color: "var(--text-muted)" }}>—</td>
            </tr>
            {tiers.map((t) => (
              <tr key={t.id} style={{ borderTop: "1px solid var(--border)" }}>
                <td style={{ padding: "0.5rem" }}>{t.label}</td>
                <td style={{ padding: "0.5rem", color: "var(--accent-lt)", fontWeight: 600 }}>{t.rpm} / dk</td>
                <td style={{ padding: "0.5rem", color: "var(--text-muted)" }}>X-SHADOWPROMPT-KEY</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Key generation */}
      <div style={{ ...card, marginBottom: "2rem" }}>
        <div style={sectionTitle}>Ücretsiz API anahtarı al</div>
        {newKey ? (
          <div>
            <p style={{ fontSize: "0.85rem", color: "var(--green)", marginBottom: "0.75rem" }}>
              ✓ Anahtar oluşturuldu — <strong>şimdi kopyala, bir daha gösterilmeyecek.</strong>
            </p>
            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
              <code style={{
                flex: 1, minWidth: 280, background: "#0a0a0a", border: "1px solid var(--accent)",
                borderRadius: 6, padding: "0.6rem 0.8rem", fontSize: "0.85rem", color: "var(--accent-lt)",
                wordBreak: "break-all",
              }}>{newKey.key}</code>
              <button style={btn(false)} onClick={copyKey}>{copied ? "✓ Kopyalandı" : "Kopyala"}</button>
            </div>
            <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.75rem" }}>
              Kademe: <strong style={{ color: "var(--text)" }}>{newKey.tier}</strong> ({newKey.rpm} req/dk).
              Bu anahtarı güvenli sakla — hash&apos;i saklanır, ham hâli geri alınamaz.
            </p>
            <button
              style={{ ...btn(false), background: "var(--bg-input)", color: "var(--text)", border: "1px solid var(--border)", marginTop: "0.75rem" }}
              onClick={() => { setNewKey(null); setMsg(null); }}
            >
              Başka anahtar oluştur
            </button>
          </div>
        ) : (
          <div style={{ display: "flex", gap: "0.75rem", alignItems: "flex-end", flexWrap: "wrap" }}>
            <div style={{ flex: 2, minWidth: 200 }}>
              <label style={label}>Anahtar adı</label>
              <input style={input} value={name} placeholder="ör. my-research-bot"
                     onChange={(e) => setName(e.target.value)}
                     onKeyDown={(e) => e.key === "Enter" && handleCreate()} />
            </div>
            <div style={{ flex: 1, minWidth: 130 }}>
              <label style={label}>Kademe</label>
              <select style={input} value={tier} onChange={(e) => setTier(e.target.value)}>
                {tiers.map((t) => <option key={t.id} value={t.id}>{t.label} ({t.rpm}/dk)</option>)}
              </select>
            </div>
            <div style={{ width: 120 }}>
              <label style={label}>Süre (gün)</label>
              <input style={input} type="number" min={1} value={ttl} placeholder="süresiz"
                     onChange={(e) => setTtl(e.target.value)} />
            </div>
            <button style={btn(busy)} disabled={busy} onClick={handleCreate}>
              {busy ? "Oluşturuluyor…" : "Anahtar al"}
            </button>
          </div>
        )}
        {msg && <p style={{ marginTop: "0.6rem", fontSize: "0.8rem", color: "var(--red)" }}>{msg}</p>}
      </div>

      {/* Upgrade */}
      {plans.length > 0 && (
        <div style={{ ...card, marginBottom: "2rem" }}>
          <div style={sectionTitle}>Kademeni yükselt</div>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", margin: "0 0 1rem" }}>
            Daha yüksek rate limit için anahtarını bir plana yükselt.
          </p>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "0.85rem" }}>
            <div style={{ flex: 1, minWidth: 220 }}>
              <label style={label}>Yükseltilecek anahtar</label>
              <input style={input} type="password" value={upgradeKey} placeholder="sp_…"
                     onChange={(e) => setUpgradeKey(e.target.value)} />
            </div>
            <div style={{ flex: 1, minWidth: 200 }}>
              <label style={label}>Makbuz e-postası (opsiyonel)</label>
              <input style={input} type="email" value={upgradeEmail} placeholder="you@example.com"
                     onChange={(e) => setUpgradeEmail(e.target.value)} />
            </div>
          </div>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            {plans.map((p) => (
              <div key={p.id} style={{ background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 8, padding: "1rem", minWidth: 170 }}>
                <div style={{ fontWeight: 700, fontSize: "0.95rem" }}>{p.label}</div>
                <div style={{ fontSize: "1.4rem", fontWeight: 800, color: "var(--accent-lt)", margin: "0.2rem 0" }}>
                  ${p.price_usd}<span style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>/ay</span>
                </div>
                <div style={{ fontSize: "0.76rem", color: "var(--text-muted)", marginBottom: "0.6rem" }}>{p.rpm} req/dk</div>
                <button style={btn(upgradeBusy || !upgradeKey.trim())} disabled={upgradeBusy || !upgradeKey.trim()}
                        onClick={() => handleUpgrade(p.id)}>
                  {upgradeBusy ? "…" : "Yükselt"}
                </button>
              </div>
            ))}
          </div>
          {upgradeMsg && (
            <p style={{ marginTop: "0.75rem", fontSize: "0.82rem", color: upgradeMsg.startsWith("✓") ? "var(--green)" : "var(--red)" }}>
              {upgradeMsg}
            </p>
          )}
        </div>
      )}

      {/* Quickstart */}
      <div style={{ ...card, marginBottom: "2rem" }}>
        <div style={sectionTitle}>Hızlı başlangıç</div>
        <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", margin: "0 0 0.6rem" }}>
          Anahtarı <code style={{ color: "var(--accent-lt)" }}>X-SHADOWPROMPT-KEY</code> header&apos;ıyla gönder:
        </p>
        <CodeBlock>{`# Semantik arama (anahtarsız da çalışır, ama düşük limit)
curl "${API_BASE}/search/?q=jailbreak+protection&top_k=3"

# Anahtarla — yüksek rate limit + kullanım takibi
curl -H "X-SHADOWPROMPT-KEY: sp_xxx" \\
  "${API_BASE}/export/?fmt=jsonl&provider=OPENAI"

# Kullanımını kontrol et
curl -H "X-SHADOWPROMPT-KEY: sp_xxx" ${API_BASE}/auth/usage`}</CodeBlock>
        <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.75rem" }}>
          Tam referans: <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer" style={{ color: "var(--accent-lt)" }}>Swagger UI</a>
          {" · "}<a href={`${API_BASE}/redoc`} target="_blank" rel="noreferrer" style={{ color: "var(--accent-lt)" }}>ReDoc</a>
        </p>
      </div>

      {/* Usage lookup */}
      <div style={card}>
        <div style={sectionTitle}>Anahtar kullanımını sorgula</div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "flex-end", flexWrap: "wrap" }}>
          <div style={{ flex: 1, minWidth: 240 }}>
            <label style={label}>API anahtarı</label>
            <input style={input} type="password" value={lookupKey} placeholder="sp_…"
                   onChange={(e) => setLookupKey(e.target.value)}
                   onKeyDown={(e) => e.key === "Enter" && handleLookup()} />
          </div>
          <button style={btn(!lookupKey.trim())} disabled={!lookupKey.trim()} onClick={handleLookup}>
            Sorgula
          </button>
        </div>
        {usageMsg && <p style={{ marginTop: "0.6rem", fontSize: "0.8rem", color: "var(--red)" }}>{usageMsg}</p>}
        {usage && (
          <div style={{ marginTop: "1rem", display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: "0.75rem" }}>
            {[
              { label: "Kademe", value: usage.key.tier },
              { label: "Bu dakika", value: `${usage.current_minute}/${usage.rpm_limit}` },
              { label: "Kalan", value: usage.remaining },
              { label: "Son 1 saat", value: usage.last_hour },
              { label: "Toplam istek", value: usage.total_requests },
            ].map(({ label: l, value }) => (
              <div key={l} style={{ background: "var(--bg-input)", borderRadius: 6, padding: "0.6rem 0.75rem" }}>
                <div style={{ fontSize: "1.1rem", fontWeight: 800, color: "var(--accent-lt)" }}>{value}</div>
                <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>{l}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
