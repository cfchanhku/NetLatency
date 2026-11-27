import pytest

pytest.importorskip("_tkinter")
import app
import i18n


def test_format_gateway_line_for_unknown_gateway_and_router(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    assert app.format_gateway_line(
        None, None, i18n.t
    ) == "Gateway (Router): Unknown"
    assert app.format_gateway_line(
        "192.168.1.1",
        {"manufacturer": None, "model": None, "friendly_name": None},
        i18n.t,
    ) == "Gateway (Router): 192.168.1.1 · Unknown model"


def test_format_gateway_line_uses_router_identity(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    assert app.format_gateway_line(
        "192.168.1.1",
        {
            "manufacturer": "Acme",
            "model": "Router X",
            "friendly_name": "Living Room",
        },
        i18n.t,
    ) == "Gateway (Router): 192.168.1.1 · Acme Router X"
    assert app.format_gateway_line(
        "192.168.1.1",
        {
            "manufacturer": None,
            "model": None,
            "friendly_name": "Living Room",
        },
        i18n.t,
    ) == "Gateway (Router): 192.168.1.1 · Living Room"


def test_format_gateway_rtt_line_handles_missing_and_empty_data(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")
    expected = "Gateway (Router) RTT: No data"

    assert app.format_gateway_rtt_line(None, i18n.t) == expected
    assert app.format_gateway_rtt_line(
        {"min": None, "avg": None, "max": None, "loss_pct": 100.0, "count": 0},
        i18n.t,
    ) == expected


def test_format_gateway_rtt_line_formats_summary_values(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    assert app.format_gateway_rtt_line(
        {
            "min": 0.62,
            "avg": 0.85,
            "max": 1.4,
            "loss_pct": 0.0,
            "count": 4,
        },
        i18n.t,
    ) == (
        "Gateway (Router) RTT: 0.85 ms "
        "(min 0.62 / max 1.40, loss rate 0.0%)"
    )
