import pytest

from monitor import next_ntp_delay, ntp_status


@pytest.mark.parametrize(
    ("failures", "expected"),
    (
        (0, 30.0),
        (1, 5.0),
        (2, 10.0),
        (3, 20.0),
        (4, 30.0),
        (10, 30.0),
        (-1, 30.0),
    ),
)
def test_next_ntp_delay(failures, expected):
    delay = next_ntp_delay(failures)

    assert delay == expected
    assert isinstance(delay, float)


@pytest.mark.parametrize(
    ("failures", "has_success", "age", "expected"),
    (
        (0, False, None, "pending"),
        (2, False, None, "pending"),
        (3, False, None, "unavailable"),
        (0, True, 12.0, "ok"),
        (1, True, 12.0, "retrying"),
        (2, True, 45.0, "retrying"),
        (3, True, 45.0, "stale"),
        (0, True, 120.0, "stale"),
        (1, True, 120.0, "stale"),
        (0, True, None, "ok"),
    ),
)
def test_ntp_status_truth_table(failures, has_success, age, expected):
    assert ntp_status(failures, has_success, age) == expected
