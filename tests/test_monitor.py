import errno
import re
import socket
import threading
import time

import ntplib
import pytest

import monitor
from monitor import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    get_hko_time,
    measure_dns,
    measure_tcp_latency,
    probe_router_tcp,
    resolve_site,
    resolve_host_ip,
)


@pytest.fixture(autouse=True)
def clear_site_resolution_cache():
    with monitor._site_cache_lock:
        monitor._site_cache.clear()
        monitor._site_tcp_failures.clear()
    yield
    with monitor._site_cache_lock:
        monitor._site_cache.clear()
        monitor._site_tcp_failures.clear()


def test_measure_tcp_latency_uses_requested_endpoint(monkeypatch):
    calls = []

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    def fake_create_connection(address, timeout):
        calls.append((address, timeout))
        return FakeConnection()

    monkeypatch.setattr(
        monitor.socket, "create_connection", fake_create_connection
    )
    latency = measure_tcp_latency(DEFAULT_HOST, DEFAULT_PORT, timeout=1)

    assert isinstance(latency, float)
    assert latency >= 0
    assert calls == [((DEFAULT_HOST, DEFAULT_PORT), 1)]


def test_measure_tcp_latency_returns_none_for_socket_error(monkeypatch):
    monkeypatch.setattr(
        monitor.socket,
        "create_connection",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            OSError("offline test")
        ),
    )
    assert measure_tcp_latency("127.0.0.1", 1, timeout=0.5) is None


def test_measure_tcp_latency_observes_preexisting_stop_event(monkeypatch):
    stop_event = threading.Event()
    stop_event.set()
    monkeypatch.setattr(
        monitor.socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: pytest.fail("unexpected DNS lookup"),
    )

    assert (
        measure_tcp_latency(
            "203.0.113.1",
            443,
            stop_event=stop_event,
        )
        is None
    )


@pytest.mark.parametrize(
    ("family", "address", "expected_family"),
    (
        (socket.AF_INET, ("203.0.113.8", 443), "ipv4"),
        (
            socket.AF_INET6,
            ("2001:db8::8", 443, 0, 0),
            "ipv6",
        ),
    ),
)
def test_measure_dns_returns_address_family_and_elapsed(
    monkeypatch, family, address, expected_family
):
    calls = []

    def fake_getaddrinfo(host, port, **kwargs):
        calls.append((host, port, kwargs))
        return [(family, socket.SOCK_STREAM, 6, "", address)]

    monkeypatch.setattr(monitor.socket, "getaddrinfo", fake_getaddrinfo)

    result = measure_dns("example.com", port=443)

    assert result["ip"] == address[0]
    assert result["family"] == expected_family
    assert isinstance(result["elapsed_ms"], float)
    assert result["elapsed_ms"] >= 0.0
    assert result["error"] is None
    assert calls == [
        (
            "example.com",
            443,
            {"type": socket.SOCK_STREAM},
        )
    ]


def test_measure_dns_returns_error_instead_of_raising(monkeypatch):
    monkeypatch.setattr(
        monitor.socket,
        "getaddrinfo",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            socket.gaierror("offline mock")
        ),
    )

    result = measure_dns("example.com")

    assert result["ip"] is None
    assert result["family"] is None
    assert result["elapsed_ms"] >= 0.0
    assert result["error"] == "offline mock"


def test_measure_dns_timeout_returns_without_waiting_for_resolver(monkeypatch):
    entered = threading.Event()
    release = threading.Event()

    def blocked_getaddrinfo(*_args, **_kwargs):
        entered.set()
        release.wait(timeout=1)
        return []

    monkeypatch.setattr(
        monitor.socket, "getaddrinfo", blocked_getaddrinfo
    )
    started = time.perf_counter()
    result = measure_dns("example.com", timeout=0.02)

    assert entered.is_set()
    assert time.perf_counter() - started < 0.5
    assert result["ip"] is None
    assert result["error"] == "DNS lookup timed out"
    release.set()


def test_probe_router_tcp_treats_refusal_as_a_tcp_reply(monkeypatch):
    calls = []

    def refuse(address, timeout):
        calls.append((address, timeout))
        raise ConnectionRefusedError(errno.ECONNREFUSED, "refused")

    monkeypatch.setattr(monitor.socket, "create_connection", refuse)

    result = probe_router_tcp("192.0.2.1", ports=(80, 443))

    assert result["rtt_ms"] is not None
    assert result["port"] == 80
    assert result["method"] == "tcp"
    assert result["error"] is None
    assert len(calls) == 1
    assert calls[0][0] == ("192.0.2.1", 80)
    assert 0.0 < calls[0][1] <= 0.3


def test_probe_router_tcp_moves_on_after_timeouts(monkeypatch):
    ports = []

    def timeout(address, **kwargs):
        ports.append(address[1])
        raise socket.timeout("timed out")

    monkeypatch.setattr(monitor.socket, "create_connection", timeout)

    result = probe_router_tcp(
        "192.0.2.1",
        ports=(80, 443, 53),
        timeout=0.3,
    )

    assert ports == [80, 443, 53]
    assert result == {
        "rtt_ms": None,
        "port": None,
        "method": None,
        "error": "timed out",
    }


def test_probe_router_tcp_closes_successful_connection(monkeypatch):
    class FakeConnection:
        closed = False

        def close(self):
            self.closed = True

    connection = FakeConnection()
    calls = []

    def fake_create_connection(address, timeout):
        calls.append((address, timeout))
        return connection

    monkeypatch.setattr(
        monitor.socket, "create_connection", fake_create_connection
    )

    result = probe_router_tcp("192.0.2.1", ports=(443,))

    assert result["method"] == "tcp"
    assert result["port"] == 443
    assert result["rtt_ms"] >= 0.0
    assert connection.closed


def test_resolve_site_cache_expires_after_300_seconds(monkeypatch):
    now = [100.0]
    resolutions = []

    def fake_dns(host, timeout=None):
        resolutions.append(host)
        return {
            "ip": f"203.0.113.{len(resolutions)}",
            "family": "ipv4",
            "elapsed_ms": 1.0,
            "error": None,
        }

    monkeypatch.setattr(monitor, "measure_dns", fake_dns)
    monkeypatch.setattr(monitor.time, "monotonic", lambda: now[0])

    first = resolve_site("example.com", force=True)
    now[0] = 400.0
    cached = resolve_site("example.com")

    assert cached["ip"] == first["ip"]
    assert len(resolutions) == 1

    now[0] = 400.001
    refreshed = resolve_site("example.com")

    assert refreshed["ip"] != first["ip"]
    assert len(resolutions) == 2


def test_resolve_site_re_resolves_after_three_tcp_failures(monkeypatch):
    resolutions = []

    def fake_dns(host, timeout=None):
        resolutions.append(host)
        return {
            "ip": f"203.0.113.{len(resolutions)}",
            "family": "ipv4",
            "elapsed_ms": 1.0,
            "error": None,
        }

    monkeypatch.setattr(monitor, "measure_dns", fake_dns)
    resolve_site("example.com", force=True)
    resolve_site("example.com", tcp_succeeded=False)
    resolve_site("example.com", tcp_succeeded=False)

    assert len(resolutions) == 1
    refreshed = resolve_site("example.com", tcp_succeeded=False)

    assert len(resolutions) == 2
    assert refreshed["ip"] == "203.0.113.2"


def test_resolve_site_success_resets_consecutive_failure_count(monkeypatch):
    resolutions = []

    def fake_dns(host, timeout=None):
        resolutions.append(host)
        return {
            "ip": "203.0.113.8",
            "family": "ipv4",
            "elapsed_ms": 1.0,
            "error": None,
        }

    monkeypatch.setattr(monitor, "measure_dns", fake_dns)
    resolve_site("example.com", force=True)
    resolve_site("example.com", tcp_succeeded=False)
    resolve_site("example.com", tcp_succeeded=False)
    resolve_site("example.com", tcp_succeeded=True)
    resolve_site("example.com", tcp_succeeded=False)

    assert len(resolutions) == 1


def test_resolve_host_ip_uses_getaddrinfo_in_worker(monkeypatch):
    caller_thread = threading.current_thread()
    called_threads = []

    def fake_getaddrinfo(host, port, **kwargs):
        called_threads.append(threading.current_thread())
        assert host == "example.com"
        assert port == DEFAULT_PORT
        assert kwargs["type"] == monitor.socket.SOCK_STREAM
        return [
            (
                monitor.socket.AF_INET,
                monitor.socket.SOCK_STREAM,
                6,
                "",
                ("203.0.113.8", port),
            )
        ]

    monkeypatch.setattr(monitor.socket, "getaddrinfo", fake_getaddrinfo)

    elapsed, address = resolve_host_ip("example.com")

    assert elapsed >= 0
    assert address == "203.0.113.8"
    assert called_threads and called_threads[0] is not caller_thread


def test_resolve_host_ip_returns_after_timeout(monkeypatch):
    entered = threading.Event()
    release = threading.Event()

    def blocked_getaddrinfo(*_args, **_kwargs):
        entered.set()
        release.wait(timeout=1)
        return []

    monkeypatch.setattr(
        monitor.socket, "getaddrinfo", blocked_getaddrinfo
    )
    started = time.monotonic()
    elapsed, address = resolve_host_ip("example.com", timeout=0.05)

    assert entered.is_set()
    assert elapsed < 0.5
    assert address is None
    release.set()


def test_resolve_host_ip_observes_stop_while_lookup_is_blocked(monkeypatch):
    entered = threading.Event()
    release = threading.Event()
    stop_event = threading.Event()

    def blocked_getaddrinfo(*_args, **_kwargs):
        entered.set()
        release.wait(timeout=1)
        return []

    monkeypatch.setattr(
        monitor.socket, "getaddrinfo", blocked_getaddrinfo
    )

    def request_stop():
        assert entered.wait(timeout=1)
        stop_event.set()

    stopper = threading.Thread(target=request_stop)
    stopper.start()
    started = time.monotonic()
    elapsed, address = resolve_host_ip(
        "example.com",
        timeout=5,
        stop_event=stop_event,
    )

    release.set()
    stopper.join(timeout=1)
    assert time.monotonic() - started < 0.5
    assert elapsed < 0.5
    assert address is None


def test_get_hko_time_returns_formatted_time_or_failure(monkeypatch):
    class FakeResponse:
        tx_time = 1_795_585_200.125

    monkeypatch.setattr(
        ntplib.NTPClient,
        "request",
        lambda *_args, **_kwargs: FakeResponse(),
    )
    result = get_hko_time()

    assert isinstance(result, str)
    if result.startswith("Time sync failed"):
        assert result.startswith("Time sync failed: ")
    else:
        assert re.fullmatch(
            r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}", result
        )


def test_get_hko_time_returns_failure_when_request_raises(monkeypatch):
    def raise_error(self, *args, **kwargs):
        raise RuntimeError("test failure")

    monkeypatch.setattr(ntplib.NTPClient, "request", raise_error)

    assert get_hko_time().startswith("Time sync failed: ")
