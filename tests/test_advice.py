import pytest

import advice


@pytest.mark.parametrize(
    ("value", "expected"),
    (
        (10.0, advice.RATING_GOOD),
        (20.0, advice.RATING_FAIR),
        (20.0001, advice.RATING_POOR),
        (None, None),
    ),
)
def test_grade_upper_boundaries(value, expected):
    assert advice.grade(value, 10.0, 20.0) == expected


def test_grade_inclusive_good_and_fair_boundaries():
    assert advice.grade(10.0, 10.0, 20.0) == advice.RATING_GOOD
    assert advice.grade(20.0, 10.0, 20.0) == advice.RATING_FAIR
    assert advice.grade(20.0001, 10.0, 20.0) == advice.RATING_POOR
    assert advice.grade(None, 10.0, 20.0) is None


def test_wan_latency_grader_cases():
    assert advice.grade_wan_latency(20.0) == advice.RATING_GOOD
    assert advice.grade_wan_latency(50.0) == advice.RATING_FAIR
    assert advice.grade_wan_latency(80.01) == advice.RATING_POOR
    assert advice.grade_wan_latency(None) is None


def test_wan_stability_grader_cases_and_zero_average():
    assert advice.grade_wan_stability(10.0, 20.0) == advice.RATING_GOOD
    assert advice.grade_wan_stability(10.0, 50.0) == advice.RATING_FAIR
    assert advice.grade_wan_stability(10.0, 60.0) == advice.RATING_POOR
    assert advice.grade_wan_stability(10.0, None) is None
    assert advice.grade_wan_stability(None, 10.0) is None
    assert advice.grade_wan_stability(0.0, 10.0) is None


def test_loss_grader_cases():
    assert advice.grade_loss(0.5) == advice.RATING_GOOD
    assert advice.grade_loss(1.0) == advice.RATING_FAIR
    assert advice.grade_loss(2.01) == advice.RATING_POOR
    assert advice.grade_loss(None) is None


def test_gateway_rtt_grader_cases():
    assert advice.grade_gateway_rtt(2.0) == advice.RATING_GOOD
    assert advice.grade_gateway_rtt(5.0) == advice.RATING_FAIR
    assert advice.grade_gateway_rtt(10.01) == advice.RATING_POOR
    assert advice.grade_gateway_rtt(None) is None


def test_ntp_failure_grader_cases():
    assert advice.grade_ntp_failures(0) == advice.RATING_GOOD
    assert advice.grade_ntp_failures(1) == advice.RATING_FAIR
    assert advice.grade_ntp_failures(3) == advice.RATING_POOR
    assert advice.grade_ntp_failures(None) is None


def test_sample_count_grader_boundaries():
    assert advice.grade_sample_count(0) == advice.RATING_INSUFFICIENT
    assert advice.grade_sample_count(9) == advice.RATING_INSUFFICIENT
    assert advice.grade_sample_count(10) == advice.RATING_FAIR
    assert advice.grade_sample_count(29) == advice.RATING_FAIR
    assert advice.grade_sample_count(30) == advice.RATING_GOOD
    assert advice.grade_sample_count(100) == advice.RATING_GOOD


def _all_good_stats():
    return {
        "avg": 20.0,
        "min": 10.0,
        "max": 30.0,
        "loss_pct": 0.0,
        "probes_total": 30,
        "probes_ok": 30,
        "ntp_failures": 0,
        "gateway_avg": 1.0,
    }


def test_analyse_all_good():
    result = advice.analyse(_all_good_stats())

    assert result["rating"] == advice.RATING_GOOD
    assert len(result["strengths"]) == 5
    assert all(
        isinstance(value, str)
        for item in result["strengths"]
        for value in item["params"].values()
    )
    assert result["strengths"][0]["params"] == {"avg": "20.00"}
    assert result["strengths"][1]["params"] == {"ratio": "1.5"}
    assert result["weaknesses"] == []
    assert result["suggestions"] == [
        {"key": "suggest_none", "params": {}}
    ]


def test_analyse_all_bad():
    result = advice.analyse(
        {
            "avg": 100.0,
            "min": 50.0,
            "max": 600.0,
            "loss_pct": 5.0,
            "probes_total": 30,
            "ntp_failures": 3,
            "gateway_avg": 20.0,
        }
    )

    assert result["rating"] == advice.RATING_POOR


def test_analyse_mixed_is_fair():
    result = advice.analyse(
        {
            "avg": 50.0,
            "min": 40.0,
            "max": 100.0,
            "loss_pct": 1.0,
            "probes_total": 30,
            "ntp_failures": 1,
            "gateway_avg": 5.0,
        }
    )

    assert result["rating"] == advice.RATING_FAIR


def test_analyse_insufficient_samples_suggests_longer_run():
    result = advice.analyse(
        {
            "avg": 100.0,
            "max": 600.0,
            "loss_pct": 5.0,
            "probes_total": 5,
            "ntp_failures": 3,
            "gateway_avg": 20.0,
        }
    )

    assert result["rating"] == advice.RATING_INSUFFICIENT
    assert {"key": "suggest_longer_run", "params": {}} in result["suggestions"]


def test_analyse_wan_latency_boundaries():
    assert advice.analyse(
        {"avg": 30.0, "max": 30.0, "probes_total": 30}
    )["grades"]["latency"] == advice.RATING_GOOD
    assert advice.analyse(
        {"avg": 80.0, "max": 80.0, "probes_total": 30}
    )["grades"]["latency"] == advice.RATING_FAIR
    assert advice.analyse(
        {"avg": 80.01, "max": 80.01, "probes_total": 30}
    )["grades"]["latency"] == advice.RATING_POOR


def test_analyse_shape_is_complete_for_missing_stats():
    result = advice.analyse({})

    assert set(result) == {
        "rating",
        "grades",
        "strengths",
        "weaknesses",
        "suggestions",
    }
    assert set(result["grades"]) == {
        "latency",
        "stability",
        "loss",
        "gateway",
        "ntp",
        "samples",
    }
    assert result["rating"] == advice.RATING_INSUFFICIENT


def test_analyse_reports_traceroute_first_hop_mismatch():
    lan = {
        "gateway_ip": "192.168.1.1",
        "traceroute": {
            "hops": [{"hop": 1, "ip": "10.0.0.1", "rtts_ms": [1.0]}]
        },
    }

    result = advice.analyse(_all_good_stats(), lan)

    assert {
        "key": "weak_traceroute_first_hop",
        "params": {"gateway": "192.168.1.1", "first_hop": "10.0.0.1"},
    } in result["weaknesses"]


def test_analyse_does_not_report_matching_traceroute_first_hop():
    lan = {
        "gateway_ip": "192.168.1.1",
        "traceroute": {
            "hops": [{"hop": 1, "ip": "192.168.1.1", "rtts_ms": [1.0]}]
        },
    }

    assert advice.analyse(_all_good_stats(), lan)["weaknesses"] == []


def test_verdict_key_maps_each_rating():
    assert advice.verdict_key(advice.RATING_GOOD) == "verdict_good"
    assert advice.verdict_key(advice.RATING_FAIR) == "verdict_fair"
    assert advice.verdict_key(advice.RATING_POOR) == "verdict_poor"
    assert (
        advice.verdict_key(advice.RATING_INSUFFICIENT)
        == "verdict_insufficient"
    )
