import { api, type PromptMeta } from "@/lib/api";
import ProviderCard from "@/components/ProviderCard";
import PromptPreview from "@/components/PromptPreview";
import QuickSearchForm from "@/components/QuickSearchForm";
import Link from "next/link";
import type { CSSProperties } from "react";

const ctaPrimary: CSSProperties = {
  background: "var(--accent)", color: "#fff", border: "none", borderRadius: 8,
  padding: "0.6rem 1.1rem", fontSize: "0.9rem", fontWeight: 700, textDecoration: "none",
};

const ctaGhost: CSSProperties = {
  background: "var(--bg-input)", color: "var(--text)", border: "1px solid var(--border)",
  borderRadius: 8, padding: "0.6rem 1.1rem", fontSize: "0.9rem", fontWeight: 600, textDecoration: "none",
};

async function getData() {
  try {
    const [prompts, health, communityData] = await Promise.all([
      api.listPrompts(),
      api.health(),
      api.communityStats().catch(() => null),
    ]);
    return { prompts, health, communityData, error: null };
  } catch {
    return {
      prompts: [] as PromptMeta[],
      health: null,
      communityData: null,
      error: "API offline — start the backend with: uvicorn src.api.main:app --reload",
    };
  }
}

export default async function DashboardPage() {
  const { prompts, health, communityData, error } = await getData();

  // Group by provider
  const byProvider = prompts.reduce<Record<string, PromptMeta[]>>((acc, p) => {
    (acc[p.provider] ??= []).push(p);
    return acc;
  }, {});

  const totalWords = prompts.reduce((s, p) => s + p.word_count, 0);
  const recent = [...prompts].sort((a, b) => b.extracted_date.localeCompare(a.extracted_date)).slice(0, 5);

  // New in last 7 days
  const sevenDaysAgo = new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10);
  const recentCount = prompts.filter((p) => p.extracted_date >= sevenDaysAgo).length;

  // Most verified
  const mostVerified = communityData?.most_verified ?? [];
  const promptMap = new Map(prompts.map((p) => [p.file_path, p]));
  const verifiedPrompts = mostVerified
    .map((v) => ({ meta: promptMap.get(v.file_path), confirms: v.confirms }))
    .filter((v): v is { meta: PromptMeta; confirms: number } => v.meta !== undefined)
    .slice(0, 5);

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", padding: "2rem 1.5rem" }}>

      {error && (
        <div style={{ background: "#7f1d1d22", border: "1px solid var(--red)", borderRadius: 8, padding: "1rem", marginBottom: "2rem", color: "var(--red)", fontSize: "0.85rem" }}>
          ⚠️ {error}
        </div>
      )}

      {/* Hero */}
      <div style={{
        marginBottom: "2.5rem",
        padding: "2.5rem 2rem",
        borderRadius: 14,
        background: "radial-gradient(120% 140% at 0% 0%, #7c3aed22 0%, transparent 55%), var(--bg-card)",
        border: "1px solid var(--border)",
      }}>
        <div style={{
          display: "inline-block", fontSize: "0.7rem", fontWeight: 700, letterSpacing: "0.08em",
          textTransform: "uppercase", color: "var(--accent-lt)", background: "#7c3aed1a",
          border: "1px solid #7c3aed33", borderRadius: 999, padding: "0.25rem 0.7rem", marginBottom: "1rem",
        }}>
          AI Transparency · Açık Kaynak
        </div>
        <h1 style={{ fontSize: "2.3rem", fontWeight: 900, marginBottom: "0.75rem", letterSpacing: "-0.03em", lineHeight: 1.1 }}>
          AI&apos;ın <span style={{ color: "var(--accent-lt)" }}>gizli talimatlarını</span> görün.
        </h1>
        <p style={{ color: "var(--text-muted)", maxWidth: 640, lineHeight: 1.65, margin: "0 0 1.5rem", fontSize: "1.02rem" }}>
          Her büyük AI modeli, davranışını belirleyen gizli bir sistem promptuyla çalışır —
          neyi söyleyemeyeceğini, hangi kısıtlamalar altında olduğunu. SHADOWPROMPT bunları
          {" "}<strong style={{ color: "var(--text)" }}>25 sağlayıcıdan</strong> toplar; arama, diff,
          güvenlik taraması ve API ile birlikte. <em>Girdisini bilmeden çıktısına güvenemezsin.</em>
        </p>
        <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
          <Link href="/search" style={ctaPrimary}>🔍 Aramaya başla</Link>
          <Link href="/developers" style={ctaGhost}>⚡ Ücretsiz API anahtarı</Link>
          <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer" style={ctaGhost}>📖 API dokümanları</a>
        </div>
        <div style={{ marginTop: "1.75rem", maxWidth: 560 }}>
          <QuickSearchForm />
        </div>
      </div>

      {/* Value props */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem", marginBottom: "2.5rem" }}>
        {[
          { icon: "🔍", title: "Semantik arama", desc: "Kavramsal sorgular — \"jailbreak koruması\" yaz, ilgili promptları bul." },
          { icon: "🧬", title: "Sürüm diff", desc: "İki prompt sürümünü karşılaştır, severity skoruyla neyin değiştiğini gör." },
          { icon: "🛡️", title: "Güvenlik tarama", desc: "Prompt-injection ve role-override tespiti — CLI ve API olarak." },
          { icon: "📡", title: "İzleme + webhook", desc: "Değişiklikleri yakala, HMAC imzalı webhook'larla haber al." },
        ].map(({ icon, title, desc }) => (
          <div key={title} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 10, padding: "1.1rem 1.25rem" }}>
            <div style={{ fontSize: "1.3rem", marginBottom: "0.4rem" }}>{icon}</div>
            <div style={{ fontWeight: 700, fontSize: "0.92rem", marginBottom: "0.3rem" }}>{title}</div>
            <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", lineHeight: 1.5 }}>{desc}</div>
          </div>
        ))}
      </div>

      {/* Stats */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "1rem", marginBottom: "2.5rem" }}>
        {[
          { label: "Providers", value: Object.keys(byProvider).length },
          { label: "Prompts", value: prompts.length },
          { label: "Total Words", value: totalWords.toLocaleString() },
          { label: "Chunks Indexed", value: health?.indexed_chunks?.toLocaleString() ?? "—" },
          { label: "New (7 days)", value: recentCount > 0 ? `+${recentCount}` : "0" },
          { label: "Comments", value: communityData?.comments.total_comments ?? "—" },
        ].map(({ label, value }) => (
          <div key={label} style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8, padding: "1rem 1.25rem" }}>
            <div style={{ fontSize: "1.5rem", fontWeight: 800, color: "var(--accent-lt)" }}>{value}</div>
            <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: 2 }}>{label}</div>
          </div>
        ))}
      </div>

      {/* Provider Grid */}
      <section style={{ marginBottom: "2.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
          <h2 style={{ fontSize: "1rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", margin: 0 }}>
            Providers
          </h2>
          <Link href="/providers" style={{ fontSize: "0.8rem", color: "var(--accent-lt)" }}>All providers →</Link>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: "0.75rem" }}>
          {Object.entries(byProvider)
            .sort((a, b) => b[1].length - a[1].length)
            .slice(0, 8)
            .map(([provider, ps]) => (
              <ProviderCard key={provider} provider={provider} prompts={ps} />
            ))}
        </div>
      </section>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "2rem" }}>
        {/* Recent prompts */}
        <section>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
            <h2 style={{ fontSize: "1rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", margin: 0 }}>
              Recent Prompts
            </h2>
            <Link href="/search" style={{ fontSize: "0.8rem", color: "var(--accent-lt)" }}>Search all →</Link>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {recent.map((p) => <PromptPreview key={p.file_path} meta={p} />)}
          </div>
        </section>

        {/* Most Verified */}
        {verifiedPrompts.length > 0 && (
          <section>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
              <h2 style={{ fontSize: "1rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", margin: 0 }}>
                ✓ Most Verified
              </h2>
              <Link href="/community" style={{ fontSize: "0.8rem", color: "var(--accent-lt)" }}>Community →</Link>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              {verifiedPrompts.map(({ meta, confirms }) => (
                <div key={meta.file_path} style={{ position: "relative" }}>
                  <PromptPreview meta={meta} />
                  <span style={{
                    position: "absolute", top: "0.5rem", right: "0.5rem",
                    fontSize: "0.65rem", padding: "1px 5px", borderRadius: 3,
                    background: "#22c55e22", color: "#22c55e", border: "1px solid #22c55e44",
                    fontWeight: 700,
                  }}>
                    ✓{confirms}
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Fallback: if no verified prompts, show more recent */}
        {verifiedPrompts.length === 0 && (
          <section>
            <h2 style={{ fontSize: "1rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "1rem" }}>
              🏆 Community
            </h2>
            <div style={{
              background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8,
              padding: "1.5rem", textAlign: "center",
            }}>
              <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", margin: "0 0 0.75rem" }}>
                No verified prompts yet. Be the first to verify one!
              </p>
              <Link href="/community" style={{
                fontSize: "0.82rem", background: "#7c3aed22", border: "1px solid #7c3aed44",
                borderRadius: 6, padding: "0.4rem 0.875rem", color: "var(--accent-lt)",
                textDecoration: "none",
              }}>
                Go to Community →
              </Link>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
