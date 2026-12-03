import math

import pytest

import pathmetrics


@pytest.mark.parametrize(
    ("site_rtt", "router_rtt", "wan_ms", "clamped"),
    (
        (18.5, 3.0, 15.5, False),
        (3.0, 3.0, 0.0, True),
        (2.0, 3.0, 0.0, True),
        (0.0, 3.0, 0.0, True),
    ),
)
def test_compute_wan_rtt_available_cases(
    site_rtt, router_rtt, wan_ms, clamped
):
    result = pathmetrics.compute_wan_rtt(site_rtt, router_rtt)

    assert result == {
        "wan_ms": wan_ms,
        "clamped": clamped,
        "available": True,
    }


@pytest.mark.parametrize(
    ("site_rtt", "router_rtt"),
    (
        (None, 1.0),
        (1.0, None),
        (None, None),
        (math.nan, 1.0),
        (1.0, math.nan),
        (math.inf, 1.0),
        (1.0, -math.inf),
        (10**400, 1.0),
    ),
)
def test_compute_wan_rtt_unavailable_inputs(site_rtt, router_rtt):
    assert pathmetrics.compute_wan_rtt(site_rtt, router_rtt) == {
        "wan_ms": None,
        "clamped": False,
        "available": False,
    }


@pytest.mark.parametrize(
    ("rtt", "estimate"),
    (
        (24.0, 12.0),
        (0.0, 0.0),
        (None, None),
        (-1.0, None),
        (math.nan, None),
        (math.inf, None),
        (-math.inf, None),
    ),
)
def test_one_way_estimate_is_half_rtt_or_unavailable(rtt, estimate):
    assert pathmetrics.one_way_estimate(rtt) == estimate


@pytest.mark.parametrize(
    ("dns_ms", "site_rtt_ms", "expected"),
    (
        (0.4, 20.0, 10.4),
        (0.0, 20.0, 10.0),
        (0.0, 0.0, 0.0),
        (None, 20.0, None),
        (0.4, None, None),
        (math.nan, 20.0, None),
        (0.4, math.inf, None),
        (math.inf, 20.0, None),
        (0.4, math.nan, None),
        (-0.1, 20.0, None),
    ),
)
def test_click_to_server_one_way_uses_dns_plus_half_site_rtt(
    dns_ms, site_rtt_ms, expected
):
    assert (
        pathmetrics.click_to_server_one_way_ms(dns_ms, site_rtt_ms)
        == expected
    )


@pytest.mark.parametrize(
    ("values", "expected"),
    (
        ([], None),
        ([None, None], None),
        ([None, 4.0, 8.0], 6.0),
        ([7.5], 7.5),
        ([-1.0, math.nan, math.inf, -math.inf], None),
        ([1.0, -2.0, 3.0], 2.0),
    ),
)
def test_average_latency_uses_only_finite_non_negative_values(
    values, expected
):
    assert pathmetrics.average_latency(values) == expected


def test_average_latency_accepts_iterators_and_avoids_sum_overflow():
    assert pathmetrics.average_latency(iter((1e308, 1e308))) == 1e308


def test_format_ms_uses_stable_precision_and_returns_none_for_missing():
    assert pathmetrics.format_ms(1.256) == "1.3 ms"
    assert pathmetrics.format_ms(1.256, digits=2) == "1.26 ms"
    assert pathmetrics.format_ms(0.0) == "0.0 ms"
    assert pathmetrics.format_ms(None) is None
    assert pathmetrics.format_ms(math.nan) is None
    assert pathmetrics.format_ms(math.inf) is None


def test_format_ms_rejects_negative_precision():
    with pytest.raises(ValueError):
        pathmetrics.format_ms(1.0, digits=-1)


def test_format_ip_canonicalizes_addresses_and_preserves_unavailable():
    assert pathmetrics.format_ip("203.0.113.8") == "203.0.113.8"
    assert (
        pathmetrics.format_ip("2001:0db8:0:0:0:0:0:1")
        == "2001:db8::1"
    )
    assert pathmetrics.format_ip(None) is None
    assert pathmetrics.format_ip("not an ip") is None


@pytest.mark.parametrize(
    ("elapsed", "threshold", "expected"),
    (
        (0.0, 1.0, True),
        (1.0, 1.0, True),
        (1.01, 1.0, False),
        (None, 1.0, False),
        (-0.1, 1.0, False),
        (math.nan, 1.0, False),
        (math.inf, 1.0, False),
        (0.5, -1.0, False),
        (0.5, math.inf, False),
    ),
)
def test_dns_cache_hit_is_only_a_fast_lookup_heuristic(
    elapsed, threshold, expected
):
    assert (
        pathmetrics.is_likely_dns_cache_hit(elapsed, threshold)
        is expected
    )
