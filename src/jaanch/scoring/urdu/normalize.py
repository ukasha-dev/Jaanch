"""Normalise Urdu and Roman Urdu before comparing text (FR-13).

Raw word error rate counts spelling variants as mistakes ("Hoga" vs "Ho ga",
different forms of ی and ہ). Normalising first makes the metric fair.
Build on the `urdunorm` package (Apache-2.0) rather than writing every rule.
"""


def normalize_urdu(text: str) -> str:
    """Unify letter forms, strip diacritics and normalise spacing in Urdu script."""
    # TODO(v0.1, week 2): add urdunorm, then cover with tests on real examples.
    raise NotImplementedError


def normalize_roman_urdu(text: str) -> str:
    """Lowercase, then map common spelling variants (hoga/ho ga, kya/kia, hai/he)."""
    # TODO(v0.1, week 2): start with a small dict of variants and grow it from real failures.
    raise NotImplementedError
