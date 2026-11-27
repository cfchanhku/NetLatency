"""Pure, deterministic network assessment rules.

Auditable thresholds:
    Dimension             Good                  Fair                 Poor
    WAN latency           <= 30.0 ms            <= 80.0 ms           > 80.0 ms
    WAN stability         max/avg <= 2.0        max/avg <= 5.0       > 5.0
    WAN loss              <= 0.5%               <= 2.0%              > 2.0%
    Gateway RTT           <= 2.0 ms             <= 10.0 ms           > 10.0 ms
    NTP failures          <= 0                  <= 2                 > 2
    Sample count          >= 30                 >= 10                < 10
"""

from __future__ import annotations

import math
from collections.abc import Mapping


RATING_GOOD = "good"
RATING_FAIR = "fair"
RATING_POOR = "poor"
RATING_INSUFFICIENT = "insufficient"

_DIMENSIONS = (
    ("latency", "avg"),
    ("stability", "ratio"),
    ("loss", "loss_pct"),
    ("gateway", "gateway_avg"),
    ("ntp", "ntp_failures"),
)


def _number(value: object) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def grade(
    value: float | None,
    good_max: float,
    fair_max: float,
) -> str | None:
    """Grade a value against inclusive good and fair upper bounds."""
    number = _number(value)
    if number is None:
        return None
    if number <= good_max:
        return RATING_GOOD
    if number <= fair_max:
        return RATING_FAIR
    return RATING_POOR


def grade_wan_latency(avg_ms: float | None) -> str | None:
    return grade(avg_ms, 30.0, 80.0)


def grade_wan_stability(
    avg_ms: float | None,
    max_ms: float | None,
) -> str | None:
    average = _number(avg_ms)
    maximum = _number(max_ms)
    if average is None or maximum is None or average <= 0:
        return None
    return grade(maximum / average, 2.0, 5.0)


def grade_loss(loss_pct: float | None) -> str | None:
    return grade(loss_pct, 0.5, 2.0)


def grade_gateway_rtt(avg_ms: float | None) -> str | None:
    return grade(avg_ms, 2.0, 10.0)


def grade_ntp_failures(failures: int | float | None) -> str | None:
    return grade(failures, 0.0, 2.0)


def grade_sample_count(n: int | None) -> str:
    count = _number(n)
    if count is None:
        return RATING_INSUFFICIENT
    if count >= 30:
        return RATING_GOOD
    if count >= 10:
        return RATING_FAIR
    return RATING_INSUFFICIENT


def _formatted(number: float | None, digits: int) -> str:
    return "" if number is None else f"{number:.{digits}f}"


def _first_hop_mismatch(
    lan: Mapping[str, object] | None,
) -> dict[str, str] | None:
    if not isinstance(lan, Mapping):
        return None
    gateway = lan.get("gateway_ip")
    traceroute = lan.get("traceroute")
    if not isinstance(gateway, str) or not gateway:
        return None
    if not isinstance(traceroute, Mapping):
        return None
    hops = traceroute.get("hops")
    if not isinstance(hops, (list, tuple)) or not hops:
        return None
    first_hop = hops[0]
    if not isinstance(first_hop, Mapping):
        return None
    first_ip = first_hop.get("ip")
    if not isinstance(first_ip, str) or not first_ip or first_ip == gateway:
        return None
    return {"gateway": gateway, "first_hop": first_ip}


def analyse(
    stats: dict,
    lan: dict | None = None,
) -> dict:
    """Return a complete localized-key assessment without raising.

    ``stats`` accepts the documented WAN keys and optional ``gateway_avg``
    (the caller supplies the cached gateway RTT average). LAN data is used
    only to detect a traceroute first-hop mismatch.
    """
    values = stats if isinstance(stats, Mapping) else {}
    average = _number(values.get("avg"))
    maximum = _number(values.get("max"))
    loss_pct = _number(values.get("loss_pct"))
    gateway_avg = _number(values.get("gateway_avg"))
    ntp_failures = _number(values.get("ntp_failures"))

    grades = {
        "latency": grade_wan_latency(average),
        "stability": grade_wan_stability(average, maximum),
        "loss": grade_loss(loss_pct),
        "gateway": grade_gateway_rtt(gateway_avg),
        "ntp": grade_ntp_failures(ntp_failures),
        "samples": grade_sample_count(values.get("probes_total")),
    }

    if grades["samples"] == RATING_INSUFFICIENT:
        rating = RATING_INSUFFICIENT
    else:
        dimensional_grades = [
            grades[key]
            for key, _ in _DIMENSIONS
            if grades[key] is not None
        ]
        if RATING_POOR in dimensional_grades:
            rating = RATING_POOR
        elif RATING_FAIR in dimensional_grades:
            rating = RATING_FAIR
        else:
            rating = RATING_GOOD

    strengths = []
    weaknesses = []
    for dimension, param_key in _DIMENSIONS:
        dimension_grade = grades[dimension]
        if dimension_grade == RATING_GOOD:
            param_value = {
                "latency": _formatted(average, 2),
                "stability": _formatted(
                    maximum / average if average and maximum is not None else None,
                    1,
                ),
                "loss": _formatted(loss_pct, 1),
                "gateway": _formatted(gateway_avg, 2),
                "ntp": (
                    str(int(ntp_failures))
                    if ntp_failures is not None
                    else ""
                ),
            }[dimension]
            strengths.append(
                {
                    "key": f"strength_{dimension}_good",
                    "params": {param_key: param_value},
                }
            )
        elif dimension_grade in (RATING_FAIR, RATING_POOR):
            param_value = {
                "latency": _formatted(average, 2),
                "stability": _formatted(
                    maximum / average if average and maximum is not None else None,
                    1,
                ),
                "loss": _formatted(loss_pct, 1),
                "gateway": _formatted(gateway_avg, 2),
                "ntp": (
                    str(int(ntp_failures))
                    if ntp_failures is not None
                    else ""
                ),
            }[dimension]
            weaknesses.append(
                {
                    "key": f"weakness_{dimension}_{dimension_grade}",
                    "params": {param_key: param_value},
                }
            )

    mismatch = _first_hop_mismatch(lan)
    if mismatch is not None:
        weaknesses.append(
            {"key": "weak_traceroute_first_hop", "params": mismatch}
        )

    suggestion_order = (
        ("stability", "suggest_stability"),
        ("loss", "suggest_loss"),
        ("latency", "suggest_latency"),
        ("gateway", "suggest_gateway"),
        ("ntp", "suggest_ntp"),
    )
    suggestions = [
        {"key": key, "params": {}}
        for dimension, key in suggestion_order
        if grades[dimension] in (RATING_FAIR, RATING_POOR)
    ]
    if grades["samples"] == RATING_INSUFFICIENT:
        suggestions.append({"key": "suggest_longer_run", "params": {}})
    if rating == RATING_GOOD:
        suggestions = [{"key": "suggest_none", "params": {}}]

    return {
        "rating": rating,
        "grades": grades,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
    }


def verdict_key(rating: str) -> str:
    return {
        RATING_GOOD: "verdict_good",
        RATING_FAIR: "verdict_fair",
        RATING_POOR: "verdict_poor",
        RATING_INSUFFICIENT: "verdict_insufficient",
    }.get(rating, "verdict_insufficient")
