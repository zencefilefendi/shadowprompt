import { defineConfig } from "vitest/config";

// Unit tests for pure client logic (lib/api.ts URL/query/header building).
// Node environment — these tests mock global fetch, no DOM needed. The Next.js
// build and Playwright E2E cover rendering separately.
export default defineConfig({
  test: {
    environment: "node",
    globals: true,
    include: ["test/**/*.test.ts"],
  },
});
