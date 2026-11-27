import pytest

from chart import (
    WINDOW_S,
    RingBuffer,
    clip_x,
    center_sample_index,
    format_age_label,
    format_tick_offset,
    label_stride,
    map_x,
    map_x_time,
    map_y,
    select_window_samples,
    time_axis_ticks,
    time_window,
    x_axis_ticks,
    y_bounds,
)


def test_ring_buffer_evicts_oldest_and_preserves_order():
    buffer = RingBuffer[int](capacity=3)
    buffer.append(1)
    buffer.append(2)
    buffer.append(3)

    assert len(buffer) == 3
    assert buffer.items() == [1, 2, 3]

    buffer.append(4)
    assert len(buffer) == 3
    assert buffer.items() == [2, 3, 4]


def test_ring_buffer_clear_empties_items():
    buffer = RingBuffer[int](capacity=2)
    buffer.append(1)

    buffer.clear()

    assert len(buffer) == 0
    assert buffer.items() == []


@pytest.mark.parametrize(
    ("average", "span", "expected"),
    (
        (10.0, 4.0, (6.0, 14.0)),
        (2.0, 4.0, (0.0, 6.0)),
        (0.0, 4.0, (0.0, 4.0)),
        (10.0, 2.5, (7.5, 12.5)),
    ),
)
def test_y_bounds(average, span, expected):
    assert y_bounds(average, span) == expected


def test_y_bounds_without_average_returns_none():
    assert y_bounds(None) is None


def test_map_y_maps_midpoint_and_clamps_out_of_range_values():
    assert map_y(5.0, 0.0, 10.0, 20.0, 120.0) == 70.0
    assert map_y(12.0, 0.0, 10.0, 20.0, 120.0) == 20.0
    assert map_y(-2.0, 0.0, 10.0, 20.0, 120.0) == 120.0


def test_map_y_equal_bounds_returns_vertical_midpoint():
    assert map_y(5.0, 5.0, 5.0, 20.0, 120.0) == 70.0


def test_map_x_spreads_samples_across_range():
    assert map_x(0, 5, 10.0, 90.0) == 10.0
    assert map_x(4, 5, 10.0, 90.0) == 90.0
    assert map_x(0, 1, 10.0, 90.0) == 90.0


def test_time_window_uses_fixed_sixty_seconds():
    assert WINDOW_S == 60.0
    assert time_window(100.0, 60.0) == (40.0, 100.0)


def test_map_x_time_maps_boundaries_and_midpoint_without_clamping():
    assert map_x_time(40.0, 40.0, 100.0, 10.0, 90.0) == 10.0
    assert map_x_time(100.0, 40.0, 100.0, 10.0, 90.0) == 90.0
    assert map_x_time(70.0, 40.0, 100.0, 10.0, 90.0) == 50.0
    assert map_x_time(39.99, 40.0, 100.0, 10.0, 90.0) is None
    assert map_x_time(100.01, 40.0, 100.0, 10.0, 90.0) is None
    assert map_x_time(5.0, 5.0, 5.0, 10.0, 90.0) == 90.0


def test_select_window_samples_keeps_one_neighbour_each_side():
    assert select_window_samples([], 10.0, 30.0) == []

    in_window = [
        (1.0, 1.0, 10.0),
        (2.0, 1.5, 20.0),
        (3.0, 2.0, 30.0),
    ]
    assert select_window_samples(in_window, 10.0, 30.0) == in_window

    samples = [
        (0.0, 0.0, 0.0),
        (1.0, 1.0, 10.0),
        (2.0, 1.5, 20.0),
        (3.0, 2.0, 30.0),
        (4.0, 2.5, 40.0),
        (5.0, 3.0, 50.0),
    ]
    assert select_window_samples(samples, 15.0, 35.0) == samples[1:5]


@pytest.mark.parametrize(
    ("x", "expected"),
    (
        (None, None),
        (-1.0, 0.0),
        (101.0, 100.0),
        (42.5, 42.5),
    ),
)
def test_clip_x(x, expected):
    assert clip_x(x, 0.0, 100.0) == expected


def test_time_axis_ticks_appends_exact_window_end_without_duplicates():
    assert time_axis_ticks(40.0, 100.0, 15.0) == [
        40.0,
        55.0,
        70.0,
        85.0,
        100.0,
    ]
    ticks = time_axis_ticks(40.0, 100.0, 15.0)
    assert ticks[-1] == 100.0
    assert ticks.count(100.0) == 1
    assert time_axis_ticks(99.0, 100.0, 15.0) == [99.0, 100.0]


def test_format_tick_offset_rounds_half_away_from_zero():
    assert format_tick_offset(100.0, 100.0) == "0s"
    assert format_tick_offset(55.0, 100.0) == "-45s"
    assert format_tick_offset(54.5, 100.0) == "-46s"


@pytest.mark.parametrize(
    ("total", "expected"),
    ((0, None), (1, 0), (2, 0), (3, 1), (5, 2), (120, 59)),
)
def test_center_sample_index(total, expected):
    assert center_sample_index(total) == expected


@pytest.mark.parametrize(
    ("sample_count", "plot_width_px", "min_spacing_px", "expected"),
    (
        (0, 400, 26.0, 1),
        (1, 400, 26.0, 1),
        (2, 400, 26.0, 1),
        (5, 400, 26.0, 1),
        (120, 400, 26.0, 8),
        (120, 0, 26.0, 1),
        (120, 400, 0.0, 1),
        (120, 1000, 26.0, 4),
    ),
)
def test_label_stride(sample_count, plot_width_px, min_spacing_px, expected):
    assert label_stride(sample_count, plot_width_px, min_spacing_px) == expected


@pytest.mark.parametrize(
    ("seconds", "expected"),
    (
        (0.0, "0s"),
        (-30.0, "-30s"),
        (-12.5, "-12.5s"),
        (-12.04, "-12s"),
        (-0.04, "0s"),
    ),
)
def test_format_age_label(seconds, expected):
    assert format_age_label(seconds) == expected


def test_x_axis_ticks_empty_and_single_sample():
    assert x_axis_ticks([], 400) == []
    assert x_axis_ticks([0.0], 400) == [(0, "0s")]


def test_x_axis_ticks_formats_actual_offsets_and_keeps_endpoints():
    offsets = [-40.0, -30.0, -20.0, -10.0, 0.0]

    assert x_axis_ticks(offsets, 400, max_ticks=5) == [
        (0, "-40s"),
        (1, "-30s"),
        (2, "-20s"),
        (3, "-10s"),
        (4, "0s"),
    ]


def test_x_axis_ticks_caps_and_orders_full_buffer_ticks():
    offsets = [float(index - 119) for index in range(120)]
    ticks = x_axis_ticks(offsets, 400, max_ticks=5)
    indices = [index for index, _ in ticks]

    assert len(ticks) == 5
    assert indices[0] == 0
    assert indices[-1] == 119
    assert indices == sorted(set(indices))
    assert ticks[-1] == (119, "0s")


def test_x_axis_ticks_returns_pairs_when_plot_width_is_zero():
    assert x_axis_ticks([-20.0, -10.0, 0.0], 0, max_ticks=3) == [
        (0, "-20s"),
        (1, "-10s"),
        (2, "0s"),
    ]


def test_x_axis_ticks_reduces_count_on_narrow_plots_but_keeps_endpoints():
    offsets = [float(index - 119) for index in range(120)]
    ticks = x_axis_ticks(offsets, 34, max_ticks=5)

    assert len(ticks) == 2
    assert ticks[0][0] == 0
    assert ticks[-1][0] == 119
