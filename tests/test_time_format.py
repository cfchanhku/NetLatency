from datetime import datetime
import re

from monitor import advance_timestamp_ms, format_timestamp_ms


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
