# QA Test Report — 1.24.0

**Version:** 1.24.0
**Date:** 2026-12-01

## Automated Results

Compilation check: all top-level and test Python files compiled with
`py_compile` — **PASS**.

Test command: `python -m pytest tests -q` — **303 passed**. Network-related
tests use mocks and do not perform live DNS, TCP, ICMP, NTP, subprocess, or
HTTP requests.

| Current release check | Result |
|---|---|
| Python compilation | All top-level and test modules compiled with `py_compile` |
| Full offline test suite | 303 passed |
| Request Path report | New one-way value, definition, line order, missing inputs, and WAN clamp/estimate cases pass in both languages |
| Help/localization | Formula, symmetry assumption, cache behavior, DNS failure, and exclusions covered in English and Traditional Chinese |
| Version CLI and metadata | `py -m version` prints 1.24.0; architecture/changelog checks pass |
| Artifact naming checks | Build scripts use version-derived names; docs and scripts contain no legacy fixed artifact names |
| Windows bundle | `cmd /c build_win.bat` built `dist\NetLatency-1.24.0.exe` and `NetLatency-1.24.0.spec`; the spec is ignored by Git |
| Windows version resources | `Get-Item` reports FileVersion/ProductVersion `1.24.0.0`, ProductName/FileDescription `Network Latency Monitor`, CompanyName `Tin 7 Development Team`, and versioned OriginalFilename |
| Windows launch | A launch attempt showed PyInstaller's “Could not create temporary directory!” error; the app subtitle could not be checked |
| macOS bundle metadata | `bash -n build_mac.sh` passed; Info.plist mutation and codesign verification were not run on Windows |

The version test confirms the release version and its architecture/changelog
references are consistent. The Windows semver check accepted a valid version
and rejected an invalid one.

## Manual Checklist

The source GUI geometry test ran at a 480 × 640 px client size in English and
Traditional Chinese. The main window remains 480 × 640 px by default and has a
480 × 640 px minimum. It measured the longest labels and values, including a
maximum-length IPv6 address and a two-line Click -> Server total. The
versioned Windows executable was built, but its launch displayed a PyInstaller
temporary-directory error; its panel appearance could not be verified.

### Request Path panel

| Check | Result |
|---|---|
| English and Traditional Chinese labels/values at 480 × 640 | Four rows, separator, bold total, label/value wrapping, two-row Local Network panel, and >=120 px chart verified by Tk geometry tests |
| Pending -> DNS/site-RTT/router/WAN values | Automated state transitions pass; DNS failure is unavailable without a partial RTT/2 fallback |
| Stop, Reset, and language toggle | Stop retains; Reset clears; language toggle changes text without changing cached inputs |
| Report line | Bilingual Click -> Server one-way line and definition appear after WAN and before the method note; missing total/site RTT uses localized unavailable text |
| Help explanation | Bilingual formula, symmetry assumption, cold/cached DNS behavior, failed-lookup behavior, and excluded phases verified |
| Widget counts | Before: 4 Local Network labels + 6 Request Path labels = 10 widgets and 7 visible rows. After: 2 Local Network labels + 8 Request Path labels + 1 separator = 11 widgets and 6 visible rows |
| Measured UI geometry | Both languages: 480 × 640 window, 476 × 122 chart, 2 Local Network children, 9 Request Path children. English longest label 122/126 px; Traditional Chinese 152/156 px. Longest DNS/IPv6 value: 165/169 px English and 199/203 px Chinese. Click -> Server total: 287 px in a 197 px column (34 px high) English; 323 px in a 163 px column (36 px high) Chinese; both wrap without growing the window |
| Live host run | Not completed: the desktop accessibility view exposed no app controls/text and screenshot capture was unavailable, so no real-host readings or both-language visual clipping check could be recorded |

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
  labels and values fit at 480 × 640 px, with the chart retaining at least
  120 px.
- **Not manually verified:** `python app.py` with a live host; Click -> Router,
  DNS, WAN, Click -> Server, Latest, Average, and Gateway RTT sample values;
  clipping in the running source app; or the versioned executable's UI. The
  executable displayed “Could not create temporary directory!” on launch.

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
- The versioned executable displayed a PyInstaller temporary-directory error
  during launch, so its panel could not be visually verified.
- The macOS build and ad-hoc signing were not run on this Windows machine.
  The tracked legacy root DMG and app bundle were not rebuilt.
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
`changelog.md` release entry all specify **1.24.0**.
