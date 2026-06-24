/**
 * SHADOWPROMPT TypeScript SDK — a thin, typed fetch client over the REST API.
 *
 *   import { Client } from "@shadowprompt/client";
 *   const sp = new Client({ baseUrl: "https://api.shadowprompt.example.com", apiKey: "sp_..." });
 *   const hits = await sp.search("jailbreak protection");
 *   const answer = await sp.ask("which models refuse medical advice?");
 *
 * Works in the browser and in Node 18+ (global fetch).
 */

export interface ClientOptions {
  baseUrl?: string;
  apiKey?: string;
  fetchImpl?: typeof fetch;
}

export interface SearchHit {
  provider: string;
  model: string;
  file: string;
  score: number | null;
  highlight: string;
}

export class ShadowPromptError extends Error {}

export class Client {
  private baseUrl: string;
  private apiKey?: string;
  private fetchImpl: typeof fetch;

  constructor(opts: ClientOptions = {}) {
    this.baseUrl = (opts.baseUrl ?? "http://localhost:8000").replace(/\/$/, "");
    this.apiKey = opts.apiKey;
    this.fetchImpl = opts.fetchImpl ?? fetch;
  }

  private async call<T>(method: string, path: string, params?: Record<string, unknown>, body?: unknown): Promise<T> {
    let url = this.baseUrl + path;
    if (params) {
      const qs = new URLSearchParams();
      for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null) qs.set(k, String(v));
      const s = qs.toString();
      if (s) url += "?" + s;
    }
    const headers: Record<string, string> = { Accept: "application/json" };
    if (this.apiKey) headers["X-SHADOWPROMPT-KEY"] = this.apiKey;
    const init: RequestInit = { method, headers };
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }
    const res = await this.fetchImpl(url, init);
    if (!res.ok) throw new ShadowPromptError(`${method} ${path} → ${res.status}`);
    return (await res.json()) as T;
  }

  health() { return this.call<{ status: string; version: string }>("GET", "/health"); }
  search(q: string, topK = 5, provider?: string, fuzzy = false) {
    return this.call<SearchHit[]>("GET", "/search/", { q, top_k: topK, provider, fuzzy });
  }
  listPrompts(provider?: string) { return this.call<unknown[]>("GET", "/prompts/", { provider }); }
  prompt(provider: string, filename: string) { return this.call<unknown>("GET", `/prompts/${provider}/${filename}`); }
  similar(provider: string, filename: string, topK = 5) {
    return this.call<unknown>("GET", `/prompts/${provider}/${filename}/similar`, { top_k: topK });
  }
  scan(text: string) { return this.call<{ threat_level: string; score: number }>("POST", "/scan/", undefined, { text }); }
  diff(oldContent: string, newContent: string) {
    return this.call<unknown>("POST", "/diff/", undefined, { old_content: oldContent, new_content: newContent });
  }
  behavioralDiff(oldContent: string, newContent: string, provider = "", model = "") {
    return this.call<unknown>("POST", "/intelligence/diff", undefined,
      { old_content: oldContent, new_content: newContent, provider, model });
  }
  archaeology(minProviders = 2, limit = 30) { return this.call<unknown>("GET", "/analysis/archaeology", { min_providers: minProviders, limit }); }
  policyMatrix() { return this.call<unknown>("GET", "/analysis/policy-matrix"); }
  ask(q: string, topK = 5) { return this.call<{ answer: string; sources: unknown[] }>("GET", "/intelligence/ask", { q, top_k: topK }); }
  intelligence(provider: string, filename: string) { return this.call<unknown>("GET", `/intelligence/${provider}/${filename}`); }
  export(fmt = "json", provider?: string) { return this.call<unknown>("GET", "/export/", { fmt, provider }); }
}
