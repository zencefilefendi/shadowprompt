import { test, expect, type Page } from "@playwright/test";

/**
 * Smoke E2E. Catches the bug class that `next build` + `pytest` missed and that
 * was only found by running the app by hand:
 *   1. SSR 500 on a route (e.g. the ProviderCard "use client" bug)  → status < 400
 *   2. React hydration mismatch (e.g. toLocaleString locale)        → no console error
 *   3. A backend endpoint 500 surfaced as "API offline" (/monitor)  → text absent
 */

// Console / page errors that indicate a real problem (ignore benign asset noise).
function collectErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() !== "error") return;
    const t = msg.text();
    if (/favicon|ERR_|Failed to load resource|net::/i.test(t)) return;
    errors.push(t);
  });
  page.on("pageerror", (err) => errors.push(String(err)));
  return errors;
}

const PAGES = [
  "/", "/search", "/ask", "/providers", "/archaeology", "/matrix", "/report", "/analysis", "/community",
  "/diff", "/scan", "/monitor", "/export", "/submit",
  "/developers", "/pricing", "/account", "/legal", "/terms", "/privacy",
];

for (const path of PAGES) {
  test(`page ${path} loads without SSR/hydration errors`, async ({ page }) => {
    const errors = collectErrors(page);
    const resp = await page.goto(path, { waitUntil: "domcontentloaded" });
    // (1) no SSR 500
    expect(resp?.status(), `${path} returned a server error`).toBeLessThan(400);
    await page.waitForTimeout(800); // let client hydrate
    // (2) no hydration / React runtime errors
    const serious = errors.filter((e) =>
      /hydrat|did not match|Minified React error|Event handlers cannot be passed/i.test(e),
    );
    expect(serious, `${path} console errors:\n${serious.join("\n")}`).toHaveLength(0);
  });
}

test("home renders hero + provider grid (SSR 500 regression)", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.locator('a[href^="/providers/"]').first()).toBeVisible();
});

test("monitor does not show 'API offline' (/monitor 500 regression)", async ({ page }) => {
  await page.goto("/monitor", { waitUntil: "networkidle" });
  await expect(page.getByText(/API offline|bağlanılamadı/i)).toHaveCount(0);
});

test("prompt page shows the LLM intelligence section", async ({ page }) => {
  await page.goto("/");
  await page.locator('a[href^="/prompt/"]').first().click();
  await expect(page.getByText(/Bu prompt ne yapıyor/i)).toBeVisible();
});

test("developers page can render a free API key form", async ({ page }) => {
  await page.goto("/developers");
  await expect(page.getByText(/Ücretsiz API anahtarı/i).first()).toBeVisible();
});
