from fastapi import APIRouter, HTTPException
from pathlib import Path
from src.parsers.file_parser import parse_prompt_file

router = APIRouter()

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}
BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")


@router.get("/")
def list_prompts():
    results = []
    for suffix in ("*.txt", "*.md", "*.mkd"):
        for path in BASE.rglob(suffix):
            if path.parts[len(BASE.parts)] in PROVIDER_DIRS:
                try:
                    entry = parse_prompt_file(str(path.relative_to(BASE)), str(BASE))
                    results.append({
                        "provider": entry.provider,
                        "model": entry.model,
                        "file_path": entry.file_path,
                        "extracted_date": entry.extracted_date,
                        "word_count": entry.word_count,
                        "hash": entry.hash,
                    })
                except Exception:
                    continue
    return results


@router.get("/{provider}/{filename:path}")
def get_prompt(provider: str, filename: str):
    if provider.upper() not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail="Provider not found")
    path = BASE / provider / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Prompt not found")
    entry = parse_prompt_file(f"{provider}/{filename}", str(BASE))
    return {
        "content": entry.content,
        "meta": {
            "provider": entry.provider,
            "model": entry.model,
            "extracted_date": entry.extracted_date,
            "word_count": entry.word_count,
            "hash": entry.hash,
        },
    }
