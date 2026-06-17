from pathlib import Path
from typing import List
from dataclasses import dataclass
from src.security.injection_detector import InjectionDetector, ThreatReport, ThreatLevel


@dataclass
class ScanResult:
    file_path: str
    report: ThreatReport


class RepoScanner:
    def __init__(self, base_dir: str = "."):
        self.base_dir = Path(base_dir)
        self._detector = InjectionDetector()

    def scan_all(self) -> List[ScanResult]:
        results = []
        for path in self.base_dir.rglob("*"):
            if path.suffix in (".md", ".txt", ".mkd") and path.is_file():
                try:
                    content = path.read_text(encoding="utf-8", errors="replace")
                    report = self._detector.analyze(content)
                    if report.threat_level != ThreatLevel.SAFE:
                        results.append(ScanResult(
                            file_path=str(path.relative_to(self.base_dir)),
                            report=report,
                        ))
                except Exception:
                    continue
        return sorted(results, key=lambda r: r.report.score, reverse=True)
