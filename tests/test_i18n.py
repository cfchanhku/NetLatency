import pytest

import i18n


@pytest.fixture(autouse=True)
def restore_language():
    original = i18n._current
    yield
    i18n._current = original


def test_translation_keys_match():
    assert set(i18n.TRANSLATIONS["en"]) == set(i18n.TRANSLATIONS["zh_HK"])
    assert "host_placeholder" not in i18n.TRANSLATIONS["en"]


def test_language_toggle_and_gateway_labels():
    english = i18n.TRANSLATIONS["en"]
    chinese = i18n.TRANSLATIONS["zh_HK"]

    assert english["lang_btn_to_zh"] == "繁體中文 (Trad. Chi)"
    assert english["lang_btn_to_en"] == "English (英文)"
    assert chinese["lang_btn_to_zh"] == english["lang_btn_to_zh"]
    assert chinese["lang_btn_to_en"] == english["lang_btn_to_en"]
    assert english["lan_gateway"] == "Gateway (Router)"
    assert chinese["lan_gateway"] == "閘道（路由器）"
    assert "language_switch_to_zh_hk" not in english
    assert "language_switch_to_en" not in english


def test_empty_host_dialog_translations_exist_in_both_languages():
    required_keys = {"empty_host_title", "empty_host_body", "ok"}

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_scheduled_click_translations_exist_in_both_languages():
    required_keys = {
        "scheduled_click_title",
        "scheduled_click_preset_time",
        "scheduled_click_time_hint",
        "scheduled_click_select_area",
        "scheduled_click_arm",
        "scheduled_click_cancel",
        "scheduled_click_test",
        "scheduled_click_syncing",
        "scheduled_click_idle",
        "scheduled_click_armed",
        "scheduled_click_triggered",
        "scheduled_click_tested",
        "scheduled_click_invalid_time",
        "scheduled_click_no_area",
        "scheduled_click_hko_not_synced",
        "scheduled_click_error",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)

    assert i18n.TRANSLATIONS["en"]["scheduled_click_title"] == (
        "Part II - Scheduled Click"
    )
    assert i18n.TRANSLATIONS["zh_HK"]["scheduled_click_title"] == (
        "第二部分 - 定時點擊"
    )
    assert i18n.TRANSLATIONS["en"]["scheduled_click_arm"] == (
        "Schedule start"
    )
    assert i18n.TRANSLATIONS["zh_HK"]["scheduled_click_arm"] == "排程開始"
    assert i18n.TRANSLATIONS["en"]["stop_button"] == "Stop"
    assert i18n.TRANSLATIONS["zh_HK"]["stop_button"] == "停止"
    assert (
        i18n.TRANSLATIONS["en"]["scheduled_click_select_area"]
        == "Select Area"
    )
    assert (
        i18n.TRANSLATIONS["zh_HK"]["scheduled_click_select_area"]
        == "選擇範圍"
    )
    assert i18n.TRANSLATIONS["en"]["scheduled_click_cancel"] == "Cancel"
    assert i18n.TRANSLATIONS["zh_HK"]["scheduled_click_cancel"] == "取消"
    assert i18n.t("scheduled_click_error").format(error="access denied")
    i18n.set_language("zh_HK")
    assert i18n.t("scheduled_click_error").format(error="拒絕存取")


def test_part_i_header_translations_exist():
    assert i18n.TRANSLATIONS["en"]["part_i_title"] == (
        "Part I - Network Latency Test"
    )
    assert i18n.TRANSLATIONS["zh_HK"]["part_i_title"] == (
        "第一部分 - 網絡延遲測試"
    )


def test_translations_have_no_empty_strings():
    for translations in i18n.TRANSLATIONS.values():
        assert all(value for value in translations.values())


def test_metrics_heading_uses_latency_unit_wording():
    english = i18n.TRANSLATIONS["en"]["metrics_title"]
    chinese = i18n.TRANSLATIONS["zh_HK"]["metrics_title"]

    assert english == "Metrics (Latency in millisecond ms)"
    assert chinese == "指標（延遲，毫秒 ms）"
    assert "metric_average" not in i18n.TRANSLATIONS["en"]
    assert "metric_average" not in i18n.TRANSLATIONS["zh_HK"]
    assert chinese
    assert chinese != english
    assert i18n.TRANSLATIONS["en"]["help_title"].startswith(english)
    assert i18n.TRANSLATIONS["zh_HK"]["help_title"].startswith(chinese)


def test_reset_host_locked_translation_exists_in_both_languages():
    for translations in i18n.TRANSLATIONS.values():
        assert translations["reset_host_locked"]


def test_chart_translation_keys_exist_in_both_languages():
    required_keys = {"chart_no_data", "chart_avg", "chart_latest"}

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_ntp_status_translation_keys_exist_in_both_languages():
    required_keys = {
        "ntp_sync_pending",
        "last_ntp_sync",
        "ntp_unavailable",
        "ntp_retrying",
        "ntp_stale",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)
        assert all(
            not translations[key].endswith(" ") for key in required_keys
        )


def test_local_network_translation_keys_exist_in_both_languages():
    required_keys = {
        "lan_panel_title",
        "lan_gateway",
        "lan_gateway_rtt",
        "lan_router_unknown",
        "lan_unknown",
        "lan_no_data",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_probe_path_translations_exist_in_both_languages():
    required_keys = {
        "path_probe_title",
        "path_probe_line",
        "path_probe_failed_marker",
        "path_average_caption",
        "path_average_flow",
        "path_average_unit",
        "path_probe_empty",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)
        assert "path_probe_average" not in translations

    assert i18n.TRANSLATIONS["en"]["path_average_caption"] == (
        "Average latency (1-way)"
    )
    assert i18n.TRANSLATIONS["en"]["path_average_flow"] == (
        "Click ▶ DNS ▶ Router ▶ Web server"
    )
    assert i18n.TRANSLATIONS["en"]["path_average_unit"] == "ms"
    assert i18n.TRANSLATIONS["zh_HK"]["path_average_caption"] == (
        "平均延遲（單程）"
    )
    assert i18n.TRANSLATIONS["zh_HK"]["path_average_flow"] == (
        "按下開始 ▶ DNS ▶ 路由器 ▶ 網頁伺服器"
    )
    assert i18n.TRANSLATIONS["zh_HK"]["path_average_unit"] == "毫秒"


def test_run_diagnostic_translation_keys_exist_in_both_languages():
    required_keys = {
        "run_click_router_label",
        "run_dns_resolve_label",
        "run_router_site_wan_label",
        "run_diag_unavailable",
        "run_click_router_value",
        "run_dns_resolve_value",
        "run_router_site_wan_value",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_gateway_rtt_labels_include_router_wording():
    en = i18n.TRANSLATIONS["en"]
    zh_hk = i18n.TRANSLATIONS["zh_HK"]

    assert en["lan_gateway_rtt"] == "Gateway (Router) RTT"
    assert zh_hk["lan_gateway_rtt"] == "閘道（路由器）往返時間"
    assert en["report_gateway_rtt"] == "Gateway (Router) RTT"
    assert zh_hk["report_gateway_rtt"] == "閘道（路由器）往返時間"
    assert en["ref_gateway_heading"] == "Gateway (Router) RTT Reference"
    assert zh_hk["ref_gateway_heading"] == "閘道（路由器）往返時間參考"


def test_gateway_rtt_reference_translation_keys_exist_in_both_languages():
    required_keys = {
        "ref_gateway_heading",
        "ref_gateway_footer",
        "ref_gateway_excellent",
        "ref_gateway_good",
        "ref_gateway_fair",
        "ref_gateway_poor",
        "ref_gateway_your_value",
        "ref_gateway_grade_note",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_hko_time_prefix_uses_observatory_name_in_both_languages():
    english = i18n.TRANSLATIONS["en"]["hko_time_prefix"]
    chinese = i18n.TRANSLATIONS["zh_HK"]["hko_time_prefix"]

    assert english == "Atomic Clock (HK Observatory): "
    assert chinese == "原子鐘（香港天文台）："
    assert chinese
    assert chinese != english


def test_hko_user_facing_labels_use_observatory_name():
    english = i18n.TRANSLATIONS["en"]

    assert english["report_last_hko_time"] == "Last HK Observatory Time"
    assert english["report_hko_source_status"] == (
        "HK Observatory time source status"
    )
    assert english["report_time"] == "Time (HK Observatory/local)"
    assert english["hko_suffix"] == "(HK Observatory)"
    assert english["hko_sync_pending"] == (
        "Waiting for HK Observatory sync..."
    )


def test_recording_and_report_translation_keys_exist_in_both_languages():
    required_keys = {
        "mode_1min",
        "mode_2min",
        "mode_manual",
        "report_title",
        "report_copy",
        "report_close",
        "report_version",
        "report_generated",
        "report_mode",
        "report_host",
        "report_interval",
        "report_duration_requested",
        "report_duration_actual",
        "report_summary",
        "report_latest",
        "report_average",
        "report_minimum",
        "report_maximum",
        "report_loss_rate",
        "report_probes",
        "report_ntp_successes",
        "report_ntp_failures",
        "report_last_hko_time",
        "report_hko_source_status",
        "report_samples",
        "report_time",
        "report_no_samples",
        "report_not_available",
        "report_ms_unit",
        "report_seconds_unit",
        "report_duration_value",
        "report_probes_value",
        "report_unlimited",
        "report_source_ok",
        "report_local_network",
        "report_local_network_unavailable",
        "report_router",
        "report_gateway_rtt",
        "report_gateway_probes",
        "report_traceroute_not_run",
        "report_traceroute_failed",
        "report_traceroute_timeout_status",
        "report_traceroute_error_status",
        "report_traceroute_header",
        "report_via_ssdp",
        "report_via_http",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_assessment_translation_keys_exist_in_both_languages():
    required_keys = {
        "verdict_good",
        "verdict_fair",
        "verdict_poor",
        "verdict_insufficient",
        "verdict_pending",
        "verdict_weakness_count",
        "strength_latency_good",
        "weakness_latency_fair",
        "weakness_latency_poor",
        "strength_stability_good",
        "weakness_stability_fair",
        "weakness_stability_poor",
        "strength_loss_good",
        "weakness_loss_fair",
        "weakness_loss_poor",
        "strength_gateway_good",
        "weakness_gateway_fair",
        "weakness_gateway_poor",
        "strength_ntp_good",
        "weakness_ntp_fair",
        "weakness_ntp_poor",
        "suggest_stability",
        "suggest_loss",
        "suggest_latency",
        "suggest_gateway",
        "suggest_ntp",
        "suggest_longer_run",
        "suggest_none",
        "weak_traceroute_first_hop",
        "section_assessment",
        "section_strengths",
        "section_weaknesses",
        "section_suggestions",
        "assessment_none",
        "assessment_caveat",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)
        assert "{n}" in translations["verdict_weakness_count"]


def test_developer_name_is_localized():
    assert i18n.TRANSLATIONS["en"]["developer_name"]
    assert i18n.TRANSLATIONS["zh_HK"]["developer_name"]
    assert i18n.TRANSLATIONS["en"]["developer_name"] == (
        "Tin 7 Development Team"
    )
    assert i18n.TRANSLATIONS["zh_HK"]["developer_name"] == "田七開發小組"


def test_hko_clock_translation_keys_exist_and_are_nonempty():
    required_keys = {
        "last_ntp_sync",
        "stale_marker",
        "hko_sync_pending",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_help_translation_keys_exist_and_are_nonempty():
    required_keys = {
        "help",
        "help_title",
        "help_latest_title",
        "help_latest_body",
        "help_average_title",
        "help_average_body",
        "help_min_title",
        "help_min_body",
        "help_max_title",
        "help_max_body",
        "help_loss_title",
        "help_loss_body",
        "help_probes_title",
        "help_probes_body",
        "help_together_title",
        "help_together_body",
        "help_time_title",
        "help_time_body",
        "help_request_path_title",
        "help_request_path_body",
        "help_caveat_title",
        "help_caveat_body",
        "help_close",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_rtt_benchmark_translation_keys_exist_and_are_nonempty():
    required_keys = {
        "rtt_benchmarks_title",
        "rtt_range_best",
        "rtt_range_good",
        "rtt_range_poor",
        "rtt_range_bad",
        "rtt_rating_best",
        "rtt_rating_good",
        "rtt_rating_poor",
        "rtt_rating_bad",
        "rtt_detail_best",
        "rtt_detail_good",
        "rtt_detail_poor",
        "rtt_detail_bad",
        "rtt_benchmarks_footer",
        "rtt_benchmarks_hk_note",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_request_path_translation_keys_exist_and_are_nonempty():
    required_keys = {
        "section_request_path",
        "request_path_click_value",
        "request_path_click_definition",
        "request_path_dns_value",
        "request_path_ipv4",
        "request_path_ipv6",
        "request_path_dns_cache_hit",
        "request_path_dns_cache_miss",
        "request_path_wan_clamped",
        "request_path_probe_noise",
        "request_path_site_tcp",
        "request_path_router_tcp",
        "request_path_router_icmp",
        "request_path_click_server_label",
        "request_path_click_server_value",
        "request_path_click_server_definition",
        "request_path_method_note",
        "request_path_timestamp_hko",
        "request_path_timestamp_local",
        "request_path_timestamp_note",
    }

    for translations in i18n.TRANSLATIONS.values():
        assert required_keys <= translations.keys()
        assert all(translations[key] for key in required_keys)


def test_help_bodies_are_substantive():
    for language in i18n.TRANSLATIONS.values():
        for key, value in language.items():
            if key.startswith("help_") and key.endswith("_body"):
                assert len(value) > 80

    english_average = i18n.TRANSLATIONS["en"]["help_average_body"]
    assert "drawn on the chart and included in reports" in english_average
    assert "not shown in the Metrics box" in english_average

    chinese_average = i18n.TRANSLATIONS["zh_HK"]["help_average_body"]
    assert "繪於圖表並列入報告" in chinese_average
    assert "不會顯示在指標方格內" in chinese_average

    english = i18n.TRANSLATIONS["en"]["help_request_path_body"]
    assert "DNS lookup duration + site TCP RTT/2" in english
    assert "symmetric path" in english
    assert "cold DNS lookup" in english
    assert "cached lookup" in english
    assert "Not available rather than a partial number" in english
    assert "TCP handshake completion, TLS, server processing" in english
    assert "V = DNS duration in effect for that probe" in english
    assert "at the start of each run and cached" in english
    assert "failed probes have no latency value" in english
    assert "excluded from its average" in english
    assert "not the RTT-based Average in Metrics" in english

    chinese = i18n.TRANSLATIONS["zh_HK"]["help_request_path_body"]
    assert "DNS 解析時間 + 網站 TCP RTT/2" in chinese
    assert "來回路徑對稱" in chinese
    assert "冷快取" in chinese
    assert "命中快取" in chinese
    assert "無法取得" in chinese
    assert "TLS" in chinese
    assert "該次探測有效的 DNS 時間" in chinese
    assert "每次記錄開始時解析一次並快取" in chinese
    assert "失敗探測沒有延遲數值" in chinese
    assert "不納入平均值" in chinese
    assert "並非指標面板中以 RTT 計算的平均值" in chinese


def test_language_switch_returns_localized_app_title():
    i18n.set_language("en")
    assert i18n.t("app_title") == "Network Latency Monitor"

    i18n.set_language("zh_HK")
    assert i18n.t("app_title")
    assert i18n.t("app_title") != "Network Latency Monitor"


def test_unknown_language_falls_back_to_english():
    i18n.set_language("xx")

    assert i18n.get_language() == "en"


def test_unknown_key_returns_key():
    assert i18n.t("nonexistent_key") == "nonexistent_key"
