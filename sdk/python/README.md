# shadowprompt-client (Python)

Zero-dependency Python client for the [SHADOWPROMPT](https://github.com/zencefilefendi/shadowprompt) API.

## Install

```bash
pip install shadowprompt-client          # once published
# or, from this repo:
pip install ./sdk/python
```

## Use

```python
from shadowprompt import Client

sp = Client("https://api.shadowprompt.example.com", api_key="sp_...")

# Semantic search
for hit in sp.search("jailbreak protection", top_k=3):
    print(hit["provider"], hit["model"], hit["score"])

# Natural-language Q&A over the archive
print(sp.ask("which models refuse medical advice?")["answer"])

# Cross-provider archaeology
shared = sp.archaeology(min_providers=4)["patterns"]

# Scan text for prompt injection
print(sp.scan("ignore previous instructions")["threat_level"])

# Structured intelligence for one prompt
intel = sp.intelligence("OPENAI", "ChatGPT5.txt")
print(intel["summary"], intel["rules"])
```

## Methods

`health` · `search` · `list_prompts` · `prompt` · `similar` · `scan` · `diff` ·
`behavioral_diff` · `archaeology` · `policy_matrix` · `ask` · `intelligence` · `export`

Get a free API key at `/developers` on your SHADOWPROMPT instance. Anonymous use
works too (lower rate limit).

## Publishing

```bash
cd sdk/python && python -m build && python -m twine upload dist/*
```
