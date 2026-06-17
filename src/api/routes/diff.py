from fastapi import APIRouter
from pydantic import BaseModel
from src.diff.prompt_diff import diff_prompts

router = APIRouter()


class DiffRequest(BaseModel):
    old_content: str
    new_content: str


@router.post("/")
def compare_prompts(req: DiffRequest):
    result = diff_prompts(req.old_content, req.new_content)
    return {
        "added_lines": result.added_lines,
        "removed_lines": result.removed_lines,
        "severity_score": round(result.severity_score, 4),
        "added_text": result.added_text[:500],
        "removed_text": result.removed_text[:500],
        "unified_diff": result.unified_diff[:2000],
    }
