import tkinter as tk

import pytest

import i18n
import report


def _report_meta():
    return {
        "mode": report.MODE_MANUAL,
        "host": "example.com",
        "interval": 2,
    }


def test_rtt_benchmark_data_has_four_unique_rows():
    assert len(report.RTT_BENCHMARKS) == 4
    assert all(
        set(benchmark)
        == {"range_key", "rating_key", "detail_key"}
        for benchmark in report.RTT_BENCHMARKS
    )
    range_keys = [row["range_key"] for row in report.RTT_BENCHMARKS]
    assert len(range_keys) == len(set(range_keys))


def test_report_renders_general_rtt_benchmarks(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")

    text = report.build_report(_report_meta(), [])

    assert i18n.t("rtt_benchmarks_title") in text
    for benchmark in report.RTT_BENCHMARKS:
        assert i18n.t(benchmark["range_key"]) in text
        assert i18n.t(benchmark["rating_key"]) in text
        assert i18n.t(benchmark["detail_key"]) in text
    assert i18n.t("rtt_benchmarks_footer") in text
    assert i18n.t("rtt_benchmarks_hk_note") in text
    assert text.index(i18n.t("section_assessment")) < text.index(
        i18n.t("rtt_benchmarks_title")
    )
    assert text.index(i18n.t("rtt_benchmarks_title")) < text.index(
        i18n.t("report_samples")
    )


def test_report_renders_benchmarks_in_traditional_chinese():
    original_language = i18n.get_language()
    try:
        i18n.set_language("zh_HK")
        text = report.build_report(_report_meta(), [])
        assert i18n.t("rtt_benchmarks_title") in text
        assert i18n.t("rtt_detail_poor") in text
    finally:
        i18n.set_language(original_language)


def test_help_renders_rtt_benchmarks_when_tk_is_available():
    from app import LatencyApp

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk is unavailable in this environment: {exc}")

    original_language = i18n.get_language()
    try:
        i18n.set_language("en")
        widget = tk.Text(root)
        app = LatencyApp.__new__(LatencyApp)
        app.root = root
        app._render_help_text(widget)
        help_text = widget.get("1.0", "end")
        assert i18n.t("help_time_title") in help_text
        assert i18n.t("help_time_body") in help_text
        assert "visual emphasis only" in help_text
        assert i18n.t("help_request_path_title") in help_text
        assert i18n.t("help_request_path_body") in help_text
        assert "RTT_wan = RTT_site - RTT_router" in help_text
        assert "RTT/2" in help_text
        assert "10 s ICMP RTT" in help_text
        assert i18n.t("help_caveat_body") in help_text
        assert i18n.t("rtt_benchmarks_title") in help_text
        for benchmark in report.RTT_BENCHMARKS:
            assert i18n.t(benchmark["range_key"]) in help_text
        assert i18n.t("rtt_benchmarks_footer") in help_text
        assert i18n.t("rtt_benchmarks_hk_note") in help_text

        i18n.set_language("zh_HK")
        app._render_help_text(widget)
        help_text = widget.get("1.0", "end")
        assert i18n.t("help_time_title") in help_text
        assert i18n.t("help_time_body") in help_text
        assert "只作視覺強調" in help_text
        assert i18n.t("help_request_path_title") in help_text
        assert i18n.t("help_request_path_body") in help_text
        assert "RTT_wan = RTT_site - RTT_router" in help_text
        assert "RTT/2" in help_text
        assert "10 秒" in help_text
        assert i18n.t("help_caveat_body") in help_text
        assert i18n.t("rtt_benchmarks_title") in help_text
        assert i18n.t("rtt_detail_poor") in help_text
    finally:
        i18n.set_language(original_language)
        root.destroy()
