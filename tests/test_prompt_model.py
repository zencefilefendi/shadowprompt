from src.models.prompt import PromptEntry

def test_prompt_entry_creation():
    entry = PromptEntry(
        provider="OPENAI",
        model="ChatGPT-5",
        file_path="OPENAI/ChatGPT5-08-07-2025.mkd",
        extracted_date="2025-08-07",
        content="You are ChatGPT..."
    )
    assert entry.provider == "OPENAI"
    assert entry.model == "ChatGPT-5"
    assert entry.word_count > 0
    assert entry.hash is not None
