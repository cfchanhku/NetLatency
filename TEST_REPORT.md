# QA Test Report — 1.44.0

**Version:** 1.44.0 | **Date:** 2026-12-09

## Automated Results

Full test command: `.venv/bin/pytest tests -q --tb=short` — **385 passed, 1
failed** in ~5 s (passing `tests` avoids pytest recursing into the `dmg_root/`
macOS `/Applications` symlink). The single failure is the pre-existing macOS
Aqua Tk `winfo_ismapped()` check on `radiobutton3` at
`tests/test_layout.py:830` in `test_main_window_layout_scales_and_scrolls`.

Focused command:
`.venv/bin/pytest tests/test_autoclick.py tests/test_app_state.py tests/test_layout.py --tb=short`
— **109 passed, 1 failed** (same pre-existing `radiobutton3.winfo_ismapped()`
failure at `tests/test_layout.py:830`).

Version tests verify the semantic version and synchronized documentation. No
packaging build was performed.

Tk layout tests ran against the local macOS display. Gateway discovery,
HKO time, clicker callbacks, and network operations were mocked; no live
latency or NTP measurements were performed. Part II layout assertions in
`tests/test_layout.py` verify that `scheduled_click_time_entry` stays compact
(at most half the frame width) on `row=0` with `scheduled_click_time_hint`
beside it, `scheduled_click_area_button` and `scheduled_click_area_label`
share `row=1`, and `scheduled_click_arm_button` and
`scheduled_click_test_button` share `scheduled_click_actions` on `row=2`.
Autoclick tests also verify that `move_and_click` re-associates hardware
pointer movement on macOS via `CGAssociateMouseAndMouseCursorPosition(True)`.

The localized application title is “Network Latency Monitor Plus” in English
and “網絡延遲監測器 Plus” in Traditional Chinese; layout checks verify both
the window title and visible header.

## Layout Coverage

Part I keeps the Atomic Clock caption and timestamp on the same row. At narrow
widths the caption wraps instead of stacking above the time, and the six 5 px
circle pips move below that row when needed. The pips retain the existing
active green (`#00a000`) and default grey (`#999999`) colors, with an 8 px
gap. The Atomic Clock uses bold cyan (`#00E5FF`) text on the dark KPI
background (`#0B1220`). Latest, Min, and Max occupy the first metric row;
Loss rate and Probes share the second row with Reset/Start.

Request Path now has three panels: per-probe history, the average-latency
KPI, and the UTC-time/UTC-minus-average readouts. The history panel is fixed
width and the KPI panel absorbs horizontal resize space; both remain on the
same row at every width. The UTC panel moves below them below 900 px, and
history entries word-wrap in narrow layouts. During Schedule start, the
third panel shows the HKO Atomic Clock in `HH:MM:SS.mmm`, using the same
`path_clock_result` label, with a bold font matching the average-latency KPI
value in the second panel and a cyan-on-dark style. Until HKO time is
available, the label remains blank rather than showing fallback text. After
Stop, it returns to the UTC readouts only if Part I is still running.

The Preset Time entry accepts only viable prefixes of the in-range
`HH:MM:SS.mmm` format, reports incomplete or rejected input inline in both
languages, and prevents arming until all fields are valid. The arm flow also
rechecks the full format before starting an HKO sync or scheduling a click,
and disables the entry while scheduling is active.

Automated geometry and state tests exercise both languages, narrow window
sizes and repeated resizes, mapped controls, scrolling, Request Path column
weights, scheduled-clock format/style, Schedule start/Stop, input
restrictions, arm guards, the Part II title translations, and the flashing
yellow cross indicator's 500 ms cycle and cleanup on completion, cancellation,
and close. These are Tk and state checks, not pixel screenshots or manual
visual verification.

## Manual and Mocked Verification Scope

- **Programmatically verified:** Schedule start/Stop state, pending-sync and
  armed-click cancellation, preserving Part I's running clock, freezing the
  last timestamp after a stopped pending sync, language-dependent labels,
  scheduled HKO format in the existing result label, exact shared Part I
  clock style, and Request Path readout restoration; the translated Part II
  title; the pointer indicator's yellow cross, position-following, flash
  interval and cleanup; full timestamp format; 10 pt bold cyan-on-dark clock
  value; fixed/expandable Request Path columns; and the two-row Part I layout.
- **Mocked:** HKO offset/time, clicker callbacks and pointer actions, gateway
  discovery, and network operations. No actual click or live server request
  was made.
- **Not manually verified:** visual appearance of the floating indicator on
  physical monitors, selecting a region on physical monitors, a real
  mouse click, live HKO synchronization, macOS/Aqua rendering, or pixel-level
  visual inspection. No booking interaction was performed.

## Historical 1.33.0 QA Report

The following verification details are retained from 1.33.0.

**Version:** 1.33.0
**Date:** 2026-12-07

## Historical 1.32.0 QA Report

The following verification details are retained from 1.32.0.

**Version:** 1.32.0
**Date:** 2026-12-07

## Historical Automated Results

Full test command: `.venv\Scripts\python.exe -m pytest -q` — **345 passed,
2 skipped, 1 failed** in 10.18 s.

The remaining failure is the existing viewport-sensitive
`tests/test_layout.py::test_main_window_layout_scales_and_scrolls` assertion:
at 480 × 480, the KPI text measures 55 px but its allocated width is 49 px.
It does not exercise the area picker.

Focused localization and app-state command:
`.venv\Scripts\python.exe -m pytest -q tests\test_i18n.py tests\test_app_state.py`
— **85 passed, 1 skipped** in 7.37 s.

The full suite's network-related tests use mocks; no live network
measurements were performed.

Version command: `.venv\Scripts\python.exe -m version` printed `1.32.0`.
No 1.32.0 packaging build was performed.

## Historical Scheduled Click Verification

- Automated tests cover Windows per-monitor-v2 awareness and physical window
  bounds, Windows virtual-screen metrics, mocked macOS virtual-bounds
  dispatch, Tk virtual-root fallback, cursor tracking, rectangle normalization,
  millisecond time parsing, HKO-clock polling, cancellation, click delay, and
  error reporting. App tests cover the Test Click action and Scheduled Click
  status handling.
- The test run was performed on Windows, but selecting an area on both
  physical monitors and a real pointer movement/click were not manually
  exercised. Native geometry tests cover negative virtual-screen origins and
  mocked physical bounds; the UI includes a Test Click button for manually
  checking the selected area's center.
- macOS was not available for manual verification. Native Aqua fullscreen,
  alpha/topmost behavior, and `pynput` pointer coordinates remain unverified.
- No real mouse click or live booking interaction was performed.

## Historical 1.30.0 Verification Details

The following Request Path measurements and packaging notes are retained from
the 1.30.0 report and are not new 1.31.0 verification.

## Request Path UTC Readout

With the test clock fixed at `2026-12-04 08:15:30.500 +08:00` and an average
of 12.4 ms, the English readout is
`00:15:30.500 - 12.4 ms` → `00:15:30.487`; Traditional Chinese is
`00:15:30.500 - 12.4毫秒` → `00:15:30.487`.

The readout appears beside the history/average column when the mapped body
viewport is at least 760 px wide, and stacks below it when narrower. The
measured desktop window was 771×770 px with a 767 px body viewport: side by
side, with a 751 px path body, 319 px left column, and 424 px readout card.
At 480×640, the body viewport was 461 px and the layout stacked; both the
left column and readout card measured 445 px wide.

## Request Path Contrast and Section Spacing

The offline Tk geometry diagnostic instantiated `LatencyApp`, called
`root.update()`, and mocked gateway discovery. At Tk scaling 1.333, the
Request Path Text colors changed from background `#f0f0f0` / foreground
`#202020` to background `#000000` / foreground `#00FF00` in both languages.

| Measurement | Before (English) | After (English) | After (Traditional Chinese) |
|---|---:|---:|---:|
| Heading-label widget bottom to Metrics box top | 4 px | 4 px | 3 px |
| Metrics header-frame bottom to Metrics box top | 0 px | 0 px | 0 px |
| First metric-cell top offset inside Metrics box | 28 px | 8 px | 8 px |
| Metrics box bottom to Local Network top | 4 px | 10 px | 10 px |

The small 3–4 px label-widget remainder is from the unchanged 24 px pip
Canvas; the header-frame-to-box gap is zero, and the empty-label strip is
removed. The first metric cell is now within 10 px of the box top in both
languages. The bordered `ttk.Frame` retains `(6, 2)` padding, a 2 px border and
groove relief; the active `TFrame` layout includes its `Frame.border` element.
The layout tests check the border configuration and both-language spacing.

## Metrics Block Update

Widget tree before:

```text
content
└─ metrics_frame (LabelFrame)
   ├─ metrics_header (heading + six-pip Canvas)
   └─ six metric cells (three rows)
```

Widget tree after:

```text
content
├─ metrics_header_frame (heading + six-pip Canvas)
└─ metrics_frame (bordered ttk.Frame with `(6, 2)` padding)
   └─ five metric cells (two columns; Probes is alone on the last row)
```

`metric_average` was removed from both i18n maps because no remaining UI or
Help code uses that metric-label key. `metrics_title`, `help_title`, and the
Average chart/report/sample data remain unchanged.

The Metrics box now begins with Latest at row 0, column 0. Automated layout
checks confirm that it contains only Latest, Min, Max, Loss rate, and Probes.

## Default Window Auto-Fit

The current run used a 1440×932 px screen and a 1420×821 px usable area.
Required and actual startup sizes matched in both languages; the body
scrollbar remained hidden.

| Language | Required / actual | Usable area | Body scrollbar |
|---|---:|---:|---:|---|
| English | 494×710 / 494×710 px | 1420×821 px | Hidden |
| Traditional Chinese | 426×751 / 426×751 px | 1420×821 px | Hidden |

The initial fit remains content-based and capped by `_screen_usable_size()`.
When the required size exceeds the usable display, the existing body scrollbar
continues to provide access to the full content. At 480×640, the scrollbar
was visible in both languages; the Metrics box measured 80 px / 86 px and the
Local Network frame 64 px / 70 px, respectively.

## Vertical Rhythm Update

| Packed container | Before `pady` | After `pady` | Measured gap after it |
|---|---:|---:|---:|
| `time_panel` | `(0, 2)` | `(10, 2)` | Buttons → clock: 12 px |
| `path_frame` | `(0, 0)` | `(10, 0)` | Clock → Request Path: 12 px |
| `metrics_header_frame` | `(0, 4)` | `(10, 0)` | Request Path → Metrics heading: 10 px |
| `metrics_frame` | `(0, 4)` | `(0, 4)` | Header frame → Metrics box: 0 px |
| `lan_frame` | `(0, 2)` | `(6, 2)` | Metrics box → Local Network: 10 px |

The layout test asserts at least 8 px above the clock, Request Path and
Metrics heading, a 0–1 px gap from the heading frame to Metrics box, a
first-cell offset of at most 10 px, and an 8–14 px Metrics-to-Local-Network
gap.

## Request Path Geometry

The 480×640 checks used eight stored sample lines in each language. These are
measured widget allocations and text-font widths, not physical monitor
scaling measurements.

| Language | Header | List | Average | Verdict | Chart | Status | List width | Longest line | ▶ glyph | Clipping |
|---|---:|---:|---:|---|---:|---:|---|
| English | 19 px | 75 px | 19 px | 19 px | 122 px | 24 px | 445 px | 256 px | 7 px | None observed |
| Traditional Chinese | 20 px | 80 px | 19 px | 20 px | 122 px | 25 px | 445 px | 290 px | 6 px | None observed |

Both longest lines fit within the 430 px target. The five-line list scrolls to
the newest entry; the main body remains scrollable when the whole window cannot
fit at a smaller screen size.

## Clock and Panel Reorder

The verified packed order is `button_row` → `time_panel` → `path_frame` →
`metrics_header_frame` → `metrics_frame` → `lan_frame` → `verdict_label` →
`chart_canvas`. The test checks both the packed order and the actual
`winfo_children()` order, and confirms that no widget is packed twice.

The stable `hko_time_prefix` key renders as “Atomic Clock (HK Observatory): ”
in English and “原子鐘（香港天文台）：” in Traditional Chinese. Clock labels
use `ClockLabel.TLabel` and `ClockValue.TLabel`: both are bold 10-point styles,
and the timestamp stays `#c62828` in every state. The existing clock value
formatting and 100 ms update behavior are unchanged.

At 480×640, the bold clock prefix and a full 23-character timestamp measure
as follows. The four-pixel inter-label gap is included in the combined width;
both languages fit on one line with no clipping. `_update_wraplengths()` still
includes both clock labels.

| Language | Prefix | Timestamp | Combined | Available | Panel height |
|---|---:|---:|---:|---:|---:|
| English | 201 px | 143 px | 348 px | 356 px | 20 px |
| Traditional Chinese | 143 px | 160 px | 307 px | 315 px | 21 px |

At 480×640, these are the measured widget heights in pixels:

| Language | Clock panel (prefix/value) | Request Path | Metrics heading | Metrics box | Local Network | Verdict | Chart | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| English | 20 (20/20) | 141 | 24 | 80 | 64 | 19 | 122 | 24 |
| Traditional Chinese | 21 (21/21) | 148 | 24 | 86 | 70 | 20 | 122 | 25 |

Both-language layout tests confirm the clock, Request Path heading/list/average,
verdict, chart, and status bar remain visible without clipping at this size.

The localized Help section uses the title “Atomic Clock (HK Observatory)” /
“原子鐘（香港天文台）”. Its body describes the bold red timestamp as visual
emphasis only and directs users to the status bar for NTP status.

## Manual Checks

Automated Tk layout checks and direct geometry measurements ran in both
languages. Gateway discovery was mocked, so no network calls were made. The
border was checked through the active `TFrame` layout and widget configuration;
no pixel screenshot or packaging build was performed.

### Metrics panel

| Check | Result |
|---|---|
| Section order | Automated `pack_slaves()` and `winfo_children()` checks confirm Reset/Start → Atomic Clock → Request Path → Metrics heading/pips → Metrics box → Local Network → verdict → chart; manual visual check not completed |
| Default auto-fit | Both languages fit at the measured normal desktop size with no body scrollbar; all content children and status are mapped |
| Heading and pips | The heading and Canvas are in the separate content-level frame directly above the Metrics box; the layout test verifies their parentage |
| Metrics border | `TFrame` layout contains `Frame.border`; the Metrics frame has 2 px borderwidth, groove relief, and `(6, 2)` padding |
| Metric cells | Five cells only; Latest is the first cell at row 0, column 0 |
| Average behavior | No Average label/value in the Metrics box; the running mean remains on the chart and in the assessment and reports |
| Flash and pips | Automated pulse tests verify that only Gateway RTT uses the flash styles and that the pips follow their timer lifecycle; visual animation check not completed |
| Atomic Clock wording | English and Traditional Chinese labels are asserted by i18n tests; visual inspection not completed |
| Clock styling | Automated tests resolve both labels as bold 10 pt and the value as `#c62828`; visual rendering not inspected |
| Clock tick | Existing clock tests passed; visual ticking was not verified |
| Vertical rhythm | Tests verify at least 8 px above the clock, Request Path, and Metrics heading; a 0–1 px header-frame-to-box gap; a first-cell offset of at most 10 px; and an 8–14 px Metrics-to-Local-Network gap |
| Default startup | Both-language measurements show all sections mapped with no body scrollbar when usable screen space permits |
| Resize and scrolling | Automated small-viewport checks verify the scrollbar appears and the body scroll region covers the content; manual resize/wheel check not completed |
| 480×640 fit | Isolated Tk layout test passed in English and Traditional Chinese with the expected content visible and chart at least 120 px high; no manual screenshot check |
| Request Path colors | Both-language Tk checks confirm background `#000000` and foreground `#00FF00` |
| Windows executable | No Windows build or executable launch was attempted; this task built the macOS DMG only |

### Request Path panel

| Check | Result |
|---|---|
| Header count and list growth | Automated state/UI checks verify live count, ordered numbering, and eight displayed test entries |
| Scrolling | Automated Tk layout check verifies newest-entry visibility and a working scrollbar |
| Failed probe | Automated state check verifies localized failure marker, contiguous numbering, and exclusion from the average |
| Language toggle | Automated checks rebuild both languages without duplicating lines or changing snapshots |
| Stop / Reset | Automated state check verifies Stop retains entries and Reset clears history, count, and average |
| Average | Unit/report tests verify arithmetic mean of usable values only and localized unavailable output |
| Help and report | Both languages explain the path formula, DNS caching/refresh, failure exclusion, RTT Average distinction, and cosmetic red clock emphasis; reports contain count/average but not the UI history |
| Live-host checklist | Not completed; the source app window became untargetable before visual inspection |

### Per-run diagnostics

- **Programmatically verified:** DNS lookup runs off-thread with a bounded
  wait, and each generation-accepted latency result is applied once on the UI
  thread. The per-probe value is snapshotted from the DNS duration in effect
  and half that probe's site RTT; failed probes are numbered but have no value.
- **Programmatically verified:** the average uses available snapshots only.
  DNS refreshes affect later probes without rewriting earlier entries; Stop
  retains history, Reset clears it, and language toggles rebuild the text
  without changing stored values.
- **Programmatically verified:** the scrollable five-line Request Path list
  fits at 480×640 in English and Traditional Chinese, and the chart retains
  122 px in the measured layout.
- **Not manually verified:** a live host run or packaged executable startup;
  the build command was denied and the source app window became untargetable.

### Host active indicator

- **Programmatically verified:** white initial state, yellow activation on
  focus, shortcut transform while yellow, white after Stop and Reset, yellow
  persistence through language toggling, and yellow/focus restoration after
  dismissing the empty-Host dialog.
- **Programmatically verified:** the timed auto-stop path routes through
  `_stop(auto=True)`, which restores the enabled Host field to white.
- **Not manually verified:** the live field's colors on launch/click and after
  Stop, timed auto-stop, Reset, language toggle, or empty-Host dialog.
- **Not manually verified:** actual visual readability of the disabled field
  during a run. Automated state checks confirm it is disabled; the code does
  not override its native disabled foreground.
- **No new i18n key** was added for this visual affordance.

### Unchanged behavior spot-checks

- **Programmatically covered:** `1` shortcut/debounce and single-click cursor
  behavior (`test_host_resolve.py`, `test_app_state.py`); empty-Host pop-up
  (`test_app_state.py`); Gateway (Router) RTT label (`test_i18n.py`,
  `test_report.py`); animation behavior (`test_pulse.py`); chart 60 s window
  (`test_chart.py`); default 1 min recording mode (`test_app_state.py`).
- **Not manually verified:** live interaction with these unchanged features.

### General RTT Benchmarks (existing feature)

- **Programmatically verified:** report section ordering, four localized
  benchmark rows, footer and Hong Kong note; Help text rendering in English
  and Traditional Chinese; and separation from the Gateway RTT reference.
- **Not manually verified:** live Help scrolling, open-window language
  toggling, or a timed recording report.

## Known Limitations

- The running Average is intentionally absent from the Metrics box; its chart line and report Summary remain available.
- The red clock value is cosmetic emphasis only; NTP health is reported in the status bar. Very small screens still use the body scrollbar.
- The 1.30.0 Windows build and executable launch were not attempted. The macOS DMG uses an ad-hoc signature and is not notarized.
- No pixel-level visual inspection was performed. The border element and its width/relief were verified programmatically, and both-language widget geometry and colors passed.
- Windows validation used programmatic Tk geometry checks rather than manual
  visual inspection or changing the physical display scaling setting.
- At the 320 px minimum width, some non-wrapping control and metric-value text
  clips horizontally at Tk scaling 2.0; the vertical scrollbar does not fix
  this. The fresh-start measurements do not establish that every widget is
  free from clipping at other screen sizes or native DPI configurations.
- macOS was not visually verified; native Aqua label and scrollbar rendering
  may differ from the Windows Tk theme.
- On macOS, the native Aqua theme may ignore ttk `fieldbackground`. In that
  case, the visible indicator is the 2 px yellow Frame halo around the field,
  rather than a full-field fill. This is by design, not a defect. The halo
  fallback is implemented unconditionally; the actual macOS rendering was
  not visually inspected during this run.
- The field intentionally stays yellow when focus moves elsewhere until
  Reset, Stop, timed auto-stop, or window close. It is a lifecycle indicator,
  not a focus indicator.
- The Host field is a `ttk.Combobox`. The active and idle colors are
  `#FFF3B0` and `#FFFFFF`, respectively. On a theme that honors
  `fieldbackground`, the fill can be yellow as well as the halo; on Aqua, the
  halo is the visible fallback.
- General RTT benchmarks are educational guidelines, not per-run verdicts,
  and remain separate from `advice.py` thresholds and Gateway RTT references.
- Some sources call 50–100 ms “Acceptable”; this app groups 50–150 ms as
  “Poor” for interactive use. The detail sentence describes the interactive
  bias.
- The Hong Kong RTT note is regional context, not a guarantee for every local
  server.
- Router TCP ports may be filtered; the 10-second ICMP RTT is an indicative
  fallback, and TCP/ICMP probes can take different router paths. A
  non-positive WAN delta is shown as probe noise. Click -> Server (1-way)
  includes the full DNS lookup duration and half the site RTT; it requires a
  resolved address and remains an estimate under a symmetric-path assumption.
  It ends at the first request packet and excludes TCP handshake completion,
  TLS, server processing, and body download. DNS is measured once per run,
  reused for 300 seconds, and refreshed after three consecutive TCP failures.
  Cold and cached resolver states affect the measured DNS term; near-zero DNS
  time is consistent with an OS cache hit but cannot prove one. DNS failure
  switches probes to the hostname and therefore shows Not available rather
  than a partial estimate. The ICMP timer has an approximately 1 ms floor.
  These measurements do not predict booking or queue outcomes.

## Traditional Chinese Benchmark Strings

- Title: `一般往返時間基準`
- Ranges: `最佳（< 20 毫秒）`, `良好（20–50 毫秒）`,
  `欠佳（50–150 毫秒）`, `差（> 150–200 毫秒）`
- Ratings: `最佳`, `良好`, `欠佳`, `差`
- Best detail: `幾乎感受不到延遲，適合競技網絡遊戲、即時視像通話及語音聊天。在本地網絡或以有線方式連接附近伺服器（例如香港本地伺服器）時，低於 10 ms 至低於 20 ms 屬常見範圍。`
- Good detail: `適合大部分即時應用、休閒遊戲、視像會議及快速瀏覽網頁，整體操作流暢。`
- Poor detail: `基本瀏覽仍可接受，但快節奏遊戲或互動通話可能出現延遲、音訊／視訊滯後，或橡皮筋效應（角色位置突然回彈）。`
- Bad detail: `延遲嚴重，載入含多個請求的網頁會變慢，連線亦較可能中斷或逾時。`
- Footer: `以上僅供一般參考，並非適用於所有活動的評分。穩定的 60 ms 連線可能比平均 20 ms、但尖峰達 120 ms 的連線感覺更好。競技遊戲常以低於 20–50 ms 為目標；語音／視像通話方面，ITU 認為約 200 ms 以內仍可接受。`
- Hong Kong note: `從香港連線至本地及附近地區伺服器通常約為 1–50 ms；無論本地網絡狀況如何，跨洲伺服器的延遲都會較高。`

## Version Consistency

`version.py`, the `Version:` header in `architecture.md`, and the
`changelog.md` release entry all specify **1.31.1**.
