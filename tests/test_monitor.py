import re
import socket

import ntplib
import pytest

from monitor import DEFAULT_HOST, DEFAULT_PORT, get_hko_time, measure_tcp_latency


@pytest.mark.network
def test_measure_tcp_latency_against_smartplay():
    try:
        with socket.create_connection(
            (DEFAULT_HOST, DEFAULT_PORT), timeout=1
        ):
            pass
    except OSError:
        pytest.skip("SmartPlay host is unreachable")

    latency = measure_tcp_latency()

    assert isinstance(latency, float)
    assert latency > 0


def test_measure_tcp_latency_returns_none_for_unreachable_local_port():
    assert measure_tcp_latency("127.0.0.1", 1, timeout=0.5) is None


def test_get_hko_time_returns_formatted_time_or_failure():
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
