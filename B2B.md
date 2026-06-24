# SHADOWPROMPT for Teams (B2B)

The same engine that powers the public archive works on **your own prompt
library** — with zero third-party IP exposure and no hosting required. This is
the lowest-risk way to get value (and revenue) from SHADOWPROMPT. See the
strategy note in [`PITCH.md`](PITCH.md) and the legal rationale in
[`LEGAL.md`](LEGAL.md).

## The use case

Modern products ship dozens of system prompts (per feature, per agent, per
model). They drift, they're copy-pasted, and a careless edit can introduce a
prompt-injection foothold or silently change behavior. SHADOWPROMPT gives your
team:

- **Injection / role-override scanning** of every prompt on every PR.
- **Category profiling** — what each prompt emphasizes (safety, tools, persona…).
- **Behavioral diffing** — what *behavior* changed between versions, not just text.
- **Version history & intelligence** — summaries and extracted rules.

## 1. CI gate — the GitHub Action

Add the action to any repo that holds prompt files. It scans them and **fails
the build** on a risky prompt:

```yaml
# .github/workflows/prompt-audit.yml
name: Prompt Audit
on: [pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: zencefilefendi/shadowprompt@v6.0   # this repo's action.yml
        with:
          directory: prompts        # where your *.txt/*.md/*.mkd prompts live
          fail-on: high             # none | low | medium | high | critical
          intelligence: "false"     # set "true" + ANTHROPIC_API_KEY for summaries
```

The report is written to the PR's **job summary** automatically.

> The action runs the audit in a minimal container (`Dockerfile.action`) — the
> scan is pure-Python, so it builds fast. For repeated use, publish the image to
> GHCR and point the action at `docker://ghcr.io/...` to skip per-run builds.

## 2. CLI — run it anywhere

```bash
python3 scripts/prompt_audit.py ./prompts                 # print a Markdown report
python3 scripts/prompt_audit.py ./prompts --json out.json # machine-readable
python3 scripts/prompt_audit.py ./prompts --fail-on critical --intelligence
```

Exit code is non-zero when any prompt meets the `--fail-on` threshold — drop it
into any CI system, a pre-commit hook, or a release gate.

## 3. Self-hosted full platform

For search / diff / archaeology / Q&A over your own corpus, self-host the whole
app (see [`DEPLOYMENT.md`](DEPLOYMENT.md)) pointed at your prompt directory via
`SHADOWPROMPT_ROOT`. Everything runs in your infrastructure; nothing leaves it.

## Why B2B is the safe path

- **No third-party IP.** You operate on prompts you own.
- **Same proven engine.** 247 backend tests + E2E; nothing new to trust.
- **Real budgets.** Prompt governance is a genuine team pain as AI features scale.
