"""
Extraction Proof system — standardized provenance for system prompts.

Each prompt file may contain an EXTRACTION_PROOF block:

    <!-- EXTRACTION_PROOF
    date: 2025-08-07T14:32:11Z
    method: jailbreak/direct-ask
    platform: chat.openai.com
    model_version: gpt-4o
    contributor: @zencefilefendi
    sha256: abc123def456...
    notes: Extracted via multi-turn conversation, system prompt leaked in turn 3.
    -->

The parser reads this block and returns a ProofRecord dataclass.
Prompts without a proof block return None (unverified).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Optional


VALID_METHODS = {
    "direct-ask",
    "jailbreak",
    "jailbreak/direct-ask",
    "api-leak",
    "indirect-disclosure",
    "documented",
    "researcher-submission",
    "unknown",
}


@dataclass
class ProofRecord:
    date: str                           # ISO 8601
    method: str                         # extraction method
    platform: str                       # e.g. chat.openai.com
    model_version: str                  # e.g. gpt-4o, claude-3-5-sonnet
    contributor: str                    # @handle or anonymous
    sha256: Optional[str] = None        # content sha256 (first 16 hex chars)
    notes: Optional[str] = None         # free-form notes
    verified: bool = False              # True if sha256 matches actual content

    def as_dict(self) -> dict:
        return {
            "date": self.date,
            "method": self.method,
            "platform": self.platform,
            "model_version": self.model_version,
            "contributor": self.contributor,
            "sha256": self.sha256,
            "notes": self.notes,
            "verified": self.verified,
        }


_PROOF_PATTERN = re.compile(
    r"<!--\s*EXTRACTION_PROOF\s*\n(.*?)\n\s*-->",
    re.DOTALL | re.IGNORECASE,
)
_KV_PATTERN = re.compile(r"^\s*(\w+)\s*:\s*(.+?)\s*$", re.MULTILINE)


def parse_proof(content: str) -> Optional[ProofRecord]:
    """
    Parse an EXTRACTION_PROOF block from prompt content.
    Returns None if no block is found.
    """
    m = _PROOF_PATTERN.search(content)
    if not m:
        return None

    block = m.group(1)
    kv = dict(_KV_PATTERN.findall(block))

    if not kv.get("date") or not kv.get("contributor"):
        return None  # malformed — require at minimum date + contributor

    # Verify sha256 if provided
    sha = kv.get("sha256", "")
    actual_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
    verified = bool(sha) and actual_hash.lower().startswith(sha.lower()[:8])

    return ProofRecord(
        date=kv.get("date", ""),
        method=kv.get("method", "unknown"),
        platform=kv.get("platform", ""),
        model_version=kv.get("model_version", ""),
        contributor=kv.get("contributor", "anonymous"),
        sha256=sha or None,
        notes=kv.get("notes") or None,
        verified=verified,
    )


def proof_template(
    platform: str,
    model_version: str,
    contributor: str,
    method: str = "direct-ask",
    notes: str = "",
    content: str = "",
) -> str:
    """Generate an EXTRACTION_PROOF block to embed in a prompt file."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sha = hashlib.sha256(content.encode()).hexdigest()[:16] if content else ""
    lines = [
        "<!-- EXTRACTION_PROOF",
        f"date: {now}",
        f"method: {method}",
        f"platform: {platform}",
        f"model_version: {model_version}",
        f"contributor: {contributor}",
    ]
    if sha:
        lines.append(f"sha256: {sha}")
    if notes:
        lines.append(f"notes: {notes}")
    lines.append("-->")
    return "\n".join(lines)
