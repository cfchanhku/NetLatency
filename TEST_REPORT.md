# QA Test Report — 1.25.1

**Version:** 1.25.1
**Date:** 2026-12-02

## Automated Results

Compilation check: all top-level and test Python files compiled with
`py_compile` — **PASS**.

Test command: `python -m pytest tests -q` — **303 passed, 1 skipped**.
Tk-dependent tests may be skipped when this validation interpreter cannot
load its Tcl/Tk `init.tcl` library; the skip count varied between runs.
Network-related tests use mocks and do not perform live DNS, TCP, ICMP, NTP,
subprocess, or HTTP requests.

| Current release check | Result |
|---|---|
| Python compilation | All top-level and test modules compiled with `py_compile` |
| Full offline test suite | 303 passed, 1 skipped in the latest run; Tcl/Tk initialization is unavailable in this interpreter |
| Layout regression test | Checks both languages, status visibility, chart minimum, scrollbar state, compact resize, screen bounds, cached values, and animation jobs. It changes Tk scaling after widget construction and does not establish fresh-start DPI behavior. |
| Request Path and localization | Bilingual value formatting, cache behavior, DNS failure, estimate handling, and Help/Report text are covered by automated tests |
| Version CLI and metadata | `py -m version` prints 1.25.1; architecture/changelog consistency is checked |
| Artifact naming checks | Build scripts use version-derived names; root Markdown and scripts are checked for legacy fixed artifact names |
| Packaging | Windows PyInstaller 6.22.3 onedir build succeeded and produced the expected versioned folder; standard-user bundle permissions are set by the build script |

## Geometry Matrix

The Windows measurements below came from fresh Tk processes on a 1267×888
display, with Tk scaling set before constructing the app. They are scripted
widget-geometry measurements, not screenshots or physical monitor-scaling
tests. `Body request` is the body's requested width × height; `Window` is the
launched window width × height; status is allocated/requested height; edge is
the window's right/bottom screen coordinate.

| Platform | Language | Tk scaling | Body request | Window | Status px | Chart px | Scrollbar | Right/bottom edge |
|---|---|---:|---:|---:|---:|---:|---|---:|
| Windows | English | 1.33 (100%) | 417×629 | 436×657 | 24/24 | 122 | No | 859,763 |
| Windows | Traditional Chinese | 1.33 (100%) | 422×647 | 441×676 | 25/25 | 122 | No | 862,773 |
| Windows | English | 1.67 (125%) | 510×689 | 529×720 | 27/27 | 122 | No | 906,795 |
| Windows | Traditional Chinese | 1.67 (125%) | 522×729 | 541×763 | 30/30 | 122 | No | 912,816 |
| Windows | English | 2.0 (150%) | 611×772 | 630×807 | 31/31 | 122 | No | 956,838 |
| Windows | Traditional Chinese | 2.0 (150%) | 610×807 | 629×808 | 33/33 | 122 | Yes | 956,839 |
| macOS | English | 1.33 (100%) | Not run | Not run | Not run | Not run | Not run | Not run |
| macOS | Traditional Chinese | 1.33 (100%) | Not run | Not run | Not run | Not run | Not run | Not run |
| macOS | English | 1.67 (125%) | Not run | Not run | Not run | Not run | Not run | Not run |
| macOS | Traditional Chinese | 1.67 (125%) | Not run | Not run | Not run | Not run | Not run | Not run |
| macOS | English | 2.0 (150%) | Not run | Not run | Not run | Not run | Not run | Not run |
| macOS | Traditional Chinese | 2.0 (150%) | Not run | Not run | Not run | Not run | Not run | Not run |

At the 320 px minimum width, the status remained allocated at its requested
height, the chart remained 122 px high, and vertical scrolling was enabled.
However, at Tk scaling 2.0 some unwrapped text is wider than its control:
English “Manual” text measured 58 px in a 13 px widget and “-- ms” measured
46 px in a 20 px value label; the Traditional Chinese Probes value measured
42 px in a 5 px value widget. The scrollbar only addresses vertical overflow.
In a 768 px-high screen simulation, the startup window stayed within the
usable screen bounds; the bottom edge was at or above 719 px.

## Manual Checks

Fresh-process geometry checks were performed on Windows with Tk scaling set
before widget construction; no separate visual/manual desktop inspection was
performed and the layout did not connect to a network. The automated layout
test changes Tk scaling after widget construction, and it skipped in the
latest test run because Tcl/Tk could not be initialized. macOS was unavailable
for visual or source-GUI verification.

### Request Path panel

| Check | Result |
|---|---|
| Panel content and wrapping | Four rows, separator, bold total, label/value wrapping, two-row Local Network panel, and >=120 px chart verified by Tk geometry tests |
| Pending -> DNS/site-RTT/router/WAN values | Automated state transitions pass; DNS failure is unavailable without a partial RTT/2 fallback |
| Stop, Reset, and language toggle | Stop retains; Reset clears; language toggle changes text without changing cached inputs |
| Report line | Bilingual Click -> Server one-way line and definition appear after WAN and before the method note; missing total/site RTT uses localized unavailable text |
| Help explanation | Bilingual formula, symmetry assumption, cold/cached DNS behavior, failed-lookup behavior, and excluded phases verified |
| Widget counts | Before: 4 Local Network labels + 6 Request Path labels = 10 widgets and 7 visible rows. After: 2 Local Network labels + 8 Request Path labels + 1 separator = 11 widgets and 6 visible rows |
| Resizing | Automated layout test checks the scrollregion, fixed status row, and >=120 px chart after a compact resize; it does not scroll each section into view or test fresh construction at each DPI setting |
| Live host run | Not performed; no real-host readings were collected |

### Per-run diagnostics

- **Programmatically verified:** DNS lookup runs off-thread with a bounded
  wait, the resolved IP is queued to the UI, router probes are paired with
  site probes, and their RTT difference is averaged for display and reports.
- **Programmatically verified:** Click -> Server (1-way) uses
  `pathmetrics.click_to_server_one_way_ms()` to add the full DNS duration to
  half the latest site RTT, stays pending until both inputs are available,
  and becomes unavailable on DNS failure. Stop preserves the cached value;
  Reset clears it; language toggles reformat without changing the cached
  calculation. The visible total row shows both components and the estimate
  marker.
- **Programmatically verified:** English and Traditional Chinese Request Path
  labels and values wrap within the available width, with the chart retaining
  at least 120 px.
- **Not manually verified:** `python app.py` with a live host or visual
  inspection of the packaged executable.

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
- No live-host measurement or packaged-executable UI check was performed.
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
`changelog.md` release entry all specify **1.25.1**.
