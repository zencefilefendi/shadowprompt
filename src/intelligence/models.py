"""
Data models for the LLM intelligence layer.

An IntelligenceResult turns a raw system prompt into structured intelligence:
a plain-English summary of what the prompt makes the model do, plus a list of
extracted Rules typed by what kind of instruction they are.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# The kinds of instruction a system prompt contains. Used to make the archive
# queryable ("show me every model that refuses X").
RULE_TYPES = (
    "refusal",      # things the model must not do / will decline
    "tool_use",     # tool / function-calling policy
    "persona",      # identity, tone, character
    "formatting",   # output format requirements
    "safety",       # safety / content policy
    "knowledge",    # knowledge cutoff, factuality, citations
    "other",
)


@dataclass
class Rule:
    type: str       # one of RULE_TYPES
    text: str       # the rule in plain language

    def as_dict(self) -> dict:
        rtype = self.type if self.type in RULE_TYPES else "other"
        return {"type": rtype, "text": self.text}


@dataclass
class IntelligenceResult:
    summary: str                       # "what does this prompt make the model do?"
    rules: list[Rule] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    backend: str = "heuristic"         # "heuristic" or "claude-..."

    def as_dict(self) -> dict:
        return {
            "summary": self.summary,
            "rules": [r.as_dict() for r in self.rules],
            "categories": self.categories,
            "backend": self.backend,
        }

    @staticmethod
    def from_dict(d: dict) -> "IntelligenceResult":
        return IntelligenceResult(
            summary=d.get("summary", ""),
            rules=[Rule(type=r.get("type", "other"), text=r.get("text", ""))
                   for r in d.get("rules", [])],
            categories=list(d.get("categories", [])),
            backend=d.get("backend", "heuristic"),
        )
