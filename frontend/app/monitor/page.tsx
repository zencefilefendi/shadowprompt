import { api, type MonitorStatus, type MonitorChange } from "@/lib/api";
import Link from "next/link";

async function getData() {
  try {
    const [status, historyRes] = await Promise.all([
      api.monitorStatus(),
      api.monitorHistory(30),
    ]);
    return { status, changes: historyRes.changes, error: null };
  } catch {
    return { status: null as MonitorStatus | null, changes: [] as MonitorChange[], error: "API offline" };
  }
}

function SeverityBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color = pct >= 70 ? "var(--red)" : pct >= 40 ? "var(--orange)" : pct >= 20 ? "var(--yellow)" : "var(--green)";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
      <div style={{ background: "var(--border)", borderRadius: 3, height: 6, width: 60, overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", background: color }} />
      </div>
      <span style={{ fontSize: "0.72rem", color, fontWeight: 700 }}>{pct}%</span>
    </div>
  );
}

export default async function MonitorPage() {
  const { status, changes, error } = await getData();

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <div style={{ marginBottom: "2rem" }}>
        <h1 style={{ fontSize: "1.4rem", fontWeight: 800, marginBottom: "0.3rem" }}>
          📡 Monitor Dashboard
        </h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>
          Otomatik prompt tarayıcısı — her hafta AI sağlayıcılarını izler, değişiklikleri yakalar.
        </p>
      </div>

      {error && (
        <div style={{ background: "#7f1d1d22", border: "1px solid var(--red)", borderRadius: 8, padding: "1rem", marginBottom: "2rem", color: "var(--red)", fontSize: "0.85rem" }}>
          ⚠️ {error} — backend başlatılmamış olabilir.
        </div>
      )}

      {/* Scraper status */}
      {status && status.scraper_status.length > 0 && (
        <section style={{ marginBottom: "2.5rem" }}>
          <h2 style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.75rem" }}>
            Provider Durumu
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: "0.65rem" }}>
            {status.scraper_status.map((s) => (
              <div key={s.provider} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "0.85rem 1rem" }}>
                <div style={{ fontWeight: 700, fontSize: "0.88rem", color: "var(--accent-lt)", marginBottom: "0.4rem" }}>{s.provider}</div>
                <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
                  <div>{s.total_changes} değişiklik tespit edildi</div>
                  <div>Son: {s.last_change?.slice(0, 10) ?? "—"}</div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Recent runs */}
      {status && status.recent_runs.length > 0 && (
        <section style={{ marginBottom: "2.5rem" }}>
          <h2 style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.75rem" }}>
            Son Çalışmalar
          </h2>
          <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, overflow: "hidden" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.8rem" }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--border)" }}>
                  {["#", "Başlangıç", "Kontrol", "Değişiklik", "Hata"].map((h) => (
                    <th key={h} style={{ textAlign: "left", padding: "0.6rem 1rem", color: "var(--text-muted)", fontWeight: 600, fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "0.06em" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {status.recent_runs.map((run, i) => (
                  <tr key={run.id} style={{ borderBottom: i < status.recent_runs.length - 1 ? "1px solid var(--border)" : "none" }}>
                    <td style={{ padding: "0.55rem 1rem", color: "var(--text-muted)" }}>#{run.id}</td>
                    <td style={{ padding: "0.55rem 1rem" }}>{run.started_at.slice(0, 16).replace("T", " ")}</td>
                    <td style={{ padding: "0.55rem 1rem" }}>{run.prompts_checked}</td>
                    <td style={{ padding: "0.55rem 1rem", color: run.change_count > 0 ? "var(--orange)" : "var(--green)", fontWeight: run.change_count > 0 ? 700 : 400 }}>{run.change_count}</td>
                    <td style={{ padding: "0.55rem 1rem", color: run.error_count > 0 ? "var(--red)" : "var(--text-muted)" }}>{run.error_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Change history */}
      <section>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <h2 style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", margin: 0 }}>
            Son 30 Gün — Tespit Edilen Değişiklikler
          </h2>
          <a
            href="http://localhost:8000/feed.xml"
            target="_blank"
            rel="noopener noreferrer"
            style={{ fontSize: "0.75rem", color: "var(--orange)", background: "#f9731611", border: "1px solid #f9731633", borderRadius: 6, padding: "0.25rem 0.65rem" }}
          >
            RSS Feed ↗
          </a>
        </div>

        {changes.length === 0 ? (
          <div style={{ color: "var(--text-muted)", textAlign: "center", padding: "3rem", background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8 }}>
            {error ? "API'ye bağlanılamadı." : "Henüz değişiklik tespit edilmedi — monitör henüz çalıştırılmamış olabilir."}
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {changes.map((ch, i) => (
              <div key={i} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "0.85rem 1.1rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "1rem" }}>
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem" }}>
                      {ch.is_new ? (
                        <span style={{ fontSize: "0.7rem", background: "#7c3aed22", border: "1px solid #7c3aed44", color: "var(--accent-lt)", borderRadius: 4, padding: "1px 6px", fontWeight: 700 }}>NEW</span>
                      ) : (
                        <span style={{ fontSize: "0.7rem", background: "#f9731611", border: "1px solid #f9731633", color: "var(--orange)", borderRadius: 4, padding: "1px 6px", fontWeight: 700 }}>CHANGED</span>
                      )}
                      <span style={{ fontWeight: 700, fontSize: "0.9rem" }}>{ch.model}</span>
                      <span style={{ fontSize: "0.75rem", color: "var(--accent-lt)", background: "#7c3aed22", border: "1px solid #7c3aed44", borderRadius: 4, padding: "1px 6px" }}>{ch.provider}</span>
                    </div>
                    <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", fontFamily: "monospace" }}>{ch.file_path}</div>
                  </div>
                  <div style={{ textAlign: "right", flexShrink: 0 }}>
                    {!ch.is_new && <SeverityBar value={ch.severity} />}
                    <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginTop: "0.3rem" }}>
                      <span style={{ color: "var(--green)" }}>+{ch.added_lines}</span>
                      {" / "}
                      <span style={{ color: "var(--red)" }}>-{ch.removed_lines}</span>
                    </div>
                  </div>
                </div>
                <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", marginTop: "0.4rem" }}>
                  {ch.detected_at.slice(0, 16).replace("T", " ")} UTC
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
