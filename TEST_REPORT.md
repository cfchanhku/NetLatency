# QA Test Report

**Version:** 1.21.0
**Date:** 2026-11-30

## Automated Results

Compilation check: all 28 top-level and test Python files compiled with
`py_compile` — **PASS**.

Test command: `python -m pytest tests -q` — **279 passed, 0 failed,
1 skipped**. The Tcl/Tk GUI case in `test_pulse.py` skipped after Tcl could
not load `init.tcl` during the full-suite run. The focused panel geometry and
pulse lifecycle tests passed when run separately with the packaged Tcl/Tk
resources. Network-related tests use mocks and do not perform live DNS, TCP,
ICMP, NTP, subprocess, or HTTP requests.

| Test module | Result |
|---|---:|
| `test_advice.py` | 20 passed |
| `test_app_state.py` | 45 passed |
| `test_brand_neutral.py` | 3 passed |
| `test_chart.py` | 43 passed |
| `test_hko_clock.py` | 5 passed |
| `test_host_resolve.py` | 16 passed |
| `test_i18n.py` | 25 passed |
| `test_lan_diag.py` | 17 passed |
| `test_lan_panel.py` | 4 passed |
| `test_monitor.py` | 18 passed |
| `test_ntp_status.py` | 17 passed |
| `test_pathmetrics.py` | 31 passed |
| `test_pulse.py` | 3 passed, 1 skipped |
| `test_report.py` | 22 passed |
| `test_rtt_benchmarks.py` | 4 passed |
| `test_time_format.py` | 3 passed |
| `test_version.py` | 3 passed |
| **Total** | **279 passed, 1 skipped** |

The version and brand-neutral modules also passed in a focused run (6 tests).
The version test confirms the release version and its architecture/changelog
references are consistent.

## Manual Checklist

The source GUI was launched with `example.com` at a 480 × 640 px client size
(496 × 679 px outer window); the language toggle was exercised. The built
executable was also launched once and opened the same-sized window without
the temporary-directory error. Its accessibility tree exposed unlabeled
groups and screenshot capture was unavailable, so no live readings or visual
clipping judgment could be recorded.

### Request Path panel

| Check | Result |
|---|---|
| English and Traditional Chinese labels and values at 480 × 640 | Automated font-width and geometry assertions passed; visual inspection unavailable |
| Pending -> DNS/router/WAN values | Automated queue/state transition assertions passed; live values were not readable |
| Stop retains the last values | Automated state assertion passed; not visually inspected |
| Reset restores placeholders and clears values | Automated state assertion passed; not visually inspected |
| Built executable opens with the panel in the 480 × 640 client area | Launch succeeded at the target client size; visual panel content was not inspectable |

### Per-run diagnostics

- **Programmatically verified:** DNS lookup runs off-thread with a bounded
  wait, the resolved IP is queued to the UI, router probes are paired with
  site probes, and their RTT difference is averaged for display and reports.
- **Programmatically verified:** English and Traditional Chinese Request Path
  labels and values fit at 480 × 640 px, with the chart retaining at least
  120 px.
- **Not manually verified:** live Click -> Router, DNS, WAN, Latest, Average,
  and Gateway RTT values; the running window's text and screenshot were not
  available to the inspection tool.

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

- On macOS, the native Aqua theme may ignore ttk `fieldbackground`. In that
  case, the visible indicator is the 2 px yellow Frame halo around the field,
  rather than a full-field fill. This is by design, not a defect. The halo
  fallback is implemented unconditionally; the actual macOS rendering was
  not visually inspected during this run.
- Although the app and built executable launched on Windows, screenshot
  capture was unavailable and the Tk accessibility tree exposed no widget
  labels. The panel's rendered appearance and clipping were therefore not
  visually verified on Windows.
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
  non-positive WAN delta is shown as probe noise. Any one-way value is only
  RTT/2 under a symmetric-path assumption; the ICMP timer has an approximately
  1 ms floor. Near-zero DNS time is consistent with an OS cache hit but cannot
  prove one. These measurements do not predict booking or queue outcomes.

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
`changelog.md` release entry all specify **1.21.0**.
