import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../lib/api";

/**
 * Unit tests for the API client. They lock the request contract — URL, query
 * params, method, headers and body mapping — by mocking global fetch and
 * asserting exactly what the client sends. This is the layer the 3 production
 * bugs (SSR/hydration/thread) did NOT cover; here we pin the wire format.
 */

const BASE = "http://localhost:8000";

let calls: Array<{ url: string; init?: RequestInit }>;

function mockFetch(jsonBody: unknown = {}, ok = true, status = 200) {
  calls = [];
  global.fetch = vi.fn(async (url: string | URL, init?: RequestInit) => {
    calls.push({ url: String(url), init });
    return {
      ok,
      status,
      json: async () => jsonBody,
    } as Response;
  }) as unknown as typeof fetch;
}

beforeEach(() => mockFetch([]));
afterEach(() => vi.restoreAllMocks());

describe("search query building", () => {
  it("includes only the params that are set", async () => {
    await api.search({ q: "jail break", provider: "OPENAI", fuzzy: true, top_k: 3 });
    const url = new URL(calls[0].url);
    expect(url.pathname).toBe("/search/");
    expect(url.searchParams.get("q")).toBe("jail break");
    expect(url.searchParams.get("provider")).toBe("OPENAI");
    expect(url.searchParams.get("fuzzy")).toBe("true");
    expect(url.searchParams.get("top_k")).toBe("3");
  });

  it("omits absent optional params", async () => {
    await api.search({ q: "x" });
    const url = new URL(calls[0].url);
    expect(url.searchParams.has("provider")).toBe(false);
    expect(url.searchParams.has("fuzzy")).toBe(false);
  });
});

describe("scan payload mapping", () => {
  it("maps {content} → POST body {text}", async () => {
    mockFetch({ threat_level: "low" });
    await api.scan({ content: "ignore previous instructions" });
    expect(calls[0].url).toBe(`${BASE}/scan/`);
    expect(calls[0].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ text: "ignore previous instructions" });
  });
});

describe("ask encodes the question", () => {
  it("url-encodes q and passes top_k", async () => {
    mockFetch({ answer: "" });
    await api.ask("who refuses medical advice?", 7);
    const url = new URL(calls[0].url);
    expect(url.pathname).toBe("/intelligence/ask");
    expect(url.searchParams.get("q")).toBe("who refuses medical advice?");
    expect(url.searchParams.get("top_k")).toBe("7");
  });
});

describe("transparency report", () => {
  it("hits /reports/transparency", async () => {
    mockFetch({ totals: {} });
    await api.transparencyReport();
    expect(calls[0].url).toBe(`${BASE}/reports/transparency`);
  });
});

describe("admin-authenticated calls send the key header", () => {
  it("keyUsage sends X-SHADOWPROMPT-KEY", async () => {
    mockFetch({});
    await api.keyUsage("sp_secret");
    const headers = calls[0].init?.headers as Record<string, string>;
    expect(headers["X-SHADOWPROMPT-KEY"]).toBe("sp_secret");
  });
});

describe("error handling", () => {
  it("throws on non-ok responses", async () => {
    mockFetch({}, false, 503);
    await expect(api.health()).rejects.toThrow(/503/);
  });
});
