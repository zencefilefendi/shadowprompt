from src.diff.version_tracker import VersionTracker


def test_tracker_records_new_version():
    tracker = VersionTracker(db_path=":memory:")
    tracker.record("OPENAI/ChatGPT5.txt", "content v1", "2025-08-07")
    tracker.record("OPENAI/ChatGPT5.txt", "content v2", "2025-09-01")
    history = tracker.get_history("OPENAI/ChatGPT5.txt")
    assert len(history) == 2


def test_tracker_deduplicates_identical_content():
    tracker = VersionTracker(db_path=":memory:")
    tracker.record("OPENAI/ChatGPT5.txt", "same content", "2025-08-07")
    tracker.record("OPENAI/ChatGPT5.txt", "same content", "2025-08-08")
    history = tracker.get_history("OPENAI/ChatGPT5.txt")
    assert len(history) == 1


def test_tracker_different_files_independent():
    tracker = VersionTracker(db_path=":memory:")
    tracker.record("OPENAI/ChatGPT5.txt", "openai content", "2025-08-07")
    tracker.record("ANTHROPIC/Claude.txt", "anthropic content", "2025-08-07")
    assert len(tracker.get_history("OPENAI/ChatGPT5.txt")) == 1
    assert len(tracker.get_history("ANTHROPIC/Claude.txt")) == 1
