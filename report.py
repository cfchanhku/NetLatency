"""Pure helpers for recording modes and localized plain-text reports."""

import math

import advice
import i18n
import pathmetrics


MODE_MANUAL = "manual"
MODE_1MIN = "1min"
MODE_2MIN = "2min"

_MODE_KEYS = {
    MODE_MANUAL: "mode_manual",
    MODE_1MIN: "mode_1min",
    MODE_2MIN: "mode_2min",
}
_SOURCE_STATUS_KEYS = {
    "pending": "ntp_sync_pending",
    "unavailable": "ntp_unavailable",
    "ok": "report_source_ok",
    "retrying": "ntp_retrying",
    "stale": "ntp_stale",
}

# General education bands are separate from app grading and gateway RTT
# references. Basis: Speedtest.now ping ranges (<20 Excellent, 20–50 Good,
# 50–100 Acceptable, 100–200 Poor, >200 Unacceptable)[reference:4]; ITU G.114
# ~200 ms mouth-to-ear threshold for interactive voice[reference:5]; Hong
# Kong local/regional medians ~25 ms to mainland China and sub-10 ms inside
# HK[reference:6][reference:7].
RTT_BENCHMARKS: list[dict[str, str]] = [
    {
        "range_key": "rtt_range_best",
        "rating_key": "rtt_rating_best",
        "detail_key": "rtt_detail_best",
    },
    {
        "range_key": "rtt_range_good",
        "rating_key": "rtt_rating_good",
        "detail_key": "rtt_detail_good",
    },
    {
        "range_key": "rtt_range_poor",
        "rating_key": "rtt_rating_poor",
        "detail_key": "rtt_detail_poor",
    },
    {
        "range_key": "rtt_range_bad",
        "rating_key": "rtt_rating_bad",
        "detail_key": "rtt_detail_bad",
    },
]

# Reference sources: OneUptime traceroute guide (LAN hop < 5 ms; > 10 ms can
# suggest congestion); RTINGS Wi-Fi latency study (6–13 ms median across 22
# routers); Mersive network metrics guide (< 20 ms excellent, 20–50 ms good,
# > 100 ms affects performance); Router Portal gateway latency guide (wired
# < 2 ms, 5 GHz Wi-Fi < 8 ms).
GATEWAY_RTT_REFERENCES: list[dict[str, str | float | None]] = [
    {
        "max_ms": 2.0,
        "rating_key": "ref_gateway_excellent",
        "basis_en": (
            "Wired Ethernet typically 0.2–0.5 ms; wired gateway latency "
            "should stay below 2 ms."
        ),
        "basis_zh": "有線乙太網絡通常為 0.2–0.5 毫秒；有線閘道延遲應低於 2 毫秒。",
    },
    {
        "max_ms": 5.0,
        "rating_key": "ref_gateway_good",
        "basis_en": "Typical LAN expectation; latency is usually under 5 ms on a LAN.",
        "basis_zh": "一般局域網預期；局域網延遲通常低於 5 毫秒。",
    },
    {
        "max_ms": 20.0,
        "rating_key": "ref_gateway_fair",
        "basis_en": (
            "Normal for many Wi-Fi routers (median 6–13 ms across tested "
            "models); above 20 ms can cause noticeable issues."
        ),
        "basis_zh": (
            "許多 Wi-Fi 路由器屬正常（受測型號中位數 6–13 毫秒）；"
            "高於 20 毫秒可能出現明顯問題。"
        ),
    },
    {
        "max_ms": None,
        "rating_key": "ref_gateway_poor",
        "basis_en": (
            "Consistently ≥ 10 ms warrants investigation; above 20 ms "
            "indicates likely LAN congestion or Wi-Fi issues."
        ),
        "basis_zh": (
            "持續 ≥ 10 毫秒值得調查；高於 20 毫秒表示可能出現局域網"
            "擁塞或 Wi-Fi 問題。"
        ),
    },
]


def mode_duration(mode: str) -> float | None:
    """Return a recording duration in seconds, or None for manual mode."""
    if mode == MODE_MANUAL:
        return None
    if mode == MODE_1MIN:
        return 60.0
    if mode == MODE_2MIN:
        return 120.0
    raise ValueError(f"invalid recording mode: {mode}")


def _format_latency(value: object) -> str:
    if value is None:
        return i18n.t("report_not_available")
    return f"{float(value):.2f} {i18n.t('report_ms_unit')}"


def _finite_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _format_request_path_latency(value: object) -> str:
    return _format_latency(_finite_number(value))


def _format_click_to_server_value(path: dict) -> str:
    total_ms = _finite_number(path.get("click_to_server_ms"))
    dns_ms = _finite_number(path.get("click_to_server_dns_ms"))
    path_ms = _finite_number(path.get("click_to_server_path_ms"))
    if total_ms is None or dns_ms is None or path_ms is None:
        return i18n.t("report_not_available")

    def format_component(value: float) -> str:
        formatted = pathmetrics.format_ms(value, digits=1)
        if formatted is None:
            return i18n.t("report_not_available")
        return i18n.t("path_ms_format").format(
            value=formatted[:-3],
            unit=i18n.t("report_ms_unit"),
        )

    return i18n.t("path_click_server_value").format(
        value=format_component(total_ms),
        dns=format_component(dns_ms),
        path=format_component(path_ms),
        estimate=i18n.t("path_estimate_marker"),
    )


def _format_request_path_click_server(path: dict) -> str:
    total_ms = _finite_number(path.get("click_to_server_ms"))
    site_rtt_ms = _finite_number(path.get("site_rtt_ms"))
    dns_ms = _finite_number(path.get("click_to_server_dns_ms"))
    network_ms = _finite_number(path.get("click_to_server_path_ms"))
    if (
        total_ms is None
        or site_rtt_ms is None
        or dns_ms is None
        or network_ms is None
    ):
        return i18n.t("report_not_available")

    def format_component(value: float) -> str | None:
        formatted = pathmetrics.format_ms(value, digits=1)
        if formatted is None:
            return None
        return i18n.t("path_ms_format").format(
            value=formatted[:-3],
            unit=i18n.t("report_ms_unit"),
        )

    total = format_component(total_ms)
    dns = format_component(dns_ms)
    network = format_component(network_ms)
    if total is None or dns is None or network is None:
        return i18n.t("report_not_available")
    return i18n.t("request_path_click_server_value").format(
        total=total,
        dns=dns,
        network=network,
    )


def _request_path_lines(meta: dict) -> list[str]:
    path = meta.get("request_path")
    if not isinstance(path, dict):
        path = {}

    click_value = _format_request_path_latency(
        path.get("click_to_router_ms")
    )
    click_value = i18n.t("request_path_click_value").format(
        value=click_value,
        definition=i18n.t("request_path_click_definition"),
    )

    dns_elapsed = _finite_number(path.get("dns_ms"))
    dns_ip = pathmetrics.format_ip(
        path.get("dns_ip")
        if isinstance(path.get("dns_ip"), str)
        else None
    ) or i18n.t("report_not_available")
    dns_family = path.get("dns_family")
    family_key = (
        {
            "ipv4": "request_path_ipv4",
            "ipv6": "request_path_ipv6",
        }.get(dns_family)
        if isinstance(dns_family, str)
        else None
    )
    family = (
        i18n.t(family_key)
        if family_key is not None
        else i18n.t("report_not_available")
    )
    cache_hit = path.get("dns_cache_hit")
    if isinstance(cache_hit, bool):
        cache_key = (
            "request_path_dns_cache_hit"
            if cache_hit
            else "request_path_dns_cache_miss"
        )
    elif dns_elapsed is not None:
        cache_key = (
            "request_path_dns_cache_hit"
            if pathmetrics.is_likely_dns_cache_hit(dns_elapsed)
            else "request_path_dns_cache_miss"
        )
    else:
        cache_key = None
    cache_note = (
        i18n.t(cache_key)
        if cache_key is not None
        else i18n.t("report_not_available")
    )
    dns_value = i18n.t("request_path_dns_value").format(
        duration=_format_request_path_latency(dns_elapsed),
        ip=dns_ip,
        family=family,
        cache=cache_note,
    )

    wan_clamped = path.get("wan_clamped") is True
    wan_ms = _finite_number(path.get("wan_ms"))
    if wan_clamped:
        wan_value = i18n.t("request_path_wan_clamped").format(
            unit=i18n.t("report_ms_unit"),
            noise=i18n.t("request_path_probe_noise"),
        )
    elif wan_ms is None:
        wan_value = i18n.t("report_not_available")
    else:
        wan_value = _format_latency(wan_ms)
    if wan_value != i18n.t("report_not_available"):
        wan_value += i18n.t("path_estimate_marker")

    router_port = path.get("router_probe_port")
    if (
        isinstance(router_port, int)
        and not isinstance(router_port, bool)
        and router_port > 0
        and path.get("router_probe_method") == "tcp"
    ):
        router_method = i18n.t("request_path_router_tcp").format(
            port=router_port
        )
    elif path.get("wan_source") == "icmp":
        router_method = i18n.t("request_path_router_icmp")
    else:
        router_method = i18n.t("report_not_available")
    method_note = i18n.t("request_path_method_note").format(
        site=i18n.t("request_path_site_tcp"),
        router=router_method,
    )
    click_server_note = _field(
        "request_path_click_server_label",
        _format_request_path_click_server(path),
    )
    probe_count = path.get("probe_count")
    if (
        isinstance(probe_count, int)
        and not isinstance(probe_count, bool)
        and probe_count >= 0
    ):
        average_count = str(probe_count)
    else:
        average_count = i18n.t("report_not_available")
    average_1way = _finite_number(path.get("average_1way_ms"))
    if average_1way is None or average_1way < 0:
        average_value = i18n.t("report_not_available")
    else:
        average_value = i18n.t("path_ms_format").format(
            value=f"{average_1way:.1f}",
            unit=i18n.t("report_ms_unit"),
        )
    average_line = i18n.t("request_path_average_latency").format(
        count=average_count,
        value=average_value,
    )
    click_server_definition = i18n.t(
        "request_path_click_server_definition"
    )

    timestamp = path.get("timestamp")
    timestamp_source_value = path.get("timestamp_source")
    timestamp_source_key = (
        {
            "hko": "request_path_timestamp_hko",
            "local": "request_path_timestamp_local",
        }.get(timestamp_source_value)
        if isinstance(timestamp_source_value, str)
        else None
    )
    timestamp_source = (
        i18n.t(timestamp_source_key)
        if timestamp_source_key is not None
        else i18n.t("report_not_available")
    )
    if not isinstance(timestamp, str) or not timestamp.strip():
        timestamp = i18n.t("report_not_available")
    timestamp_note = i18n.t("request_path_timestamp_note").format(
        source=timestamp_source,
        timestamp=timestamp,
    )

    return [
        "",
        f"## {i18n.t('section_request_path')}",
        _field("run_click_router_label", click_value),
        _field(
            "run_click_server_label",
            _format_click_to_server_value(path),
        ),
        average_line,
        _field("run_dns_resolve_label", dns_value),
        _field("run_router_site_wan_label", wan_value),
        click_server_note,
        click_server_definition,
        method_note,
        timestamp_note,
    ]


def _format_run_duration(value: object) -> str:
    if value is None:
        return i18n.t("run_diag_unavailable")
    return i18n.t("run_click_router_value").format(
        value=float(value),
        unit=i18n.t("report_seconds_unit"),
    )


def _format_dns_resolution(duration: object, ip: object) -> str:
    if not isinstance(ip, str) or not ip or duration is None:
        return i18n.t("run_diag_unavailable")
    return i18n.t("run_dns_resolve_value").format(
        duration=float(duration),
        unit=i18n.t("report_seconds_unit"),
        ip=ip,
    )


def _format_router_site_wan(value: object) -> str:
    if value is None:
        return i18n.t("run_diag_unavailable")
    return i18n.t("run_router_site_wan_value").format(
        value=float(value),
        unit=i18n.t("report_ms_unit"),
    )


def _format_loss(value: object) -> str:
    if value is None:
        return i18n.t("report_not_available")
    return f"{float(value):.1f}%"


def _format_duration(value: object) -> str:
    if value is None:
        return i18n.t("report_unlimited")
    return i18n.t("report_duration_value").format(
        value=f"{float(value):.1f}",
        unit=i18n.t("report_seconds_unit"),
    )


def _format_probes(total: object, success: object) -> str:
    return i18n.t("report_probes_value").format(
        total=total if total is not None else 0,
        success=success if success is not None else 0,
    )


def _field(label_key: str, value: str) -> str:
    return f"- {i18n.t(label_key)}: {value}"


def _gateway_rtt_reference_lines(gateway_avg: object = None) -> list[str]:
    basis_key = (
        "basis_zh" if i18n.get_language() == "zh_HK" else "basis_en"
    )
    average = float(gateway_avg) if gateway_avg is not None else None
    matching_index = None
    if average is not None:
        for index, reference in enumerate(GATEWAY_RTT_REFERENCES):
            max_ms = reference["max_ms"]
            if max_ms is None or average <= float(max_ms):
                matching_index = index
                break

    lines = ["", f"### {i18n.t('ref_gateway_heading')}"]
    for index, reference in enumerate(GATEWAY_RTT_REFERENCES):
        line = (
            f"{i18n.t(str(reference['rating_key']))} — "
            f"{reference[basis_key]}"
        )
        if index == matching_index and average is not None:
            line += " " + i18n.t("ref_gateway_your_value").format(
                value=f"{average:.2f}",
                unit=i18n.t("report_ms_unit"),
            )
        lines.append(line)
    lines.extend(
        (
            i18n.t("ref_gateway_footer"),
            i18n.t("ref_gateway_grade_note"),
        )
    )
    return lines


def _rtt_benchmark_lines() -> list[str]:
    # This educational section has no per-run marker; that remains in the
    # separate Gateway RTT reference block.
    lines = ["", f"## {i18n.t('rtt_benchmarks_title')}"]
    for benchmark in RTT_BENCHMARKS:
        lines.append(
            f"{i18n.t(benchmark['range_key'])} — "
            f"{i18n.t(benchmark['rating_key'])}: "
            f"{i18n.t(benchmark['detail_key'])}"
        )
    lines.extend(
        (
            "",
            i18n.t("rtt_benchmarks_footer"),
            "",
            i18n.t("rtt_benchmarks_hk_note"),
        )
    )
    return lines


def aggregate_gateway_rtt(samples: list[dict]) -> dict:
    """Aggregate gateway RTT probe summaries for a single recording."""
    if not samples:
        return {
            "min": None,
            "avg": None,
            "max": None,
            "loss_pct": 100.0,
            "count": 0,
        }

    minima = [sample["min"] for sample in samples if sample.get("min") is not None]
    averages = [
        sample["avg"] for sample in samples if sample.get("avg") is not None
    ]
    maxima = [sample["max"] for sample in samples if sample.get("max") is not None]
    losses = [
        sample["loss_pct"]
        for sample in samples
        if sample.get("loss_pct") is not None
    ]
    count = sum(int(sample.get("count", 0)) for sample in samples)
    return {
        "min": round(min(minima), 2) if minima else None,
        "avg": round(sum(averages) / len(averages), 2) if averages else None,
        "max": round(max(maxima), 2) if maxima else None,
        "loss_pct": round(sum(losses) / len(losses), 1) if losses else 100.0,
        "count": count,
    }


def _local_network_lines(lan: dict | None) -> list[str]:
    lines = ["", f"## {i18n.t('report_local_network')}"]
    if lan is None:
        lines.append(i18n.t("report_local_network_unavailable"))
        lines.extend(_gateway_rtt_reference_lines())
        return lines

    gateway = lan.get("gateway_ip") or i18n.t("lan_unknown")
    lines.append(_field("lan_gateway", str(gateway)))

    router = lan.get("router") or {}
    identity = [
        value.strip()
        for key in ("manufacturer", "model")
        if isinstance((value := router.get(key)), str) and value.strip()
    ]
    if not identity:
        friendly_name = router.get("friendly_name")
        if isinstance(friendly_name, str) and friendly_name.strip():
            identity.append(friendly_name.strip())
    router_name = " ".join(identity) or i18n.t("lan_unknown")
    via_key = {
        "ssdp": "report_via_ssdp",
        "http": "report_via_http",
    }.get(router.get("source"))
    if via_key is not None:
        router_name += f" {i18n.t(via_key)}"
    lines.append(_field("report_router", router_name))

    rtt = lan.get("gateway_rtt") or {}
    lines.append(
        _field(
            "report_gateway_rtt",
            " / ".join(
                (
                    f"{i18n.t('report_minimum')}: "
                    f"{_format_latency(rtt.get('min'))}",
                    f"{i18n.t('report_average')}: "
                    f"{_format_latency(rtt.get('avg'))}",
                    f"{i18n.t('report_maximum')}: "
                    f"{_format_latency(rtt.get('max'))}",
                    f"{i18n.t('report_loss_rate')}: "
                    f"{_format_loss(rtt.get('loss_pct'))}",
                    i18n.t("report_gateway_probes").format(
                        count=rtt.get("count", 0)
                    ),
                )
            ),
        )
    )
    lines.extend(_gateway_rtt_reference_lines(rtt.get("avg")))

    traceroute = lan.get("traceroute") or {}
    target = str(
        traceroute.get("target") or i18n.t("report_not_available")
    )
    status = traceroute.get("status", "not_run")
    if status == "not_run":
        lines.append(i18n.t("report_traceroute_not_run"))
    elif status in ("timeout", "error"):
        status_key = (
            "report_traceroute_timeout_status"
            if status == "timeout"
            else "report_traceroute_error_status"
        )
        lines.append(
            i18n.t("report_traceroute_failed").format(
                status=i18n.t(status_key),
                target=target,
            )
        )
    else:
        lines.append(
            i18n.t("report_traceroute_header").format(target=target)
        )
        for hop in traceroute.get("hops", []):
            hop_number = int(hop["hop"])
            hop_ip = hop.get("ip") or "*"
            rtts = " / ".join(
                f"{float(value):.2f} {i18n.t('report_ms_unit')}"
                for value in hop.get("rtts_ms", [])
            )
            hop_line = f"{hop_number:>3}  {hop_ip:<15}"
            if rtts:
                hop_line += f"  {rtts}"
            lines.append(hop_line)
    return lines


def _assessment_stats(meta: dict, samples: list[dict], lan: dict | None) -> dict:
    last_sample = samples[-1] if samples else {}

    def summary_value(meta_key: str, sample_key: str | None = None) -> object:
        value = meta.get(meta_key)
        if value is not None:
            return value
        return last_sample.get(sample_key or meta_key)

    gateway_rtt = lan.get("gateway_rtt") if isinstance(lan, dict) else None
    gateway_avg = (
        gateway_rtt.get("avg")
        if isinstance(gateway_rtt, dict)
        else None
    )
    return {
        "avg": summary_value("average"),
        "min": summary_value("minimum", "min"),
        "max": summary_value("maximum", "max"),
        "loss_pct": summary_value("loss_rate"),
        "probes_total": summary_value("probes_total"),
        "probes_ok": summary_value("probes_ok"),
        "ntp_failures": meta.get("ntp_failures"),
        "duration_s": meta.get("actual_duration"),
        "gateway_avg": gateway_avg,
    }


def _assessment_lines(assessment: dict) -> list[str]:
    lines = [
        "",
        f"## {i18n.t('section_assessment')}",
        i18n.t(advice.verdict_key(assessment["rating"])),
        "",
        f"### {i18n.t('section_strengths')}",
    ]
    for item in assessment["strengths"]:
        lines.append(
            "- " + i18n.t(item["key"]).format(**item["params"])
        )

    lines.extend(("", f"### {i18n.t('section_weaknesses')}"))
    weaknesses = assessment["weaknesses"]
    if weaknesses:
        for item in weaknesses:
            lines.append(
                "- " + i18n.t(item["key"]).format(**item["params"])
            )
    else:
        lines.append(i18n.t("assessment_none"))

    lines.extend(("", f"### {i18n.t('section_suggestions')}"))
    for item in assessment["suggestions"]:
        lines.append(
            "- " + i18n.t(item["key"]).format(**item["params"])
        )
    lines.extend(("", i18n.t("assessment_caveat")))
    return lines


def build_report(
    meta: dict,
    samples: list[dict],
    lan: dict | None = None,
) -> str:
    """Build a localized report.

    ``lan`` may contain ``gateway_ip``, a ``router`` mapping with
    ``manufacturer``, ``model``, ``friendly_name`` and ``source``, a
    ``gateway_rtt`` summary (``min``, ``avg``, ``max``, ``loss_pct``,
    ``count``), and ``traceroute`` data (``target``, ``status``, and a list
    of ``hops`` containing ``hop``, ``ip`` and ``rtts_ms``). Missing LAN data
    is represented by a localized not-available line. ``meta`` may include a
    ``request_path`` snapshot with click-to-router, DNS, WAN, probe-method,
    and timestamp fields; older callers may omit it.
    """
    mode_key = _MODE_KEYS.get(meta.get("mode"))
    if mode_key is None:
        mode_duration(meta.get("mode"))

    mode = i18n.t(mode_key)
    requested_duration = _format_duration(meta.get("requested_duration"))
    actual_duration = _format_duration(meta.get("actual_duration"))
    interval = i18n.t("report_duration_value").format(
        value=meta.get("interval", i18n.t("report_not_available")),
        unit=i18n.t("report_seconds_unit"),
    )
    source_key = _SOURCE_STATUS_KEYS.get(meta.get("hko_source_status"))
    source_status = (
        i18n.t(source_key)
        if source_key is not None
        else i18n.t("report_not_available")
    )
    last_hko_time = (
        meta.get("last_hko_time") or i18n.t("report_not_available")
    )
    probes = _format_probes(
        meta.get("probes_total"), meta.get("probes_ok")
    )

    lines = [
        f"# {i18n.t('app_title')}",
        _field("report_version", str(meta.get("version", ""))),
        _field(
            "report_generated",
            str(meta.get("generated_at") or i18n.t("report_not_available")),
        ),
        _field("report_mode", mode),
        _field("report_host", str(meta.get("host", ""))),
        _field("report_interval", interval),
        _field("report_duration_requested", requested_duration),
        _field("report_duration_actual", actual_duration),
        "",
        f"## {i18n.t('report_summary')}",
        _field("report_latest", _format_latency(meta.get("latest"))),
        _field("report_average", _format_latency(meta.get("average"))),
        _field("report_minimum", _format_latency(meta.get("minimum"))),
        _field("report_maximum", _format_latency(meta.get("maximum"))),
        _field("report_loss_rate", _format_loss(meta.get("loss_rate"))),
        _field("report_probes", probes),
        _field(
            "report_ntp_successes",
            str(meta.get("ntp_successes", 0)),
        ),
        _field(
            "report_ntp_failures",
            str(meta.get("ntp_failures", 0)),
        ),
        _field("report_last_hko_time", str(last_hko_time)),
        _field("report_hko_source_status", source_status),
        _field(
            "run_click_router_label",
            _format_run_duration(meta.get("click_router_s")),
        ),
        _field(
            "run_dns_resolve_label",
            _format_dns_resolution(
                meta.get("dns_resolve_s"),
                meta.get("dns_ip"),
            ),
        ),
        _field(
            "run_router_site_wan_label",
            _format_router_site_wan(meta.get("router_site_wan_ms")),
        ),
    ]
    lines.extend(_request_path_lines(meta))
    assessment = advice.analyse(
        _assessment_stats(meta, samples, lan),
        lan,
    )
    lines.extend(_assessment_lines(assessment))
    lines.extend(_rtt_benchmark_lines())
    lines.extend(_local_network_lines(lan))
    lines.extend(
        (
            "",
            f"## {i18n.t('report_samples')}",
        "| "
        + " | ".join(
            i18n.t(key)
            for key in (
                "report_time",
                "report_latest",
                "report_average",
                "report_minimum",
                "report_maximum",
                "report_loss_rate",
                "report_probes",
            )
        )
        + " |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        )
    )

    for sample in samples:
        sample_time = (
            sample.get("ts_hko")
            or sample.get("ts_local")
            or i18n.t("report_not_available")
        )
        lines.append(
            "| "
            + " | ".join(
                (
                    str(sample_time),
                    _format_latency(sample.get("latest")),
                    _format_latency(sample.get("average")),
                    _format_latency(sample.get("min")),
                    _format_latency(sample.get("max")),
                    _format_loss(sample.get("loss_rate")),
                    _format_probes(
                        sample.get("probes_total"),
                        sample.get("probes_ok"),
                    ),
                )
            )
            + " |"
        )
    if not samples:
        lines.append(i18n.t("report_no_samples"))

    lines.extend(("", i18n.t("help_caveat_body")))
    return "\n".join(lines)
