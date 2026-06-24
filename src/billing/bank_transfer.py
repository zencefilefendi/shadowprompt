"""
Manual bank-transfer (havale / EFT) payment details.

This is the zero-account payment rail: the buyer is shown the seller's bank
details plus a unique reference code, makes a transfer from their own bank, and
an admin confirms receipt — which upgrades the key's tier. No payment processor,
no card data, nothing to integrate. Works the day the product ships.

Bank details come from the environment so they are never hard-coded into the
repo. Until configured, placeholders make it obvious what to fill in.
"""

from __future__ import annotations

import os
import secrets


def bank_details() -> dict:
    """The seller's bank account, for display on the checkout panel."""
    return {
        "bank_name": os.environ.get("SHADOWPROMPT_BANK_NAME", "<BANKA ADI>"),
        "account_name": os.environ.get("SHADOWPROMPT_BANK_ACCOUNT_NAME", "<HESAP SAHİBİ>"),
        "iban": os.environ.get("SHADOWPROMPT_BANK_IBAN", "TR00 0000 0000 0000 0000 0000 00"),
        "currency": os.environ.get("SHADOWPROMPT_BANK_CURRENCY", "TRY"),
        "note": os.environ.get(
            "SHADOWPROMPT_BANK_NOTE",
            "Açıklama kısmına aşağıdaki referans kodunu yazmayı unutmayın.",
        ),
    }


def new_reference() -> str:
    """A short, human-quotable reference the buyer writes in the transfer note."""
    return "SP-" + secrets.token_hex(4).upper()
