# Privacy Policy

> Template policy reflecting how SHADOWPROMPT actually handles data. Have an
> attorney review before relying on it commercially.

_Last updated: 2026-06-21_

## Summary

SHADOWPROMPT is built privacy-first. **We do not use tracking cookies and we do
not store raw IP addresses.** Analytics are aggregate and cookieless.

## What we collect

- **API keys**: stored only as a SHA-256 hash. The raw secret is shown once and
  never retrievable. We record per-key usage counts and timestamps for rate
  limiting and your usage dashboard.
- **Cookieless analytics**: for each page view we store the path and a
  **per-day, non-reversible visitor hash** derived from (date + server salt + IP
  + user-agent). Because the date is mixed in, the hash rotates daily and cannot
  be tied to an individual across days. We never store the raw IP. Search queries
  are stored in aggregate to improve the product.
- **Billing**: handled by our payment processor (Stripe). We do not store card
  numbers. We keep a record of your plan and checkout session status.
- **Takedown / contact requests**: the contact details you submit are stored to
  process your request.

## What we do NOT do

- No tracking cookies, no advertising pixels, no cross-site tracking.
- No selling or renting of personal data.
- No storage of raw IP addresses or card details.

## Legal basis & retention

We process data to provide the Service (contract) and to keep it secure and
abuse-free (legitimate interest). Usage and analytics records are retained only
as long as needed for those purposes.

## Your rights

You may request access to, or deletion of, data associated with your API key or
a contact request via the address on `/legal`. Because analytics are
pseudonymous and rotate daily, they cannot be linked back to you individually.

## Third parties

- **Stripe** — payment processing (their privacy policy governs card data).
- **Hosting/CDN** — serves the Service; standard server logs may apply at the
  infrastructure level.

## Changes

Material changes to this policy will be announced on the site.
