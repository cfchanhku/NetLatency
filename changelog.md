# Changelog

All notable changes to this project are documented here. This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Version: 1.44.0

## [1.44.0] - 2026-12-09

### Changed

- Place the **Preset Time** `HH:MM:SS.mmm` / validation label next to the
  compact **Preset Time** input box on the first row, and place the
  **Select Area** button and its selected-area readout together on the second
  row above the **Schedule start** / **Test Click** action row.

### Tests

- `python -m pytest tests -q --tb=short`: 385 passed, 1 failed (pre-existing macOS Tk `winfo_ismapped` check on `radiobutton3` in `test_main_window_layout_scales_and_scrolls`).

## [1.43.0] - 2026-12-09

### Changed

- Keep the **Preset Time** input box compact (non-stretched) and align the
  **Select Area** button on the same row next to it, with **Schedule start** and
  **Test Click** on the action row below.

### Fixed

- Re-associate hardware pointer movement (`CGAssociateMouseAndMouseCursorPosition(True)`)
  after synthetic mouse clicks on macOS so mouse movement control is restored
  immediately after an auto-click.

### Tests

- `python -m pytest tests -q --tb=short`: 385 passed, 1 failed (pre-existing macOS Tk `winfo_ismapped` check on `radiobutton3` in `test_main_window_layout_scales_and_scrolls`).

## [1.42.0] - 2026-12-09

### Changed

- Place the Part II Schedule to click buttons (**Select Area**, **Schedule start**,
  and **Test Click**) together in one row alongside the status readout, with the
  selected-area readout on the row below.

### Tests

- `python -m pytest tests -q --tb=short`: 384 passed, 1 failed (pre-existing macOS Tk `winfo_ismapped` check on `radiobutton3` in `test_main_window_layout_scales_and_scrolls`).

## [1.41.0] - 2026-12-08

### Changed

- Rename the English app title to “Network Latency Monitor Plus” and the
  Traditional Chinese title to “網絡延遲監測器 Plus”.
- Match the scheduled HKO clock's font size and bold weight to the average
  latency KPI value in the second Request Path panel.

### Tests

- `python -m pytest -q`: 383 passed, 2 skipped.

## [1.40.0] - 2026-12-08

### Changed

- Show the scheduled HKO time in Request Path's existing `path_clock_result`
  label in `HH:MM:SS.mmm`, sharing Part I's bold cyan-on-dark clock style.
- Keep the scheduled clock blank until HKO time is available instead of
  displaying pending/fallback text.
- Apply the same cyan-on-dark clock styling to Part I.

### Tests

- `python -m pytest -q`: 383 passed, 2 skipped.

## [1.39.0] - 2026-12-08

### Changed

- Rename Part II to “Schedule to click” in English and Traditional Chinese.
- Show a flashing yellow cross indicator beside the pointer while a scheduled
  click is pending or armed, and remove it on completion, cancellation, or
  window close.

### Tests

- `python -m pytest -q`: 383 passed, 2 skipped.

## [1.38.0] - 2026-12-08

### Changed

- Show the HKO Atomic Clock in Request Path's third panel while Schedule
  start is active, using the Part I clock styles and `HH:MM:SS.mmm` format.
- Keep the Request Path history panel fixed-width and let the average-latency
  panel absorb horizontal resize space.

### Tests

- `python -m pytest -q`: 383 passed.

## [1.37.0] - 2026-12-08

### Changed

- Keep Request Path history and average KPI side by side at every width;
  word-wrap history entries in narrow layouts.
- Restrict Preset Time edits to viable `HH:MM:SS.mmm` prefixes, show
  localized inline validation feedback, and block arming until the complete
  in-range format is entered.

### Tests

- `python -m pytest -q`: 381 passed, 1 skipped.

## [1.36.0] - 2026-12-09

### Changed

- Split Request Path into probe-history, average-latency, and UTC readout
  panels, with responsive stacking; Schedule start leaves the UTC panel blank.
- Keep the Part I Atomic Clock caption and timestamp on one row, wrapping the
  caption at narrow widths.
- Replace the six hyphen indicators with centered 5 px circle pips using the
  existing green and grey state colors.
- Update layout, app-state, and pulse regression tests and UI documentation.

### Tests

- `python -m pytest -q`: 356 passed, 1 skipped.

## [1.35.0] - 2026-12-08

### Changed

- Compact Part I into a two-row metric/control layout and move the Atomic
  Clock directly below Host alongside the six-pip indicator.
- Remove the duplicated live Atomic Clock from the Request Path right panel;
  retain its UTC and UTC-minus-average readouts.
- Update responsive layout regression tests and UI documentation.

## [1.34.0] - 2026-12-07

### Changed

- Made Part II Schedule start a localized Start/Stop toggle. Stop cancels a
  pending HKO sync or armed click and leaves Part I's running clock alone.
- Cleared the prior Part I UTC-minus-average readout when Part II starts and
  matched its live Atomic Clock prefix, color, size, weight, and full timestamp
  format to Part I.
- Moved the five metric values and six-pip indicator into Part I above
  Reset/Start and removed the separate Metrics section.
- Updated the responsive layout and documentation for the revised Part I,
  Part II, and Request Path behavior.

## [1.33.0] - 2026-12-07

### Changed

- Decoupled Scheduled Click from the network-latency monitor. Schedule start
  now starts an HKO time sync when needed and displays the live HKO clock in
  the Request Path panel.
- Changed the area picker control to a Select Area/Cancel toggle. Cancel and
  Escape clear the active or previously selected area so it can be reselected.
- Scheduled Click now waits for an asynchronous HKO sync before arming and
  reports synchronization failures without requiring Part I to run.
- Forwarded HKO clock errors from `ScheduledClicker` through its error callback.

## [1.32.0] - 2026-12-07

### Changed

- Added a bilingual “Part I - Network Latency Test” header and right-aligned
  recording mode options.
- Added a horizontal divider and renamed the Scheduled Click panel to
  “Part II - Scheduled Click”.
- Renamed the “Arm” action to “Schedule start” in both languages.

## [1.31.1] - 2026-12-07

### Changed

- Made the area-selection control a toggle labeled “Select area & press
  Enter” before selection and “Selected” after confirmation; clicking it
  again clears the selected area.
- Added a stippled semi-transparent yellow circle and centered crosshair that
  follows the pointer during area selection.
- Expanded the borderless selection overlay across the virtual desktop for
  multi-monitor use, using Windows virtual-screen metrics and macOS
  CoreGraphics/Tk virtual-root geometry.

## [1.31.0] - 2026-12-07

### Added

- Added millisecond-accurate HKO preset-time scheduling for a single mouse click.
- Added a cross-platform, resizable rectangle area picker with repositionable
  handles, a cursor crosshair, and virtual-desktop multi-monitor coverage.
- Added the bilingual Scheduled Click panel with arm, cancel, and status
  controls and a toggleable area-selection button.
- Added `pynput` for mouse cursor movement and clicking.

## [1.30.0] - 2026-12-04

### Changed

- Split Request Path into a left-side history and average tile and a
  right-side UTC-minus-average readout.
- Added the UTC estimate of when the first request packet reaches the server.
- Added a responsive stacked layout for narrower windows.
- Updated Request Path state, timing, layout, and formatting tests.

## [1.29.0] - 2026-12-04

### Changed

- Changed the Request Path history list to a black background with green text.
- Removed the blank label strip below the Metrics heading while retaining the
  bordered, padded Metrics box.
- Added a 10 px gap above the Local Network block.
- Updated bilingual layout tests for the list colors and section spacing.

## [1.28.0] - 2026-12-03

### Changed

- Initial auto-fit now avoids a body scrollbar when all content fits the usable desktop screen, while retaining screen-bounded sizing and scrolling for smaller viewports.
- Renamed the clock section “Atomic Clock (HK Observatory)”; its label is bold and its bold red time value is visual emphasis only.
- Added vertical spacing above the Atomic Clock, Request Path, and Metrics sections; the Metrics heading now sits directly on its box.
- Startup sizing fits all sections without scrolling when the usable screen permits, with the body scrollbar retained as the fallback.

## [1.27.0] - 2026-12-03

### Changed

- Moved the Metrics heading and six-pip indicator outside and above the Metrics box.
- Renamed the HK Observatory time section to “Atomic Clock (HK Observatory Time)” and moved it under the Reset/Start buttons.
- Moved Request Path above the Metrics box.
- Reflowed the remaining five Metrics cells into a compact two-column grid.

### Removed

- Removed the Average label and value from the Metrics box; the running average remains on the chart and in the assessment and reports.

## [1.26.0] - 2026-12-03

### Added

- Added a scrollable per-probe Request Path list and one-way average.

### Changed

- The Request Path block now shows the probe history instead of the four summary rows.

## [1.25.1] - 2026-12-02

### Fixed

- Fixed Windows one-file startup failures caused by invalid or unwritable system temp paths by directing PyInstaller extraction to the current user's LocalAppData directory and checking the embedded runtime files.

### Changed

- Windows builds now produce a directly runnable `dist\NetLatency-<version>.exe`; no Python installation, runtime folder, or ZIP extraction is required.

## [1.25.0] - 2026-12-01

### Added

- Added main-window layout regression coverage for English and Traditional Chinese, including resize, status-bar, chart, scrolling, and language-toggle checks. The test iterates 100%, 125%, and 150% Tk scaling after widget construction.

### Changed

- Main-window startup size is measured from the current language and clamped to usable screen bounds; long labels wrap as the viewport narrows.
- The main body now scrolls vertically when needed, with platform-appropriate mouse-wheel handling that does not capture Help or Report text scrolling.
- The minimum width is 320 px when the usable screen permits; at 150% Tk scaling, some non-wrapping mode and metric-value text can clip at that width.

### Fixed

- Kept the status bar fixed and fully readable outside the scroll region, and preserved the chart's 120 px minimum height when the remaining content does not fit.
- Removed the fixed main-window size/minimum that caused vertical clipping at high DPI and on smaller displays.

## [1.24.0] - 2026-12-01

### Changed

- Windows and macOS build artifacts now include the version from `version.py` (`NetLatency-<version>.exe` / `.app` / `.dmg`); unversioned artifacts are no longer produced.
- Windows executable version resources and macOS bundle version fields are derived from `version.py`.

## [1.23.0] - 2026-12-01

### Changed

- Build scripts derive and validate the release version from `version.py` and use versioned Windows and macOS artifact names
- The macOS build stages release files under `build/` and preserves the tracked legacy DMG and app bundle

## [1.22.0] - 2026-12-01

### Added

- Added the Click -> Server one-way report line and definition, showing the cached total with DNS and network components

### Changed

- Consolidated the Request Path panel to four rows and removed duplicate seconds-based diagnostics from the Local Network frame

## [1.21.0] - 2026-11-30

### Added

- Added pure path-metric helpers and three per-run measurements: Click -> Router time, DNS resolution time/IP/family, and Router -> Site (WAN) delta from matched probes
- Added the bilingual Request Path panel, a Request Path report section, and Help content describing the measurements and their limitations

### Changed

- Latest now excludes DNS lookup time because DNS is measured separately
- Bounded hostname resolution and added a per-interval TCP router probe without moving network work onto the Tk main thread
- Switched the Windows build to a folder-style bundle to avoid one-file extraction failures in restricted temporary directories

### Fixed

- Cancel pending queue-poll and startup gateway-discovery callbacks when the window closes
- Report clamped non-positive WAN deltas as probe noise instead of displaying a negative value

## [1.20.3] - 2026-11-27

### Changed

- macOS build script now uses `--onedir` (no `--onefile`), full ad-hoc signing of nested binaries, signature verification, and a staged DMG with Applications symlink

### Fixed

- Fixed app failing to launch silently on macOS Tahoe 26 due to missing/incomplete code signature

## [1.20.2] - 2026-11-26

### Fixed

- Corrected the guarded Host indicator test to check ttk disabled state with `instate()`

### Documentation

- Updated `TEST_REPORT.md` with v1.20.2 QA results, Host indicator coverage, and manual-visual-check limitations

## [1.20.1] - 2026-11-26

### Added

- Added a yellow active-state indicator to the Host field, reverting to white on Reset, Stop, timed auto-stop, and window close

### Changed

- Added a 2 px Frame-halo fallback for macOS Aqua, where ttk `fieldbackground` may be ignored

## [1.20.0] - 2026-11-26

### Added

- Added the General RTT Benchmarks section to Help and reports, backed by a shared `RTT_BENCHMARKS` constant, localized `rtt_*` keys, and focused tests

### Changed

- Updated `TEST_REPORT.md` with v1.20.0 automated results, benchmark QA checks, and known limitations

## [1.19.0] - 2026-11-26

### Changed

- Enlarged the six-pip indicator to a 24 px canvas with 14 pt bold hyphens and brighter green
- Changed the six-pip animation to cumulative fill with an additional one-second all-green hold step before looping
- Added cumulative semantics and the `hold_full` option to `pip_states()`

## [1.18.1] - 2026-11-26

### Changed

- Renamed the main-window and report gateway RTT labels to “Gateway (Router) RTT” / “閘道（路由器）往返時間”, including assessment suggestions
- Renamed the report reference heading to “Gateway (Router) RTT Reference” / “閘道（路由器）往返時間參考”
- Kept the existing i18n key names unchanged; the Help dialog had no matching old label
- Updated `TEST_REPORT.md` with v1.18.1 automated results and text-label QA status

## [1.18.0] - 2026-11-26

### Added

- Added bold, red, flashing Average and Gateway RTT values, plus an animated six-pip Start indicator beside the Metrics heading
- Added Tk-free `pulse.py` helpers and focused unit/lifecycle tests

### Changed

- Documented animation timing, accessibility rationale, independent timers, and Stop/Reset/close cancellation
- Updated `TEST_REPORT.md` with v1.18.0 automated results, area-by-area QA status, and known limitations

## [1.17.4] - 2026-11-26

### Added

- Added a localized modal pop-up when Start is pressed with an empty Host
- Added Tk lifecycle and localization tests and updated `TEST_REPORT.md`

### Changed

- Updated language-toggle labels and Gateway label wording in the panel and report
- Reused the `lan_gateway` translation key for the report Gateway label

### Removed

- Replaced the obsolete compact language-toggle translation keys with `lang_btn_to_zh` and `lang_btn_to_en`

## [1.17.3] - 2026-11-26

### Changed

- Removed brand wording from Help content and README; report caveat text is brand-neutral, and the report host line now shows the resolved hostname

### Added

- Added `tests/test_brand_neutral.py` regression coverage for translations, README text, and report output
- Updated `TEST_REPORT.md` with v1.17.3 automated QA results and the pre-change brand inventory

## [1.17.2] - 2026-11-26

### Changed

- Renamed the main-window heading to “Metrics (Latency in millisecond ms)” (en) / “指標（延遲，毫秒 ms）” (zh_HK), and updated the Help window title; report content is unchanged because it has no Metrics section heading
- Updated `TEST_REPORT.md` with the v1.17.2 automated results, QA checklist, known limitations, and local gateway RTT sample

## [1.17.1] - 2026-11-26

### Changed

- Default recording mode is now “Record 1 min” instead of Manual; Reset restores the default mode while stopped

## [1.17.0] - 2026-11-26

### Added

- Cited Gateway RTT reference ranges, localized labels, a matching-value marker, and a note explaining the app's stricter wired-baseline grading

## [1.16.3] - 2026-11-26

### Changed

- Host field no longer displays hint text and remains empty on launch and after Reset
- Updated `TEST_REPORT.md` with the v1.16.3 QA checklist and automated results

### Added

- Typing `1` expands to `SmartPlay` in the Host field after a 400 ms debounce, or immediately on Enter, FocusOut, and Start

### Removed

- Removed the `host_placeholder` i18n key and placeholder state

## [1.16.2] - 2026-11-25

### Fixed

- A single click in the Host field now focuses it, clears the placeholder, and accepts typing

### Changed

- Renamed the displayed time label to “HK Observatory Time” in English and “香港天文台時間” in Traditional Chinese; updated related report, time-status, and CLI smoke-output wording
- Updated `TEST_REPORT.md` with the v1.16.2 QA checklist, module results, and known limitations

## [1.16.1] - 2026-11-25

### Fixed

- Ensure empty Host submissions are rejected and the localized placeholder is restored after Reset and Stop

## [1.16.0] - 2026-11-25

### Added

- `1` host shortcut and localized in-Entry Host placeholder
- `host_placeholder` translations in English and Traditional Chinese

### Changed

- Host now starts empty and Reset restores the empty field with its placeholder instead of `SmartPlay`

## [1.15.0] - 2026-11-25

### Added

- Rule-based assessment engine with strengths, weaknesses, and suggestions
- Localized live verdict on the main window and Assessment section in reports
- Boundary and integration tests for assessment thresholds and rendering

### Changed

- Updated `TEST_REPORT.md` with v1.15.0 QA sign-off, full-suite results, and a real-network verdict

## [1.14.0] - 2026-11-25

### Added

- `chart.py` time-window helpers and tests for timestamp mapping, clipping, and fixed ticks

### Changed

- Chart X axis now scrolls through a fixed 60-second time-proportional window with 15-second ticks and a mid-time Average label

## [1.13.0] - 2026-11-25

### Added

- Local Network section in reports with gateway, router identity, gateway RTT summary, and per-hop traceroute
- Background traceroute capture for timed recordings and gateway RTT aggregation

### Changed

- `report.build_report()` now accepts an optional `lan` diagnostics mapping
- Updated `TEST_REPORT.md` with v1.13.0 LAN diagnostics sign-off results

## [1.12.0] - 2026-11-25

### Added

- Local Network panel showing default gateway, best-effort router identity, and gateway RTT
- One-shot background gateway/router discovery and 10-second gateway RTT probes in the existing worker
- Localized panel formatters and focused tests

## [1.11.0] - 2026-11-25

### Added

- `lan_diag.py` gateway discovery, gateway ping, best-effort SSDP/HTTP router identification, traceroute parsing, and tests

## [1.10.0] - 2026-11-25

### Added

- Three Start modes: one-minute recording, two-minute recording, and manual monitoring
- Main-thread automatic stopping for timed recordings and a localized report window with copy support
- `report.py` mode/report helpers and focused tests

### Changed

- Updated `TEST_REPORT.md` with v1.10.0 QA sign-off results

## [1.9.0] - 2026-11-25

### Added

- X-axis with time scale derived from sample timestamps

### Changed

- Chart buffer now stores a monotonic timestamp per sample
- Updated `TEST_REPORT.md` with v1.9.0 X-axis validation results

## [1.8.0] - 2026-11-25

### Added

- Centre Average value label above the red curve
- Per-point Latest value labels on the green curve
- `chart.py` `center_sample_index()` and `label_stride()` helpers with tests

### Changed

- Updated `TEST_REPORT.md` with v1.8.0 automated results and chart-annotation QA checks

## [1.7.1] - 2026-11-25

### Fixed

- Transient NTP failures no longer surface a raw error string

### Added

- Consecutive-failure NTP state machine, retry backoff, and three status translations

## [1.7.0] - 2026-11-25

### Added

- Live dual-curve latency chart (Average red, Latest green) with a dynamic ±4 ms Y-axis
- Tk-free chart helpers and tests, plus three chart translation keys

## [1.6.1] - 2026-11-25

### Changed

- Interval minimum raised to 2 seconds

### Fixed

- Reset now also restores the Host field to its default when monitoring is stopped

## [1.6.0] - 2026-11-25

### Added

- `SmartPlay` host alias with `resolve_host()` and an editable host field

### Changed

- App title renamed to “Network Latency Monitor” (en) / “網絡延遲監測器” (zh_HK)

## [1.5.1] - 2026-11-25

### Fixed

- HKO Time display now pauses on Stop and resumes on Start instead of ticking continuously
- NTP-sync age no longer updates while stopped

## [1.5.0] - 2026-11-25

### Added

- Live HKO clock via monotonic interpolation and stale-sync detection

### Changed

- “Last update” now reports the last NTP sync event rather than a frozen timestamp

## [1.4.0] - 2026-11-25

### Added

- Localized developer name (`Tin 7 Development Team` / `田七開發小組`)

### Changed

- Subtitle now follows the language toggle
- HKO Time display advances between 30-second NTP synchronizations

## [1.3.1] - 2026-11-25

### Changed

- “Last update” and HKO Time displays use millisecond precision

## [1.3.0] - 2026-11-25

### Added

- Version/developer subtitle, `version.py` single source of truth, and `test_version.py` drift checks
- Consolidated v1.3.0 final test report

### Changed

- Increased the main window height so the HKO update status remains visible in Traditional Chinese

## [1.2.1] - 2026-11-25

### Changed

- Language toggle button restyled to compact size

## [1.2.0] - 2026-11-25

### Added

- Help button, bilingual HelpDialog, and help content keys
- Consolidated v1.2.0 final test report

### Changed

- `retranslate_ui()` now also refreshes an open Help window

## [1.1.0] - 2026-11-25

### Added

- i18n module, Traditional Chinese translations, and top-right language toggle

### Changed

- app.py strings routed through i18n.t()

## [1.0.0] - 2026-11-25

### Added

- packaging scripts and README; first stable personal release
- TEST_REPORT.md

## [0.4.0] - 2026-11-25

### Added

- validation, reset, and worker error propagation

### Fixed

- stats reset when restarting monitoring

## [0.3.0] - 2026-11-25

### Added

- tkinter UI, worker thread, queue-based updates

## [0.2.0] - 2026-11-25

### Added

- monitor functions and unit tests

## [0.1.0] - 2026-11-25

### Added

- project scaffold and documentation skeleton
