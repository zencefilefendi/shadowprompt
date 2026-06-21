import type { Metadata } from "next";
import { Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";
import Nav from "@/components/Nav";

const mono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "SHADOWPROMPT — AI System Prompt Transparency",
  description:
    "Extracted system prompts from OpenAI, Anthropic, Google, xAI and 20+ AI providers. Search, diff, and analyze the hidden instructions shaping AI behavior.",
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
            Araştırma & şeffaflık arşivi. İçerik ilgili sağlayıcılara aittir. &nbsp;
            <Link href="/legal" style={{ color: "var(--accent-lt)" }}>Hukuki & Kaldırma talebi</Link>
          </div>
        </footer>
      </body>
    </html>
  );
}
