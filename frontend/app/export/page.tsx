import { Suspense } from "react";
import ExportClient from "./ExportClient";

export const metadata = { title: "Export — SHADOWPROMPT" };

export default function ExportPage() {
  return (
    <Suspense fallback={<div style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>Loading…</div>}>
      <ExportClient />
    </Suspense>
  );
}
