import re
from pathlib import Path
from src.models.prompt import PromptEntry

DATE_PATTERN = re.compile(r"(\d{2})-(\d{2})-(\d{4})")


def parse_prompt_file(relative_path: str, base_dir: str = ".") -> PromptEntry:
    path = Path(base_dir) / relative_path
    parts = Path(relative_path).parts
    provider = parts[0] if len(parts) >= 2 else "UNKNOWN"
    filename = Path(relative_path).stem

    content = path.read_text(encoding="utf-8", errors="replace")

    # Date: MM-DD-YYYY → YYYY-MM-DD
    date_match = DATE_PATTERN.search(filename)
    extracted_date = ""
    if date_match:
        mm, dd, yyyy = date_match.groups()
        extracted_date = f"{yyyy}-{mm}-{dd}"

    # Model name: strip date chunks, underscores, dashes
    model = DATE_PATTERN.sub("", filename).strip("-_").replace("_", " ").replace("-", " ").strip()

    return PromptEntry(
        provider=provider,
        model=model,
        file_path=relative_path,
        extracted_date=extracted_date,
        content=content,
    )
