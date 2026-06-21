"""
Transactional email (v4.4): pluggable provider + templates + billing receipt.
"""

import pytest

from src.email import provider as mail
from src.email import templates


# ── Provider selection ──────────────────────────────────────────────────────────

def test_default_is_stub(monkeypatch):
    monkeypatch.delenv(mail.ENV_MODE, raising=False)
    monkeypatch.delenv(mail.ENV_SMTP_HOST, raising=False)
    assert mail.get_mailer().mailer_id == "stub"


def test_console_mode(monkeypatch):
    monkeypatch.delenv(mail.ENV_SMTP_HOST, raising=False)
    monkeypatch.setenv(mail.ENV_MODE, "console")
    assert mail.get_mailer().mailer_id == "console"


def test_smtp_when_host_set(monkeypatch):
    monkeypatch.setenv(mail.ENV_SMTP_HOST, "smtp.example.com")
    assert mail.get_mailer().mailer_id == "smtp"


def test_stub_records_sent():
    m = mail.StubMailer()
    assert m.send("a@b.com", "Hi", "body") is True
    assert m.sent[0]["to"] == "a@b.com"


def test_send_empty_recipient_is_false():
    assert mail.send("", "s", "b") is False


def test_send_never_raises(monkeypatch):
    class _Boom:
        mailer_id = "boom"
        def send(self, *a):
            raise RuntimeError("smtp down")
    monkeypatch.setattr(mail, "get_mailer", lambda: _Boom())
    assert mail.send("x@y.com", "s", "b") is False   # swallowed


# ── Templates ───────────────────────────────────────────────────────────────────

def test_welcome_template():
    subject, body = templates.welcome("Ada", "free", 60)
    assert "Welcome" in subject
    assert "Ada" in body
    assert "free" in body


def test_receipt_template():
    subject, body = templates.payment_receipt("Ada", "Research", "research", 29)
    assert "Research" in subject
    assert "$29" in body


# ── Billing receipt wiring ──────────────────────────────────────────────────────

def test_fulfill_sends_receipt_when_email_present(tmp_path, monkeypatch):
    from src.auth import keys
    from src.billing import service, store
    monkeypatch.setattr(keys, "DB_PATH", tmp_path / "auth.db")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "billing.db")
    keys._init_db(); store._init_db()

    sent = []
    monkeypatch.setattr(mail, "get_mailer", lambda: type("M", (), {
        "mailer_id": "test", "send": lambda self, to, s, b: sent.append(to) or True})())

    raw, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/x", email="buyer@example.com")
    service.fulfill(out["session_id"])
    assert sent == ["buyer@example.com"]


def test_fulfill_no_email_no_send(tmp_path, monkeypatch):
    from src.auth import keys
    from src.billing import service, store
    monkeypatch.setattr(keys, "DB_PATH", tmp_path / "auth.db")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "billing.db")
    keys._init_db(); store._init_db()

    sent = []
    monkeypatch.setattr(mail, "get_mailer", lambda: type("M", (), {
        "mailer_id": "test", "send": lambda self, to, s, b: sent.append(to) or True})())

    raw, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/x")  # no email
    service.fulfill(out["session_id"])
    assert sent == []
