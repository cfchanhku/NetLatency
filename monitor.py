"""Measure TCP latency and retrieve HKO time.

The host shortcuts are ``"1"`` and ``"SmartPlay"``; both select the default
SmartPLAY host. Lowercase ``"smartplay"`` is not a shortcut and follows the
normal hostname path, where it is lowercased then rejected for lacking a dot.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import socket
import time
from urllib.parse import urlparse

import ntplib


DEFAULT_HOST = "smartplay.lcsd.gov.hk"
DEFAULT_PORT = 443
NTP_SERVER = "stdtime.gov.hk"
HOST_ALIASES = {"SmartPlay": DEFAULT_HOST}
HOST_SHORTCUTS = {"1": DEFAULT_HOST, "SmartPlay": DEFAULT_HOST}


def resolve_host(raw: str) -> str:
    """Resolve a shortcut or editable host value to a normalized hostname.

    Shortcut matching is exact and case-sensitive. Other input is parsed as a
    hostname, lowercased, and checked for a dot unless it is ``localhost``.
    """
    value = raw.strip()
    if not value:
        raise ValueError("empty host")
    if value in HOST_SHORTCUTS:
        return HOST_SHORTCUTS[value]

    candidate = value
    if candidate.lower().startswith(("http://", "https://")):
        candidate = candidate.split("://", 1)[1]
    try:
        hostname = urlparse(f"//{candidate}").hostname
    except ValueError:
        raise ValueError("invalid host") from None
    if not hostname:
        raise ValueError("invalid host")
    hostname = hostname.lower()
    if "." not in hostname and hostname != "localhost":
        raise ValueError("invalid host")
    return hostname


def validate_interval(raw: str) -> int:
    """Return an integer probe interval from 2 through 10 seconds."""
    try:
        interval = int(raw)
    except ValueError:
        raise ValueError("invalid interval") from None
    if not 2 <= interval <= 10:
        raise ValueError("invalid interval")
    return interval


def next_ntp_delay(consecutive_failures: int) -> float:
    """Return the retry delay for the current number of NTP failures."""
    failures = max(0, consecutive_failures)
    if failures == 1:
        return 5.0
    if failures == 2:
        return 10.0
    if failures == 3:
        return 20.0
    return 30.0


def ntp_status(
    consecutive_failures: int,
    has_last_success: bool,
    age_seconds: float | None,
) -> str:
    """Classify NTP health for the status bar."""
    failures = max(0, consecutive_failures)
    if not has_last_success:
        return "unavailable" if failures >= 3 else "pending"
    if failures >= 3:
        return "stale"
    if age_seconds is not None and age_seconds > 90:
        return "stale"
    if failures in (1, 2):
        return "retrying"
    return "ok"


def sync_hko_offset_with_error(
    timeout: float = 2.0,
) -> tuple[tuple[float, float] | None, str | None]:
    """Return an NTP offset result plus private diagnostic text on failure."""
    try:
        response = ntplib.NTPClient().request(
            NTP_SERVER, version=3, timeout=timeout
        )
        tx_time = response.tx_time
        offset = tx_time - time.monotonic()
        return (offset, tx_time), None
    except Exception as exc:
        return None, str(exc) or type(exc).__name__


def sync_hko_offset(timeout: float = 2.0) -> tuple[float, float] | None:
    """Return the HKO-to-monotonic clock offset and NTP transmit time."""
    result, _ = sync_hko_offset_with_error(timeout)
    return result


def hko_now(offset: float) -> datetime:
    """Return current HKO time in the UTC+8 timezone."""
    return datetime.fromtimestamp(
        time.monotonic() + offset,
        tz=timezone(timedelta(hours=8)),
    )


def format_timestamp_ms(dt: datetime | None = None) -> str:
    """Format a datetime as YYYY-MM-DD HH:MM:SS.mmm."""
    timestamp = dt if dt is not None else datetime.now()
    return timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def advance_timestamp_ms(timestamp: datetime, elapsed_seconds: float) -> str:
    """Format a timestamp advanced by elapsed monotonic time."""
    return format_timestamp_ms(
        timestamp + timedelta(seconds=elapsed_seconds)
    )


def measure_tcp_latency(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    timeout: float = 3,
) -> float | None:
    """Return TCP connection latency in milliseconds, or None on socket errors."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return round((time.perf_counter() - start) * 1000, 2)
    except OSError:
        return None


def get_hko_time(timeout: float = 2) -> str:
    """Return HKO NTP time to millisecond precision or a readable error."""
    result = sync_hko_offset(timeout)
    if result is None:
        return "Time sync failed: NTP request failed"
    offset, _ = result
    return format_timestamp_ms(hko_now(offset))


if __name__ == "__main__":
    print(f"TCP latency: {measure_tcp_latency()} ms")
    print(f"HK Observatory time: {get_hko_time()}")
