/**
 * SHADOWPROMPT API client
 * Talks to the FastAPI backend (default: http://localhost:8000)
 */

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface PromptMeta {
  provider: string;
  model: string;
  file_path: string;
  extracted_date: string;
  word_count: number;
  hash: string;
}

export interface PromptDetail {
  content: string;
  meta: PromptMeta;
}

export interface SearchResult {
  provider: string;
  model: string;
  file: string;
  extracted_date: string;
  score: number | null;
  highlight: string;
  chunk_idx?: number;
  match_type: "semantic" | "fuzzy";
}

export interface DiffResult {
  added_lines: number;
  removed_lines: number;
  severity_score: number;
  added_text: string;
  removed_text: string;
  unified_diff: string;
}

export interface ScanResult {
  threat_level: "safe" | "low" | "medium" | "high" | "critical";
  reasons: string[];
  score: number;
  flags?: string[];
  details?: Record<string, unknown>;
}

export interface HealthResult {
  status: string;
  project: string;
  version: string;
  indexed_prompts: number;
  indexed_chunks: number;
}

export interface CategoryScore {
  score: number;
  excerpt: string;
  matched_signals: string[];
}

export interface CategoryResult {
  file_path: string;
  provider: string;
  model: string;
  categories: Record<string, CategoryScore>;
  top_categories: string[];
}

export interface ProviderProfile {
  provider: string;
  prompt_count: number;
  scores: Record<string, number>;
  top_categories: string[];
}

export interface CompareResult {
  provider_a: ProviderProfile;
  provider_b: ProviderProfile;
  delta: Record<string, number>;
  radar_data: Array<Record<string, string | number>>;
  insight: string;
}

export interface TrendPoint {
  date: string;
  score: number;
  version_count: number;
}

export interface TrendResult {
  provider: string;
  category: string;
  months: number;
  direction: string;
  delta_total: number;
  points: TrendPoint[];
}

export interface MonitorRun {
  id: number;
  started_at: string;
  finished_at: string;
  scrapers_run: number;
  prompts_checked: number;
  change_count: number;
  error_count: number;
}

export interface MonitorChange {
  provider: string;
  model: string;
  file_path: string;
  url: string;
  severity: number;
  added_lines: number;
  removed_lines: number;
  detected_at: string;
  is_new: number;
}

export interface MonitorStatus {
  recent_runs: MonitorRun[];
  scraper_status: Array<{
    provider: string;
    last_change: string;
    total_changes: number;
    last_run: string;
  }>;
}

export interface PromptStats {
  total_prompts: number;
  total_providers: number;
  total_words: number;
  recent_7d: number;
  providers: string[];
}

export interface Comment {
  id: number;
  line_number: number | null;
  comment: string;
  author: string;
  type: string;
  created_at: string;
  upvotes: number;
}

export interface CommentsResult {
  file_path: string;
  count: number;
  comments: Comment[];
}

export interface VerificationSummary {
  file_path: string;
  confirms: number;
  conflicts: number;
  total: number;
  badge: string;
  verifiers: string[];
}

export interface HallEntry {
  category: string;
  category_label: string;
  file_path: string;
  provider: string;
  model: string;
  value: number;
  value_label: string;
  excerpt: string;
}

export interface ContributorProfile {
  handle: string;
  approved_submissions: number;
  total_submissions: number;
  verifications: number;
  comments: number;
  commits: number;
  score: number;
}

export interface ContributorsResult {
  count: number;
  stats: {
    total_contributors: number;
    approved_submissions: number;
    verifications: number;
    comments: number;
  };
  contributors: ContributorProfile[];
}

export interface CommunityStats {
  comments: {
    total_comments: number;
    files_with_comments: number;
    unique_authors: number;
    by_type: Record<string, number>;
  };
  recent_comments: Array<{
    file_path: string;
    author: string;
    type: string;
    preview: string;
    created_at: string;
  }>;
  most_verified: Array<{
    file_path: string;
    confirms: number;
    total: number;
  }>;
}

export interface SubmissionResult {
  id: number;
  status: string;
  content_hash: string;
  word_count: number;
  has_proof: boolean;
  warnings: string[];
  submitted_at: string;
  message: string;
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  word_count: number;
  content_hash: string;
  has_proof: boolean;
  duplicate_of: string | null;
  summary: string;
}

export interface SubmissionMeta {
  id: number;
  provider: string;
  filename: string;
  contributor: string;
  method: string | null;
  note: string | null;
  content_hash: string;
  word_count: number;
  has_proof: boolean;
  status: string;
  submitted_at: string;
  reviewed_at: string | null;
  review_note: string | null;
}

export interface ProofRecord {
  date: string;
  method: string;
  platform: string;
  model_version: string;
  contributor: string;
  sha256: string | null;
  notes: string | null;
  verified: boolean;
}

// ── Auth & Webhooks (v2.0) ────────────────────────────────────────────────

export interface Tier {
  id: string;
  label: string;
  rpm: number;
}

export interface ApiKeyInfo {
  id: number;
  name: string;
  key_prefix: string;
  tier: string;
  rpm: number;
  active: boolean;
  is_admin?: boolean;
  expires_at?: string | null;
  created_at: string;
  last_used: string | null;
}

export interface AuditEntry {
  id: number;
  ts: number;
  principal: string;
  action: string;
  target: string | null;
  detail: Record<string, unknown> | null;
  ip: string | null;
}

export interface NewKeyResult extends ApiKeyInfo {
  key: string;
  warning: string;
}

export interface KeyUsage {
  key: ApiKeyInfo;
  current_minute: number;
  rpm_limit: number;
  remaining: number;
  total_requests: number;
  last_hour: number;
  top_endpoints: Array<{ endpoint: string; count: number }>;
}

export interface WebhookInfo {
  id: number;
  url: string;
  events: string[];
  provider_filter: string | null;
  severity_threshold: number;
  active: boolean;
  has_secret: boolean;
  created_at: string;
}

export interface WebhookEventType {
  id: string;
  description: string;
}

export interface WebhookDelivery {
  id: number;
  webhook_id: number;
  event: string;
  status_code: number | null;
  success: boolean;
  attempt: number;
  delivered_at: string;
  error: string | null;
}

export interface BankTransferOrder {
  reference: string;
  status: string;
  plan: string;
  tier: string;
  amount: number;
  currency: string;
  bank: {
    bank_name: string;
    account_name: string;
    iban: string;
    currency: string;
    note: string;
  };
}

export interface TransparencyReport {
  generated_at: string;
  totals: { providers: number; prompts: number; categories: number };
  category_landscape: { category: string; avg: number; leader: string; leader_score: number }[];
  instruction_density_ranking: { provider: string; prompt_count: number; density: number }[];
  shared_dna: { pattern: string; provider_count: number; providers: string[] }[];
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

async function getWithKey<T>(path: string, key: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "X-SHADOWPROMPT-KEY": key },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

// ── Admin-authenticated variants (send X-SHADOWPROMPT-KEY) ────────────────────
// Used for privileged management endpoints (key/webhook admin, audit log).

function adminHeaders(key: string): Record<string, string> {
  return { "X-SHADOWPROMPT-KEY": key };
}

async function delWithKey<T>(path: string, key: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "DELETE",
    headers: adminHeaders(key),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

async function postWithKey<T>(path: string, body: unknown, key: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...adminHeaders(key) },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

export const api = {
  health: () => get<HealthResult>("/health"),

  promptStats: () => get<PromptStats>("/prompts/stats"),

  listPrompts: (params?: {
    provider?: string;
    sort?: "date" | "words" | "provider";
    order?: "asc" | "desc";
    limit?: number;
    offset?: number;
  }) => {
    if (!params || Object.keys(params).length === 0) return get<PromptMeta[]>("/prompts/");
    const p = new URLSearchParams();
    if (params.provider) p.set("provider", params.provider);
    if (params.sort) p.set("sort", params.sort);
    if (params.order) p.set("order", params.order);
    if (params.limit) p.set("limit", String(params.limit));
    if (params.offset) p.set("offset", String(params.offset));
    return get<PromptMeta[]>(`/prompts/?${p}`);
  },

  getPrompt: (provider: string, filename: string) =>
    get<PromptDetail>(`/prompts/${provider}/${filename}`),

  // ── Billing (v4.0) ──
  billingPlans: () =>
    get<{
      plans: Array<{ id: string; label: string; tier: string; price_usd: number; price_try: number; rpm: number }>;
      provider: string;
      payment_methods: string[];
    }>("/billing/plans"),

  billingCheckout: (payload: { api_key: string; plan: string; email?: string }) =>
    post<{ session_id: string; url: string; provider: string }>("/billing/checkout", payload),

  // ── Bank transfer / havale-EFT (v6.7) ──
  bankTransfer: (payload: { api_key: string; plan: string; email?: string }) =>
    post<BankTransferOrder>("/billing/bank-transfer", payload),

  bankTransferStatus: (reference: string) =>
    get<{ reference: string; status: string; plan: string; tier: string; amount: number; currency: string }>(
      `/billing/bank-transfer/${reference}`
    ),

  // A key holder's own bank-transfer orders (account page).
  myOrders: (apiKey: string) =>
    post<{ orders: Array<{ reference: string; status: string; plan: string; tier: string; amount: number; currency: string; created_at: number; resolved_at: number | null }> }>(
      "/billing/my-orders", { api_key: apiKey }
    ),

  // Admin: pending bank orders + confirm/reject (X-SHADOWPROMPT-KEY).
  bankOrdersPending: (adminKey: string) =>
    getWithKey<{ count: number; orders: Array<{ reference: string; key_id: number; plan: string; tier: string; amount: number; currency: string; email: string | null; created_at: number }> }>(
      "/billing/bank-transfer", adminKey
    ),

  confirmBankOrder: (reference: string, adminKey: string) =>
    postWithKey<{ reference: string; status: string; upgraded_to: string }>(
      `/billing/bank-transfer/${reference}/confirm`, {}, adminKey
    ),

  rejectBankOrder: (reference: string, adminKey: string) =>
    postWithKey<{ reference: string; status: string }>(
      `/billing/bank-transfer/${reference}/reject`, {}, adminKey
    ),

  billingSimulate: (sessionId: string) =>
    post<{ session_id: string; status: string; upgraded_to: string }>(`/billing/simulate/${sessionId}`, {}),

  billingCancel: (apiKey: string) =>
    post<{ status: string; tier: string }>("/billing/cancel", { api_key: apiKey }),

  submitTakedown: (payload: { file_path: string; requester: string; contact: string; reason: string }) =>
    post<{ id: number; status: string; message: string }>("/legal/takedown", payload),

  promptArchaeology: (minProviders = 2, limit = 30) =>
    get<{
      count: number;
      min_providers: number;
      total_prompts: number;
      patterns: Array<{ pattern: string; providers: string[]; provider_count: number }>;
    }>(`/analysis/archaeology?min_providers=${minProviders}&limit=${limit}`),

  ask: (q: string, topK = 5) =>
    get<{
      question: string;
      answer: string;
      backend: string;
      sources: Array<{ provider: string; model: string; file_path: string; excerpt: string; score: number }>;
    }>(`/intelligence/ask?q=${encodeURIComponent(q)}&top_k=${topK}`),

  policyMatrix: () =>
    get<{
      categories: string[];
      providers: Array<{ provider: string; prompt_count: number; scores: Record<string, number> }>;
    }>("/analysis/policy-matrix"),

  behavioralDiff: (payload: { old_content: string; new_content: string; provider?: string; model?: string }) =>
    post<{
      backend: string;
      added_rules: Array<{ type: string; text: string }>;
      removed_rules: Array<{ type: string; text: string }>;
      category_deltas: Array<{ category: string; delta: number; old: number; new: number }>;
      summary: string;
    }>("/intelligence/diff", payload),

  promptIntelligence: (provider: string, filename: string) =>
    get<{
      file_path: string;
      model: string;
      summary: string;
      rules: Array<{ type: string; text: string }>;
      categories: string[];
      backend: string;
    }>(`/intelligence/${provider}/${filename}`),

  similarPrompts: (provider: string, filename: string, topK = 5) =>
    get<{
      file_path: string;
      count: number;
      similar: Array<{ file_path: string; provider: string; model: string; score: number }>;
    }>(`/prompts/${provider}/${filename}/similar?top_k=${topK}`),

  search: (params: {
    q: string;
    provider?: string;
    after?: string;
    before?: string;
    min_words?: number;
    fuzzy?: boolean;
    top_k?: number;
  }) => {
    const p = new URLSearchParams({ q: params.q });
    if (params.provider) p.set("provider", params.provider);
    if (params.after) p.set("after", params.after);
    if (params.before) p.set("before", params.before);
    if (params.min_words) p.set("min_words", String(params.min_words));
    if (params.fuzzy) p.set("fuzzy", "true");
    if (params.top_k) p.set("top_k", String(params.top_k));
    return get<SearchResult[]>(`/search/?${p}`);
  },

  diff: (old_content: string, new_content: string) =>
    post<DiffResult>("/diff/", { old_content, new_content }),

  scan: (payload: { content: string }) =>
    post<ScanResult>("/scan/", { text: payload.content }),

  monitorStatus: () => get<MonitorStatus>("/monitor/status"),

  monitorHistory: (days?: number) =>
    get<{ days: number; count: number; changes: MonitorChange[] }>(
      `/monitor/history${days ? `?days=${days}` : ""}`
    ),

  getCategories: (provider: string, filename: string) =>
    get<CategoryResult>(`/analysis/categories/${provider}/${filename}`),

  compareProviders: (a: string, b: string) =>
    get<CompareResult>(`/analysis/compare?a=${a}&b=${b}`),

  allProfiles: () => get<ProviderProfile[]>("/analysis/profiles"),

  trends: (provider: string, category: string, months?: number) =>
    get<TrendResult>(`/analysis/trends/${provider}?category=${category}${months ? `&months=${months}` : ""}`),

  communityStats: () => get<CommunityStats>("/community/stats"),

  hallOfFame: () =>
    get<{ count: number; entries: HallEntry[] }>("/community/hall-of-fame"),

  contributors: (limit?: number) =>
    get<ContributorsResult>(`/community/contributors${limit ? `?limit=${limit}` : ""}`),

  getComments: (filePath: string) =>
    get<CommentsResult>(`/community/comments/${filePath}`),

  addComment: (payload: {
    file_path: string;
    comment: string;
    author?: string;
    type?: string;
    line_number?: number;
  }) => post<{ id: number; created_at: string; author: string }>("/community/comments", payload),

  upvoteComment: (id: number) =>
    post<{ upvoted: boolean }>(`/community/comments/${id}/upvote`, {}),

  getVerification: (filePath: string) =>
    get<VerificationSummary>(`/community/verify/${filePath}`),

  submitVerification: (payload: {
    file_path: string;
    verifier: string;
    content: string;
    matches?: boolean;
    method?: string;
    note?: string;
  }) =>
    post<{ id: number; content_hash: string; matches: boolean; badge: string; total_verifications: number }>(
      "/community/verify",
      payload
    ),

  getProof: (filePath: string) =>
    get<{ file_path: string; has_proof: boolean; proof: ProofRecord | null }>(
      `/community/proof/${filePath}`
    ),

  validateSubmission: (payload: { provider: string; filename: string; content: string }) =>
    post<ValidationResult>("/submit/validate", payload),

  submitPrompt: (payload: {
    provider: string;
    filename: string;
    content: string;
    contributor?: string;
    method?: string;
    note?: string;
  }) => post<SubmissionResult>("/submit/", payload),

  getSubmission: (id: number) =>
    get<SubmissionMeta>(`/submit/${id}`),

  // Admin-gated (v2.3.1): moderator queue view requires an admin key.
  listSubmissions: (adminKey: string, params?: { status?: string; provider?: string; limit?: number }) => {
    const p = new URLSearchParams();
    if (params?.status) p.set("status", params.status);
    if (params?.provider) p.set("provider", params.provider);
    if (params?.limit) p.set("limit", String(params.limit));
    return getWithKey<{ count: number; submissions: SubmissionMeta[] }>(
      `/submit/queue${p.toString() ? "?" + p.toString() : ""}`, adminKey
    );
  },

  submissionStats: () =>
    get<{ total: number; pending: number; approved: number; rejected: number }>("/submit/queue/stats"),

  exportStats: (params?: {
    provider?: string;
    after?: string;
    before?: string;
    min_words?: number;
    max_words?: number;
  }) => {
    const p = new URLSearchParams();
    if (params?.provider) p.set("provider", params.provider);
    if (params?.after) p.set("after", params.after);
    if (params?.before) p.set("before", params.before);
    if (params?.min_words) p.set("min_words", String(params.min_words));
    if (params?.max_words) p.set("max_words", String(params.max_words));
    return get<{
      count: number;
      providers: string[];
      by_provider: Record<string, number>;
      total_words: number;
      avg_words: number;
      date_range: { earliest: string; latest: string } | null;
    }>(`/export/stats${p.toString() ? "?" + p.toString() : ""}`);
  },

  exportPreview: (params?: {
    provider?: string;
    after?: string;
    before?: string;
    min_words?: number;
    max_words?: number;
    limit?: number;
  }) => {
    const p = new URLSearchParams();
    if (params?.provider) p.set("provider", params.provider);
    if (params?.after) p.set("after", params.after);
    if (params?.before) p.set("before", params.before);
    if (params?.min_words) p.set("min_words", String(params.min_words));
    if (params?.max_words) p.set("max_words", String(params.max_words));
    if (params?.limit) p.set("limit", String(params.limit));
    return get<{
      total: number;
      showing: number;
      entries: Array<{
        provider: string; model: string; file_path: string;
        extracted_date: string; word_count: number; hash: string;
      }>;
    }>(`/export/preview${p.toString() ? "?" + p.toString() : ""}`);
  },

  exportFormats: () =>
    get<{ formats: Array<{ id: string; ext: string; mime: string; desc: string }> }>("/export/formats"),

  // ── Auth (v2.0) ──
  authTiers: () => get<{ tiers: Tier[] }>("/auth/tiers"),

  registerKey: (payload: { name: string; tier: string; ttl_days?: number }) =>
    post<NewKeyResult>("/auth/register", payload),

  // Admin-gated (v2.3): requires an admin key or the break-glass token.
  listKeys: (adminKey: string) =>
    getWithKey<{ keys: ApiKeyInfo[] }>("/auth/keys", adminKey),

  revokeKey: (id: number, adminKey: string) =>
    delWithKey<{ revoked: boolean; id: number }>(`/auth/keys/${id}`, adminKey),

  rotateKey: (id: number, adminKey: string) =>
    postWithKey<NewKeyResult>(`/auth/keys/${id}/rotate`, {}, adminKey),

  analyticsSummary: (adminKey: string, days = 7) =>
    getWithKey<{
      window_days: number;
      total_views: number;
      unique_visitors: number;
      top_paths: Array<{ path: string; count: number }>;
      top_search_queries: Array<{ query: string; count: number }>;
      by_day: Array<{ day: string; views: number; visitors: number }>;
    }>(`/analytics/summary?days=${days}`, adminKey),

  auditLog: (adminKey: string, limit?: number) =>
    getWithKey<{ entries: AuditEntry[] }>(
      `/auth/audit${limit ? `?limit=${limit}` : ""}`, adminKey
    ),

  keyUsage: (key: string) => getWithKey<KeyUsage>("/auth/usage", key),

  // ── Webhooks (v2.0; management admin-gated in v2.3) ──
  webhookEvents: () => get<{ events: WebhookEventType[] }>("/webhooks/events"),

  listWebhooks: (adminKey: string) =>
    getWithKey<{ webhooks: WebhookInfo[] }>("/webhooks/", adminKey),

  registerWebhook: (payload: {
    url: string;
    events: string[];
    provider_filter?: string;
    severity_threshold?: number;
    secret?: string;
  }, adminKey: string) => postWithKey<WebhookInfo>("/webhooks/", payload, adminKey),

  deleteWebhook: (id: number, adminKey: string) =>
    delWithKey<{ deleted: boolean; id: number }>(`/webhooks/${id}`, adminKey),

  testWebhook: (id: number, adminKey: string) =>
    postWithKey<{ queued: boolean; webhook_id: number; url: string }>(
      `/webhooks/${id}/test`, {}, adminKey
    ),

  webhookDeliveries: (id: number, adminKey: string, limit?: number) =>
    getWithKey<{ webhook_id: number; count: number; deliveries: WebhookDelivery[] }>(
      `/webhooks/${id}/deliveries${limit ? `?limit=${limit}` : ""}`, adminKey
    ),

  // ── Transparency report (v6.4) ──
  transparencyReport: () => get<TransparencyReport>("/reports/transparency"),

  // ── Submission moderation (v2.1; admin-gated in v2.3.1) ──
  approveSubmission: (id: number, adminKey: string, review_note?: string) =>
    postWithKey<{ id: number; status: string; written_to: string; reviewed_at: string; message: string }>(
      `/submit/${id}/approve`, { review_note: review_note ?? null }, adminKey
    ),

  rejectSubmission: (id: number, adminKey: string, review_note?: string) =>
    postWithKey<{ id: number; status: string; reviewed_at: string; message: string }>(
      `/submit/${id}/reject`, { review_note: review_note ?? null }, adminKey
    ),
};
