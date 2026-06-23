"""
Pluggable LLM intelligence provider.

Same optional-dependency pattern as the embedder, billing and rate-limit
backends: a `ClaudeProvider` (when ANTHROPIC_API_KEY is set and the `anthropic`
package is installed) produces rich, LLM-generated structured intelligence; a
`HeuristicProvider` is the always-available default that derives a useful result
from the existing regex categorizer — no API key, no cost, never crashes.

`get_provider()` returns Claude when configured, else the heuristic provider.
"""

from __future__ import annotations

import json
import os

from src.analysis.categorizer import get_categorizer
from src.intelligence.models import IntelligenceResult, Rule, RULE_TYPES
from src.observability.logging import get_logger

_log = get_logger("shadowprompt.intelligence")

ENV_API_KEY = "ANTHROPIC_API_KEY"
ENV_MODEL = "SHADOWPROMPT_LLM_MODEL"
DEFAULT_MODEL = "claude-haiku-4-5"

# Maps the regex categorizer's category → the rule type we expose.
_CATEGORY_TO_RULE = {
    "safety_restrictions": "safety",
    "persona_definition": "persona",
    "tool_use": "tool_use",
    "memory_policy": "other",
    "output_format": "formatting",
    "political_framing": "safety",
    "copyright": "refusal",
    "jailbreak_resistance": "refusal",
}
_CATEGORY_LABEL = {
    "safety_restrictions": "güvenlik kısıtlamaları",
    "persona_definition": "persona/kimlik tanımı",
    "tool_use": "araç/fonksiyon kullanımı",
    "memory_policy": "bellek politikası",
    "output_format": "çıktı formatı",
    "political_framing": "politik çerçeveleme",
    "copyright": "telif/içerik koruması",
    "jailbreak_resistance": "jailbreak direnci",
}


class HeuristicProvider:
    """Zero-dependency provider built on the existing categorizer."""

    backend_id = "heuristic"

    def analyze(self, provider: str, model: str, content: str) -> IntelligenceResult:
        result = get_categorizer().categorize(content)
        top = [c for c in result.top_categories(6) if result.scores[c].score > 0.05]

        rules: list[Rule] = []
        for cat in top:
            score = result.scores[cat]
            excerpt = (score.excerpt or "").strip()
            if not excerpt:
                continue
            rtype = _CATEGORY_TO_RULE.get(cat, "other")
            text = excerpt if len(excerpt) <= 240 else excerpt[:237] + "…"
            rules.append(Rule(type=rtype, text=text))

        labels = [_CATEGORY_LABEL.get(c, c) for c in top[:3]]
        if labels:
            summary = (
                f"{model or 'Bu model'} promptu ağırlıklı olarak şu konularda talimat içeriyor: "
                + ", ".join(labels) + "."
            )
        else:
            summary = f"{model or 'Bu model'} promptu için belirgin bir kategori sinyali bulunamadı."

        return IntelligenceResult(
            summary=summary,
            rules=rules,
            categories=top,
            backend=self.backend_id,
        )


_SYSTEM = (
    "You analyze AI system prompts. Given a system prompt, return STRICT JSON with "
    "keys: summary (one plain-English sentence describing what this prompt makes the "
    "model do), rules (array of {type, text} where type is one of "
    f"{list(RULE_TYPES)} and text is a short plain-language rule), categories "
    "(array of short category strings). Return ONLY the JSON object, no prose."
)


class ClaudeProvider:
    """LLM-backed provider via the Anthropic SDK."""

    def __init__(self, api_key: str, model: str):
        import anthropic  # optional dependency
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model
        self.backend_id = model

    def analyze(self, provider: str, model: str, content: str) -> IntelligenceResult:
        # Cap input so a giant prompt doesn't blow the context / cost.
        snippet = content[:12000]
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=_SYSTEM,
            messages=[{
                "role": "user",
                "content": f"Provider: {provider}\nModel: {model}\n\nSYSTEM PROMPT:\n{snippet}",
            }],
        )
        text = "".join(getattr(b, "text", "") for b in msg.content).strip()
        data = _parse_json(text)
        res = IntelligenceResult.from_dict(data)
        res.backend = self.backend_id
        return res


def _parse_json(text: str) -> dict:
    """Extract a JSON object from the model's reply, tolerating code fences."""
    s = text.strip()
    if s.startswith("```"):
        s = s.split("```", 2)[1]
        if s.startswith("json"):
            s = s[4:]
    start, end = s.find("{"), s.rfind("}")
    if start != -1 and end != -1:
        s = s[start:end + 1]
    return json.loads(s)


def get_provider():
    """Claude when configured + importable, else the heuristic provider."""
    key = os.environ.get(ENV_API_KEY)
    if key:
        try:
            import anthropic  # noqa: F401
            model = os.environ.get(ENV_MODEL, DEFAULT_MODEL)
            _log.info("intelligence_backend", extra={"backend": model})
            return ClaudeProvider(key, model)
        except Exception as e:
            _log.warning("intelligence_fallback", extra={"reason": str(e)})
    return HeuristicProvider()
