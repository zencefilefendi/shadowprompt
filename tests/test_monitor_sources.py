"""
Config-driven monitor sources (src/monitor/sources.py).

Network is monkeypatched (_fetch + _robots_allowed) so tests are offline.
"""

import json

import pytest

from src.monitor import sources as S
from src.monitor.scraper import ScraperError


def _scraper(provider, srcs, monkeypatch, fetched: dict):
    sc = S.GenericConfigScraper(provider, srcs)
    monkeypatch.setattr(sc, "_robots_allowed", lambda url: True)
    monkeypatch.setattr(sc, "_fetch", lambda url: fetched[url])
    return sc


def test_raw_mode_returns_content(monkeypatch):
    src = S.ConfigSource("OPENAI", "GPT-5", "https://x/raw.txt", mode="raw")
    sc = _scraper("OPENAI", [src], monkeypatch, {"https://x/raw.txt": "SYSTEM PROMPT TEXT"})
    out = sc.scrape_all()
    assert len(out) == 1
    assert out[0].provider == "OPENAI"
    assert out[0].model == "GPT-5"
    assert out[0].content == "SYSTEM PROMPT TEXT"


def test_json_mode_extracts_nested(monkeypatch):
    src = S.ConfigSource("ACME", "M", "https://x/api.json", mode="json", selector="data.system_prompt")
    body = json.dumps({"data": {"system_prompt": "hello from json"}})
    sc = _scraper("ACME", [src], monkeypatch, {"https://x/api.json": body})
    out = sc.scrape_all()
    assert out[0].content == "hello from json"


def test_json_mode_list_index(monkeypatch):
    src = S.ConfigSource("ACME", "M", "https://x/a.json", mode="json", selector="items.0.text")
    body = json.dumps({"items": [{"text": "first"}, {"text": "second"}]})
    sc = _scraper("ACME", [src], monkeypatch, {"https://x/a.json": body})
    assert sc.scrape_all()[0].content == "first"


def test_regex_mode_extracts_group(monkeypatch):
    src = S.ConfigSource("ACME", "M", "https://x/p", mode="regex", selector=r"<pre>(.*?)</pre>")
    sc = _scraper("ACME", [src], monkeypatch, {"https://x/p": "junk <pre>THE PROMPT</pre> more"})
    assert sc.scrape_all()[0].content == "THE PROMPT"


def test_regex_no_match_skips(monkeypatch):
    src = S.ConfigSource("ACME", "M", "https://x/p", mode="regex", selector=r"<pre>(.*?)</pre>")
    sc = _scraper("ACME", [src], monkeypatch, {"https://x/p": "no match here"})
    assert sc.scrape_all() == []   # ScraperError → skipped, not crashed


def test_load_sources_parses_json(tmp_path):
    cfg = tmp_path / "sources.json"
    cfg.write_text(json.dumps([
        {"provider": "OPENAI", "model": "GPT-5", "url": "https://x/1.txt", "mode": "raw"},
        {"provider": "ANTHROPIC", "model": "Claude", "url": "https://x/2.json", "mode": "json", "selector": "p"},
    ]))
    srcs = S.load_sources(cfg)
    assert len(srcs) == 2
    assert srcs[1].mode == "json"
    assert srcs[1].selector == "p"


def test_load_sources_missing_returns_empty(tmp_path):
    assert S.load_sources(tmp_path / "nope.json") == []


def test_load_sources_invalid_mode_raises(tmp_path):
    cfg = tmp_path / "bad.json"
    cfg.write_text(json.dumps([{"provider": "X", "model": "M", "url": "u", "mode": "telepathy"}]))
    with pytest.raises(ValueError):
        S.load_sources(cfg)


def test_build_scrapers_groups_by_provider():
    srcs = [
        S.ConfigSource("OPENAI", "A", "u1"),
        S.ConfigSource("OPENAI", "B", "u2"),
        S.ConfigSource("ANTHROPIC", "C", "u3"),
    ]
    scrapers = S.build_scrapers(srcs)
    assert len(scrapers) == 2
    counts = {s.provider: len(s.targets()) for s in scrapers}
    assert counts["OPENAI"] == 2
    assert counts["ANTHROPIC"] == 1
