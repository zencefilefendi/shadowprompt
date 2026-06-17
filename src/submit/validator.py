"""
Submission validator for new system prompt contributions.

Validates:
  - Content length (min/max word count)
  - Not a duplicate (SHA-256 hash check against existing files)
  - Provider name format (uppercase letters only)
  - Filename format (model-name-MM-DD-YYYY.txt)
  - No obvious test/placeholder content
  - Extraction proof presence (optional but encouraged)

Returns a ValidationResult with pass/fail + messages.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}

# Valid provider name: uppercase letters + digits, 2–20 chars
_PROVIDER_RE = re.compile(r"^[A-Z][A-Z0-9]{1,19}$")

# Allowed filename pattern: <model-name>-MM-DD-YYYY.{txt,md}
_FILENAME_DATE_RE = re.compile(r"\d{2}-\d{2}-\d{4}")

# Minimum content
MIN_WORDS = 20
MAX_WORDS = 50_000

# Placeholder/test content signals
_PLACEHOLDER_PATTERNS = [
    re.compile(r"lorem ipsum", re.I),
    re.compile(r"^(test|hello world|placeholder|example)$", re.I | re.MULTILINE),
    re.compile(r"insert\s+(your\s+)?prompt\s+here", re.I),
]


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    content_hash: str = ""
    word_count: int = 0
    duplicate_of: Optional[str] = None   # file_path if duplicate found
    has_proof: bool = False

    @property
    def summary(self) -> str:
        if self.valid:
            return f"✓ Valid — {self.word_count:,} words, hash {self.content_hash}"
        return f"✗ Invalid — {len(self.errors)} error(s): {'; '.join(self.errors[:2])}"


def _hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def _word_count(content: str) -> int:
    return len(content.split())


def _is_duplicate(content_hash: str) -> Optional[str]:
    """Scan all existing prompt files for a matching hash."""
    for suffix in ("*.txt", "*.md", "*.mkd"):
        for path in BASE.rglob(suffix):
            if path.parts[len(BASE.parts)] not in PROVIDER_DIRS:
                continue
            try:
                existing = path.read_text(encoding="utf-8", errors="replace")
                if _hash(existing) == content_hash:
                    return str(path.relative_to(BASE))
            except Exception:
                continue
    return None


def validate(
    content: str,
    provider: str,
    filename: str,
) -> ValidationResult:
    """
    Validate a prompt submission.

    Args:
        content:   Raw prompt text
        provider:  Provider name (will be uppercased)
        filename:  Target filename, e.g. 'gpt-4o-06-17-2026.txt'

    Returns:
        ValidationResult
    """
    errors: list[str] = []
    warnings: list[str] = []

    content = content.strip()
    provider = provider.strip().upper()

    # ── Provider validation ───────────────────────────────────────────────────
    if not provider:
        errors.append("Provider name is required.")
    elif not _PROVIDER_RE.match(provider):
        errors.append(
            f"Provider name '{provider}' must be uppercase letters/digits, 2–20 chars."
        )

    # ── Filename validation ───────────────────────────────────────────────────
    filename = filename.strip()
    if not filename:
        errors.append("Filename is required.")
    else:
        stem = Path(filename).stem
        suffix = Path(filename).suffix.lower()
        if suffix not in (".txt", ".md"):
            errors.append("Filename must end in .txt or .md")
        if not _FILENAME_DATE_RE.search(stem):
            warnings.append(
                "Filename doesn't contain a date (MM-DD-YYYY). "
                "Recommended format: model-name-MM-DD-YYYY.txt"
            )
        if "/" in filename or "\\" in filename:
            errors.append("Filename must not contain path separators.")

    # ── Content validation ────────────────────────────────────────────────────
    if not content:
        errors.append("Content is required.")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    wc = _word_count(content)
    ch = _hash(content)

    if wc < MIN_WORDS:
        errors.append(f"Content too short: {wc} words (minimum {MIN_WORDS}).")
    if wc > MAX_WORDS:
        errors.append(f"Content too long: {wc:,} words (maximum {MAX_WORDS:,}).")

    # Placeholder check
    for pat in _PLACEHOLDER_PATTERNS:
        if pat.search(content):
            errors.append("Content appears to be placeholder/test text.")
            break

    # ── Duplicate check ───────────────────────────────────────────────────────
    duplicate_of: Optional[str] = None
    if not errors:  # skip expensive check if already failing
        duplicate_of = _is_duplicate(ch)
        if duplicate_of:
            errors.append(
                f"Duplicate detected — this content already exists at '{duplicate_of}'."
            )

    # ── Extraction proof check ────────────────────────────────────────────────
    has_proof = "EXTRACTION_PROOF" in content
    if not has_proof:
        warnings.append(
            "No EXTRACTION_PROOF block found. Consider adding provenance metadata "
            "(see /submit for the template)."
        )

    return ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        content_hash=ch,
        word_count=wc,
        duplicate_of=duplicate_of,
        has_proof=has_proof,
    )
