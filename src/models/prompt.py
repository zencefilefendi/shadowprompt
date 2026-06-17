import hashlib
from dataclasses import dataclass
from typing import Optional


@dataclass
class PromptEntry:
    provider: str
    model: str
    file_path: str
    extracted_date: str
    content: str
    notes: Optional[str] = None

    @property
    def word_count(self) -> int:
        return len(self.content.split())

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]
