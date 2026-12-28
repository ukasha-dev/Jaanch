"""Parsers for Pakistani details the agent must get exactly right (FR-12)."""

import re

CNIC_PATTERN = re.compile(r"^\d{5}-\d{7}-\d$")


def is_valid_cnic(value: str) -> bool:
    """A CNIC is 13 digits, usually written 12345-1234567-1."""
    digits = re.sub(r"\D", "", value)
    return len(digits) == 13 and (CNIC_PATTERN.match(value) is not None or value == digits)


def parse_pkr(text: str) -> int | None:
    """Extract a rupee amount from text, e.g. "Rs. 4,750", "2 lakh", "ڈیڑھ ہزار".

    Returns the amount in rupees, or None if no amount is found.
    """
    # TODO(v0.1, week 2): digits with commas, lakh/crore, and the Urdu fraction words
    # سوا (x1.25), ڈیڑھ (1.5), ڈھائی (2.5), پونے (x-0.25). Ask 2-3 Urdu speakers to review.
    raise NotImplementedError


def normalize_pk_phone(value: str) -> str | None:
    """Return a mobile number as 03XXXXXXXXX, accepting +92 and spaced/dashed forms."""
    digits = re.sub(r"\D", "", value)
    if digits.startswith("92") and len(digits) == 12:
        digits = "0" + digits[2:]
    if len(digits) == 11 and digits.startswith("03"):
        return digits
    return None
