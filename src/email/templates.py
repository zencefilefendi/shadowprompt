"""
Plain-text transactional email templates. Kept simple and dependency-free.
"""

from __future__ import annotations


def welcome(name: str, tier: str, rpm: int) -> tuple[str, str]:
    subject = "Welcome to SHADOWPROMPT"
    body = (
        f"Hi {name},\n\n"
        f"Your SHADOWPROMPT API key is ready on the '{tier}' tier "
        f"({rpm} requests/min).\n\n"
        "Quickstart:\n"
        "  curl -H \"X-SHADOWPROMPT-KEY: <your-key>\" \\\n"
        "    \"$API/search/?q=jailbreak+protection&top_k=3\"\n\n"
        "Manage your key and usage at /account.\n\n"
        "— SHADOWPROMPT"
    )
    return subject, body


def payment_receipt(name: str, plan: str, tier: str, amount_usd: int) -> tuple[str, str]:
    subject = f"Your SHADOWPROMPT receipt — {plan}"
    body = (
        f"Hi {name},\n\n"
        f"Thanks for upgrading to the {plan} plan (${amount_usd}/mo). "
        f"Your key now has '{tier}' tier limits.\n\n"
        "Manage or cancel anytime at /account.\n\n"
        "— SHADOWPROMPT"
    )
    return subject, body
