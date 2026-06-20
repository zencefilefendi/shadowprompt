from src.parsers.file_parser import parse_prompt_file
from src.paths import PROJECT_ROOT

BASE = str(PROJECT_ROOT)


def test_parse_openai_file():
    result = parse_prompt_file("OPENAI/ChatGPT5-08-07-2025.mkd", base_dir=BASE)
    assert result.provider == "OPENAI"
    assert len(result.content) > 100


def test_parse_infers_date_from_filename():
    result = parse_prompt_file("OPENAI/ChatGPT5-08-07-2025.mkd", base_dir=BASE)
    assert result.extracted_date == "2025-08-07"


def test_parse_infers_provider():
    result = parse_prompt_file("ANTHROPIC/Claude_4.txt", base_dir=BASE)
    assert result.provider == "ANTHROPIC"
