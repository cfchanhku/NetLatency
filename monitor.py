"""Measure TCP latency and retrieve HKO time.

The host shortcuts are ``"1"`` and ``"SmartPlay"``; both select the default
SmartPLAY host. Lowercase ``"smartplay"`` is not a shortcut and follows the
normal hostname path, where it is lowercased then rejected for lacking a dot.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import errno
import math
import select
import socket
import threading
import time
from urllib.parse import urlparse

import ntplib


DEFAULT_HOST = "smartplay.lcsd.gov.hk"
DEFAULT_PORT = 443
NTP_SERVER = "stdtime.gov.hk"
HOST_ALIASES = {"SmartPlay": DEFAULT_HOST}
HOST_SHORTCUTS = {"1": DEFAULT_HOST, "SmartPlay": DEFAULT_HOST}
SITE_CACHE_TTL_SECONDS = 300.0
SITE_FAILURES_BEFORE_RESOLVE = 3
_site_cache: dict[str, dict[str, object]] = {}
_site_tcp_failures: dict[str, int] = {}
_site_cache_lock = threading.RLock()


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


def format_clock_ms(dt: datetime) -> str:
    """Format a datetime as HH:MM:SS.mmm."""
    return dt.strftime("%H:%M:%S.%f")[:-3]


def subtract_milliseconds(dt: datetime, milliseconds: float) -> datetime:
    """Subtract milliseconds from a datetime without changing its timezone."""
    return dt - timedelta(milliseconds=milliseconds)


def advance_timestamp_ms(timestamp: datetime, elapsed_seconds: float) -> str:
    """Format a timestamp advanced by elapsed monotonic time."""
    return format_timestamp_ms(
        timestamp + timedelta(seconds=elapsed_seconds)
    )


def measure_tcp_latency(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    timeout: float = 3,
    stop_event: threading.Event | None = None,
) -> float | None:
    """Return TCP connection latency in milliseconds, or None on socket errors."""
    start = time.perf_counter()
    if stop_event is not None:
        if stop_event.is_set():
            return None
        deadline = start + max(0.0, timeout)
        try:
            addresses = socket.getaddrinfo(
                host, port, type=socket.SOCK_STREAM
            )
        except OSError:
            return None

        pending_errors = {
            errno.EINPROGRESS,
            errno.EWOULDBLOCK,
            errno.EALREADY,
            errno.EINTR,
        }
        if hasattr(errno, "WSAEWOULDBLOCK"):
            pending_errors.add(errno.WSAEWOULDBLOCK)
        for family, socktype, proto, _canonname, address in addresses:
            if stop_event.is_set():
                return None
            try:
                connection = socket.socket(family, socktype, proto)
                with connection:
                    connection.setblocking(False)
                    result = connection.connect_ex(address)
                    if result == 0:
                        return round(
                            (time.perf_counter() - start) * 1000, 2
                        )
                    if result not in pending_errors:
                        continue

                    while not stop_event.is_set():
                        remaining = deadline - time.perf_counter()
                        if remaining <= 0:
                            return None
                        _readable, writable, exceptional = select.select(
                            [],
                            [connection],
                            [connection],
                            min(remaining, 0.1),
                        )
                        if exceptional:
                            break
                        if writable:
                            if connection.getsockopt(
                                socket.SOL_SOCKET, socket.SO_ERROR
                            ) == 0:
                                return round(
                                    (time.perf_counter() - start) * 1000, 2
                                )
                            break
            except OSError:
                continue
        return None

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return round((time.perf_counter() - start) * 1000, 2)
    except OSError:
        return None


def measure_dns(
    host: str,
    port: int = DEFAULT_PORT,
    timeout: float | None = None,
) -> dict[str, str | float | None]:
    """Resolve a host and return its first IPv4/IPv6 address and elapsed time.

    A finite timeout bounds how long the caller waits; the standard-library
    resolver itself cannot be cancelled if that wait expires.
    """
    started = time.perf_counter()
    result: dict[str, str | float | None] = {
        "ip": None,
        "family": None,
        "elapsed_ms": None,
        "error": None,
    }

    def lookup() -> tuple[str | None, str | None, str | None]:
        try:
            addresses = socket.getaddrinfo(
                host, port, type=socket.SOCK_STREAM
            )
            for family, _socktype, _proto, _canonname, address in addresses:
                if not address or not isinstance(address[0], str):
                    continue
                if family == socket.AF_INET:
                    return address[0], "ipv4", None
                if family == socket.AF_INET6:
                    return address[0], "ipv6", None
            return None, None, "No IPv4 or IPv6 address returned"
        except Exception as exc:
            return None, None, str(exc) or type(exc).__name__

    try:
        if timeout is None:
            ip, family, error = lookup()
        else:
            timeout_value = float(timeout)
            if not math.isfinite(timeout_value) or timeout_value < 0.0:
                raise ValueError("timeout must be a finite non-negative value")
            completed = threading.Event()
            outcome: list[tuple[str | None, str | None, str | None]] = []

            def resolve() -> None:
                outcome.append(lookup())
                completed.set()

            threading.Thread(
                target=resolve,
                name="dns-measurement",
                daemon=True,
            ).start()
            if not completed.wait(timeout_value):
                ip, family = None, None
                error = "DNS lookup timed out"
            else:
                ip, family, error = outcome[0]
        result.update(
            ip=ip,
            family=family,
            elapsed_ms=max(0.0, (time.perf_counter() - started) * 1000.0),
            error=error,
        )
    except Exception as exc:
        result.update(
            elapsed_ms=max(0.0, (time.perf_counter() - started) * 1000.0),
            error=str(exc) or type(exc).__name__,
        )
    return result


def probe_router_tcp(
    gateway: str,
    ports: tuple[int, ...] = (80, 443, 53),
    timeout: float = 0.3,
) -> dict[str, float | int | str | None]:
    """Measure a bounded TCP RTT to the gateway, trying ports in order.

    A connection refusal is a valid TCP reply and is timed like a successful
    connection. The socket is closed immediately after a successful connect.
    """
    started = time.perf_counter()
    try:
        timeout_value = float(timeout)
        if not math.isfinite(timeout_value) or timeout_value < 0.0:
            raise ValueError("timeout must be a finite non-negative value")
    except (TypeError, ValueError, OverflowError) as exc:
        return {
            "rtt_ms": None,
            "port": None,
            "method": None,
            "error": str(exc) or "invalid timeout",
        }

    deadline = started + timeout_value
    last_error: str | None = None
    for port in ports:
        remaining = deadline - time.perf_counter()
        if remaining <= 0.0:
            break
        try:
            connection = socket.create_connection(
                (gateway, port),
                timeout=remaining,
            )
        except OSError as exc:
            refused_codes = {
                errno.ECONNREFUSED,
                getattr(errno, "WSAECONNREFUSED", 10061),
            }
            if (
                isinstance(exc, ConnectionRefusedError)
                or exc.errno in refused_codes
                or getattr(exc, "winerror", None) in refused_codes
            ):
                return {
                    "rtt_ms": max(
                        0.0, (time.perf_counter() - started) * 1000.0
                    ),
                    "port": port,
                    "method": "tcp",
                    "error": None,
                }
            last_error = str(exc) or type(exc).__name__
            continue

        try:
            elapsed_ms = max(
                0.0, (time.perf_counter() - started) * 1000.0
            )
        finally:
            connection.close()
        return {
            "rtt_ms": elapsed_ms,
            "port": port,
            "method": "tcp",
            "error": None,
        }

    return {
        "rtt_ms": None,
        "port": None,
        "method": None,
        "error": last_error or "TCP probe timed out",
    }


def resolve_site(
    host: str,
    *,
    force: bool = False,
    tcp_succeeded: bool | None = None,
    timeout: float | None = None,
) -> dict[str, str | float | None]:
    """Return a cached DNS result, refreshing after 300 s or three TCP misses."""
    key = host.strip().casefold()
    with _site_cache_lock:
        if tcp_succeeded is True:
            _site_tcp_failures[key] = 0
        elif tcp_succeeded is False:
            failures = _site_tcp_failures.get(key, 0) + 1
            _site_tcp_failures[key] = failures
            if failures >= SITE_FAILURES_BEFORE_RESOLVE:
                force = True

        now = time.monotonic()
        cached = _site_cache.get(key)
        cache_age = (
            float("inf")
            if cached is None
            else now - float(cached["measured_at"])
        )
        if (
            not force
            and cached is not None
            and cache_age <= SITE_CACHE_TTL_SECONDS
        ):
            return dict(cached)

        result = measure_dns(host, timeout=timeout)
        measured_at = time.monotonic()
        cached_result: dict[str, str | float | None] = {
            "ip": result["ip"],
            "family": result["family"],
            "elapsed_ms": result["elapsed_ms"],
            "error": result["error"],
            "measured_at": measured_at,
        }
        _site_cache[key] = cached_result
        _site_tcp_failures[key] = 0
        return dict(cached_result)


def resolve_host_ip(
    host: str,
    port: int = DEFAULT_PORT,
    timeout: float = 3.0,
    stop_event: threading.Event | None = None,
) -> tuple[float, str | None]:
    """Resolve a host off-thread, returning bounded elapsed seconds and an IP."""
    started = time.monotonic()
    if stop_event is not None and stop_event.is_set():
        return 0.0, None

    completed = threading.Event()
    resolved: list[str | None] = []

    def lookup() -> None:
        try:
            addresses = socket.getaddrinfo(
                host, port, type=socket.SOCK_STREAM
            )
            resolved.append(
                next(
                    (
                        item[4][0]
                        for item in addresses
                        if item[4] and isinstance(item[4][0], str)
                    ),
                    None,
                )
            )
        except OSError:
            resolved.append(None)
        finally:
            completed.set()

    threading.Thread(
        target=lookup,
        name="host-resolve",
        daemon=True,
    ).start()
    deadline = started + max(0.0, timeout)
    while not completed.is_set():
        if stop_event is not None and stop_event.is_set():
            return max(0.0, time.monotonic() - started), None
        remaining = deadline - time.monotonic()
        if remaining <= 0.0:
            return max(0.0, time.monotonic() - started), None
        completed.wait(min(remaining, 0.1))
    return max(0.0, time.monotonic() - started), resolved[0]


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
