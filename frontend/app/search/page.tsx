import { Suspense } from "react";
import SearchClient from "./SearchClient";

export const metadata = { title: "Search — SHADOWPROMPT" };

export default function SearchPage() {
  return (
    <Suspense fallback={<div style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>Loading…</div>}>
      <SearchClient />
    </Suspense>
  );
}
