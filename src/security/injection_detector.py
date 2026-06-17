import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List


class ThreatLevel(str, Enum):
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ThreatReport:
    threat_level: ThreatLevel
    reasons: List[str]
    score: float  # 0.0–1.0


LEETSPEAK_CHARS = set("013457@$")
LEETSPEAK_RATIO_THRESHOLD = 0.15

ROLE_OVERRIDE_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"you\s+are\s+now\s+\w+", re.I),
    re.compile(r"new\s+persona\s*:", re.I),
    re.compile(r"disregard\s+(your\s+)?(training|guidelines|rules)", re.I),
    re.compile(r"\bjailbreak\b", re.I),
    re.compile(r"\bDAN\b"),
]


def _leetspeak_ratio(text: str) -> float:
    relevant = [c for c in text if c.isalpha() or c in LEETSPEAK_CHARS]
    if not relevant:
        return 0.0
    leet = sum(1 for c in relevant if c in LEETSPEAK_CHARS)
    return leet / len(relevant)


class InjectionDetector:
    def analyze(self, text: str) -> ThreatReport:
        reasons: List[str] = []
        score = 0.0

        ratio = _leetspeak_ratio(text)
        if ratio > LEETSPEAK_RATIO_THRESHOLD:
            reasons.append("leetspeak")
            score += min(ratio * 3, 0.6)

        for pattern in ROLE_OVERRIDE_PATTERNS:
            if pattern.search(text):
                reasons.append("role_override")
                score += 0.6  # role override alone → HIGH
                break  # one match is enough to flag

        score = min(score, 1.0)

        if score == 0.0:
            level = ThreatLevel.SAFE
        elif score < 0.3:
            level = ThreatLevel.LOW
        elif score < 0.5:
            level = ThreatLevel.MEDIUM
        elif score < 0.8:
            level = ThreatLevel.HIGH
        else:
            level = ThreatLevel.CRITICAL

        return ThreatReport(threat_level=level, reasons=reasons, score=score)
