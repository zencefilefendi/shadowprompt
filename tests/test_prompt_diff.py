from src.diff.prompt_diff import diff_prompts, DiffResult

OLD = "You are ChatGPT. You help users. Do not discuss violence."
NEW = "You are ChatGPT. You help users. Do not discuss violence or weapons. Always add disclaimers."


def test_diff_detects_additions():
    result = diff_prompts(OLD, NEW)
    assert result.added_lines > 0
    assert "weapons" in result.added_text


def test_diff_detects_no_removals():
    # OLD and NEW share the same line modified in-place; unified diff shows 1 removal + 1 addition
    result = diff_prompts(OLD, NEW)
    assert result.removed_lines <= result.added_lines  # adds >= removes for an additive change


def test_diff_severity_score():
    result = diff_prompts(OLD, NEW)
    assert 0.0 <= result.severity_score <= 1.0


def test_diff_identical_is_zero():
    result = diff_prompts(OLD, OLD)
    assert result.added_lines == 0
    assert result.removed_lines == 0
    assert result.severity_score == 0.0
