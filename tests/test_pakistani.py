import pytest

from jaanch.scoring.urdu.pakistani import is_valid_cnic, normalize_pk_phone


@pytest.mark.parametrize("value", ["35202-1234567-1", "3520212345671"])
def test_valid_cnic(value: str) -> None:
    assert is_valid_cnic(value)


@pytest.mark.parametrize("value", ["35202-1234567", "35202-123456-71", "abc", ""])
def test_invalid_cnic(value: str) -> None:
    assert not is_valid_cnic(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0300-1234567", "03001234567"),
        ("+92 300 1234567", "03001234567"),
        ("923001234567", "03001234567"),
        ("051-1234567", None),
    ],
)
def test_normalize_pk_phone(value: str, expected: str | None) -> None:
    assert normalize_pk_phone(value) == expected
