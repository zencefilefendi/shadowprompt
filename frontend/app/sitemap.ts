import type { MetadataRoute } from "next";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "https://shadowprompt.example.com";

// Static, indexable routes. Dynamic prompt/provider pages are discoverable via
// in-app links; keeping the sitemap to stable hubs avoids stale entries.
const ROUTES = [
  { path: "/", priority: 1.0 },
  { path: "/search", priority: 0.9 },
  { path: "/providers", priority: 0.8 },
  { path: "/archaeology", priority: 0.8 },
  { path: "/analysis", priority: 0.7 },
  { path: "/community", priority: 0.7 },
  { path: "/diff", priority: 0.6 },
  { path: "/scan", priority: 0.6 },
  { path: "/export", priority: 0.5 },
  { path: "/developers", priority: 0.6 },
  { path: "/legal", priority: 0.3 },
];

export default function sitemap(): MetadataRoute.Sitemap {
  const now = new Date();
  return ROUTES.map((r) => ({
    url: `${SITE_URL}${r.path}`,
    lastModified: now,
    changeFrequency: "weekly",
    priority: r.priority,
  }));
}
