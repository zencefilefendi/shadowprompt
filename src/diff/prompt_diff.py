import difflib
from dataclasses import dataclass


@dataclass
class DiffResult:
    added_lines: int
    removed_lines: int
    added_text: str
    removed_text: str
    severity_score: float  # 0.0 = identical, 1.0 = completely different
    unified_diff: str


def diff_prompts(old: str, new: str) -> DiffResult:
    old_lines = old.splitlines(keepends=True)
    new_lines = new.splitlines(keepends=True)

    added, removed = 0, 0
    added_text_parts, removed_text_parts = [], []
    unified = []

    for line in difflib.unified_diff(old_lines, new_lines, lineterm=""):
        unified.append(line)
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
            added_text_parts.append(line[1:].strip())
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
            removed_text_parts.append(line[1:].strip())

    total = len(old_lines) + len(new_lines) or 1
    severity = min((added + removed) / total, 1.0)

    return DiffResult(
        added_lines=added,
        removed_lines=removed,
        added_text=" ".join(added_text_parts),
        removed_text=" ".join(removed_text_parts),
        severity_score=severity,
        unified_diff="".join(unified),
    )
