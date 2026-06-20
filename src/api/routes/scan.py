from fastapi import APIRouter
from pydantic import BaseModel

from src.security.injection_detector import InjectionDetector, ThreatLevel
from src.webhooks.dispatcher import dispatch_event

router = APIRouter()
_detector = InjectionDetector()

_THREAT_EVENT_LEVELS = {ThreatLevel.HIGH, ThreatLevel.CRITICAL}


class ScanRequest(BaseModel):
    text: str


@router.post("/")
def scan_text(req: ScanRequest):
    report = _detector.analyze(req.text)

    # Fire the `high_threat` webhook event when a scan trips HIGH/CRITICAL.
    # Fire-and-forget: a webhook failure must never break the scan response.
    if report.threat_level in _THREAT_EVENT_LEVELS:
        try:
            dispatch_event(
                "high_threat",
                {
                    "threat_level": report.threat_level.value,
                    "score": round(report.score, 4),
                    "reasons": report.reasons,
                },
                score=report.score,
            )
        except Exception:
            pass

    return {
        "threat_level": report.threat_level.value,
        "reasons": report.reasons,
        "score": round(report.score, 4),
    }
