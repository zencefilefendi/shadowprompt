"use client";

import { useState, type CSSProperties } from "react";
import { api } from "@/lib/api";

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

export default function LegalPage() {
  const [form, setForm] = useState({ file_path: "", requester: "", contact: "", reason: "" });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  function set(k: keyof typeof form, v: string) { setForm((f) => ({ ...f, [k]: v })); }

  async function submit() {
    if (form.reason.trim().length < 10) { setMsg("✗ Lütfen gerekçeyi (en az 10 karakter) yazın."); return; }
    setBusy(true); setMsg(null);
    try {
      const r = await api.submitTakedown({
        file_path: form.file_path.trim(), requester: form.requester.trim(),
        contact: form.contact.trim(), reason: form.reason.trim(),
      });
      setMsg(`✓ Talebiniz alındı (#${r.id}). Verdiğiniz iletişim adresinden dönüş yapılacak.`);
      setForm({ file_path: "", requester: "", contact: "", reason: "" });
    } catch (e: unknown) {
      setMsg(`✗ ${e instanceof Error ? e.message : "Gönderilemedi"}`);
    } finally { setBusy(false); }
  }

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: "2rem 1.5rem" }}>
      <h1 style={{ fontSize: "1.6rem", fontWeight: 800, marginBottom: "0.4rem" }}>
        ⚖️ Hukuki Bildirim & İçerik Politikası
      </h1>
      <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", lineHeight: 1.65, marginBottom: "1.5rem" }}>
        SHADOWPROMPT bir <strong style={{ color: "var(--text)" }}>araştırma ve şeffaflık arşividir</strong>.
        Kamuya açıklanmış veya sızdırılmış AI sistem promptlarını; akademik çalışma, güvenlik araştırması
        ve kamu bilgilenmesi için toplar, indeksler ve analiz eder. Yazılım MIT lisanslıdır; arşivlenen
        prompt içeriği ilgili sağlayıcılara aittir ve yorum/eleştiri/araştırma amacıyla saklanır.
      </p>

      <div style={{ ...card, marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "0.95rem", fontWeight: 700, marginBottom: "0.6rem" }}>Adil Kullanım</h2>
        <ul style={{ color: "var(--text-muted)", fontSize: "0.85rem", lineHeight: 1.7, paddingLeft: "1.1rem", margin: 0 }}>
          <li>AI güvenlik/politika kararlarına dair yorum ve eleştiri</li>
          <li>Sağlayıcılar arası karşılaştırmalı araştırma (Prompt Arkeolojisi)</li>
          <li>Güvenlik analizi (prompt-injection tespiti)</li>
          <li>Dil modellerinin nasıl yapılandırıldığına dair eğitim</li>
        </ul>
        <p style={{ color: "var(--text-muted)", fontSize: "0.8rem", marginTop: "0.75rem", marginBottom: 0 }}>
          Hiçbir içerik satılmaz; platform arşivlenen hiçbir prompt üzerinde mülkiyet iddia etmez.
          Detaylı politika için repodaki <code style={{ color: "var(--accent-lt)" }}>LEGAL.md</code>.
        </p>
      </div>

      {/* Takedown form */}
      <div style={card}>
        <h2 style={{ fontSize: "0.95rem", fontWeight: 700, marginBottom: "0.4rem" }}>İçerik Kaldırma Talebi</h2>
        <p style={{ color: "var(--text-muted)", fontSize: "0.82rem", marginBottom: "1rem" }}>
          Hak sahibiyseniz, belirli bir içeriğin kaldırılmasını talep edebilirsiniz. Her talep
          kaydedilir ve iyi niyetle incelenir.
        </p>
        <div style={{ display: "grid", gap: "0.85rem" }}>
          <div>
            <label style={label}>Dosya yolu</label>
            <input style={input} value={form.file_path} placeholder="ör. OPENAI/ChatGPT5.txt"
                   onChange={(e) => set("file_path", e.target.value)} />
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.85rem" }}>
            <div>
              <label style={label}>Talep eden (kişi/kurum)</label>
              <input style={input} value={form.requester}
                     onChange={(e) => set("requester", e.target.value)} />
            </div>
            <div>
              <label style={label}>İletişim (e-posta)</label>
              <input style={input} value={form.contact}
                     onChange={(e) => set("contact", e.target.value)} />
            </div>
          </div>
          <div>
            <label style={label}>Gerekçe (mülkiyet / hukuki dayanak)</label>
            <textarea style={{ ...input, minHeight: 90, resize: "vertical" }} value={form.reason}
                      onChange={(e) => set("reason", e.target.value)} />
          </div>
          <button
            onClick={submit}
            disabled={busy || !form.file_path.trim() || !form.contact.trim()}
            style={{
              background: busy ? "var(--border)" : "var(--accent)", color: "#fff", border: "none",
              borderRadius: 6, padding: "0.6rem 1.1rem", fontSize: "0.85rem", fontWeight: 700,
              cursor: busy ? "not-allowed" : "pointer", justifySelf: "start",
            }}
          >
            {busy ? "Gönderiliyor…" : "Talebi gönder"}
          </button>
          {msg && (
            <p style={{ fontSize: "0.82rem", color: msg.startsWith("✓") ? "var(--green)" : "var(--red)", margin: 0 }}>
              {msg}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
