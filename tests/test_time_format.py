from datetime import datetime, timedelta, timezone
import re

from monitor import (
    advance_timestamp_ms,
    format_clock_ms,
    format_timestamp_ms,
    subtract_milliseconds,
)


TIMESTAMP_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}$"
)


def test_format_timestamp_ms_has_exactly_three_fractional_digits():
    timestamp = format_timestamp_ms(
        datetime(2026, 11, 25, 7, 0, 0, 123456)
    )

    assert TIMESTAMP_PATTERN.fullmatch(timestamp)
    assert timestamp.endswith(".123")
    assert len(timestamp.rpartition(".")[2]) == 3


def test_format_timestamp_ms_uses_current_time_when_none():
    timestamp = format_timestamp_ms(None)

    assert TIMESTAMP_PATTERN.fullmatch(timestamp)


def test_advance_timestamp_ms_carries_across_second_and_day_boundaries():
    timestamp = advance_timestamp_ms(
        datetime(2026, 11, 25, 23, 59, 59, 900000), 0.2
    )

    assert timestamp == "2026-11-26 00:00:00.100"


def test_format_clock_ms_is_zero_padded_and_truncates_microseconds():
    timestamp = format_clock_ms(
        datetime(
            2026,
            11,
            25,
            3,
            4,
            5,
            999999,
            tzinfo=timezone.utc,
        )
    )

    assert timestamp == "03:04:05.999"
    assert re.fullmatch(r"\d{2}:\d{2}:\d{2}\.\d{3}", timestamp)


def test_subtract_milliseconds_preserves_timezone_across_boundaries():
    local_tz = timezone(timedelta(hours=8))
    second_boundary = datetime(
        2026, 11, 25, 12, 0, 0, 5000, tzinfo=local_tz
    )
    day_boundary = datetime(
        2026, 11, 25, 0, 0, 0, 5000, tzinfo=timezone.utc
    )

    second_result = subtract_milliseconds(second_boundary, 12.4)
    day_result = subtract_milliseconds(day_boundary, 12.4)

    assert second_result == datetime(
        2026, 11, 25, 11, 59, 59, 992600, tzinfo=local_tz
    )
    assert second_result.tzinfo is local_tz
    assert day_result == datetime(
        2026, 11, 24, 23, 59, 59, 992600, tzinfo=timezone.utc
    )
    assert day_result.tzinfo is timezone.utc
