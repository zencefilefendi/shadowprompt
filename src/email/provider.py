"""
Pluggable transactional email.

Same optional-dependency pattern as billing/embedder: a `StubMailer` (default,
records nothing externally), a `ConsoleMailer` (logs the message — handy in dev),
and an `SMTPMailer` (real delivery via stdlib smtplib when SMTP env vars are set).

`get_mailer()` resolves by env:
  - SHADOWPROMPT_SMTP_HOST set      → SMTPMailer
  - SHADOWPROMPT_EMAIL=console      → ConsoleMailer
  - otherwise                       → StubMailer

`send()` never raises into the caller — a mail failure must not break a checkout
or a registration.
"""

from __future__ import annotations

import os
import smtplib
from dataclasses import dataclass, field
from email.message import EmailMessage

from src.observability.logging import get_logger

_log = get_logger("shadowprompt.email")

ENV_MODE = "SHADOWPROMPT_EMAIL"
ENV_FROM = "SHADOWPROMPT_EMAIL_FROM"
ENV_SMTP_HOST = "SHADOWPROMPT_SMTP_HOST"
ENV_SMTP_PORT = "SHADOWPROMPT_SMTP_PORT"
ENV_SMTP_USER = "SHADOWPROMPT_SMTP_USER"
ENV_SMTP_PASS = "SHADOWPROMPT_SMTP_PASS"

DEFAULT_FROM = "SHADOWPROMPT <no-reply@shadowprompt.local>"


@dataclass
class StubMailer:
    """No-op mailer (default). Useful when email isn't configured."""
    mailer_id: str = "stub"
    sent: list = field(default_factory=list)

    def send(self, to: str, subject: str, body: str) -> bool:
        self.sent.append({"to": to, "subject": subject, "body": body})
        return True


@dataclass
class ConsoleMailer:
    """Logs the message instead of delivering — for local development."""
    mailer_id: str = "console"
    sent: list = field(default_factory=list)

    def send(self, to: str, subject: str, body: str) -> bool:
        self.sent.append({"to": to, "subject": subject, "body": body})
        _log.info("email_console", extra={"to": to, "subject": subject})
        print(f"\n[email→{to}] {subject}\n{body}\n")
        return True


class SMTPMailer:
    """Real delivery via stdlib smtplib (STARTTLS)."""
    mailer_id = "smtp"

    def __init__(self, host: str, port: int, user: str | None, password: str | None, sender: str):
        self._host, self._port = host, port
        self._user, self._password = user, password
        self._from = sender

    def send(self, to: str, subject: str, body: str) -> bool:
        try:
            msg = EmailMessage()
            msg["From"] = self._from
            msg["To"] = to
            msg["Subject"] = subject
            msg.set_content(body)
            with smtplib.SMTP(self._host, self._port, timeout=10) as s:
                s.starttls()
                if self._user:
                    s.login(self._user, self._password or "")
                s.send_message(msg)
            return True
        except Exception as e:
            _log.warning("email_send_failed", extra={"to": to, "reason": str(e)})
            return False


def get_mailer():
    """Resolve the configured mailer. Never raises."""
    sender = os.environ.get(ENV_FROM, DEFAULT_FROM)
    host = os.environ.get(ENV_SMTP_HOST)
    if host:
        try:
            return SMTPMailer(
                host=host,
                port=int(os.environ.get(ENV_SMTP_PORT, "587")),
                user=os.environ.get(ENV_SMTP_USER),
                password=os.environ.get(ENV_SMTP_PASS),
                sender=sender,
            )
        except Exception as e:
            _log.warning("email_fallback", extra={"reason": str(e)})
    if os.environ.get(ENV_MODE, "").lower() == "console":
        return ConsoleMailer()
    return StubMailer()


def send(to: str, subject: str, body: str) -> bool:
    """Convenience: resolve a mailer and send. Returns False on any failure."""
    if not to:
        return False
    try:
        return get_mailer().send(to, subject, body)
    except Exception as e:
        _log.warning("email_error", extra={"reason": str(e)})
        return False
