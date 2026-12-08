"""In-memory translations for the SmartPlay Latency Monitor."""

# Use stable snake_case keys in both language maps.
# Add each new user-visible string to every supported language.
TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "Network Latency Monitor Plus",
        "developer_name": "Tin 7 Development Team",
        "host_label": "Host:",
        "empty_host_title": "Host required",
        "empty_host_body": "Enter a host before starting the monitor.",
        "ok": "OK",
        "interval_label": "Interval:",
        "lan_panel_title": "Local Network",
        "path_panel_title": "Request Path",
        "path_pending": "—",
        "path_unavailable": "Not available",
        "path_ms_format": "{value} {unit}",
        "path_probe_title": (
            "Click to web server (1-way, current no. of probes is {count})"
        ),
        "path_probe_line": (
            "{number}. Click ▶ DNS ▶ Router ▶ Web server - {value}"
        ),
        "path_probe_failed_marker": "failed",
        "path_probe_ms_value": "{value} ms",
        "path_probe_empty": "No probes yet",
        "path_average_caption": "Average latency (1-way)",
        "path_average_flow": "Click ▶ DNS ▶ Router ▶ Web server",
        "path_average_unit": "ms",
        "path_click_server_value": (
            "{value} (DNS {dns} + path {path}){estimate}"
        ),
        "path_estimate_marker": " (est.)",
        "lan_gateway": "Gateway (Router)",
        "lan_gateway_rtt": "Gateway (Router) RTT",
        "lan_router_unknown": "Unknown model",
        "lan_unknown": "Unknown",
        "lan_no_data": "No data",
        "run_click_router_label": "CLICK -> ROUTER",
        "run_click_server_label": "CLICK -> SERVER (1-WAY)",
        "run_dns_resolve_label": "DNS RESOLVE",
        "run_router_site_wan_label": "ROUTER -> SITE (WAN)",
        "run_diag_unavailable": "N/A",
        "run_click_router_value": "{value:.3f} {unit}",
        "run_dns_resolve_value": "{duration:.3f} {unit} · {ip}",
        "run_router_site_wan_value": "{value:.2f} {unit}",
        "request_path_click_value": "{value} ({definition})",
        "request_path_click_definition": "click to first router reply",
        "request_path_dns_value": "{duration} · {ip} ({family}) · {cache}",
        "request_path_ipv4": "IPv4",
        "request_path_ipv6": "IPv6",
        "request_path_dns_cache_hit": "likely OS cache hit (heuristic)",
        "request_path_dns_cache_miss": (
            "not a likely OS cache hit (heuristic)"
        ),
        "request_path_wan_clamped": "<= 0 {unit} ({noise})",
        "request_path_probe_noise": "probe noise",
        "request_path_site_tcp": "TCP port 443",
        "request_path_router_tcp": "TCP port {port}",
        "request_path_router_icmp": "10 s ICMP RTT fallback",
        "request_path_click_server_label": "Click -> Server (one-way)",
        "request_path_click_server_value": (
            "{total} (DNS {dns} + network {network}; estimate)"
        ),
        "request_path_average_latency": (
            "Average latency (1-way) over {count} probes: {value}"
        ),
        "request_path_click_server_definition": (
            "Definition: time from Start until the first request packet "
            "reaches the server"
        ),
        "request_path_method_note": (
            "Method: Site RTT uses {site}; router RTT uses {router}. "
            "A router-to-site figure derived from two different probe types "
            "is indicative, not exact. Click -> Server total is DNS duration "
            "plus half the TCP site RTT; it excludes TCP handshake completion, "
            "TLS, server processing, and body download."
        ),
        "request_path_timestamp_hko": "HKO",
        "request_path_timestamp_local": "local",
        "request_path_timestamp_note": (
            "These values belong to this run; timestamp basis: "
            "{source}, {timestamp}."
        ),
        "part_i_title": "Part I - Network Latency Test",
        "mode_1min": "Record 1 min",
        "mode_2min": "Record 2 min",
        "mode_manual": "Manual",
        "start_button": "Start",
        "stop_button": "Stop",
        "stopping_button": "Stopping...",
        "reset_button": "Reset",
        "help": "Help",
        "help_title": "Metrics (Latency in millisecond ms) Help",
        "help_latest_title": "Latest",
        "help_latest_body": (
            "The latest value is the most recent TCP handshake round-trip "
            "time, in milliseconds. It is a single snapshot and can be "
            "noisy. Typical healthy ranges are 2–15 ms on wired connections, "
            "10–40 ms on home broadband, 15–60 ms on 5G, and 50–200+ ms on "
            "congested Wi-Fi. These are rough examples, not guarantees."
        ),
        "help_average_title": "Average",
        "help_average_body": (
            "The arithmetic mean of successful probes since Start or Reset. "
            "It is drawn on the chart and included in reports, not shown in "
            "the Metrics box. It is the most stable indicator of typical "
            "connection quality, but remains sensitive to unusually high or "
            "low outliers."
        ),
        "help_min_title": "Min",
        "help_min_body": (
            "The best successful probe observed. If Min is much lower than "
            "Average, the connection has high variance. If Min is already "
            "high, the network path is genuinely slow even in its best case."
        ),
        "help_max_title": "Max",
        "help_max_body": (
            "The slowest successful probe, and the most important value for "
            "the 7:00 AM scenario. As a rule of thumb, Max/Average around "
            "1–2× is stable, 2–5× suggests occasional spikes, and above 5× "
            "indicates significant instability."
        ),
        "help_loss_title": "Loss rate",
        "help_loss_body": (
            "The percentage of probes that failed within the 3-second "
            "timeout. Aim for 0.0%. A 0.5–1% loss rate can be normal on "
            "mobile networks; sustained loss above 5% is a reliability "
            "red flag."
        ),
        "help_probes_title": "Probes",
        "help_probes_body": (
            "The counters show total probes / successful probes. They help "
            "you judge how much data supports the statistics. Run the monitor "
            "for 5–10 minutes (about 150–300 probes at a 2-second interval) "
            "before relying on Average, Min, Max, or Loss rate."
        ),
        "help_together_title": "Reading the metrics together",
        "help_together_body": (
            "Speed: Latest / Average / Min\n"
            "Stability: Max and the spread between Min and Average\n"
            "Reliability: Loss rate and Probes\n"
            "For the 7:00 AM scenario, reliability and stability matter more "
            "than raw speed."
        ),
        "help_time_title": "Atomic Clock (HK Observatory)",
        "help_time_body": (
            "The bold cyan time value on a dark background is visual emphasis "
            "only; its colour does not indicate synchronization health. "
            "Check the status bar for NTP synchronization status."
        ),
        "help_request_path_title": "Request Path",
        "help_request_path_body": (
            "Click -> Router is the time from Start to the first router "
            "probe reply. DNS Resolve reports the hostname lookup time, "
            "resolved IP, and address family. Router -> Site (WAN) is "
            "calculated as RTT_wan = RTT_site - RTT_router; non-positive "
            "results are clamped to 0 as probe noise. One-way delay can be "
            "estimated as RTT/2, but this is not a measurement and assumes "
            "a symmetric path. Click -> Server (one-way) estimates the time "
            "from Start until the first request packet reaches the server "
            "as DNS lookup duration + site TCP RTT/2. It assumes a symmetric "
            "path and excludes TCP handshake completion, TLS, server "
            "processing, and body download. A cold DNS lookup may take "
            "longer; a cached lookup can be near zero. DNS is measured once "
            "at the start of each run and cached, then refreshed after 300 "
            "seconds or three consecutive TCP failures. The scrollable "
            "per-probe list shows V = DNS duration in effect for that probe "
            "+ site TCP "
            "RTT/2. If DNS fails, the hostname fallback hides lookup "
            "time inside the RTT, so Click -> Server shows Not available "
            "rather than a partial number. ICMP and TCP probes may use different "
            "router "
            "code paths, so the router figure and WAN difference are "
            "indicative, not exact. TCP probes to router ports may be "
            "filtered; if unavailable, the app falls back to the 10 s ICMP "
            "RTT. The per-probe list snapshots the DNS duration in effect "
            "when each result is applied; failed probes have no latency "
            "value, so they remain listed and counted but are excluded from "
            "its average. This one-way average is an "
            "estimate assuming a symmetric path, not the RTT-based Average "
            "in Metrics. The right-hand readout shows the UTC clock time "
            "minus this average, estimating when the first request packet "
            "reaches the server."
        ),
        "rtt_benchmarks_title": "General RTT Benchmarks",
        "rtt_range_best": "Best (< 20 ms)",
        "rtt_range_good": "Good (20–50 ms)",
        "rtt_range_poor": "Poor (50–150 ms)",
        "rtt_range_bad": "Bad (> 150–200 ms)",
        "rtt_rating_best": "Best",
        "rtt_rating_good": "Good",
        "rtt_rating_poor": "Poor",
        "rtt_rating_bad": "Bad",
        "rtt_detail_best": (
            "Ideal for competitive online gaming, live video calls, and "
            "voice chat with virtually no perceivable delay. On a local "
            "network or wired connection to a nearby server (such as local "
            "servers in Hong Kong), sub-10 ms to sub-20 ms is typical."
        ),
        "rtt_detail_good": (
            "Smooth for most real-time apps, casual gaming, video "
            "conferencing, and fast web browsing."
        ),
        "rtt_detail_poor": (
            "Acceptable for basic browsing, but lag, audio/video delay, or "
            "rubber-banding can appear in fast-paced games or interactive "
            "calls."
        ),
        "rtt_detail_bad": (
            "Heavy lag, slow page loads with many requests, and dropped or "
            "timed-out connections become likely."
        ),
        "rtt_benchmarks_footer": (
            "These are general guidelines, not a verdict on every activity. "
            "A stable 60 ms connection can feel better than an average 20 ms "
            "connection that spikes to 120 ms. For competitive gaming, under "
            "20–50 ms is a common target; for voice/video calls, the ITU "
            "considers up to ~200 ms acceptable."
        ),
        "rtt_benchmarks_hk_note": (
            "From Hong Kong, local and nearby regional servers typically sit "
            "in the 1–50 ms range; intercontinental servers will be higher "
            "regardless of your local network."
        ),
        "help_caveat_title": "Important caveat",
        "help_caveat_body": (
            "None of these values predict your queue position. They measure "
            "only the network path to the monitored site, not queue "
            "processing or booking outcomes. TCP handshake latency is not "
            "queue-processing speed at the booking site; NTP precision is "
            "limited by network conditions and is millisecond-level, not an "
            "atomic clock. This tool does not improve booking success. Even "
            "a perfect connection can still land at queue position 8,000."
        ),
        "help_close": "Close",
        "lang_btn_to_zh": "繁體中文 (Trad. Chi)",
        "lang_btn_to_en": "English (英文)",
        "metrics_title": "Metrics (Latency in millisecond ms)",
        "metric_latest": "Latest",
        "metric_minimum": "Min",
        "metric_maximum": "Max",
        "metric_loss_rate": "Loss rate",
        "metric_probes": "Probes total/success",
        "chart_no_data": "No data yet",
        "chart_avg": "Average",
        "chart_latest": "Latest",
        "verdict_good": "Network looks good",
        "verdict_fair": "Network is usable with caveats",
        "verdict_poor": "Network has significant issues",
        "verdict_insufficient": "Not enough data to assess",
        "verdict_pending": "Assessment pending…",
        "verdict_weakness_count": "· {n} areas to improve",
        "strength_latency_good": "Average WAN latency is low ({avg} ms).",
        "weakness_latency_fair": "Average WAN latency is elevated ({avg} ms).",
        "weakness_latency_poor": "Average WAN latency is high ({avg} ms).",
        "strength_stability_good": (
            "WAN latency is stable (max/average {ratio}×)."
        ),
        "weakness_stability_fair": (
            "WAN latency has occasional spikes (max/average {ratio}×)."
        ),
        "weakness_stability_poor": (
            "WAN latency is highly variable (max/average {ratio}×)."
        ),
        "strength_loss_good": "Probe loss is low ({loss_pct}%).",
        "weakness_loss_fair": "Probe loss is noticeable ({loss_pct}%).",
        "weakness_loss_poor": "Probe loss is high ({loss_pct}%).",
        "strength_gateway_good": (
            "Gateway (Router) RTT is low ({gateway_avg} ms)."
        ),
        "weakness_gateway_fair": (
            "Gateway (Router) RTT is elevated ({gateway_avg} ms)."
        ),
        "weakness_gateway_poor": (
            "Gateway (Router) RTT is high ({gateway_avg} ms)."
        ),
        "strength_ntp_good": (
            "No NTP sync failures were observed ({ntp_failures})."
        ),
        "weakness_ntp_fair": (
            "Some NTP sync failures were observed ({ntp_failures})."
        ),
        "weakness_ntp_poor": (
            "Frequent NTP sync failures were observed ({ntp_failures})."
        ),
        "suggest_stability": (
            "Reduce background traffic and compare at different times; "
            "spikes may reflect congestion."
        ),
        "suggest_loss": (
            "Check Wi-Fi signal, cabling, and local congestion; compare "
            "from another device."
        ),
        "suggest_latency": (
            "Try wired Ethernet or a closer access point; latency also "
            "depends on the external route."
        ),
        "suggest_gateway": (
            "Try wired Ethernet or improve Wi-Fi placement. Gateway ping "
            "uses ICMP, which some routers de-prioritize, so high RTT may "
            "not reflect forwarding delay."
        ),
        "suggest_ntp": (
            "Check UDP port 123 connectivity, firewall rules, and NTP "
            "server availability."
        ),
        "suggest_longer_run": (
            "Collect at least 30 probes before relying on this assessment."
        ),
        "suggest_none": "No specific improvement is indicated by these rules.",
        "weak_traceroute_first_hop": (
            "The first traceroute hop ({first_hop}) differs from the detected "
            "gateway ({gateway}); a VPN or route change may explain this."
        ),
        "section_assessment": "Assessment",
        "section_request_path": "Request Path",
        "section_strengths": "Strengths",
        "section_weaknesses": "Weaknesses",
        "section_suggestions": "Suggestions",
        "assessment_none": "None found.",
        "assessment_caveat": (
            "This rule-based assessment reflects only the recorded window "
            "and is not a prediction of booking outcomes."
        ),
        "report_title": "Report",
        "report_copy": "Copy",
        "report_close": "Close",
        "report_version": "Version",
        "report_generated": "Generated",
        "report_mode": "Mode",
        "report_host": "Host",
        "report_interval": "Interval",
        "report_duration_requested": "Requested duration",
        "report_duration_actual": "Actual duration",
        "report_summary": "Summary",
        "report_latest": "Latest",
        "report_average": "Average",
        "report_minimum": "Min",
        "report_maximum": "Max",
        "report_loss_rate": "Loss rate",
        "report_probes": "Probes (total/success)",
        "report_ntp_successes": "NTP sync successes",
        "report_ntp_failures": "NTP sync failures",
        "report_last_hko_time": "Last HK Observatory Time",
        "report_hko_source_status": "HK Observatory time source status",
        "report_samples": "Samples",
        "report_time": "Time (HK Observatory/local)",
        "report_no_samples": "No samples recorded.",
        "report_not_available": "N/A",
        "report_ms_unit": "ms",
        "report_seconds_unit": "s",
        "report_duration_value": "{value} {unit}",
        "report_probes_value": "{total} / {success}",
        "report_unlimited": "Unlimited",
        "report_source_ok": "Available",
        "report_local_network": "Local Network",
        "report_local_network_unavailable": (
            "Local network diagnostics not available."
        ),
        "report_router": "Router",
        "report_gateway_rtt": "Gateway (Router) RTT",
        "report_gateway_probes": "probes {count}",
        "ref_gateway_heading": "Gateway (Router) RTT Reference",
        "ref_gateway_footer": (
            "These are general benchmarks; your router may legitimately "
            "differ. Wired connections should be closer to the low end."
        ),
        "ref_gateway_excellent": "Excellent",
        "ref_gateway_good": "Good",
        "ref_gateway_fair": "Fair",
        "ref_gateway_poor": "Poor",
        "ref_gateway_your_value": "← your {value} {unit}",
        "ref_gateway_grade_note": (
            "The app's gateway grade is stricter than some public "
            "benchmarks because it uses a wired baseline: Good is ≤ 2 ms, "
            "Fair is > 2–10 ms, and Poor is > 10 ms. Wi-Fi can fit a public "
            "reference band yet receive a lower app grade."
        ),
        "report_traceroute_not_run": "Traceroute not run.",
        "report_traceroute_failed": "Traceroute {status}: {target}",
        "report_traceroute_timeout_status": "timed out",
        "report_traceroute_error_status": "failed",
        "report_traceroute_header": "Traceroute to {target}",
        "report_via_ssdp": "(via SSDP)",
        "report_via_http": "(via HTTP)",
        "hko_time_prefix": "Atomic Clock (HK Observatory): ",
        "scheduled_click_title": "Part II - Schedule to click",
        "scheduled_click_preset_time": "Preset Time:",
        "scheduled_click_time_hint": "HH:MM:SS.mmm",
        "scheduled_click_time_incomplete": "Incomplete time — enter all fields.",
        "scheduled_click_time_invalid": (
            "Use HH:MM:SS.mmm (hours 00–23, minutes/seconds 00–59, ms 000–999)."
        ),
        "scheduled_click_time_valid": "Time format valid.",
        "scheduled_click_select_area": "Select Area",
        "scheduled_click_arm": "Schedule start",
        "scheduled_click_cancel": "Cancel",
        "scheduled_click_test": "Test Click",
        "scheduled_click_idle": "Idle",
        "scheduled_click_armed": "Armed",
        "scheduled_click_triggered": "Triggered",
        "scheduled_click_tested": "Test click sent",
        "scheduled_click_invalid_time": "Invalid time",
        "scheduled_click_no_area": "No area selected",
        "scheduled_click_hko_not_synced": "HKO time not synced",
        "scheduled_click_syncing": "Syncing HKO time...",
        "scheduled_click_error": "Click failed: {error}",
        "time_sync_failed_prefix": "Time sync failed: ",
        "status_ready": "Ready",
        "status_monitoring": "Monitoring {host}:{port}",
        "status_waiting_for_worker": "Waiting for the previous worker to stop.",
        "invalid_host": "Enter a valid domain or localhost.",
        "invalid_interval": "Interval must be a whole number from 2 to 10.",
        "reset_host_locked": "Host kept — stop monitoring to change it.",
        "status_stopping": "Stopping monitor...",
        "status_stopped": "Stopped",
        "status_worker_stopped": "Monitor stopped.",
        "status_probe_failed": "Probe failed (timeout or unavailable).",
        "status_worker_error": "Worker error: {error}",
        "status_time_sync_failed": "Time sync failed: {error}",
        "last_update": "Last update: {timestamp} {suffix}",
        "hko_suffix": "(HK Observatory)",
        "local_suffix": "(local)",
        "ntp_sync_pending": "Waiting for time sync...",
        "last_ntp_sync": "Last NTP sync",
        "ntp_unavailable": "Time sync unavailable — check network (UDP 123)",
        "ntp_retrying": "retrying",
        "ntp_stale": "stale",
        "stale_marker": " (stale)",
        "hko_sync_pending": "Waiting for HK Observatory sync...",
        "time_placeholder": "--",
        "latency_placeholder": "-- ms",
        "loss_placeholder": "--%",
        "loss_format": "{value:.1f}%",
        "probes_format": "{total} / {success}",
        "latency_format": "{value:.2f} ms",
    },
    "zh_HK": {
        "app_title": "網絡延遲監測器 Plus",
        "developer_name": "田七開發小組",
        "host_label": "主機：",
        "empty_host_title": "需要輸入主機",
        "empty_host_body": "開始監察前，請先輸入主機。",
        "ok": "確定",
        "interval_label": "間隔：",
        "lan_panel_title": "本機網絡",
        "path_panel_title": "請求路徑",
        "path_pending": "—",
        "path_unavailable": "無法取得",
        "path_ms_format": "{value}{unit}",
        "path_probe_title": (
            "按下開始至網站伺服器（單程；目前探測次數：{count}）"
        ),
        "path_probe_line": (
            "{number}. 按下開始 ▶ DNS ▶ 路由器 ▶ 網頁伺服器 - {value}"
        ),
        "path_probe_failed_marker": "失敗",
        "path_probe_ms_value": "{value}毫秒",
        "path_probe_empty": "尚未探測",
        "path_average_caption": "平均延遲（單程）",
        "path_average_flow": "按下開始 ▶ DNS ▶ 路由器 ▶ 網頁伺服器",
        "path_average_unit": "毫秒",
        "path_click_server_value": (
            "{value}：DNS {dns} + 路徑 {path}{estimate}"
        ),
        "path_estimate_marker": "（估算）",
        "lan_gateway": "閘道（路由器）",
        "lan_gateway_rtt": "閘道（路由器）往返時間",
        "lan_router_unknown": "型號不詳",
        "lan_unknown": "不詳",
        "lan_no_data": "尚無數據",
        "run_click_router_label": "按下開始 -> 路由器",
        "run_click_server_label": "按下開始 -> 伺服器（單程）",
        "run_dns_resolve_label": "DNS 解析",
        "run_router_site_wan_label": "路由器 -> 網站（廣域網）",
        "run_diag_unavailable": "不適用",
        "run_click_router_value": "{value:.3f}{unit}",
        "run_dns_resolve_value": "{duration:.3f}{unit} · {ip}",
        "run_router_site_wan_value": "{value:.2f}{unit}",
        "request_path_click_value": "{value}（{definition}）",
        "request_path_click_definition": "按下開始至首次收到路由器回覆",
        "request_path_dns_value": "{duration} · {ip}（{family}）· {cache}",
        "request_path_ipv4": "IPv4",
        "request_path_ipv6": "IPv6",
        "request_path_dns_cache_hit": "可能命中作業系統快取（啟發式判斷）",
        "request_path_dns_cache_miss": (
            "未顯示為可能命中作業系統快取（啟發式判斷）"
        ),
        "request_path_wan_clamped": "<= 0 {unit}（{noise}）",
        "request_path_probe_noise": "探測雜訊",
        "request_path_site_tcp": "TCP 連接埠 443",
        "request_path_router_tcp": "TCP 連接埠 {port}",
        "request_path_router_icmp": "10 秒 ICMP RTT 後備值",
        "request_path_click_server_label": "按下開始 -> 伺服器（單程）",
        "request_path_click_server_value": (
            "{total}（DNS {dns} + 網絡 {network}；估算）"
        ),
        "request_path_average_latency": (
            "單程平均延遲（涵蓋 {count} 次探測）：{value}"
        ),
        "request_path_click_server_definition": (
            "定義：由按下開始至第一個請求封包到達伺服器的時間"
        ),
        "request_path_method_note": (
            "方法：網站 RTT 使用 {site}；路由器 RTT 使用 {router}。"
            "由兩種不同探測方式推算的路由器至網站數值只供參考，並非精確值。"
            "「按下開始 -> 伺服器」總時間為 DNS 解析時間加上 TCP 網站 RTT 的一半；"
            "不包括 TCP 握手完成、TLS、伺服器處理或下載內容的時間。"
        ),
        "request_path_timestamp_hko": "香港天文台（HKO）",
        "request_path_timestamp_local": "本機",
        "request_path_timestamp_note": (
            "這些數值屬於本次記錄；時間戳來源為 {source}：{timestamp}。"
        ),
        "part_i_title": "第一部分 - 網絡延遲測試",
        "mode_1min": "記錄 1 分鐘",
        "mode_2min": "記錄 2 分鐘",
        "mode_manual": "手動",
        "start_button": "開始",
        "stop_button": "停止",
        "stopping_button": "正在停止…",
        "reset_button": "重設",
        "help": "說明",
        "help_title": "指標（延遲，毫秒 ms）說明",
        "help_latest_title": "最新延遲",
        "help_latest_body": (
            "最新值是最近一次 TCP 握手往返時間，以毫秒計。它只是單次快照，"
            "容易受短暫網絡波動影響。常見健康參考範圍：有線網絡 2–15 ms、"
            "家居寬頻 10–40 ms、5G 15–60 ms；繁忙或擠塞的 Wi-Fi 可達 "
            "50–200 ms 或更高。這些只是參考值，並非保證。"
        ),
        "help_average_title": "平均",
        "help_average_body": (
            "這是由開始監察或重設起，所有成功探測結果的算術平均值。它是"
            "繪於圖表並列入報告，但不會顯示在指標方格內。它是反映一般連線"
            "質素最穩定的指標。樣本數增加有助看清整體趨勢，但仍容易受特別"
            "高或低的離群值影響，因此可配合最高值及最低值判斷整體波動。"
        ),
        "help_min_title": "最低",
        "help_min_body": (
            "這是觀察到的最佳成功探測結果。如果最低值遠低於平均值，代表"
            "連線波動較大；如果最低值本身已偏高，即使在最佳情況下，網絡路徑"
            "仍然較慢。它只代表曾出現過的最佳時刻，並不代表日常速度。"
        ),
        "help_max_title": "最高",
        "help_max_body": (
            "這是最慢的一次成功探測，也是早上 7:00 情況下最值得留意的數值。"
            "一般而言，最高值／平均值約為 1–2 倍代表穩定，2–5 倍表示偶有"
            "尖峰，超過 5 倍則代表明顯不穩定。"
        ),
        "help_loss_title": "遺失率",
        "help_loss_body": (
            "這是 3 秒逾時內失敗的探測所佔百分比。目標是 0.0%。流動網絡出現 "
            "0.5–1% 遺失率有時屬正常；如果持續高於 5%，便是可靠性方面的警號。"
            "應配合探測次數判斷，不要只看單次波動。"
        ),
        "help_probes_title": "探測次數",
        "help_probes_body": (
            "計數器顯示探測總數／成功次數，讓你判斷統計數據有多少樣本支持。"
            "建議讓監察程式運行 5–10 分鐘（每 2 秒探測一次約有 150–300 次"
            "探測），再參考平均、最低、最高及遺失率。"
        ),
        "help_together_title": "綜合解讀指標",
        "help_together_body": (
            "速度：最新延遲／平均／最低\n"
            "穩定性：最高值，以及最低值與平均值之間的差距\n"
            "可靠性：遺失率及探測次數\n"
            "在早上 7:00 的情況下，可靠性與穩定性比單純速度更重要，"
            "應優先留意這兩方面。"
        ),
        "help_time_title": "原子鐘（香港天文台）",
        "help_time_body": (
            "此時間顯示以「原子鐘（香港天文台）」為標題。時間數值以粗體青綠色"
            "字體置於深色背景，只作視覺強調，不代表 NTP 同步健康狀態、準確度"
            "或失敗警示。"
            "請查看狀態列了解最近一次 NTP 同步及其狀態；停止監察後，時間會"
            "保留最後顯示值。"
        ),
        "help_request_path_title": "請求路徑",
        "help_request_path_body": (
            "按下開始至路由器顯示首次探測回覆的時間，就是「按下開始 -> 路由器」；"
            "DNS 解析會顯示主機名稱解析時間、IP 位址及位址系列。「路由器 -> 網站"
            "（廣域網）」按 RTT_wan = RTT_site - RTT_router 計算；結果小於或等於"
            "零時會以 0 顯示，並標示為探測雜訊。單程延遲可用 RTT/2 估算，但這"
            "並非實測，而且假設來回路徑對稱。「按下開始 -> 伺服器（單程）」估算"
            "由按下開始至第一個請求封包到達伺服器的時間，公式為 DNS 解析時間 + "
            "網站 TCP RTT/2。此估算假設來回路徑對稱，不包括 TCP 握手完成、TLS、"
            "伺服器處理或下載內容的時間。冷快取時 DNS 解析可能較慢；命中快取時"
            "則可能接近 0。DNS 失敗時會改用主機名稱探測，DNS 時間會隱藏在"
            "RTT 之中，因此「按下開始 -> 伺服器」會顯示「無法取得」，不會顯示"
            "部分數值。ICMP 與 TCP 探測可能經過路由器內"
            "不同處理路徑，因此路由器數值及廣域網差值只供參考，並非精確值。"
            "路由器可能過濾 TCP 探測連接埠；若 TCP 探測不可用，程式會改用 10 秒"
            "ICMP RTT 後備值。DNS 每次記錄開始時解析一次並快取，並於 300 秒後或"
            "連續三次 TCP 失敗後重新解析。可捲動逐次探測清單顯示 V = 該次探測有效的 "
            "DNS 時間 + 網站 TCP RTT/2。逐次探測清單會記錄每個結果套用時有效的 DNS 時間；"
            "失敗探測沒有延遲數值，因此會列出並計入次數，但不納入平均值。此單程平均是假設來回路徑對稱的"
            "估算，並非指標面板中以 RTT 計算的平均值。右側讀數會以 UTC 時間減去此平均值，"
            "估算第一個請求封包到達伺服器的時間。"
        ),
        "rtt_benchmarks_title": "一般往返時間基準",
        "rtt_range_best": "最佳（< 20 毫秒）",
        "rtt_range_good": "良好（20–50 毫秒）",
        "rtt_range_poor": "欠佳（50–150 毫秒）",
        "rtt_range_bad": "差（> 150–200 毫秒）",
        "rtt_rating_best": "最佳",
        "rtt_rating_good": "良好",
        "rtt_rating_poor": "欠佳",
        "rtt_rating_bad": "差",
        "rtt_detail_best": (
            "幾乎感受不到延遲，適合競技網絡遊戲、即時視像通話及語音聊天。"
            "在本地網絡或以有線方式連接附近伺服器（例如香港本地伺服器）時，"
            "低於 10 ms 至低於 20 ms 屬常見範圍。"
        ),
        "rtt_detail_good": (
            "適合大部分即時應用、休閒遊戲、視像會議及快速瀏覽網頁，"
            "整體操作流暢。"
        ),
        "rtt_detail_poor": (
            "基本瀏覽仍可接受，但快節奏遊戲或互動通話可能出現延遲、"
            "音訊／視訊滯後，或橡皮筋效應（角色位置突然回彈）。"
        ),
        "rtt_detail_bad": (
            "延遲嚴重，載入含多個請求的網頁會變慢，連線亦較可能中斷或逾時。"
        ),
        "rtt_benchmarks_footer": (
            "以上僅供一般參考，並非適用於所有活動的評分。穩定的 60 ms "
            "連線可能比平均 20 ms、但尖峰達 120 ms 的連線感覺更好。"
            "競技遊戲常以低於 20–50 ms 為目標；語音／視像通話方面，"
            "ITU 認為約 200 ms 以內仍可接受。"
        ),
        "rtt_benchmarks_hk_note": (
            "從香港連線至本地及附近地區伺服器通常約為 1–50 ms；"
            "無論本地網絡狀況如何，跨洲伺服器的延遲都會較高。"
        ),
        "help_caveat_title": "重要限制",
        "help_caveat_body": (
            "以上數值均不能預測你的排隊位置。它們只量度到所監測網站的網絡"
            "路徑，並不反映訂場網站的排隊處理或預約結果。TCP 握手延遲不等於"
            "訂場網站的排隊處理速度；NTP 時間精度受網絡狀況限制，只能達毫秒級，"
            "並非原子鐘。"
            "本工具不會提高預約成功率；即使連線表現完美，仍可能排到第 8,000 位。"
        ),
        "help_close": "關閉",
        "lang_btn_to_zh": "繁體中文 (Trad. Chi)",
        "lang_btn_to_en": "English (英文)",
        "metrics_title": "指標（延遲，毫秒 ms）",
        "metric_latest": "最新延遲",
        "metric_minimum": "最低",
        "metric_maximum": "最高",
        "metric_loss_rate": "遺失率",
        "metric_probes": "探測總數／成功數",
        "chart_no_data": "尚無數據",
        "chart_avg": "平均",
        "chart_latest": "最新",
        "verdict_good": "網絡狀況良好",
        "verdict_fair": "網絡可用，但有注意事項",
        "verdict_poor": "網絡存在明顯問題",
        "verdict_insufficient": "數據不足，未能評估",
        "verdict_pending": "正在等待評估…",
        "verdict_weakness_count": "· {n} 項待改善",
        "strength_latency_good": "WAN 平均延遲低（{avg} ms）。",
        "weakness_latency_fair": "WAN 平均延遲偏高（{avg} ms）。",
        "weakness_latency_poor": "WAN 平均延遲高（{avg} ms）。",
        "strength_stability_good": (
            "WAN 延遲穩定（最高值／平均值 {ratio} 倍）。"
        ),
        "weakness_stability_fair": (
            "WAN 延遲偶有尖峰（最高值／平均值 {ratio} 倍）。"
        ),
        "weakness_stability_poor": (
            "WAN 延遲波動很大（最高值／平均值 {ratio} 倍）。"
        ),
        "strength_loss_good": "探測丟失率低（{loss_pct}%）。",
        "weakness_loss_fair": "探測丟失率值得留意（{loss_pct}%）。",
        "weakness_loss_poor": "探測丟失率高（{loss_pct}%）。",
        "strength_gateway_good": "閘道 RTT 低（{gateway_avg} ms）。",
        "weakness_gateway_fair": "閘道 RTT 偏高（{gateway_avg} ms）。",
        "weakness_gateway_poor": "閘道 RTT 高（{gateway_avg} ms）。",
        "strength_ntp_good": "未發現 NTP 同步失敗（{ntp_failures} 次）。",
        "weakness_ntp_fair": "曾出現 NTP 同步失敗（{ntp_failures} 次）。",
        "weakness_ntp_poor": "NTP 同步失敗頻繁（{ntp_failures} 次）。",
        "suggest_stability": (
            "減少背景網絡流量，並在不同時段比較；延遲尖峰可能與網絡擠塞有關。"
        ),
        "suggest_loss": (
            "檢查 Wi-Fi 訊號、網線和本地網絡使用情況，亦可用另一部裝置比較。"
        ),
        "suggest_latency": (
            "可嘗試使用有線網絡或靠近無線接入點；延遲亦受外部網絡路徑影響。"
        ),
        "suggest_gateway": (
            "可嘗試使用有線網絡或改善 Wi-Fi 位置。閘道探測使用 ICMP；"
            "部分路由器會降低 ICMP 優先級，因此 RTT 偏高未必代表實際轉發延遲。"
        ),
        "suggest_ntp": (
            "檢查 UDP 123 連線、防火牆規則及 NTP 伺服器是否可用。"
        ),
        "suggest_longer_run": "請收集至少 30 次探測，再參考此評估。",
        "suggest_none": "根據這些規則，暫無特定改善建議。",
        "weak_traceroute_first_hop": (
            "Traceroute 首個節點（{first_hop}）與偵測到的閘道（{gateway}）不同；"
            "VPN 或路由變更可能造成此情況。"
        ),
        "section_assessment": "網絡評估",
        "section_request_path": "請求路徑",
        "section_strengths": "優點",
        "section_weaknesses": "弱點",
        "section_suggestions": "改善建議",
        "assessment_none": "未發現。",
        "assessment_caveat": (
            "此規則式評估只反映本次記錄時段，並非對訂票結果的預測。"
        ),
        "report_title": "報告",
        "report_copy": "複製",
        "report_close": "關閉",
        "report_version": "版本",
        "report_generated": "產生時間",
        "report_mode": "模式",
        "report_host": "主機",
        "report_interval": "探測間隔",
        "report_duration_requested": "要求時長",
        "report_duration_actual": "實際時長",
        "report_summary": "摘要",
        "report_latest": "最新",
        "report_average": "平均",
        "report_minimum": "最低",
        "report_maximum": "最高",
        "report_loss_rate": "遺失率",
        "report_probes": "探測次數（總數／成功）",
        "report_ntp_successes": "NTP 同步成功次數",
        "report_ntp_failures": "NTP 同步失敗次數",
        "report_last_hko_time": "最後香港天文台時間",
        "report_hko_source_status": "香港天文台時間來源狀態",
        "report_samples": "樣本",
        "report_time": "時間（香港天文台／本機）",
        "report_no_samples": "沒有記錄到樣本。",
        "report_not_available": "不適用",
        "report_ms_unit": "毫秒",
        "report_seconds_unit": "秒",
        "report_duration_value": "{value}{unit}",
        "report_probes_value": "{total} / {success}",
        "report_unlimited": "不限時",
        "report_source_ok": "正常",
        "report_local_network": "本機網絡",
        "report_local_network_unavailable": "本機網絡診斷不可用。",
        "report_router": "路由器",
        "report_gateway_rtt": "閘道（路由器）往返時間",
        "report_gateway_probes": "探測次數 {count}",
        "ref_gateway_heading": "閘道（路由器）往返時間參考",
        "ref_gateway_footer": (
            "以上為一般參考範圍；不同路由器的合理表現可能有所不同。"
            "有線連線應較接近較低延遲範圍。"
        ),
        "ref_gateway_excellent": "極佳",
        "ref_gateway_good": "良好",
        "ref_gateway_fair": "尚可",
        "ref_gateway_poor": "欠佳",
        "ref_gateway_your_value": "← 你的 {value}{unit}",
        "ref_gateway_grade_note": (
            "本應用採用比部分公開基準更嚴格的有線基準：良好為 ≤ 2 毫秒、"
            "尚可為 > 2–10 毫秒、欠佳為 > 10 毫秒。因此，Wi-Fi 延遲"
            "即使落在公開參考範圍內，仍可能獲得較低評級。"
        ),
        "report_traceroute_not_run": "路由追蹤未執行。",
        "report_traceroute_failed": "路由追蹤{status}：{target}",
        "report_traceroute_timeout_status": "逾時",
        "report_traceroute_error_status": "失敗",
        "report_traceroute_header": "路由追蹤至 {target}",
        "report_via_ssdp": "（透過 SSDP）",
        "report_via_http": "（透過 HTTP）",
        "hko_time_prefix": "原子鐘（香港天文台）：",
        "scheduled_click_title": "第二部分 - 排程點擊",
        "scheduled_click_preset_time": "預設時間：",
        "scheduled_click_time_hint": "HH:MM:SS.mmm",
        "scheduled_click_time_incomplete": "時間未輸入完整，請填妥所有欄位。",
        "scheduled_click_time_invalid": (
            "格式錯誤：請用 HH:MM:SS.mmm（時 00–23、分秒 00–59、毫秒 000–999）。"
        ),
        "scheduled_click_time_valid": "時間格式正確。",
        "scheduled_click_select_area": "選擇範圍",
        "scheduled_click_arm": "排程開始",
        "scheduled_click_cancel": "取消",
        "scheduled_click_test": "測試點擊",
        "scheduled_click_idle": "閒置",
        "scheduled_click_armed": "已設定",
        "scheduled_click_triggered": "已觸發",
        "scheduled_click_tested": "測試點擊已送出",
        "scheduled_click_invalid_time": "時間無效",
        "scheduled_click_no_area": "未選擇範圍",
        "scheduled_click_hko_not_synced": "香港天文台時間尚未同步",
        "scheduled_click_syncing": "正在同步香港天文台時間…",
        "scheduled_click_error": "點擊失敗：{error}",
        "time_sync_failed_prefix": "時間同步失敗：",
        "status_ready": "就緒",
        "status_monitoring": "正在監察 {host}:{port}",
        "status_waiting_for_worker": "正在等待上一個工作執行緒停止。",
        "invalid_host": "請輸入有效的網域名稱或 localhost。",
        "invalid_interval": "間隔必須是 2 至 10 秒的整數。",
        "reset_host_locked": "已保留主機 — 請先停止監察以更改。",
        "status_stopping": "正在停止監察…",
        "status_stopped": "已停止",
        "status_worker_stopped": "監察已停止。",
        "status_probe_failed": "探測失敗（逾時或無法連線）。",
        "status_worker_error": "工作執行緒錯誤：{error}",
        "status_time_sync_failed": "時間同步失敗：{error}",
        "last_update": "最後更新：{timestamp} {suffix}",
        "hko_suffix": "（香港天文台）",
        "local_suffix": "（本機時間）",
        "ntp_sync_pending": "正在等候時間同步…",
        "last_ntp_sync": "上次 NTP 同步",
        "ntp_unavailable": "時間同步不可用 — 請檢查網絡 (UDP 123)",
        "ntp_retrying": "重試中",
        "ntp_stale": "已過時",
        "stale_marker": "（已過期）",
        "hko_sync_pending": "正在等候香港天文台時間同步…",
        "time_placeholder": "--",
        "latency_placeholder": "-- ms",
        "loss_placeholder": "--%",
        "loss_format": "{value:.1f}%",
        "probes_format": "{total} / {success}",
        "latency_format": "{value:.2f} ms",
    },
}

_current = "en"


def set_language(code: str) -> None:
    """Set the active language, falling back to English for unknown codes."""
    global _current
    _current = code if isinstance(code, str) and code in TRANSLATIONS else "en"


def get_language() -> str:
    """Return the active supported language."""
    return (
        _current
        if isinstance(_current, str) and _current in TRANSLATIONS
        else "en"
    )


def t(key: str) -> str:
    """Return a translated string, or the key itself when it is unknown."""
    if not isinstance(key, str):
        return str(key)
    return TRANSLATIONS[get_language()].get(key, key)
