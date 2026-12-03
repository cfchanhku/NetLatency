# QA Test Report — 1.27.0

**Version:** 1.27.0
**Date:** 2026-12-03

## Automated Results

Compilation check: all top-level and test Python files compiled with
`py_compile` — **PASS**.

Test command: `python -m pytest tests -q` — latest full run: **314 passed,
1 skipped**. The skip was `tests/test_layout.py` because Tk initialization
raised `invalid command name "tcl_findLibrary"`; the targeted layout suite
passed separately.
The suite's network-related tests use mocks and do not perform live DNS, TCP,
ICMP, NTP, subprocess, or HTTP requests.

| Current release check | Result |
|---|---|
| Python compilation | All 30 top-level and test modules compiled with `py_compile` |
| Full offline test suite | 314 passed, 1 skipped (Tk initialization; see above) |
| Targeted UI regressions | 89 passed, including both-language 480×640 layout, five unique Metrics cells, header/LabelFrame parentage and pack order, status visibility, chart minimum, scrollbar state, screen bounds, cached values, and animations |
| Request Path and localization | Bilingual per-probe formatting, DNS snapshots, failures, averaging, history limits, reset/stop behavior, and Help/Report content are covered by automated tests |
| Version CLI and metadata | `python -m version` prints 1.27.0; architecture/changelog consistency is checked |
| Artifact naming checks | Build scripts use version-derived names; root Markdown and scripts are checked for legacy fixed artifact names |
| Packaging | `build_win.bat` completed and verified `dist\NetLatency-1.27.0.exe`; the launch attempt produced a transient “Window Dialog” and no visible NetLatency window, so startup was not verified |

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
└─ metrics_frame (LabelFrame)
   └─ five metric cells (two columns; Probes is alone on the last row)
```

`metric_average` was removed from both i18n maps because no remaining UI or
Help code uses that metric-label key. `metrics_title`, `help_title`, and the
Average chart/report/sample data remain unchanged.

## Request Path Geometry

The 480×640 checks used eight stored sample lines in each language. These are
measured widget allocations and text-font widths, not physical monitor
scaling measurements.

| Language | Header | List | Average | Verdict | Chart | Status | List width | Longest line | ▶ glyph | Clipping |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| English | 19 px | 75 px | 19 px | 19 px | 122 px | 24 px | 445 px | 256 px | 7 px | None observed |
| Traditional Chinese | 20 px | 80 px | 19 px | 20 px | 122 px | 25 px | 445 px | 290 px | 6 px | None observed |

Both longest lines fit within the 430 px target. The five-line list scrolls to
the newest entry; the main body remains scrollable when the whole window cannot
fit at a smaller screen size.

## Manual Checks

Automated Tk layout checks ran in both languages at 480×640. A manual
`python app.py` inspection was not completed. The packaged 1.27.0 executable
was built, but its single launch attempt showed only a transient “Window
Dialog”; no NetLatency window became available for visual inspection. No live
network measurements were collected; macOS was unavailable.

### Metrics panel

| Check | Result |
|---|---|
| Header and pips | Content-level header frame is immediately before `metrics_frame`; heading and Canvas are outside the LabelFrame |
| Metric cells | Latest, Min, Max, Loss rate, and Probes each appear once; the LabelFrame contains five cells with no skipped grid row |
| Average behavior | The Average cell is absent; the internal mean remains in the chart, assessment, report Summary, and recorded samples |
| Flash | Automated pulse test verifies only Gateway RTT receives `PulseOn.TLabel` / `PulseOff.TLabel`; timer and pip lifecycle tests remain green |

### Request Path panel

| Check | Result |
|---|---|
| Header count and list growth | Automated state/UI checks verify live count, ordered numbering, and eight displayed test entries |
| Scrolling | Automated Tk layout check verifies newest-entry visibility and a working scrollbar |
| Failed probe | Automated state check verifies localized failure marker, contiguous numbering, and exclusion from the average |
| Language toggle | Automated checks rebuild both languages without duplicating lines or changing snapshots |
| Stop / Reset | Automated state check verifies Stop retains entries and Reset clears history, count, and average |
| Average | Unit/report tests verify arithmetic mean of usable values only and localized unavailable output |
| Help and report | Both languages explain the formula, DNS caching/refresh, failure exclusion, and distinction from RTT Average; reports contain count/average but not the UI history |
| Live-host checklist | Not completed; `python app.py` could not be driven because the UI automation was interrupted |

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
- **Not manually verified:** a live host run, due to the UI-control
  interruption and packaged executable startup error recorded above.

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

- Windows validation used programmatic Tk geometry checks rather than manual
  visual inspection or changing the physical display scaling setting.
- At the 320 px minimum width, some non-wrapping control and metric-value text
  clips horizontally at Tk scaling 2.0; the vertical scrollbar does not fix
  this. The fresh-start measurements do not establish that every widget is
  free from clipping at other screen sizes or native DPI configurations.
- macOS was not visually verified; native Aqua label and scrollbar rendering
  may differ from the Windows Tk theme.
- The packaged one-file executable build completed, but a launch attempt
  produced a transient “Window Dialog” and no visible NetLatency window;
  app UI behavior from that binary remains unverified.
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
`changelog.md` release entry all specify **1.27.0**.
