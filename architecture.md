# Architecture

Version: 1.44.0

## Project Overview

A lightweight Python desktop diagnostic tool for TCP latency to `smartplay.lcsd.gov.hk:443`, Hong Kong Observatory time from `stdtime.gov.hk` via NTP, and optional scheduled mouse clicks against that clock.

## Goals & Non-Goals

Provide a simple cross-platform view of connection latency and NTP time. This is not a booking bot, does not automate bookings, and does not aim to improve booking success.

## Tech Stack

Python, Tkinter, `ntplib`, `pynput`, and PyInstaller; `pytest` is used for development testing.

## File Structure

```text
app.py
autoclick.py
area_picker.py
advice.py
monitor.py
pathmetrics.py
report.py
lan_diag.py
i18n.py
chart.py
pulse.py
version.py
requirements.txt
architecture.md
changelog.md
README.md
TEST_REPORT.md
.gitignore
pytest.ini
build_win.bat
build_mac.sh
tests/
├── __init__.py
├── test_monitor.py
├── test_i18n.py
├── test_version.py
├── test_time_format.py
├── test_hko_clock.py
├── test_app_state.py
├── test_advice.py
├── test_brand_neutral.py
├── test_host_resolve.py
├── test_chart.py
├── test_ntp_status.py
├── test_report.py
├── test_lan_diag.py
├── test_lan_panel.py
├── test_pathmetrics.py
├── test_pulse.py
├── test_layout.py
├── test_rtt_benchmarks.py
├── test_area_picker.py
└── test_autoclick.py
```

## Module Responsibilities

- `app.py`: Tkinter interface, probe controls, result queue polling, chart rendering, recording lifecycle, report window, Local Network, Request Path and Scheduled Click panels, live assessment verdict, and display statistics. The main window measures its content and sizes itself to the usable screen.
- `autoclick.py`: Tk-free rectangle geometry, millisecond HKO preset-time parsing, delayed `pynput` mouse click helper, and cancellable scheduled click worker with error callbacks.
- `area_picker.py`: borderless Tk `Toplevel` and Canvas overlay spanning the virtual desktop for drawing, moving, resizing, and confirming a global screen-space rectangle; Windows UI setup uses per-monitor-v2 DPI awareness and verifies physical overlay bounds.
- `advice.py`: pure, deterministic threshold grading and assessment-key generation; no Tkinter, I/O, subprocess, or localization dependency.
- `monitor.py`: measures site TCP latency and bounded DNS/router TCP probes, caches resolved site addresses, and provides HKO NTP offset and time helpers; contains no GUI code.
- `pathmetrics.py`: Tk-free, I/O-free helpers for WAN RTT deltas, clamping, one-way RTT and click-to-server estimates, formatting, and the DNS-cache heuristic.
- `report.py`: Tk-free recording mode, localized plain-text report helpers, Request Path rendering, and LAN RTT aggregation.
- `lan_diag.py`: standard-library-only default gateway, router identification, ping, and traceroute diagnostics with locale-independent parsers.
- `chart.py`: Tk-free ring buffer and coordinate/bounds helpers for the live latency chart.
- `pulse.py`: pure helpers for the six-pip indicator and value-flash state.
- `i18n.py`: in-memory English and Hong Kong Traditional Chinese translations.
- `version.py`: single source of truth for the application version.
- `tests/`: automated tests.

### UI

The app title is “Network Latency Monitor Plus” in English and “網絡延遲監測器 Plus” in Traditional Chinese. The title and header label are refreshed through `retranslate_ui()`. The title, full-label 9-point language toggle, version/developer subtitle, Local Network panel, Request Path panel, Part II Schedule to click panel, and live assessment verdict share a responsive main window. A bold Part I header sits at the left of the recording-mode row, with the three mode options aligned to the right. From top to bottom, the content stack places the Part I row, Host/Interval controls, the Atomic Clock (HK Observatory) and six-pip indicator directly below Host, the five metric values and Reset/Start controls in a two-row grid, a horizontal divider, Part II Schedule to click, Request Path, Local Network, verdict, and chart. The metrics are part of Part I; there is no separate Metrics heading or section. The clock and pips share a compact line; the five metrics use three cells on the first row and two on the second, with Reset/Start alongside the second row. The Atomic Clock caption and timestamp remain on one row at all widths; at narrow widths the caption wraps and the pips move below the clock row when needed. The Atomic Clock prefix and timestamp use bold 10-point ttk styles with a dark background and cyan timestamp; its color is visual emphasis only, not a synchronization or health indicator. Part II accepts an `HH:MM:SS.mmm` preset in HKO time, opens a borderless area picker covering the virtual desktop, displays the selected screen coordinates, and provides a Schedule start/Stop toggle, a Test Click button, and localized status. Part II is independent of the Part I latency worker: Schedule start starts an HKO sync when needed and waits for its result without starting network-latency measurements. Stop cancels a pending sync and any armed click; it freezes the last displayed Part I clock when Part I is idle, but does not stop its tick when monitoring is running. While Schedule start is active, a yellow cross indicator follows the pointer at a slight offset and flashes every 500 ms; it disappears on completion, cancellation, or window close. The area button reads Select Area when closed and Cancel while the picker is open; Cancel or Escape discards the selection, while Enter or double-click confirms it. The picker lets the user draw a rectangle, move it, resize it with corner and edge handles, or cancel with Escape. Request Path and Local Network titles use bold 10-point styles. Request Path has three sibling display panels: per-probe history, the average-latency KPI, and UTC-time/UTC-minus-average readouts. The history panel is fixed-width in column 0; the average KPI in column 1 has weight 1 and absorbs horizontal resize space. They remain side by side at every viewport width; only the third panel moves below them below 900 px. During Schedule start, the third panel's existing `path_clock_result` label displays the live HKO Atomic Clock time in `HH:MM:SS.mmm` using the bold `KpiValue.TLabel` style, matching the second-panel average KPI's 24-point font while retaining its cyan foreground and dark background. If the time has not synced yet, the value remains empty rather than showing fallback text.  On Stop, the third panel returns to the UTC readouts only if Part I is still running; otherwise it is cleared. The history Text uses a black background and green text, and its entries word-wrap in the narrow side-by-side layout. New probe lines append and scroll into view; language changes, Reset, Stop, and history trimming rebuild the Text from stored snapshots without changing their values. On a normal desktop, initial auto-fit shows all content without a body scrollbar when the usable screen height can accommodate it; the scrollbar appears only when content exceeds the available viewport. At 480 x 640, the Part I clock caption wraps beside its time value, the pips sit below that row, and the Request Path history/KPI stay side by side with UTC readouts below; measured widget sizes and scrolling behavior are recorded in `TEST_REPORT.md`. The longest Request Path sample line measured 256 px and 290 px respectively, within the 430 px target. The Local Network panel follows Request Path and has only gateway identity and Gateway RTT rows; per-run DNS and path diagnostics are shown in Request Path and reports.

#### Part II - Schedule to click

The Part II - Schedule to click panel is localized in English and Hong Kong Traditional
Chinese. Preset times use the current HKO date and UTC+8 timezone, require a
strict `HH:MM:SS.mmm` format, and must be in the future. The **Preset Time**
input box uses a compact fixed width with its `HH:MM:SS.mmm` / validation label
beside it on the first row, **Select Area** and the selected-area coordinates
share the second row, and **Schedule start**, **Test Click**, and the status
readout share the action row below. On macOS, `move_and_click` calls `CGAssociateMouseAndMouseCursorPosition(True)`
after synthetic click events to restore hardware pointer movement control.
Schedule start requires a selected
rectangle. The Preset Time entry restricts edits to viable digits and
separator positions, shows localized inline feedback for incomplete or
invalid values, and does not arm until hours are 00-23, minutes and seconds
are 00-59, and milliseconds are 000-999. The field is disabled while
Schedule start is active. If the HKO clock has not been synced, Schedule
start begins a background sync
and arms the click when the sync succeeds. The Schedule start button toggles
to Stop while the HKO clock is requested, synchronization is pending, or a
click is armed. Stop cancels the click and pending sync. If Part I is idle,
its HKO tick is cancelled and its displayed timestamp freezes; if Part I is
running, its clock tick continues. Schedule start displays the live HKO clock in the existing `path_clock_result`
label in the third Request Path panel using the Part I clock's
`HH:MM:SS.mmm` format, bold cyan-on-dark style, while
synchronizing HKO time for the scheduled action. While scheduling is active,
a small topmost yellow cursor indicator with a dark cross follows the pointer
at a slight offset and flashes every 500 ms. It is hidden on click completion,
Stop/cancellation, or window close. Stop restores the UTC readouts only if
Part I remains active. The area button reads
“Select Area” while the picker is closed and “Cancel” while it is open.
Clicking Cancel or pressing Escape clears the current selection so it can be
reselected. The borderless picker covers
the virtual desktop using Windows virtual-screen metrics under per-monitor-v2
DPI awareness and verifies the native window and Tk canvas bounds, or macOS
CoreGraphics/Tk virtual-root geometry, and displays a stippled yellow circle
with a centered crosshair at the pointer. The overlay returns global
screen-space coordinates; the clicker targets the rectangle center. The
optional Test Click button sends an immediate click to that center when no
scheduled click is armed. The separate Schedule start/Stop toggle is the
cancellation control; there is no second schedule-cancel button.
`ScheduledClicker` waits coarsely until about 50 ms before the target, then
polls `monitor.hko_now` until the target is reached. Cancel and main-window
close signal its cancellation event. The click worker reports completion
through the existing thread-safe result queue; only the Tk queue poll updates
panel status. Mouse clicks wait 20 ms after pointer movement, and failures are
shown in the panel status.

#### Request Path layout and UTC readout

The Request Path body has three sibling panels: probe history, the average-latency KPI, and a third panel used for two UTC readout rows or the scheduled HKO clock. The history is fixed-width, while the KPI panel has weight 1 and absorbs resize space; both remain side by side at every viewport width, with history entries word-wrapped when narrow. At widths of at least 900 px the third panel shares that row; below 900 px it moves beneath the first two panels. During Schedule start the existing `path_clock_result` label displays the live HKO clock in `HH:MM:SS.mmm` using the bold `KpiValue.TLabel` style, matching the second-panel average KPI's 24-point font while retaining its cyan foreground and dark background. Before sync completes, it remains empty instead of displaying fallback text. After Stop, it restores the UTC readouts only when Part I is still running.

The readout shows the current UTC time and that time minus the available
one-way average. It converts the NTP-synchronized Hong Kong Observatory
clock to UTC; when no Observatory offset is available, it uses system UTC.
The estimate remains pending until the average is available, updates every
100 ms while monitoring, and freezes when Stop is pressed. `format_timestamp_ms()`
formats the Part I Atomic Clock line as `YYYY-MM-DD HH:MM:SS.mmm`;
`monitor.py`'s `format_clock_ms()` formats the UTC readout values, and
`subtract_milliseconds()` calculates the time-minus-average result without
discarding the source datetime's timezone.

#### Window sizing and scrolling

At startup, `LatencyApp._required_content_size()` measures the requested body width and height plus the fixed status row and small outer margins, using the active language's Tk font metrics. The startup geometry uses this required content size when it fits, then clamps it to the smaller of Tk's `wm_maxsize()` and the screen size with reserved edge space (20 px horizontally and 80 px vertically for platform decorations and system areas). The geometry is centered within that usable area. Tk's current scaling and platform font metrics are used as reported by the widgets; the app does not impose a separate DPI multiplier. If the full content cannot fit, the main body remains scrollable rather than opening off-screen; the status bar stays outside the scroll region. A later language change may grow the window to reveal the translated content, but never shrinks it automatically or exceeds the usable screen. Measured English and Traditional Chinese required/actual sizes are in `TEST_REPORT.md`.

The status label is in a fixed row outside the body Canvas and is not part of the scroll region. A vertical scrollbar is shown only when the inner frame's requested height exceeds the body viewport; the Canvas window tracks the viewport width, configured long labels wrap to that width, and the inner content height is at least the viewport height so the chart can expand into spare space. The chart has a 120 px requested minimum in the scrollable content. The minimum main-window size follows the code's policy: `min(320, usable_width)` horizontally and `min(status_requested_height + 124, usable_height)` vertically. If the usable screen is smaller than these targets, the minimum is reduced to the usable dimension.

Main-body wheel input uses Windows `<MouseWheel>` deltas in 120-unit steps, macOS small-delta `<MouseWheel>` events, and Linux Button-4/Button-5. A body-only bind tag keeps Help and Report text scrolling independent. The layout regression test checks both languages while iterating Tk scaling values corresponding to 100%, 125%, and 150%, and checks status, chart, scrollbar, scroll-region, and language-toggle state. It changes Tk scaling after constructing the widgets, so it is not a fresh-start DPI test; see `TEST_REPORT.md` for measured startup geometry and validation limits. At the 320 px minimum width, some non-wrapping mode and metric-value text can clip horizontally at Tk scaling 2.0; the vertical scrollbar does not resolve that limitation.

An empty Host submission keeps the existing status-bar message and opens one modal `tk.Toplevel` with localized title, body, and a single localized OK button. The dialog is transient, non-resizable, centered over the main window, and uses `grab_set()`; repeated Start attempts raise and focus the existing dialog. Return, Escape, and the window close control dismiss it and return focus to Host. Main-window close destroys the dialog before the root.

The five Part I metric values use a compact three-column, two-row grid in a
content-level frame below Host/Interval: Latest, Min, and Max on the first
row; Loss rate and Probes total/success on the second. Reset/Start share the
second row. The six-pip Canvas shares the Atomic Clock line directly below
Host and moves beneath the clock labels at narrow widths; this frame is not a
separate titled or bordered Metrics section.
The visible Average cell is absent, but the running mean and its chart curve,
assessment, report Summary, and recorded-sample values are unchanged. The
existing `metrics_title` i18n key and its bilingual wording remain for the
Help window title; the key is no longer displayed as a main-window section
heading. `retranslate_ui()` updates labels and values without resetting the
stored measurements. The Request Path average KPI uses separate localized
caption, numeric value, unit, and flow labels; its numeric value remains
pending until an average is available, and the unit is hidden while pending.
The Request Path panel and other content remain reachable through the
main-body scrollbar when they do not fit; the chart retains its 120 px
requested minimum. The Help window remains 560 × 520 px and scrollable.

At 480×640, the full content exceeds the viewport and the visible body
scrollbar provides access to all sections in both languages; the individual
clock and Request Path widgets retain their measured sizes without clipping.
The detailed viewport and content measurements are recorded in
`TEST_REPORT.md`.

### Animations

Only the Gateway (Router) RTT line uses the ttk `PulseOn.TLabel` and `PulseOff.TLabel` styles, which differ only by foreground color. Its widget font remains bold at 9 pt. While running, its style alternates between red (`#c62828`) and dark grey (`#444444`) with the existing 500 ms `root.after` callback. This is a 2 Hz state-change rate, deliberately below the 3 Hz photosensitivity threshold. The running site Average remains available to the chart, assessment, report Summary, and recorded samples; it is not among the five displayed Part I metric values and does not participate in this flash.

The six indicators are 5 px circle ovals on a 150 × 24 Tk-unit Canvas,
centered as a group with an 8 px gap. The default grey is `#999999`; active
pips use brighter green `#00a000`. On every 1000 ms pip tick, all six Canvas
items are set to green or grey from `pulse.pip_states(self._pip_step)`.

By default, `pip_states()` cumulatively fills the pips and holds the all-green state for one extra step. For six pips, the seven-step cycle is:

| Step | Lit pips |
|---:|---|
| 0 | 0 |
| 1 | 0–1 |
| 2 | 0–2 |
| 3 | 0–3 |
| 4 | 0–4 |
| 5 | 0–5 |
| 6 | 0–5 (all-green hold) |
| 7 | wraps to step 0 |

Thus all six pips are green at steps 5 and 6 before the cycle restarts. `pip_states()` also accepts `hold_full=False` for a cycle of exactly `count` steps. `pulse.next_flash_state()` provides the pure flash toggle. `retranslate_ui()` does not touch the pips or reset the selected flash style; language changes update neither timer nor animation progress.

Both animations use their own timers and only change label styles or Canvas item colours. They do not use the 100 ms HKO clock tick, chart redraws, text formatting, layout work, or network operations. Start creates each timer at most once. The shared cancellation routine is called on every lifecycle exit:

| Event | Flash timer and values | Pip timer and indicator |
|---|---|---|
| Stop | Cancel; leave the Gateway RTT line bold red | Cancel; reset step to 0 and all pips to grey |
| Reset | Cancel; leave the Gateway RTT line bold red | Cancel; reset step to 0 and all pips to grey |
| Window close | Cancel before destroying the root | Cancel, reset step to 0 and all pips to grey before destroying the root |

### Host Resolution

The editable `ttk.Combobox` starts empty, uses `state="normal"` while stopped, and has `takefocus=True`; it has no placeholder or overlay. A `<Button-1>` binding calls `focus_set()` without suppressing the default class binding, so one click places the insertion cursor and allows typing. On each Host `<KeyRelease>`, a 400 ms debounce is scheduled; when the trimmed field value is exactly `"1"`, it is replaced in-place with `"SmartPlay"` and the cursor moves to the end. Any other input is unchanged, so values such as `"10.0.0.1"` remain safe while the user continues typing. `<Return>`, `<KP_Enter>`, FocusOut, and Start expand `"1"` immediately. Start reads the actual field text and passes it through the existing `resolve_host()` path. Reset clears the field when stopped, and language changes do not modify Host text.

`monitor.HOST_SHORTCUTS` maps the exact, case-sensitive inputs `"1"` and `"SmartPlay"` to `smartplay.lcsd.gov.hk`. The lowercase `"smartplay"` is not a shortcut: it follows normal hostname normalization, is lowercased, then rejected as a single-label hostname. Other domain inputs remain accepted; `resolve_host()` strips whitespace, scheme, path, query, and fragment, lowercases the hostname, and rejects empty or single-label names other than `localhost`.

### Host Field Focus Indicator

The Host control is a `ttk.Combobox` with `HostActive.TCombobox` and `HostIdle.TCombobox` styles for the yellow (`#FFF3B0`) and white (`#FFFFFF`) field backgrounds. Because macOS Aqua can ignore ttk `fieldbackground`, the widget is always wrapped in a `tk.Frame` with 2 px padding; its background changes with the state to provide an unconditional 2 px halo. The app does not change the global ttk theme for this indicator. The active style changes only the field background; disabled text retains the platform's native ttk rendering.

`<FocusIn>` activates the yellow state. `<FocusOut>` still handles the existing shortcut behavior but deliberately does not clear the color: disabling the field on Start can fire that event, and yellow remains visible during the run. The state returns to white on stopped Reset, in the shared `_stop()` path for manual Stop and timed auto-stop (`_auto_stop()` calls `_stop(auto=True)`), and before the root is destroyed by `WM_DELETE_WINDOW`.

### Interval and Reset

The probe interval is restricted to whole seconds from 2 through 10, with a default of 2 seconds; Start rejects invalid typed values rather than clamping them. Reset always clears all six statistics. When monitoring is stopped it clears Host to an empty value; while monitoring is running it leaves Host unchanged and displays a localized note. While stopped, the editable field remains in `normal` state with `takefocus=True`.

### Live Chart

The chart uses `tkinter.Canvas` only; no matplotlib or plotting dependency is used. `chart.py` provides the ring buffer, time-window helpers, and a dynamic ±4 ms band around the current Average. The lower Y bound is clamped to 0 ms, and values outside the band are pinned to the plot edge. The app stores aligned `(latest_or_None, average_or_None, monotonic_timestamp)` samples in a 120-entry ring buffer. This existing capacity is retained to preserve recent history and boundary neighbours; only the 60-second visible window is drawn. Redraws occur on each sample, a 50 ms debounced resize, retranslation, and Reset; Stop preserves the displayed curves. The HKO clock tick does not redraw the chart.

The Average value is labelled above the red curve at the lower-middle sample index (`center_sample_index()`, `floor((total - 1) / 2)`); if its Average is missing or outside the current band, the renderer searches outward for the nearest valid sample and skips the label if none exists. Latest values are labelled at green sample points, with `label_stride()` increasing the index step only when horizontal spacing would be below 26 px. Average labels are skipped within 24 px of either horizontal plot edge, and Latest labels within 12 px; text bounds are clamped to `[top + 2, bottom - 2]`. Latest labels are drawn after the green polyline; the red polyline follows, and the Average label is drawn last. A single full-buffer redraw with the time axis measured 1.007 ms on the development machine.

The X axis is time-proportional and always spans the fixed `chart.WINDOW_S` duration of 60 seconds, from `time.monotonic() - WINDOW_S` to the current monotonic time at redraw. `map_x_time()` maps in-window timestamps without clamping; `select_window_samples()` includes the in-window samples plus at most one chronological neighbour on either side. The renderer pins an out-of-window neighbour to the corresponding plot edge with `clip_x()` so line segments enter and leave at the boundary. If the buffer is empty or contains no in-window samples, the chart shows the existing “No data yet” state rather than drawing stale points.

The axis uses `time_axis_ticks()` with a 15-second grid anchored at the left edge and always includes the exact right-edge timestamp. A 60-second window therefore labels approximately `-60s`, `-45s`, `-30s`, `-15s`, and `0s`. `format_tick_offset()` displays whole-second offsets, rounding half away from zero. Because a non-grid-aligned final tick can be close to the preceding grid tick, labels use actual Canvas bounding boxes to avoid overlap and clipping; the final `0s` label takes priority. The Average label is anchored at the in-window sample nearest the window's mid-time, then searches outward for the nearest valid Average within the current Y band. Latest labels are drawn only for in-window samples. Their existing `label_stride()` remains index-based, so it only approximates horizontal spacing if the probe interval changes during a run.

There is no smooth animation or periodic chart redraw: rendering remains once per incoming sample, once per debounced resize, and once per retranslation or Reset. In particular, the 100 ms HKO clock tick does not redraw or scroll the chart. `map_x()` remains for compatibility and is deprecated as index-spaced; new rendering uses `map_x_time()`. Reset clears the buffer and therefore returns the chart to its no-data state.

## Assessment Engine

`advice.py` applies deterministic thresholds and returns rating identifiers, dimension grades, strengths, weaknesses, and suggestions as stable i18n keys with preformatted string parameters. It never imports Tkinter or `i18n`, and it performs no I/O. Callers pass the gateway RTT average as the optional `gateway_avg` stats value; `lan` is used only to detect when the first traceroute hop differs from the known gateway.

| Dimension | Good | Fair | Poor |
|---|---:|---:|---:|
| WAN average latency | ≤ 30.0 ms | ≤ 80.0 ms | > 80.0 ms |
| WAN stability (`max / avg`) | ≤ 2.0 | ≤ 5.0 | > 5.0 |
| WAN loss | ≤ 0.5% | ≤ 2.0% | > 2.0% |
| Gateway RTT average | ≤ 2.0 ms | ≤ 10.0 ms | > 10.0 ms |
| NTP failures | 0 | ≤ 2 | > 2 |
| Probe count | ≥ 30 | ≥ 10 | < 10 (insufficient) |

The overall rating is `insufficient` whenever the probe-count grade is insufficient; otherwise any poor dimension makes it `poor`, any fair dimension makes it `fair`, and all remaining cases are `good`. A traceroute first-hop mismatch adds a weakness but does not independently change the rating. Missing or invalid inputs produce missing dimension grades rather than raising.

The main window shows a localized pending verdict until the first processed probe, then recomputes the assessment for every latency result. It stores only the rating and weakness count for display; translation is applied when rendering, and the live label uses green, amber, red, or grey for good, fair, poor, or insufficient. The report builds an assessment from its final recorded summary and LAN snapshot, rendering the same keys at report-build time so the existing language-toggle regeneration localizes the whole section without changing numeric parameters.

The report includes strengths, weaknesses, and suggestions, including a localized “None found” line when there are no weaknesses. Its caveat is: “This rule-based assessment reflects only the recorded window and is not a prediction of booking outcomes.” Gateway suggestions mention that ICMP de-prioritization can make ping RTT differ from forwarding delay.

## Recording Modes and Reports

The Start controls provide `report.MODE_1MIN` (`"1min"`), `report.MODE_2MIN` (`"2min"`), and `report.MODE_MANUAL` (`"manual"`). `MODE_1MIN` is selected on launch and restored by Reset while monitoring is stopped; Reset leaves the selected mode unchanged while monitoring is running. `report.mode_duration()` maps timed modes to 60 or 120 seconds and manual mode to no duration. Timed runs schedule `_auto_stop()` on the Tk main thread with `root.after`; it delegates to the common `_stop(auto=True)` path. Manual mode runs until Stop and never opens a report. Reset cancels any pending auto-stop and clears the active recording samples without opening a report.

Timed samples are captured by the main thread as dictionaries containing `ts_hko`, `ts_local`, `latest`, `average`, `min`, `max`, `loss_rate`, `probes_total`, and `probes_ok`. Per-run NTP success and failure counts are tracked alongside these samples. The existing run diagnostics remain in Summary; the Request Path snapshot is rendered in its own localized section after Summary and before Assessment. It includes click-to-first-router-reply time, the Click -> Server (1-way) estimate and its DNS/path ingredients, DNS duration/IP/family and cache heuristic, the WAN delta and clamping state, probe method/port, and the run timestamp basis. The one-way value is available only after successful DNS resolution and a site RTT; DNS failure does not fall back to a hostname RTT. `report.build_report(meta, samples, lan=None)` keeps its optional `lan` argument and renders Summary, Request Path, Assessment, general RTT benchmarks, optional Local Network diagnostics, and the Samples table in that order. The Request Path method note identifies TCP port 443 for the site and the router TCP port or 10-second ICMP fallback; its WAN delta is explicitly indicative rather than exact. The report retains the booking-outcome caveat and uses HKO sample timestamps when available, otherwise local time. The recorded host metadata uses the resolved hostname, falling back to localized Unknown when empty; traceroute continues to receive the same resolved target.

The single `ReportWindow` is a transient, read-only, scrollable 640×520 Tkinter window. Its Copy button sends the full report text to the system clipboard; Close clears the app's report-window reference and stored report data. If a report is already open, a newer report refreshes that window and raises it rather than creating a duplicate. Language changes regenerate the report in place and preserve the current scroll position. The main window fits its content to the usable screen and scrolls the body when the content exceeds the available height.

Timed reports pass an in-memory `lan` mapping with `gateway_ip`, `router` (`manufacturer`, `model`, `friendly_name`, `source`), `gateway_rtt` (`min`, `avg`, `max`, `loss_pct`, `count`), and `traceroute` (`target`, `status`, `hops` containing `hop`, `ip`, and `rtts_ms`). `report.aggregate_gateway_rtt()` combines each 10-second gateway probe using the minimum of minima, mean of averages, maximum of maxima, mean loss, and total successful RTT count; an empty input has null latency values, 100% loss, and zero count.

Each timed Start initializes its trace result to `not_run` and launches `lan_diag.run_traceroute()` for the resolved monitoring host in a daemon worker thread. Neither Start nor Stop waits for that worker. The report snapshots the last result available at Stop; if traceroute is still running then, the report shows the localized “Traceroute not run” fallback. Later completion does not retroactively alter the already-open report. The report's Local Network section is generated from the stored `_report_lan` snapshot, so language changes retranslate section labels, status, and SSDP/HTTP source text while retaining hop values and numbers.

## LAN Diagnostics

`lan_diag.py` uses only the Python standard library and has no Tkinter dependency. Its parsing helpers are pure; subprocess and network functions are synchronous and must be called by a worker thread. Gateway and route parsing use numeric addresses and hop numbers rather than localized labels. Ping RTTs are extracted with locale-independent `time=<n> ms` and `time<1ms` patterns, while traceroute parsing uses hop numbers, IPv4 tokens, and numeric RTTs. A ping result below 1 ms is reported as 1.0 ms.

| Diagnostic | macOS | Windows |
|---|---|---|
| Default gateway | `route -n get default` | `route print -4` |
| Gateway/host ping | `ping -c <count> -W 2000 <host>` | `ping -n <count> -w 2000 <host>` |
| Traceroute | `traceroute -n -m <max_hops> -w 1 -q 1 <target>` | `tracert -d -h <max_hops> -w 1000 <target>` |

Router identification is best-effort: send an SSDP M-SEARCH for an Internet Gateway Device, fetch and parse the first advertised UPnP description, then fall back to the gateway's HTTP root page (`<title>` and `Server` header); if both provide no identity, return source `none`. Network operations use bounded timeouts and report missing data rather than raising. Gateway MAC/OUI lookup, an OUI database, and SNMP are deliberately out of scope.

### Local Network Panel

The compact, localized Local Network panel appears below Request Path, after the clock and Request Path panel. It contains exactly two rows: cached default gateway and best-effort router identity, followed by the latest gateway RTT summary. Unknown values remain localized and the last values remain visible after Stop. Per-run DNS and path diagnostics are shown only in the Request Path panel and report.

Gateway discovery and router identification run once in a short-lived worker after the window is created, never on the Tk main thread. The app caches results in `_gateway_ip` and `_router_info`; if discovery returned no gateway, pressing Start after a previous stop retries discovery. The existing measurement worker performs a gateway ping every 10 seconds while monitoring, only when `_gateway_ip` is known, and sends the summary through the existing queue as `gateway_rtt`. Discovery sends `gateway_info` and `router_info` queue messages. The main thread handles these messages, updates `_gateway_rtt`, and refreshes the panel. No discovery runs periodically. The ping is bounded by the subprocess timeout (10 seconds), and the worker checks the Stop Event before and after the probe.

The cached panel state is `_gateway_ip`, `_router_info`, and `_gateway_rtt`; `format_gateway_line()` and `format_gateway_rtt_line()` render those values through the current `i18n.t()` language. Retrying unknown gateway discovery on Start is protected by a pending flag so the startup attempt and a rapid Start do not launch duplicate discovery threads.

The Request Path panel displays the run's applied-probe count, a scrollable history of one-way estimates, and the arithmetic average. Each per-probe history entry snapshots the current `click_to_server_ms` and DNS duration when that latency result is applied; later DNS refreshes affect only later entries. The Text retains at most 500 entries with absolute numbering, while the average uses every available estimate from the current run. Failed probes are listed and included in the count but excluded from the average. A successful probe without a valid DNS result is listed as unavailable and also excluded. Timed report metadata contains the count and average but not the UI-only history. The per-probe estimate is a symmetric-path one-way estimate, not the RTT-based Average metric. The underlying run diagnostics continue to capture click-to-first-router-reply time, DNS resolution duration/IP/family, site RTT minus router RTT for matched probes, and the current Click -> Server (1-way) estimate for reports. The latter is DNS duration plus `pathmetrics.one_way_estimate(latest_site_rtt_ms)`, remains unavailable if DNS fails, and does not fall back to a hostname RTT. Stop preserves history; Start and Reset clear it. The worker uses the resolved address for site TCP probes when DNS succeeds; on failure it continues probing by hostname. It uses a bounded TCP router probe for the WAN calculation and retains the existing per-interval ICMP one-shot used by the legacy summary diagnostics, plus the 10-second ICMP gateway summary ping. When TCP router probes are unavailable, the 10-second ICMP RTT can supply a marked WAN estimate. Missing DNS or router replies remain localized as unavailable and do not replace the site's TCP metrics.

The main-window RTT row and report summary use the existing `lan_gateway_rtt` and `report_gateway_rtt` keys, rendered as “Gateway (Router) RTT” / “閘道（路由器）往返時間”. The report reference heading uses the existing `ref_gateway_heading` key, rendered as “Gateway (Router) RTT Reference” / “閘道（路由器）往返時間參考”. The key names remain unchanged.

### Gateway RTT References

The Local Network section of each report includes informational average-RTT bands: Excellent (≤ 2 ms), Good (> 2–5 ms), Fair (> 5–20 ms), and Poor (> 20 ms). Each row includes its English or Traditional Chinese basis prose from `GATEWAY_RTT_REFERENCES`; the prose stays in the reference data because it is citation-style explanation, while the heading, ratings, footer, grade note, and value marker are localized with i18n. The value marker appears only when a gateway average is available, but the reference block remains present when LAN diagnostics or gateway RTT data are unavailable.

The references name OneUptime's traceroute guidance, RTINGS' Wi-Fi latency study, Mersive's network metrics guide, and Router Portal's gateway latency guide. These benchmark bands are explanatory and do not alter `advice.py`: the app retains its stricter gateway grades of Good ≤ 2 ms, Fair ≤ 10 ms, and Poor > 10 ms, reflecting a wired baseline. The report's grade note explains why a Wi-Fi value can fit a public reference band and still receive a lower app grade.

### General RTT Benchmarks

`report.RTT_BENCHMARKS` is the single source of the four educational RTT rows rendered in both the Help dialog and recording reports. Its source comment cites Speedtest.now ping ranges, the ITU G.114 mouth-to-ear guidance, and Hong Kong local/regional latency figures. The localized rows share `rtt_*` translation keys and are followed by a general caveat and Hong Kong context note.

These broad WAN benchmarks are educational only: they do not change `advice.py` assessment thresholds or the separate `GATEWAY_RTT_REFERENCES` block. In reports, the general section has no per-run value marker; that comparison remains in the Local Network Gateway RTT reference block. Help and report content are rebuilt from the same constant and current language.

## Versioning

`version.py` defines `__version__` as the single source of truth. When changing it, update the `Version:` header in `architecture.md` and add a matching heading and entry to `changelog.md` in the same change. `tests/test_version.py` enforces semantic-version format and checks that both documentation versions match the code.

The app subtitle uses a universal `v` prefix with `__version__` from `version.py`.

## Threading Model

The latency UI remains responsive by running probes on a worker thread. At run start the worker performs a bounded DNS resolution; it re-resolves after the 300-second cache lifetime or three consecutive TCP failures. Each monitoring interval performs the site TCP probe and, when a gateway is known, one bounded router TCP probe (ports 80, 443, then 53, with a 300 ms total timeout). The existing ICMP gateway summary probe remains on its 10-second cadence. Stop is checked before and after bounded probes and during interval waits; no worker touches Tk widgets. The worker sends `dns_result` messages with IP, family, elapsed time, error and completion timestamps, and `router_probe` messages with router RTT, port/method, matched site RTT and monotonic/performance-counter timestamps, through a thread-safe `queue.Queue`. Part II starts a separate daemon thread for HKO synchronization when no offset is available; its `hko_sync` result uses the same queue, and it does not start the latency worker. The requested HKO clock continues on Tk's timer while scheduled-click mode is active. Tkinter's `root.after(200, ...)` polls the queue and updates widgets only on the main thread. Stop clears the latency running event and sets the stop event; window close cancels scheduled UI callbacks, signals stop, and destroys the root without joining workers.

## Data Flow

At Start, the worker resolves the monitored host once and queues the DNS result before the first site probe; it uses the resolved IP when available and falls back to the hostname if resolution fails. The cached result is refreshed after 300 seconds or three consecutive failed site TCP probes. Each interval measures site TCP RTT to port 443, then makes one bounded router TCP probe and queues both RTTs with matching timestamps. The existing per-interval ICMP one-shot continues to support the older run summary diagnostics; the four-packet ICMP gateway RTT summary still runs every 10 seconds, independently of the per-interval router TCP probe. `Latest` measures the TCP connection to the resolved IP when DNS succeeds, so it excludes DNS lookup time. All results, including errors and timestamps, flow through `queue.Queue`; `_poll_queue()` and `_apply_result()` perform the only UI updates. The click-to-router value comes from the first TCP router reply, and the WAN value is `RTT_site - RTT_router`; the WAN delta is always indicative, while the ICMP fallback and clamped non-positive results are additionally marked as estimates. Click -> Server uses the same run's DNS duration and latest site RTT: `click_to_server_ms = dns_ms + site_rtt_ms / 2`; the cached total and its components are sent to the report without re-deriving a different total. After the generation check accepts an applied latency result and the current estimate is refreshed, `_apply_result()` snapshots `V_i = DNS_i + site_RTT_i / 2` exactly once into the per-probe history. Failed results are listed but have no usable value; the arithmetic average uses available values only. A later DNS refresh affects subsequent snapshots, never earlier history entries.

## Time Display

Timestamps use the canonical format `YYYY-MM-DD HH:MM:SS.mmm`. The status bar reports the last NTP sync event and its age rather than displaying the live clock. A stale marker is shown when the latest sync fails or is more than 90 seconds old.

### Atomic Clock (HK Observatory)

The worker samples `tx_time` and computes a monotonic clock offset. While monitoring is running, the UI interpolates current HKO time from `time.monotonic() + offset` and refreshes the “Atomic Clock (HK Observatory)” label every 100 ms. Its prefix uses a bold 10-point light-foreground style on a dark background, and the bold 10-point timestamp is cyan (`#00E5FF`) on that same background as visual emphasis only; the colour is not an NTP health indicator. Stop cancels the scheduled tick and leaves the last displayed value unchanged; Start resumes from the current monotonic time using the retained offset. The display is explicitly UTC+8. A failed sync preserves the previous offset so the clock continues ticking while running; the status bar reports NTP health according to the failure state. While stopped, the status bar shows the stopped status instead of updating the NTP-sync age counter. The existing `hko_time_prefix` i18n key is retained; English displays “Atomic Clock (HK Observatory): ” and Traditional Chinese displays “原子鐘（香港天文台）：”. The Help panel identifies the same clock and explains that color is cosmetic emphasis.

### NTP Failure Handling

`monitor.ntp_status()` classifies the status as pending (no success, fewer than three failures), unavailable (no success after three failures), retrying (one or two failures after a success), stale (three failures after a success or a success older than 90 seconds), or ok. Retry delays are:

| Consecutive failures | Delay |
| --- | ---: |
| 0 (success) | 30 seconds |
| 1 | 5 seconds |
| 2 | 10 seconds |
| 3 | 20 seconds |
| 4 or more | 30 seconds |

Worker waits use a Stop event so shutdown remains responsive without changing the TCP probe cadence. Raw NTP exception text is kept out of the UI and written to stderr once at the start of each failure episode. Failed syncs do not clear the last good monotonic offset, so the HKO clock continues ticking from it while monitoring runs.

## Internationalisation

`i18n.py` stores English (`en`) and Hong Kong Traditional Chinese (`zh_HK`) strings in plain dictionaries. Translation keys use stable `snake_case` names and must be present in both language maps. The in-memory language toggle defaults to English each launch; `retranslate_ui()` reapplies translated widget labels while leaving metric values intact. For Chinese UI text, fonts are tried in this order: PingFang HK, Heiti TC, Microsoft JhengHei, then the Tk default font.

The subtitle's developer name is localized through the `developer_name` key. `retranslate_ui()` refreshes the subtitle with the selected language while preserving its version and separator.

User-facing documentation text is brand-neutral; the only remaining brand occurrence in static UI wording is the `1`-shortcut display value. Runtime host input and the resolved endpoint in the report are technical data and remain visible as such.

The top-right language toggle uses `lang_btn_to_zh` (“繁體中文 (Trad. Chi)”) and `lang_btn_to_en` (“English (英文)”); these are language names and therefore have the same exact strings in both language maps. The 9-point `Compact.TButton` style keeps full labels without a fixed width. The Gateway label uses `lan_gateway` (“Gateway (Router)” / “閘道（路由器）”) in both the Local Network panel and report.

The Help button opens one non-modal, transient help window. Opening it again raises and focuses the existing window; changing language updates its title and Close button and re-renders its text in place. Help content is stored in the same bilingual translation maps.

## Help Content

The Help window explains nine sections in English and Hong Kong Traditional Chinese:

- Latest
- Average (running mean for the chart and reports; not a Metrics cell)
- Min
- Max
- Loss rate
- Probes
- Reading the metrics together
- Request Path
- Important caveat

## Error Handling

Invalid hosts and intervals outside 2–10 whole seconds are reported in the status bar without starting a worker. Worker exceptions are sent through the result queue and displayed by the UI. Failed TCP probes count toward loss rate, and NTP failure messages remain visible in the time panel.

## Packaging Strategy

Build each artifact on its target operating system with Python 3.9 or newer
and Tkinter available. Windows runs `.\build_win.bat` and produces exactly
`dist\NetLatency-<version>.exe`, a PyInstaller one-file windowed executable
embedding the Python runtime, Tkinter/Tcl/Tk resources, and native
dependencies. Distribute this executable directly; users double-click it
without installing Python, dependencies, or an installer. The build clears
`dist` and its PyInstaller work/spec directory, then inspects the executable
archive for the Python DLL and Tk resources.
At runtime, the bootloader expands `%LOCALAPPDATA%` and extracts into a
per-run `_MEI...` directory under `Temp`, avoiding invalid `%TEMP%`/`%TMP%`
settings. That directory is removed on normal exit.

On macOS, `./build_mac.sh` produces `dist/NetLatency-<version>.app` and
`NetLatency-<version>.dmg`; distribute the DMG. It contains the self-contained
app bundle and is mounted by double-clicking. The app is ad-hoc signed but not
Developer ID signed or notarized. The DMG staging directory is under ignored
`build/`, keeping the tracked legacy `dmg_root` unchanged; the app bundle is
verified with codesign before creating the DMG. PyInstaller cannot
cross-compile, so each artifact must be built on its target OS. Windows may
show SmartScreen warnings. Gatekeeper may block the unnotarized macOS download;
users may need to Control-click/right-click and choose Open or allow the app in
Privacy & Security. ZIP files are not required for distribution. Public
Developer ID signing and notarization are not configured.

## Limitations

Measurement results depend on network availability and the remote TCP and NTP services. TCP handshake latency is not queue speed. The WAN delta subtracts two RTTs measured with different endpoints and potentially different router code paths, so it is indicative rather than exact. Click -> Server estimates DNS duration plus half the TCP site RTT; the half-RTT assumption requires a symmetric path and is not a measurement. It measures only until the first request packet reaches the server and excludes TCP handshake completion, TLS, server processing, and body download. DNS is resolved once per run and reused for 300 seconds (or refreshed after three consecutive TCP failures); a cold lookup may add resolver/network delay, while an operating-system cache hit may make it near zero. If lookup fails, the worker probes by hostname, which hides DNS within the RTT, so the estimate is Not available rather than a partial number. The displayed per-probe history is capped at 500 entries with absolute numbering; its average still includes every available probe value from the run. ICMP ping RTTs below 1 ms are reported at a 1 ms floor. NTP precision depends on network conditions at millisecond level rather than an atomic-clock reference.
