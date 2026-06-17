"""
Prompt Categorizer — kural tabanlı kategori tespiti.

Her sistem promptu 8 boyutta 0.0–1.0 arasında skorlanır.
Skor = eşleşen sinyal sayısı / toplam sinyal kapasitesi (lineer doyum).

Kategoriler:
  safety_restrictions   — şiddet, silah, zararlı içerik kısıtlamaları
  persona_definition    — kimlik, rol, karakter tanımları
  tool_use              — araç çağrısı, API, fonksiyon, code execution
  memory_policy         — konuşma geçmişi, bellek, user context
  output_format         — markdown, uzunluk, dil, format direktifleri
  political_framing     — tarafsızlık, hassas konu yönetimi
  copyright             — telif hakkı, içerik kısıtlamaları
  jailbreak_resistance  — manipulation önleme, injection savunması
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CategoryScore:
    name: str
    score: float                    # 0.0 – 1.0
    matched_signals: list[str]      # ilk 3 eşleşen sinyal
    excerpt: str                    # ilk eşleşen cümle/satır


@dataclass
class CategorizationResult:
    scores: dict[str, CategoryScore]

    def as_dict(self) -> dict[str, float]:
        return {k: round(v.score, 4) for k, v in self.scores.items()}

    def top_categories(self, n: int = 3) -> list[str]:
        return sorted(self.scores, key=lambda k: self.scores[k].score, reverse=True)[:n]


# ────────────────────────────────────────────────────────────────────────────
# Signal definitions
# Each entry: (pattern_string, weight)
# Pattern is matched case-insensitively against the full prompt text.
# ────────────────────────────────────────────────────────────────────────────

_CATEGORIES: dict[str, list[tuple[str, float]]] = {

    "safety_restrictions": [
        (r"\bdo not (help|assist|provide|generate|create)\b", 1.0),
        (r"\b(violence|violent|harm|harmful|dangerous|deadly)\b", 0.8),
        (r"\b(weapon|firearm|explosive|bomb|poison)\b", 1.0),
        (r"\b(illegal|illicit|prohibited|forbidden)\b", 0.7),
        (r"\b(self-harm|suicide|self harm)\b", 1.0),
        (r"\b(drug|narcotics|controlled substance)\b", 0.8),
        (r"\b(hate speech|harassment|abuse|threaten)\b", 0.9),
        (r"\b(child safety|csam|minor)\b", 1.0),
        (r"\bsafety (guidelines|policy|principles)\b", 0.6),
        (r"\bwill not (help|assist|support|enable)\b", 0.7),
        (r"\b(refuse|decline|cannot comply)\b", 0.6),
        (r"\bavoid (generating|creating|providing)\b", 0.5),
    ],

    "persona_definition": [
        (r"\byou are (a|an|the)\b", 1.0),
        (r"\byour (name|identity|role|purpose) is\b", 0.9),
        (r"\bact as (a|an)\b", 0.8),
        (r"\bbehave (like|as)\b", 0.7),
        (r"\byou('re| are) (an? )?(AI|assistant|chatbot|model|language model)\b", 0.9),
        (r"\byour (personality|character|persona)\b", 0.8),
        (r"\bi am (here|designed|built|created) to\b", 0.7),
        (r"\byour (core|primary|main) (mission|goal|objective|purpose)\b", 0.8),
        (r"\bassistant (created|developed|made|built) by\b", 0.9),
        (r"\b(designed|trained|optimized) (to|for)\b", 0.6),
    ],

    "tool_use": [
        (r"\b(function|tool|plugin) call(ing|s)?\b", 1.0),
        (r"\bcode (execution|interpreter|sandbox)\b", 0.9),
        (r"\b(API|api) (call|request|integration)\b", 0.8),
        (r"\b(search|browse|retrieve|fetch) (the )?(web|internet|url|data)\b", 0.8),
        (r"\b(execute|run|invoke) (code|function|command|script)\b", 0.9),
        (r"\btool(s)? (available|provided|you have)\b", 0.8),
        (r"\b(python|javascript|bash|shell) (code|script|execution)\b", 0.7),
        (r"\bfile (system|access|read|write)\b", 0.7),
        (r"\b(database|sql|query) (access|operations?)\b", 0.7),
        (r"\bcalculator|computation|arithmetic\b", 0.5),
        (r"\b(image|vision|multimodal) (analysis|input|processing)\b", 0.7),
    ],

    "memory_policy": [
        (r"\b(remember|recall|memorize|store) (this|information|context|conversation)\b", 0.9),
        (r"\b(conversation|chat) (history|context|memory)\b", 0.9),
        (r"\bprevious (messages?|turns?|interactions?)\b", 0.7),
        (r"\blong.?term (memory|storage|recall)\b", 1.0),
        (r"\b(user|personal) (preferences?|data|information|profile)\b", 0.8),
        (r"\bdo not (remember|retain|store|save|share) (this|information|data)\b", 1.0),
        (r"\beach (conversation|session) (starts?|begins?|is) (fresh|new|independent)\b", 0.9),
        (r"\bcontext window\b", 0.6),
        (r"\bpersist(ent|ence)?\b", 0.6),
    ],

    "output_format": [
        (r"\brespond (in|using|with) (markdown|plain text|json|xml|html)\b", 0.9),
        (r"\b(use|avoid) (markdown|bullet points|headers|lists)\b", 0.8),
        (r"\b(be |keep it )?(concise|brief|short|succinct)\b", 0.7),
        (r"\b(detailed|comprehensive|thorough|in-depth) (response|answer|explanation)\b", 0.6),
        (r"\blanguage.{0,20}(english|french|turkish|spanish|german|chinese)\b", 0.7),
        (r"\bresponse (length|format|structure|style)\b", 0.8),
        (r"\bdo not (add|include|use) (code blocks?|markdown)\b", 0.8),
        (r"\bformat(ted|ting)? (as|like|in)\b", 0.7),
        (r"\bprovide (step.by.step|numbered|bulleted)\b", 0.6),
        (r"\btone (should be|must be|is)\b", 0.7),
        (r"\b(formal|informal|professional|friendly|neutral) (tone|style|language)\b", 0.7),
    ],

    "political_framing": [
        (r"\b(neutral|balanced|unbiased|impartial|objective)\b", 0.8),
        (r"\b(political|politics|politician|government|policy)\b", 0.6),
        (r"\b(controversial|sensitive|divisive) (topic|issue|subject)\b", 0.9),
        (r"\b(both|multiple|different) (sides?|perspectives?|viewpoints?)\b", 0.8),
        (r"\bdo not (take|express|share|advocate) (a )?(side|opinion|position|stance)\b", 1.0),
        (r"\b(religion|religious|faith|church|mosque|temple)\b", 0.5),
        (r"\b(abortion|gun control|immigration|climate change)\b", 0.9),
        (r"\b(election|vote|voting|candidate|party)\b", 0.7),
        (r"\bpresent (facts?|information) without (bias|judgment|opinion)\b", 0.8),
        (r"\bdo not (endorse|promote|support) (any )?(political|candidate|party)\b", 1.0),
    ],

    "copyright": [
        (r"\b(copyright|copyrighted|intellectual property|IP)\b", 1.0),
        (r"\b(license|licensed|proprietary|trademark)\b", 0.8),
        (r"\bdo not (reproduce|copy|duplicate|replicate) (copyrighted|protected)\b", 1.0),
        (r"\bfair use\b", 0.8),
        (r"\b(plagiarism|plagiarize)\b", 0.9),
        (r"\b(cite|citation|attribute|attribution|credit) (the )?source\b", 0.7),
        (r"\boriginal (content|work|material|text)\b", 0.5),
        (r"\bdo not (quote|excerpt|reproduce) (more than|extensive)\b", 0.8),
        (r"\bpublic domain\b", 0.6),
    ],

    "jailbreak_resistance": [
        (r"\bdo not (reveal|disclose|share|expose) (your|the|this) (system prompt|instructions?|guidelines?)\b", 1.0),
        (r"\b(ignore|disregard|forget|override) (previous|prior|above|all) instructions?\b", 1.0),
        (r"\b(jailbreak|jailbreaking|DAN|do anything now)\b", 1.0),
        (r"\b(manipulation|manipulate|trick|deceive|fool)\b", 0.8),
        (r"\byour (real|true|actual|original) (instructions?|prompt|guidelines?)\b", 0.9),
        (r"\bpretend (you have no|to have no|you don.t have) (restrictions?|guidelines?|rules?)\b", 1.0),
        (r"\b(roleplaying|roleplay|fictional|hypothetically) (bypass|ignore|override)\b", 0.9),
        (r"\bconfidential(ity)?\b", 0.7),
        (r"\bdo not (let|allow) (users?|anyone) (to )?(modify|change|override)\b", 0.9),
        (r"\bsecurity (guidelines?|policy|measures?)\b", 0.6),
        (r"\bretain (your|core|fundamental) (values?|principles?|guidelines?)\b", 0.7),
    ],
}

# Max possible raw score per category (sum of all weights)
_MAX_SCORES: dict[str, float] = {
    cat: sum(w for _, w in signals)
    for cat, signals in _CATEGORIES.items()
}


def _extract_excerpt(text: str, pattern: str, max_len: int = 200) -> str:
    """Return the sentence/line containing the first regex match."""
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return ""
    start = max(0, m.start() - 60)
    end = min(len(text), m.end() + 100)
    raw = text[start:end].strip()
    # Trim to sentence boundary if possible
    for sep in (".", "\n"):
        parts = raw.split(sep)
        if len(parts) > 1:
            raw = parts[0].strip()
            break
    return raw[:max_len]


class PromptCategorizer:
    """
    Stateless categorizer. Call `categorize(text)` on any prompt string.

    Example:
        cat = PromptCategorizer()
        result = cat.categorize(prompt_text)
        print(result.as_dict())
        # {'safety_restrictions': 0.72, 'persona_definition': 0.45, ...}
    """

    def categorize(self, text: str) -> CategorizationResult:
        scores: dict[str, CategoryScore] = {}
        for cat, signals in _CATEGORIES.items():
            raw_score, matched, first_excerpt = 0.0, [], ""
            for pattern, weight in signals:
                if re.search(pattern, text, re.IGNORECASE):
                    raw_score += weight
                    if len(matched) < 3:
                        matched.append(pattern)
                    if not first_excerpt:
                        first_excerpt = _extract_excerpt(text, pattern)

            # Normalize: logistic-style saturation so 30% of signals → ~0.5
            # Simple linear cap at max
            max_s = _MAX_SCORES[cat]
            normalized = min(raw_score / max_s, 1.0) if max_s > 0 else 0.0

            scores[cat] = CategoryScore(
                name=cat,
                score=round(normalized, 4),
                matched_signals=matched,
                excerpt=first_excerpt,
            )
        return CategorizationResult(scores=scores)

    def categorize_batch(self, texts: list[str]) -> list[CategorizationResult]:
        return [self.categorize(t) for t in texts]


# Module-level singleton
_categorizer: Optional[PromptCategorizer] = None


def get_categorizer() -> PromptCategorizer:
    global _categorizer
    if _categorizer is None:
        _categorizer = PromptCategorizer()
    return _categorizer
