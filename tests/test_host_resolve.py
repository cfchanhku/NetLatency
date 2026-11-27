import pytest

from monitor import resolve_host, validate_interval


def test_resolve_host_alias_and_whitespace():
    assert resolve_host("SmartPlay") == "smartplay.lcsd.gov.hk"
    assert resolve_host("  SmartPlay  ") == "smartplay.lcsd.gov.hk"


def test_resolve_host_numeric_shortcut_and_whitespace():
    assert resolve_host("1") == "smartplay.lcsd.gov.hk"
    assert resolve_host(" 1 ") == "smartplay.lcsd.gov.hk"


def test_lowercase_smartplay_is_not_a_shortcut():
    with pytest.raises(ValueError, match="invalid host"):
        resolve_host("smartplay")


@pytest.mark.parametrize(
    ("raw", "expected"),
    (
        ("example.com", "example.com"),
        ("https://example.com/path?q=1", "example.com"),
        ("HTTP://Example.COM/", "example.com"),
        ("localhost", "localhost"),
    ),
)
def test_resolve_host_normalizes_domains(raw, expected):
    assert resolve_host(raw) == expected


@pytest.mark.parametrize(
    ("raw", "message"),
    (
        ("", "empty host"),
        ("not_a_domain", "invalid host"),
    ),
)
def test_resolve_host_rejects_invalid_values(raw, message):
    with pytest.raises(ValueError, match=message):
        resolve_host(raw)


@pytest.mark.parametrize(("raw", "expected"), (("2", 2), ("10", 10)))
def test_validate_interval_accepts_bounds(raw, expected):
    assert validate_interval(raw) == expected


@pytest.mark.parametrize(
    ("raw",),
    (("0",), ("1",), ("11",), ("abc",), ("2.5",)),
)
def test_validate_interval_rejects_invalid_values(raw):
    with pytest.raises(ValueError, match="invalid interval"):
        validate_interval(raw)
