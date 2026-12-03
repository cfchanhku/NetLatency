"""Pure helpers for interpreting network path measurements."""

from __future__ import annotations

import ipaddress
import math
from collections.abc import Iterable
from numbers import Real


def _finite_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def compute_wan_rtt(
    site_rtt_ms: float | None,
    router_rtt_ms: float | None,
) -> dict[str, float | bool | None]:
    """Return site-minus-router RTT, clamping non-positive deltas to zero."""
    site = _finite_number(site_rtt_ms)
    router = _finite_number(router_rtt_ms)
    if site is None or router is None:
        return {"wan_ms": None, "clamped": False, "available": False}

    difference = site - router
    if difference <= 0.0:
        return {"wan_ms": 0.0, "clamped": True, "available": True}
    return {
        "wan_ms": difference,
        "clamped": False,
        "available": True,
    }


def one_way_estimate(rtt_ms: float | None) -> float | None:
    """Estimate one-way delay as half the RTT; this is not a measurement."""
    rtt = _finite_number(rtt_ms)
    if rtt is None or rtt < 0.0:
        return None
    return rtt / 2.0


def click_to_server_one_way_ms(
    dns_ms: float | None,
    site_rtt_ms: float | None,
) -> float | None:
    """Return DNS duration plus estimated one-way site RTT when valid."""
    dns = _finite_number(dns_ms)
    if dns is None or dns < 0.0:
        return None
    path_ms = one_way_estimate(site_rtt_ms)
    if path_ms is None:
        return None
    total = dns + path_ms
    return total if math.isfinite(total) else None


def average_latency(values: Iterable[float | None]) -> float | None:
    """Return the mean of finite, non-negative latency values."""
    count = 0
    average = 0.0
    for value in values:
        number = _finite_number(value)
        if number is None or number < 0.0:
            continue
        count += 1
        average += (number - average) / count
    return average if count else None


def format_ms(value: float | None, digits: int = 1) -> str | None:
    """Format a finite millisecond value; return None for unavailable values."""
    number = _finite_number(value)
    if number is None:
        return None
    if not isinstance(digits, int) or isinstance(digits, bool) or digits < 0:
        raise ValueError("digits must be a non-negative integer")
    return f"{number:.{digits}f} ms"


def format_ip(value: str | None) -> str | None:
    """Return a canonical IP address, or None when no address is available."""
    if value is None:
        return None
    try:
        return ipaddress.ip_address(value).compressed
    except (TypeError, ValueError):
        return None


def is_likely_dns_cache_hit(
    elapsed_ms: float | None,
    threshold_ms: float = 1.0,
) -> bool:
    """Heuristically flag very fast DNS lookups; this does not prove a cache hit."""
    elapsed = _finite_number(elapsed_ms)
    threshold = _finite_number(threshold_ms)
    return (
        elapsed is not None
        and threshold is not None
        and elapsed >= 0.0
        and threshold >= 0.0
        and elapsed <= threshold
    )
