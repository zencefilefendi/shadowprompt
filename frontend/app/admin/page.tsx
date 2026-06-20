import { Suspense } from "react";
import AdminClient from "./AdminClient";

export const metadata = { title: "Admin — SHADOWPROMPT" };

export default function AdminPage() {
  return (
    <Suspense fallback={<div style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>Loading…</div>}>
      <AdminClient />
    </Suspense>
  );
}
