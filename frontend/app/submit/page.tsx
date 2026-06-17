import { Suspense } from "react";
import SubmitClient from "./SubmitClient";

export const metadata = { title: "Submit a Prompt — SHADOWPROMPT" };

export default function SubmitPage() {
  return (
    <Suspense fallback={<div style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>Loading…</div>}>
      <SubmitClient />
    </Suspense>
  );
}
