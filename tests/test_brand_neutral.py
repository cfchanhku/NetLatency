import ast
from pathlib import Path

import i18n
from report import MODE_1MIN, build_report


ROOT = Path(__file__).resolve().parents[1]
BRAND_VARIANTS = ("SmartPlay", "SmartPLAY", "Smartplay")


def _translation_dictionaries_from_source():
    source_path = ROOT / "i18n.py"
    source = source_path.read_text(encoding="utf-8")
    module = ast.parse(source, filename=str(source_path))
    assignment = next(
        node
        for node in module.body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "TRANSLATIONS"
    )
    return ast.literal_eval(assignment.value)


def test_translation_values_are_brand_neutral():
    translations = _translation_dictionaries_from_source()

    for language in ("en", "zh_HK"):
        for value in translations[language].values():
            assert not any(
                brand in value for brand in BRAND_VARIANTS
            ), f"{language} translation contains brand text: {value}"


def test_readme_is_brand_neutral():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    for brand in BRAND_VARIANTS:
        assert brand not in readme, f"README.md contains brand text: {brand}"


def test_build_report_is_brand_neutral(monkeypatch):
    monkeypatch.setattr(i18n, "_current", "en")
    meta = {
        "version": "1.17.3",
        "mode": MODE_1MIN,
        "host": "example.com",
        "interval": 2,
        "requested_duration": 60.0,
        "actual_duration": 60.0,
        "generated_at": "2026-11-26 09:00:00.000",
        "latest": 12.0,
        "average": 12.0,
        "minimum": 12.0,
        "maximum": 12.0,
        "loss_rate": 0.0,
        "probes_total": 1,
        "probes_ok": 1,
        "ntp_successes": 1,
        "ntp_failures": 0,
        "last_hko_time": "2026-11-26 09:00:00.000",
        "hko_source_status": "ok",
        "request_path": {
            "click_to_router_ms": 8.5,
            "dns_ms": 0.4,
            "dns_ip": "203.0.113.8",
            "dns_family": "ipv4",
            "dns_cache_hit": True,
            "wan_ms": 11.0,
            "wan_clamped": False,
            "wan_estimated": False,
            "wan_source": "tcp",
            "router_probe_method": "tcp",
            "router_probe_port": 443,
            "timestamp": "2026-11-26 09:00:00.000",
            "timestamp_source": "hko",
        },
    }
    lan = {
        "gateway_ip": "192.168.1.1",
        "router": {},
        "gateway_rtt": {
            "min": 1.0,
            "avg": 1.0,
            "max": 1.0,
            "loss_pct": 0.0,
            "count": 1,
        },
        "traceroute": {
            "target": "example.com",
            "status": "not_run",
            "hops": [],
        },
    }

    output = build_report(meta, [], lan)

    for brand in BRAND_VARIANTS:
        assert brand not in output, (
            f"build_report output contains brand text: {brand}"
        )
