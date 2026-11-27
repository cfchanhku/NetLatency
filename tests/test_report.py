import pytest

import i18n
from report import (
    MODE_1MIN,
    MODE_2MIN,
    MODE_MANUAL,
    aggregate_gateway_rtt,
    build_report,
    mode_duration,
)


@pytest.mark.parametrize(
    ("mode", "duration"),
    (
        (MODE_MANUAL, None),
        (MODE_1MIN, 60.0),
        (MODE_2MIN, 120.0),
    ),
)
def test_mode_duration(mode, duration):
    assert mode_duration(mode) == duration


def test_mode_duration_rejects_unknown_mode():
    with pytest.raises(ValueError):
        mode_duration("unknown")


def _report_meta():
    return {
        "version": "1.10.0",
        "mode": MODE_1MIN,
        "host": "example.com",
        "interval": 2,
        "requested_duration": 60.0,
        "actual_duration": 58.4,
        "generated_at": "2026-11-25 18:30:00.000",
        "latest": 18.346,
        "average": 12.346,
        "minimum": 2.0,
        "maximum": 20.0,
        "loss_rate": 5.26,
        "probes_total": 12,
        "probes_ok": 11,
        "ntp_successes": 2,
        "ntp_failures": 1,
        "last_hko_time": "2026-11-25 18:29:30.000",
        "hko_source_status": "stale",
    }


def _samples():
    return [
        {
            "ts_hko": "2026-11-25 18:29:32.000",
            "ts_local": "2026-11-25 18:29:32.100",
            "latest": 10.126,
            "average": 10.126,
            "min": 10.126,
            "max": 10.126,
            "loss_rate": 0.0,
            "probes_total": 1,
            "probes_ok": 1,
        },
        {
            "ts_hko": None,
            "ts_local": "2026-11-25 18:29:34.100",
            "latest": 11.5,
            "average": 10.813,
            "min": 10.126,
            "max": 11.5,
            "loss_rate": 0.0,
            "probes_total": 2,
            "probes_ok": 2,
        },
        {
            "ts_hko": "2026-11-25 18:29:36.000",
            "ts_local": "2026-11-25 18:29:36.100",
            "latest": 18.346,
            "average": 12.346,
            "min": 10.126,
            "max": 18.346,
            "loss_rate": 5.26,
            "probes_total": 3,
            "probes_ok": 2,
        },
    ]


def test_build_report_contains_summary_and_one_row_per_sample(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    text = build_report(_report_meta(), _samples())

    assert isinstance(text, str)
    assert "Network Latency Monitor" in text
    assert "1.10.0" in text
    assert i18n.t("mode_1min") in text
    assert "18.35 ms" in text
    assert "12.35 ms" in text
    assert "5.3%" in text
    assert "12 / 11" in text
    assert f"{i18n.t('report_ntp_successes')}: 2" in text
    assert f"{i18n.t('report_ntp_failures')}: 1" in text
    assert f"{i18n.t('report_duration_requested')}: 60.0 s" in text
    assert f"{i18n.t('report_duration_actual')}: 58.4 s" in text
    assert f"{i18n.t('report_minimum')}: 2.00 ms" in text
    assert f"{i18n.t('report_maximum')}: 20.00 ms" in text
    rows = [line for line in text.splitlines() if line.startswith("| 2026-")]
    assert len(rows) == 3
    assert "2026-11-25 18:29:32.000" in rows[0]
    assert "2026-11-25 18:29:34.100" in rows[1]
    assert "2026-11-25 18:29:36.000" in rows[2]


def test_build_report_empty_samples_keeps_header_and_summary(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    text = build_report(_report_meta(), [])

    assert isinstance(text, str)
    assert "No samples recorded." in text
    assert "1.10.0" in text
    assert "Summary" in text
    assert "12 / 11" in text


def test_build_report_uses_current_language(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "zh_HK")

    text = build_report(_report_meta(), [])

    assert "網絡延遲監測器" in text
    assert "記錄 1 分鐘" in text
    assert "網絡評估" in text
    assert "沒有記錄到樣本。" in text


def _lan_data():
    return {
        "gateway_ip": "192.168.1.1",
        "router": {
            "manufacturer": "Acme",
            "model": "Router X",
            "friendly_name": "Home Router",
            "source": "ssdp",
        },
        "gateway_rtt": {
            "min": 0.62,
            "avg": 0.85,
            "max": 1.4,
            "loss_pct": 0.0,
            "count": 4,
        },
        "traceroute": {
            "target": "smartplay.lcsd.gov.hk",
            "status": "ok",
            "hops": [
                {"hop": 1, "ip": "192.168.1.1", "rtts_ms": [0.8]},
                {"hop": 2, "ip": "10.0.0.1", "rtts_ms": [1.2]},
                {"hop": 3, "ip": None, "rtts_ms": []},
                {"hop": 4, "ip": "203.0.113.1", "rtts_ms": [8.4]},
            ],
        },
    }


def test_build_report_without_lan_shows_not_available(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    text = build_report(_report_meta(), _samples(), lan=None)

    assert "Local Network" in text
    assert "Local network diagnostics not available." in text


def test_build_report_includes_lan_summary_and_traceroute(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    text = build_report(_report_meta(), _samples(), _lan_data())

    assert "Local Network" in text
    assert "Gateway (Router): 192.168.1.1" in text
    assert "192.168.1.1" in text
    assert "Acme Router X (via SSDP)" in text
    assert "Gateway (Router) RTT" in text
    assert "Gateway RTT" not in text
    assert "0.62 ms" in text
    assert "0.85 ms" in text
    assert "1.40 ms" in text
    assert "0.0%" in text
    assert "10.0.0.1" in text
    assert "203.0.113.1" in text
    assert "  3  *" in text
    assert text.index("## Local Network") < text.index("## Samples")


def test_report_gateway_label_tracks_language(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")
    english = build_report(_report_meta(), _samples(), _lan_data())
    assert "Gateway (Router): 192.168.1.1" in english
    assert i18n.t("lan_gateway_rtt") in english
    assert i18n.t("report_gateway_rtt") in english
    assert i18n.t("ref_gateway_heading") in english
    assert "Gateway RTT" not in english

    monkeypatch.setattr(i18n, "_current", "zh_HK")
    chinese = build_report(_report_meta(), _samples(), _lan_data())
    assert "閘道（路由器）: 192.168.1.1" in chinese
    assert i18n.t("lan_gateway_rtt") in chinese
    assert i18n.t("report_gateway_rtt") in chinese
    assert i18n.t("ref_gateway_heading") in chinese
    assert "閘道往返時間" not in chinese


def test_build_report_includes_gateway_rtt_references_and_matching_value(
    monkeypatch,
):
    monkeypatch.setattr(i18n, "_current", "en")
    lan = _lan_data()
    lan["gateway_rtt"].update(min=8.2, avg=8.2, max=8.2)

    text = build_report(_report_meta(), _samples(), lan)
    lines = text.splitlines()

    assert "### Gateway (Router) RTT Reference" in lines
    assert "Gateway RTT" not in text
    for label in ("Excellent", "Good", "Fair", "Poor"):
        assert any(line.startswith(f"{label} — ") for line in lines)
    assert any(
        line.startswith("Fair — ")
        and "Normal for many Wi-Fi routers" in line
        and "← your 8.20 ms" in line
        for line in lines
    )
    assert (
        "The app's gateway grade is stricter than some public benchmarks "
        "because it uses a wired baseline:" in text
    )


def test_gateway_rtt_reference_appears_without_a_value(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    for lan in (None, {**_lan_data(), "gateway_rtt": {}}):
        text = build_report(_report_meta(), _samples(), lan)
        reference_block = text.split(
            "### Gateway (Router) RTT Reference", 1
        )[1]
        assert "Gateway RTT" not in text

        assert "Excellent — " in reference_block
        assert "Good — " in reference_block
        assert "Fair — " in reference_block
        assert "Poor — " in reference_block
        assert "← your " not in reference_block


def test_gateway_rtt_reference_uses_current_language():
    i18n.set_language("zh_HK")
    try:
        text = build_report(_report_meta(), _samples(), _lan_data())
    finally:
        i18n.set_language("en")

    assert "### 閘道（路由器）往返時間參考" in text
    assert "閘道往返時間" not in text
    assert "極佳 — 有線乙太網絡通常為 0.2–0.5 毫秒" in text
    assert "← 你的 0.85毫秒" in text


def test_build_report_includes_mixed_assessment(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    text = build_report(_report_meta(), _samples(), _lan_data())

    assert "## Assessment" in text
    assert "Network has significant issues" in text
    assert "### Strengths" in text
    assert "- Average WAN latency is low (12.35 ms)." in text
    assert "### Weaknesses" in text
    assert "- Probe loss is high (5.3%)." in text
    assert "### Suggestions" in text
    assert "recorded window" in text
    assert (
        text.index("## Summary")
        < text.index("## Assessment")
        < text.index("## Local Network")
        < text.index("## Samples")
    )


def test_build_report_shows_none_found_when_assessment_has_no_weaknesses(
    monkeypatch,
):
    monkeypatch.setattr(i18n, "_current", "en")
    meta = _report_meta()
    meta.update(
        {
            "average": 20.0,
            "minimum": 10.0,
            "maximum": 30.0,
            "loss_rate": 0.0,
            "probes_total": 30,
            "probes_ok": 30,
            "ntp_failures": 0,
        }
    )

    text = build_report(meta, _samples(), _lan_data())

    assert "Network looks good" in text
    assert "### Weaknesses\nNone found." in text


@pytest.mark.parametrize(
    ("status", "expected"),
    (
        ("not_run", "Traceroute not run."),
        ("timeout", "Traceroute timed out: smartplay.lcsd.gov.hk"),
    ),
)
def test_build_report_renders_traceroute_fallback(monkeypatch, status, expected):
    monkeypatch.setattr(i18n, "_current", "en")
    lan = _lan_data()
    lan["traceroute"] = {
        "target": "smartplay.lcsd.gov.hk",
        "status": status,
        "hops": [],
    }

    text = build_report(_report_meta(), [], lan)

    assert expected in text


def test_aggregate_gateway_rtt_empty_summary():
    assert aggregate_gateway_rtt([]) == {
        "min": None,
        "avg": None,
        "max": None,
        "loss_pct": 100.0,
        "count": 0,
    }


def test_aggregate_gateway_rtt_combines_probe_summaries():
    assert aggregate_gateway_rtt(
        [
            {
                "min": 0.62,
                "avg": 0.85,
                "max": 1.4,
                "loss_pct": 0.0,
                "count": 4,
            },
            {
                "min": 0.72,
                "avg": 0.95,
                "max": 1.6,
                "loss_pct": 25.0,
                "count": 4,
            },
        ]
    ) == {
        "min": 0.62,
        "avg": 0.9,
        "max": 1.6,
        "loss_pct": 12.5,
        "count": 8,
    }
