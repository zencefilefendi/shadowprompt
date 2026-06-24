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


def payment_receipt(name: str, plan: str, tier: str, amount: int,
                    currency: str = "USD") -> tuple[str, str]:
    # Render the price with the right symbol: $ for USD, else "<amount> CUR".
    price = f"${amount}" if currency.upper() == "USD" else f"{amount} {currency.upper()}"
    subject = f"Your SHADOWPROMPT receipt — {plan}"
    body = (
        f"Hi {name},\n\n"
        f"Thanks for upgrading to the {plan} plan ({price}/mo). "
        f"Your key now has '{tier}' tier limits.\n\n"
        "Manage or cancel anytime at /account.\n\n"
        "— SHADOWPROMPT"
    )
    return subject, body
