import type { Metadata } from "next";
import { Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";
import Nav from "@/components/Nav";

const mono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "https://shadowprompt.example.com";
const DESCRIPTION =
  "Search, diff, and analyze the hidden system prompts of OpenAI, Anthropic, Google, xAI and 25+ AI providers. Semantic search, version diffs, injection scanning, and cross-provider prompt archaeology.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "SHADOWPROMPT — AI System Prompt Transparency",
    template: "%s · SHADOWPROMPT",
  },
  description: DESCRIPTION,
  keywords: [
    "AI system prompt", "system prompt leak", "LLM transparency", "prompt engineering",
    "ChatGPT system prompt", "Claude system prompt", "prompt injection", "AI safety",
  ],
  authors: [{ name: "zencefilefendi" }],
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    siteName: "SHADOWPROMPT",
    title: "SHADOWPROMPT — AI System Prompt Transparency",
    description: DESCRIPTION,
    url: SITE_URL,
  },
  twitter: {
    card: "summary_large_image",
    title: "SHADOWPROMPT — AI System Prompt Transparency",
    description: DESCRIPTION,
  },
  robots: { index: true, follow: true },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${mono.variable} h-full`}>
      <body className="min-h-full flex flex-col">
        <Nav />
        <main className="flex-1">{children}</main>
        <footer className="text-center py-4 text-xs" style={{ color: "var(--text-muted)", borderTop: "1px solid var(--border)", lineHeight: 1.8 }}>
          <div>
            SHADOWPROMPT — AI transparency, one prompt at a time. &nbsp;|&nbsp;{" "}
            <span style={{ color: "var(--accent-lt)" }}>zencefilefendi 🫚</span>
          </div>
          <div style={{ marginTop: 2 }}>
            Araştırma & şeffaflık arşivi. İçerik ilgili sağlayıcılara aittir.
          </div>
          <div style={{ marginTop: 4, display: "flex", gap: "0.75rem", justifyContent: "center", flexWrap: "wrap" }}>
            <Link href="/pricing" style={{ color: "var(--accent-lt)" }}>Fiyatlandırma</Link>
            <Link href="/terms" style={{ color: "var(--accent-lt)" }}>Şartlar</Link>
            <Link href="/privacy" style={{ color: "var(--accent-lt)" }}>Gizlilik</Link>
            <Link href="/legal" style={{ color: "var(--accent-lt)" }}>Hukuki & Kaldırma</Link>
          </div>
        </footer>
      </body>
    </html>
  );
}
