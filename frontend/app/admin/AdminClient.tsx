"use client";

import { useState, useEffect, useCallback } from "react";
import {
  api,
  type ApiKeyInfo,
  type NewKeyResult,
  type KeyUsage,
  type WebhookInfo,
  type WebhookEventType,
  type WebhookDelivery,
  type Tier,
  type SubmissionMeta,
} from "@/lib/api";

// ── Shared styles ──────────────────────────────────────────────────────────

const inputStyle: React.CSSProperties = {
  background: "var(--bg-input)",
  border: "1px solid var(--border)",
  borderRadius: 6,
  color: "var(--text)",
  fontSize: "0.82rem",
  padding: "0.45rem 0.7rem",
  width: "100%",
  boxSizing: "border-box",
  fontFamily: "inherit",
};

const labelStyle: React.CSSProperties = {
  fontSize: "0.72rem",
  color: "var(--text-muted)",
  display: "block",
  marginBottom: 4,
  fontWeight: 600,
  textTransform: "uppercase",
  letterSpacing: "0.04em",
};

const cardStyle: React.CSSProperties = {
  background: "var(--bg-card)",
  border: "1px solid var(--border)",
  borderRadius: 8,
  padding: "1.25rem",
};

const sectionLabel: React.CSSProperties = {
  fontSize: "0.78rem",
  fontWeight: 700,
  color: "var(--text-muted)",
  textTransform: "uppercase",
  letterSpacing: "0.06em",
  marginBottom: "1rem",
};

function primaryBtn(disabled: boolean): React.CSSProperties {
  return {
    background: disabled ? "var(--border)" : "var(--accent)",
    color: disabled ? "var(--text-muted)" : "#fff",
    border: "none",
    borderRadius: 6,
    padding: "0.55rem 1rem",
    fontSize: "0.82rem",
    fontWeight: 700,
    cursor: disabled ? "not-allowed" : "pointer",
  };
}

const ghostBtn: React.CSSProperties = {
  background: "var(--bg-input)",
  color: "var(--text-muted)",
  border: "1px solid var(--border)",
  borderRadius: 5,
  padding: "0.3rem 0.6rem",
  fontSize: "0.72rem",
  cursor: "pointer",
};

const dangerBtn: React.CSSProperties = {
  background: "transparent",
  color: "var(--red)",
  border: "1px solid #ef444455",
  borderRadius: 5,
  padding: "0.3rem 0.6rem",
  fontSize: "0.72rem",
  cursor: "pointer",
};

const th: React.CSSProperties = {
  textAlign: "left",
  padding: "0.5rem 0.75rem",
  color: "var(--text-muted)",
  fontWeight: 600,
  fontSize: "0.66rem",
  textTransform: "uppercase",
  letterSpacing: "0.04em",
};

const td: React.CSSProperties = {
  padding: "0.5rem 0.75rem",
  color: "var(--text)",
  fontSize: "0.76rem",
  borderTop: "1px solid var(--border)",
};

function Msg({ msg }: { msg: string | null }) {
  if (!msg) return null;
  const ok = msg.startsWith("✓");
  return (
    <p style={{ marginTop: "0.6rem", fontSize: "0.76rem", color: ok ? "var(--green)" : "var(--red)" }}>
      {msg}
    </p>
  );
}

// ════════════════════════════════════════════════════════════════════════════

const ADMIN_KEY_STORAGE = "shadowprompt_admin_key";

export default function AdminClient() {
  const [adminKey, setAdminKey] = useState("");
  const [draft, setDraft] = useState("");
  const [authed, setAuthed] = useState(false);

  // Restore a previously entered admin key from localStorage.
  useEffect(() => {
    const saved = typeof window !== "undefined" ? window.localStorage.getItem(ADMIN_KEY_STORAGE) : null;
    if (saved) {
      setAdminKey(saved);
      setDraft(saved);
      setAuthed(true);
    }
  }, []);

  function unlock() {
    const k = draft.trim();
    if (!k) return;
    setAdminKey(k);
    setAuthed(true);
    window.localStorage.setItem(ADMIN_KEY_STORAGE, k);
  }

  function lock() {
    setAdminKey("");
    setAuthed(false);
    window.localStorage.removeItem(ADMIN_KEY_STORAGE);
  }

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.25rem" }}>
        ⚙️ Admin
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.88rem", marginBottom: "2rem", lineHeight: 1.6 }}>
        Manage API keys (tiered rate limits) and webhook subscriptions for the SHADOWPROMPT API.
        Privileged actions require an admin key or the break-glass admin token.
      </p>

      {/* Admin credential gate */}
      <div style={{ ...cardStyle, marginBottom: "2rem" }}>
        <div style={sectionLabel}>🔐 Admin Authentication</div>
        {authed ? (
          <div style={{ display: "flex", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
            <span style={{ fontSize: "0.8rem", color: "var(--green)" }}>
              ✓ Authenticated — admin actions enabled.
            </span>
            <button style={ghostBtn} onClick={lock}>Sign out</button>
          </div>
        ) : (
          <div style={{ display: "flex", gap: "0.6rem", alignItems: "flex-end", flexWrap: "wrap" }}>
            <div style={{ flex: 1, minWidth: 260 }}>
              <label style={labelStyle}>Admin key or token</label>
              <input
                style={inputStyle}
                type="password"
                value={draft}
                placeholder="sp_… or SHADOWPROMPT_ADMIN_TOKEN"
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && unlock()}
              />
            </div>
            <button style={primaryBtn(!draft.trim())} disabled={!draft.trim()} onClick={unlock}>
              Unlock
            </button>
          </div>
        )}
      </div>

      {authed ? (
        <>
          <AnalyticsSection adminKey={adminKey} />
          <div style={{ height: "2.5rem" }} />
          <ApiKeysSection adminKey={adminKey} />
          <div style={{ height: "2.5rem" }} />
          <WebhooksSection adminKey={adminKey} />
          <div style={{ height: "2.5rem" }} />
          <BankOrdersSection adminKey={adminKey} />
          <div style={{ height: "2.5rem" }} />
          <SubmissionsSection adminKey={adminKey} />
        </>
      ) : (
        <p style={{ color: "var(--text-muted)", fontSize: "0.84rem" }}>
          Enter your admin credential above to manage keys and webhooks.
        </p>
      )}
    </div>
  );
}

// ── Submission moderation ───────────────────────────────────────────────────

function statusColor(status: string): string {
  if (status === "approved") return "var(--green)";
  if (status === "rejected") return "var(--red)";
  return "var(--yellow)";
}

// ── Bank-transfer orders (havale/EFT) ───────────────────────────────────────

interface BankOrder {
  reference: string; key_id: number; plan: string; tier: string;
  amount: number; currency: string; email: string | null; created_at: number;
}

function BankOrdersSection({ adminKey }: { adminKey: string }) {
  const [orders, setOrders] = useState<BankOrder[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(() => {
    api.bankOrdersPending(adminKey)
      .then((r) => setOrders(r.orders))
      .catch(() => setOrders([]));
  }, [adminKey]);

  useEffect(() => { load(); }, [load]);

  async function confirm(ref: string) {
    setBusy(ref); setMsg(null);
    try {
      const r = await api.confirmBankOrder(ref, adminKey);
      setMsg(`${ref} onaylandı → ${r.upgraded_to}`);
      load();
    } catch { setMsg(`${ref} onaylanamadı`); } finally { setBusy(null); }
  }

  async function reject(ref: string) {
    setBusy(ref); setMsg(null);
    try {
      await api.rejectBankOrder(ref, adminKey);
      setMsg(`${ref} reddedildi`);
      load();
    } catch { setMsg(`${ref} reddedilemedi`); } finally { setBusy(null); }
  }

  return (
    <section>
      <div style={sectionLabel}>Havale / EFT Siparişleri (bekleyen)</div>
      <Msg msg={msg} />
      {orders.length > 0 ? (
        <div style={{ ...cardStyle, padding: 0, overflow: "hidden", marginTop: "0.6rem" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ background: "var(--bg-input)" }}>
                <th style={th}>Referans</th>
                <th style={th}>Key</th>
                <th style={th}>Tutar</th>
                <th style={th}>E-posta</th>
                <th style={th}></th>
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.reference} style={{ borderTop: "1px solid var(--border)" }}>
                  <td style={{ ...th, fontFamily: "monospace", fontWeight: 700 }}>{o.reference}</td>
                  <td style={th}>#{o.key_id} → {o.tier}</td>
                  <td style={th}>{o.amount} {o.currency}</td>
                  <td style={th}>{o.email ?? "—"}</td>
                  <td style={{ ...th, whiteSpace: "nowrap" }}>
                    <button onClick={() => confirm(o.reference)} disabled={busy === o.reference}
                      style={{ ...ghostBtn, color: "var(--green)", marginRight: "0.4rem" }}>Onayla</button>
                    <button onClick={() => reject(o.reference)} disabled={busy === o.reference}
                      style={{ ...ghostBtn, color: "var(--red)" }}>Reddet</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p style={{ color: "var(--text-muted)", fontSize: "0.82rem", marginTop: "0.6rem" }}>
          Bekleyen havale siparişi yok.
        </p>
      )}
    </section>
  );
}

// ── Analytics dashboard ─────────────────────────────────────────────────────

interface AnalyticsData {
  total_views: number;
  unique_visitors: number;
  top_paths: Array<{ path: string; count: number }>;
  top_search_queries: Array<{ query: string; count: number }>;
  by_day: Array<{ day: string; views: number; visitors: number }>;
}

function AnalyticsSection({ adminKey }: { adminKey: string }) {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [days, setDays] = useState(7);

  useEffect(() => {
    api.analyticsSummary(adminKey, days).then(setData).catch(() => setData(null));
  }, [adminKey, days]);

  const maxDay = data ? Math.max(1, ...data.by_day.map((d) => d.views)) : 1;

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
        <div style={sectionLabel}>📊 Analytics (cookieless)</div>
        <div style={{ display: "flex", gap: "0.3rem" }}>
          {[7, 30, 90].map((d) => (
            <button key={d} onClick={() => setDays(d)}
              style={{ ...ghostBtn, ...(days === d ? { color: "var(--accent-lt)", borderColor: "var(--accent-lt)" } : {}) }}>
              {d}g
            </button>
          ))}
        </div>
      </div>

      {!data ? (
        <p style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>Veri yok ya da yüklenemedi.</p>
      ) : (
        <div style={{ display: "grid", gap: "1rem" }}>
          {/* Top stats */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: "0.75rem" }}>
            {[
              { label: "Tekil ziyaretçi", value: data.unique_visitors },
              { label: "Görüntülenme", value: data.total_views },
              { label: "Arama sorgusu", value: data.top_search_queries.reduce((s, q) => s + q.count, 0) },
            ].map((s) => (
              <div key={s.label} style={{ ...cardStyle, padding: "0.9rem 1rem" }}>
                <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--accent-lt)" }}>{s.value}</div>
                <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{s.label}</div>
              </div>
            ))}
          </div>

          {/* Daily bar chart */}
          {data.by_day.length > 0 && (
            <div style={cardStyle}>
              <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginBottom: "0.6rem" }}>Günlük görüntülenme</div>
              <div style={{ display: "flex", alignItems: "flex-end", gap: 3, height: 60 }}>
                {data.by_day.map((d) => (
                  <div key={d.day} title={`${d.day}: ${d.views} görüntülenme, ${d.visitors} ziyaretçi`}
                    style={{ flex: 1, background: "var(--accent)", borderRadius: "2px 2px 0 0", height: `${(d.views / maxDay) * 100}%`, minHeight: 2 }} />
                ))}
              </div>
            </div>
          )}

          {/* Top paths + queries */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div style={cardStyle}>
              <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginBottom: "0.6rem" }}>En çok ziyaret</div>
              {data.top_paths.slice(0, 6).map((p) => (
                <div key={p.path} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem", padding: "0.2rem 0" }}>
                  <span style={{ color: "var(--text)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{p.path}</span>
                  <span style={{ color: "var(--text-muted)", marginLeft: 8 }}>{p.count}</span>
                </div>
              ))}
            </div>
            <div style={cardStyle}>
              <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginBottom: "0.6rem" }}>En çok aranan</div>
              {data.top_search_queries.length === 0 ? (
                <span style={{ fontSize: "0.76rem", color: "var(--text-muted)" }}>Henüz arama yok.</span>
              ) : data.top_search_queries.slice(0, 6).map((q) => (
                <div key={q.query} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem", padding: "0.2rem 0" }}>
                  <span style={{ color: "var(--accent-lt)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{q.query}</span>
                  <span style={{ color: "var(--text-muted)", marginLeft: 8 }}>{q.count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function SubmissionsSection({ adminKey }: { adminKey: string }) {
  const [statusFilter, setStatusFilter] = useState("pending");
  const [subs, setSubs] = useState<SubmissionMeta[]>([]);
  const [stats, setStats] = useState<{ total: number; pending: number; approved: number; rejected: number } | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(async () => {
    try {
      const [list, st] = await Promise.all([
        api.listSubmissions(adminKey, { status: statusFilter === "all" ? undefined : statusFilter, limit: 100 }),
        api.submissionStats(),
      ]);
      setSubs(list.submissions);
      setStats(st);
    } catch {
      setSubs([]);
    }
  }, [statusFilter, adminKey]);

  useEffect(() => { load(); }, [load]);

  async function handleApprove(s: SubmissionMeta) {
    if (!window.confirm(`Approve and write ${s.provider}/${s.filename} to disk?`)) return;
    setBusyId(s.id); setMsg(null);
    try {
      const r = await api.approveSubmission(s.id, adminKey);
      setMsg(`✓ ${r.message}`);
      await load();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Approve failed"}`);
    } finally { setBusyId(null); }
  }

  async function handleReject(s: SubmissionMeta) {
    setBusyId(s.id); setMsg(null);
    try {
      const r = await api.rejectSubmission(s.id, adminKey);
      setMsg(`✓ ${r.message}`);
      await load();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Reject failed"}`);
    } finally { setBusyId(null); }
  }

  return (
    <section>
      <div style={sectionLabel}>Submission Queue</div>

      {stats && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "0.75rem", marginBottom: "1rem" }}>
          <UsageStat label="Total" value={stats.total} />
          <UsageStat label="Pending" value={stats.pending} />
          <UsageStat label="Approved" value={stats.approved} />
          <UsageStat label="Rejected" value={stats.rejected} />
        </div>
      )}

      <div style={{ display: "flex", gap: "0.4rem", marginBottom: "0.6rem" }}>
        {["pending", "approved", "rejected", "all"].map(s => (
          <button
            key={s}
            onClick={() => setStatusFilter(s)}
            style={{
              ...ghostBtn,
              background: statusFilter === s ? "var(--accent)" : "var(--bg-input)",
              color: statusFilter === s ? "#fff" : "var(--text-muted)",
              textTransform: "capitalize",
            }}
          >
            {s}
          </button>
        ))}
      </div>

      <Msg msg={msg} />

      {subs.length > 0 ? (
        <div style={{ ...cardStyle, padding: 0, overflow: "hidden", marginTop: "0.6rem" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ background: "var(--bg-input)" }}>
                <th style={th}>Provider</th>
                <th style={th}>Filename</th>
                <th style={th}>Contributor</th>
                <th style={th}>Words</th>
                <th style={th}>Proof</th>
                <th style={th}>Status</th>
                <th style={th}></th>
              </tr>
            </thead>
            <tbody>
              {subs.map(s => (
                <tr key={s.id}>
                  <td style={{ ...td, fontWeight: 600, color: "var(--accent-lt)" }}>{s.provider}</td>
                  <td style={{ ...td, fontFamily: "monospace" }}>{s.filename}</td>
                  <td style={{ ...td, color: "var(--text-muted)" }}>{s.contributor}</td>
                  <td style={{ ...td, color: "var(--text-muted)" }}>{s.word_count.toLocaleString("en-US")}</td>
                  <td style={td}>{s.has_proof ? "✓" : "—"}</td>
                  <td style={td}>
                    <span style={{ color: statusColor(s.status), fontWeight: 600, textTransform: "capitalize" }}>{s.status}</span>
                  </td>
                  <td style={{ ...td, textAlign: "right", whiteSpace: "nowrap" }}>
                    {s.status === "pending" && (
                      <>
                        <button
                          disabled={busyId === s.id}
                          onClick={() => handleApprove(s)}
                          style={{ ...ghostBtn, color: "var(--green)", border: "1px solid #22c55e55", marginRight: 4 }}
                        >
                          Approve
                        </button>
                        <button disabled={busyId === s.id} onClick={() => handleReject(s)} style={dangerBtn}>
                          Reject
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>
          No {statusFilter === "all" ? "" : statusFilter} submissions.
        </p>
      )}
    </section>
  );
}

// ── API Keys ────────────────────────────────────────────────────────────────

function ApiKeysSection({ adminKey }: { adminKey: string }) {
  const [tiers, setTiers] = useState<Tier[]>([]);
  const [keys, setKeys] = useState<ApiKeyInfo[]>([]);
  const [name, setName] = useState("");
  const [tier, setTier] = useState("free");
  const [newKey, setNewKey] = useState<NewKeyResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const [usageKey, setUsageKey] = useState("");
  const [usage, setUsage] = useState<KeyUsage | null>(null);
  const [usageMsg, setUsageMsg] = useState<string | null>(null);

  const loadKeys = useCallback(async () => {
    try {
      const r = await api.listKeys(adminKey);
      setKeys(r.keys);
    } catch {
      setKeys([]);
    }
  }, [adminKey]);

  useEffect(() => {
    api.authTiers().then(r => setTiers(r.tiers)).catch(() => setTiers([]));
    loadKeys();
  }, [loadKeys]);

  async function handleCreate() {
    if (name.trim().length < 2) {
      setMsg("✗ Name must be at least 2 characters.");
      return;
    }
    setBusy(true);
    setMsg(null);
    setNewKey(null);
    try {
      const k = await api.registerKey({ name: name.trim(), tier });
      setNewKey(k);
      setName("");
      setMsg("✓ Key created. Copy it now — it will never be shown again.");
      await loadKeys();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Failed to create key"}`);
    } finally {
      setBusy(false);
    }
  }

  async function handleRevoke(id: number) {
    setMsg(null);
    try {
      await api.revokeKey(id, adminKey);
      setMsg(`✓ Key #${id} revoked.`);
      await loadKeys();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Failed to revoke"}`);
    }
  }

  async function handleRotate(id: number) {
    if (!window.confirm(`Rotate key #${id}? The old secret stops working immediately.`)) return;
    setMsg(null);
    try {
      const r = await api.rotateKey(id, adminKey);
      setNewKey(r);
      setMsg(`✓ Key #${id} rotated — copy the new secret below.`);
      await loadKeys();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Failed to rotate"}`);
    }
  }

  async function handleCheckUsage() {
    setUsageMsg(null);
    setUsage(null);
    if (!usageKey.trim()) return;
    try {
      const u = await api.keyUsage(usageKey.trim());
      setUsage(u);
    } catch (e: unknown) {
      setUsageMsg(`✗ ${e instanceof Error ? e.message : "Invalid key"}`);
    }
  }

  return (
    <section>
      <div style={sectionLabel}>API Keys</div>

      <div style={{ ...cardStyle, marginBottom: "1.25rem" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 160px auto", gap: "0.75rem", alignItems: "end" }}>
          <div>
            <label style={labelStyle}>Key Name</label>
            <input
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="e.g. research-pipeline"
              style={inputStyle}
              onKeyDown={e => { if (e.key === "Enter") handleCreate(); }}
            />
          </div>
          <div>
            <label style={labelStyle}>Tier</label>
            <select value={tier} onChange={e => setTier(e.target.value)} style={inputStyle}>
              {tiers.map(t => (
                <option key={t.id} value={t.id}>{t.label} — {t.rpm}/min</option>
              ))}
            </select>
          </div>
          <button onClick={handleCreate} disabled={busy} style={primaryBtn(busy)}>
            {busy ? "Generating…" : "Generate Key"}
          </button>
        </div>

        {newKey && (
          <div style={{
            marginTop: "1rem",
            background: "#7c3aed14",
            border: "1px solid #7c3aed44",
            borderRadius: 6,
            padding: "0.75rem 0.9rem",
          }}>
            <div style={{ fontSize: "0.72rem", color: "var(--accent-lt)", fontWeight: 700, marginBottom: 6 }}>
              ⚠ {newKey.warning}
            </div>
            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
              <code style={{
                flex: 1, fontFamily: "monospace", fontSize: "0.82rem", color: "var(--text)",
                background: "var(--bg-input)", padding: "0.45rem 0.6rem", borderRadius: 5,
                border: "1px solid var(--border)", overflowX: "auto", whiteSpace: "nowrap",
              }}>
                {newKey.key}
              </code>
              <button
                onClick={() => { navigator.clipboard.writeText(newKey.key).catch(() => {}); setMsg("✓ Key copied to clipboard."); }}
                style={ghostBtn}
              >
                Copy
              </button>
            </div>
          </div>
        )}

        <Msg msg={msg} />
      </div>

      {/* Keys table */}
      {keys.length > 0 ? (
        <div style={{ ...cardStyle, padding: 0, overflow: "hidden" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ background: "var(--bg-input)" }}>
                <th style={th}>Name</th>
                <th style={th}>Prefix</th>
                <th style={th}>Tier</th>
                <th style={th}>Limit</th>
                <th style={th}>Status</th>
                <th style={th}>Last Used</th>
                <th style={th}></th>
              </tr>
            </thead>
            <tbody>
              {keys.map(k => (
                <tr key={k.id}>
                  <td style={{ ...td, fontWeight: 600 }}>{k.name}</td>
                  <td style={{ ...td, fontFamily: "monospace", color: "var(--text-muted)" }}>{k.key_prefix}</td>
                  <td style={td}>{k.tier}</td>
                  <td style={{ ...td, color: "var(--text-muted)" }}>{k.rpm}/min</td>
                  <td style={td}>
                    <span style={{ color: k.active ? "var(--green)" : "var(--text-muted)", fontWeight: 600 }}>
                      {k.active ? "● active" : "○ revoked"}
                    </span>
                    {k.is_admin && (
                      <span style={{ marginLeft: 6, fontSize: "0.62rem", color: "var(--accent-lt)", border: "1px solid #7c3aed44", borderRadius: 3, padding: "0 4px" }}>admin</span>
                    )}
                    {k.expires_at && (
                      <div style={{ fontSize: "0.66rem", color: "var(--yellow)", marginTop: 2 }}>
                        ⏳ {k.expires_at.slice(0, 10)}
                      </div>
                    )}
                  </td>
                  <td style={{ ...td, color: "var(--text-muted)" }}>{k.last_used ?? "—"}</td>
                  <td style={{ ...td, textAlign: "right", whiteSpace: "nowrap" }}>
                    {k.active && (
                      <>
                        <button onClick={() => handleRotate(k.id)} style={{ ...ghostBtn, marginRight: 6 }}>Rotate</button>
                        <button onClick={() => handleRevoke(k.id)} style={dangerBtn}>Revoke</button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>No API keys yet.</p>
      )}

      {/* Usage checker */}
      <div style={{ ...cardStyle, marginTop: "1.25rem" }}>
        <div style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em", marginBottom: "0.75rem" }}>
          Usage Lookup
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <input
            value={usageKey}
            onChange={e => setUsageKey(e.target.value)}
            placeholder="Paste a key (sp_…) to see its usage"
            style={{ ...inputStyle, fontFamily: "monospace" }}
            onKeyDown={e => { if (e.key === "Enter") handleCheckUsage(); }}
          />
          <button onClick={handleCheckUsage} style={primaryBtn(false)}>Check</button>
        </div>
        <Msg msg={usageMsg} />
        {usage && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "0.75rem", marginTop: "1rem" }}>
            <UsageStat label="This minute" value={`${usage.current_minute}/${usage.rpm_limit}`} />
            <UsageStat label="Remaining" value={usage.remaining} />
            <UsageStat label="Last hour" value={usage.last_hour} />
            <UsageStat label="Total" value={usage.total_requests} />
          </div>
        )}
      </div>
    </section>
  );
}

function UsageStat({ label, value }: { label: string; value: string | number }) {
  return (
    <div style={{ background: "var(--bg-input)", border: "1px solid var(--border)", borderRadius: 6, padding: "0.6rem", textAlign: "center" }}>
      <div style={{ fontSize: "1.1rem", fontWeight: 800, color: "var(--accent-lt)" }}>{value}</div>
      <div style={{ fontSize: "0.68rem", color: "var(--text-muted)", marginTop: 2 }}>{label}</div>
    </div>
  );
}

// ── Webhooks ──────────────────────────────────────────────────────────────

function WebhooksSection({ adminKey }: { adminKey: string }) {
  const [eventTypes, setEventTypes] = useState<WebhookEventType[]>([]);
  const [hooks, setHooks] = useState<WebhookInfo[]>([]);
  const [url, setUrl] = useState("");
  const [events, setEvents] = useState<string[]>([]);
  const [providerFilter, setProviderFilter] = useState("");
  const [severity, setSeverity] = useState("0.0");
  const [secret, setSecret] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const [expanded, setExpanded] = useState<number | null>(null);
  const [deliveries, setDeliveries] = useState<WebhookDelivery[]>([]);

  const loadHooks = useCallback(async () => {
    try {
      const r = await api.listWebhooks(adminKey);
      setHooks(r.webhooks);
    } catch {
      setHooks([]);
    }
  }, [adminKey]);

  useEffect(() => {
    api.webhookEvents().then(r => setEventTypes(r.events)).catch(() => setEventTypes([]));
    loadHooks();
  }, [loadHooks]);

  function toggleEvent(id: string) {
    setEvents(prev => prev.includes(id) ? prev.filter(e => e !== id) : [...prev, id]);
  }

  async function handleRegister() {
    if (!url.trim()) { setMsg("✗ URL is required."); return; }
    if (events.length === 0) { setMsg("✗ Select at least one event."); return; }
    setBusy(true);
    setMsg(null);
    try {
      await api.registerWebhook({
        url: url.trim(),
        events,
        provider_filter: providerFilter.trim() || undefined,
        severity_threshold: Number(severity) || 0,
        secret: secret.trim() || undefined,
      }, adminKey);
      setUrl(""); setEvents([]); setProviderFilter(""); setSeverity("0.0"); setSecret("");
      setMsg("✓ Webhook registered.");
      await loadHooks();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Failed to register webhook"}`);
    } finally {
      setBusy(false);
    }
  }

  async function handleTest(id: number) {
    setMsg(null);
    try {
      await api.testWebhook(id, adminKey);
      setMsg(`✓ Test ping queued for webhook #${id}. Check deliveries.`);
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Test failed"}`);
    }
  }

  async function handleDelete(id: number) {
    setMsg(null);
    try {
      await api.deleteWebhook(id, adminKey);
      setMsg(`✓ Webhook #${id} deleted.`);
      if (expanded === id) setExpanded(null);
      await loadHooks();
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Delete failed"}`);
    }
  }

  async function toggleDeliveries(id: number) {
    if (expanded === id) { setExpanded(null); return; }
    setExpanded(id);
    setDeliveries([]);
    try {
      const r = await api.webhookDeliveries(id, adminKey, 20);
      setDeliveries(r.deliveries);
    } catch {
      setDeliveries([]);
    }
  }

  return (
    <section>
      <div style={sectionLabel}>Webhooks</div>

      <div style={{ ...cardStyle, marginBottom: "1.25rem" }}>
        <div style={{ marginBottom: "0.85rem" }}>
          <label style={labelStyle}>Endpoint URL</label>
          <input
            value={url}
            onChange={e => setUrl(e.target.value)}
            placeholder="https://your-server.com/webhook"
            style={inputStyle}
          />
        </div>

        <div style={{ marginBottom: "0.85rem" }}>
          <label style={labelStyle}>Events</label>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
            {eventTypes.map(ev => (
              <label key={ev.id} style={{ display: "flex", alignItems: "center", gap: "0.5rem", cursor: "pointer", fontSize: "0.8rem" }}>
                <input
                  type="checkbox"
                  checked={events.includes(ev.id)}
                  onChange={() => toggleEvent(ev.id)}
                  style={{ accentColor: "var(--accent)" }}
                />
                <code style={{ color: "var(--accent-lt)" }}>{ev.id}</code>
                <span style={{ color: "var(--text-muted)" }}>— {ev.description}</span>
              </label>
            ))}
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem", marginBottom: "0.85rem" }}>
          <div>
            <label style={labelStyle}>Provider Filter (optional)</label>
            <input
              value={providerFilter}
              onChange={e => setProviderFilter(e.target.value)}
              placeholder="e.g. OPENAI — blank = all"
              style={inputStyle}
            />
          </div>
          <div>
            <label style={labelStyle}>Severity Threshold (high_threat)</label>
            <input
              type="number" min={0} max={1} step={0.1}
              value={severity}
              onChange={e => setSeverity(e.target.value)}
              style={inputStyle}
            />
          </div>
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label style={labelStyle}>Signing Secret (optional — HMAC-SHA256)</label>
          <input
            value={secret}
            onChange={e => setSecret(e.target.value)}
            placeholder="Used to sign the X-SHADOWPROMPT-Signature header"
            style={inputStyle}
          />
        </div>

        <button onClick={handleRegister} disabled={busy} style={primaryBtn(busy)}>
          {busy ? "Registering…" : "Register Webhook"}
        </button>

        <Msg msg={msg} />
      </div>

      {/* Webhooks table */}
      {hooks.length > 0 ? (
        <div style={{ ...cardStyle, padding: 0, overflow: "hidden" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ background: "var(--bg-input)" }}>
                <th style={th}>URL</th>
                <th style={th}>Events</th>
                <th style={th}>Filter</th>
                <th style={th}>Signed</th>
                <th style={th}>Status</th>
                <th style={th}></th>
              </tr>
            </thead>
            <tbody>
              {hooks.map(w => (
                <tr key={w.id}>
                  <td style={{ ...td, fontFamily: "monospace", maxWidth: 220, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{w.url}</td>
                  <td style={td}>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 3 }}>
                      {w.events.map(e => (
                        <span key={e} style={{ fontSize: "0.66rem", padding: "1px 5px", borderRadius: 3, background: "var(--bg-input)", border: "1px solid var(--border)", color: "var(--text-muted)" }}>{e}</span>
                      ))}
                    </div>
                  </td>
                  <td style={{ ...td, color: "var(--text-muted)" }}>{w.provider_filter ?? "all"}</td>
                  <td style={td}>{w.has_secret ? "🔒" : "—"}</td>
                  <td style={td}>
                    <span style={{ color: w.active ? "var(--green)" : "var(--text-muted)", fontWeight: 600 }}>
                      {w.active ? "● active" : "○ off"}
                    </span>
                  </td>
                  <td style={{ ...td, textAlign: "right", whiteSpace: "nowrap" }}>
                    <button onClick={() => toggleDeliveries(w.id)} style={{ ...ghostBtn, marginRight: 4 }}>
                      {expanded === w.id ? "Hide" : "Log"}
                    </button>
                    {w.active && <button onClick={() => handleTest(w.id)} style={{ ...ghostBtn, marginRight: 4 }}>Test</button>}
                    {w.active && <button onClick={() => handleDelete(w.id)} style={dangerBtn}>Delete</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {expanded !== null && (
            <div style={{ borderTop: "1px solid var(--border)", padding: "0.9rem 1rem", background: "var(--bg)" }}>
              <div style={{ fontSize: "0.7rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em", marginBottom: "0.6rem" }}>
                Recent Deliveries — webhook #{expanded}
              </div>
              {deliveries.length > 0 ? (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
                  {deliveries.map(d => (
                    <div key={d.id} style={{ display: "flex", gap: "0.6rem", alignItems: "center", fontSize: "0.72rem" }}>
                      <span style={{ color: d.success ? "var(--green)" : "var(--red)", fontWeight: 700, minWidth: 54 }}>
                        {d.success ? "✓ ok" : "✗ fail"}
                      </span>
                      <code style={{ color: "var(--accent-lt)", minWidth: 110 }}>{d.event}</code>
                      <span style={{ color: "var(--text-muted)", minWidth: 70 }}>
                        {d.status_code ?? "—"} · try {d.attempt}
                      </span>
                      <span style={{ color: "var(--text-muted)" }}>{d.delivered_at}</span>
                      {d.error && <span style={{ color: "var(--red)", opacity: 0.8, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{d.error}</span>}
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ color: "var(--text-muted)", fontSize: "0.76rem", margin: 0 }}>No deliveries yet.</p>
              )}
            </div>
          )}
        </div>
      ) : (
        <p style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>No webhooks registered.</p>
      )}
    </section>
  );
}
