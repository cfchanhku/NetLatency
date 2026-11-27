from datetime import datetime, timedelta, timezone

import ntplib

import monitor


HKO_TIMEZONE = timezone(timedelta(hours=8))


def test_hko_now_returns_aware_utc_plus_8_datetime(monkeypatch):
    monotonic_value = 100.0
    offset = 1_700_000_000.25 - monotonic_value
    monkeypatch.setattr(
        monitor.time, "monotonic", lambda: monotonic_value
    )

    result = monitor.hko_now(offset)
    expected = datetime.fromtimestamp(
        monotonic_value + offset, tz=HKO_TIMEZONE
    )

    assert result == expected
    assert result.utcoffset() == timedelta(hours=8)


def test_hko_now_tracks_monotonic_advance(monkeypatch):
    monotonic_values = iter((100.0, 100.25))
    monkeypatch.setattr(
        monitor.time, "monotonic", lambda: next(monotonic_values)
    )
    offset = 1_700_000_000.0 - 100.0

    first = monitor.hko_now(offset)
    second = monitor.hko_now(offset)

    assert second - first == timedelta(milliseconds=250)


def test_sync_hko_offset_returns_none_when_request_fails(monkeypatch):
    def fail_request(self, *args, **kwargs):
        raise RuntimeError("NTP unavailable")

    monkeypatch.setattr(ntplib.NTPClient, "request", fail_request)

    assert monitor.sync_hko_offset() is None


def test_sync_hko_offset_with_error_preserves_exception_text(monkeypatch):
    def fail_request(self, *args, **kwargs):
        raise RuntimeError("NTP timed out")

    monkeypatch.setattr(ntplib.NTPClient, "request", fail_request)

    result, error = monitor.sync_hko_offset_with_error()

    assert result is None
    assert error == "NTP timed out"


def test_sync_hko_offset_returns_offset_and_transmit_time(monkeypatch):
    transmit_time = 1_700_000_123.5

    class Response:
        tx_time = transmit_time

    def fake_request(self, server, version, timeout):
        assert server == monitor.NTP_SERVER
        assert version == 3
        return Response()

    monkeypatch.setattr(ntplib.NTPClient, "request", fake_request)
    monkeypatch.setattr(monitor.time, "monotonic", lambda: 100.0)

    result = monitor.sync_hko_offset(timeout=1.5)

    assert result is not None
    offset, tx = result
    assert isinstance(offset, float)
    assert offset == transmit_time - 100.0
    assert tx == transmit_time
