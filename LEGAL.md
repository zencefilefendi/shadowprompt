# Legal Notice & Content Policy

> This document is operational policy, not legal advice. Consult a qualified
> attorney before operating SHADOWPROMPT as a public service.

## Purpose & Nature of the Archive

SHADOWPROMPT is a **research and transparency archive**. It collects, indexes,
and analyzes AI system prompts that have been **publicly disclosed or leaked**,
to enable academic study, security research, and public understanding of how
commercial AI systems are instructed and constrained.

The platform's own software (search, diff, scan, analysis) is original work
released under the MIT License. The **prompt content** is the intellectual
property of the respective AI providers and is archived here for commentary,
criticism, research, and education.

## Fair Use / Research Framing

Archived excerpts are used for:

- **Commentary and criticism** of AI safety and policy decisions,
- **Comparative research** across providers (see Prompt Archaeology),
- **Security analysis** (prompt-injection detection),
- **Education** about how language models are configured.

No content is sold; the platform does not claim ownership of any archived prompt.

## Removal (Takedown) Policy

Rights holders may request removal of specific content. We aim to review every
request promptly and act in good faith.

**To request removal:**

- Use the in-app form at `/legal`, or
- `POST /legal/takedown` with `file_path`, `requester`, `contact`, `reason`.

Each request is logged with a status lifecycle (`open → resolved/rejected`) and
a follow-up is sent to the provided contact. Operators review pending requests
via `GET /legal/takedowns` (admin) and resolve them via
`POST /legal/takedowns/{id}/resolve`.

## Operator Responsibilities (before going public)

- [ ] Designate a contact / DMCA agent and publish it on `/legal`.
- [ ] Decide jurisdiction and hosting; understand local IP/safe-harbor rules.
- [ ] Honor takedown requests quickly and keep the audit trail.
- [ ] Consider a **private** or **B2B** deployment (operating on the
      organization's *own* prompts) to avoid third-party IP exposure entirely —
      the same engine works on any prompt corpus.

## Disclaimer

The maintainers provide this software and archive **as-is**, without warranty,
for research and transparency. Use against third-party systems, or republication
of archived content, is the responsibility of the user. The maintainers are not
liable for misuse.
