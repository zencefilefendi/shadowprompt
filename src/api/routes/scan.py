from fastapi import APIRouter
from pydantic import BaseModel
from src.security.injection_detector import InjectionDetector

router = APIRouter()
_detector = InjectionDetector()


class ScanRequest(BaseModel):
    text: str


@router.post("/")
def scan_text(req: ScanRequest):
    report = _detector.analyze(req.text)
    return {
        "threat_level": report.threat_level.value,
        "reasons": report.reasons,
        "score": round(report.score, 4),
    }
