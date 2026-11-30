"""Dependency-free LAN diagnostics and locale-independent parsers.

The parsing helpers are pure and safe to use in tests without network access.
Call the command- and network-performing functions from a worker thread; they
are synchronous and must not run on a GUI thread. Router identification is
best-effort. Gateway MAC/OUI lookup and SNMP are deliberately out of scope.
"""

from __future__ import annotations

import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET


_IPV4_TOKEN = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_PING_RTT = re.compile(r"[=<]\s*(\d+(?:\.\d+)?)\s*ms", re.IGNORECASE)
_PING_LOSS = re.compile(r"\((\d+)\s*%")
_TRACE_RTT = re.compile(r"(\d+(?:\.\d+)?)\s*ms", re.IGNORECASE)
_LOCATION = re.compile(r"(?im)^\s*location\s*:\s*(\S+)")
_HTML_TITLE = re.compile(r"(?is)<title\b[^>]*>(.*?)</title\s*>")

_MSEARCH = (
    "M-SEARCH * HTTP/1.1\r\n"
    "HOST: 239.255.255.250:1900\r\n"
    'MAN: "ssdp:discover"\r\n'
    "MX: 1\r\n"
    "ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n"
    "\r\n"
).encode("ascii")


def _run_command(command: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
    """Run a diagnostic command without opening a console on Windows."""
    options = {
        "capture_output": True,
        "text": True,
        "timeout": timeout,
    }
    if sys.platform == "win32":
        options["creationflags"] = getattr(
            subprocess, "CREATE_NO_WINDOW", 0x08000000
        )
    return subprocess.run(command, **options)


def _is_ipv4(value: str) -> bool:
    try:
        socket.inet_pton(socket.AF_INET, value)
    except (OSError, ValueError):
        return False
    return True


def parse_gateway_macos(output: str) -> str | None:
    """Extract a valid IPv4 gateway from `route -n get default` output."""
    for line in output.splitlines():
        key, separator, value = line.partition(":")
        if separator and key.strip().lower() == "gateway":
            gateway = value.strip()
            return gateway if _is_ipv4(gateway) else None
    return None


def parse_gateway_windows(output: str) -> str | None:
    """Extract the gateway from a numeric default-route row in `route print`."""
    for line in output.splitlines():
        tokens = line.split()
        if (
            len(tokens) >= 3
            and tokens[0] == "0.0.0.0"
            and tokens[1] == "0.0.0.0"
            and _is_ipv4(tokens[2])
        ):
            return tokens[2]
    return None


def get_default_gateway(timeout: float = 5.0) -> str | None:
    """Discover the default IPv4 gateway using the current platform's route command."""
    if sys.platform == "darwin":
        command = ["route", "-n", "get", "default"]
        parser = parse_gateway_macos
    elif sys.platform == "win32":
        command = ["route", "print", "-4"]
        parser = parse_gateway_windows
    else:
        return None

    try:
        result = _run_command(command, timeout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    if result.returncode != 0:
        return None
    return parser(result.stdout or "")


def parse_ping_rtts(output: str) -> list[float]:
    """Return ping RTTs in milliseconds; a `<1 ms` response is recorded as 1.0."""
    return [float(value) for value in _PING_RTT.findall(output)]


def parse_ping_loss(output: str) -> float | None:
    """Return the first integer packet-loss percentage, if present."""
    match = _PING_LOSS.search(output)
    return None if match is None else float(match.group(1))


def summarize_rtts(
    rtts: list[float],
    loss_pct: float | None,
) -> dict[str, float | int | None]:
    """Summarize RTTs and packet loss, rounding latency to 2 and loss to 1 decimals."""
    count = len(rtts)
    if count:
        minimum = round(min(rtts), 2)
        average = round(sum(rtts) / count, 2)
        maximum = round(max(rtts), 2)
        resolved_loss = 0.0 if loss_pct is None else loss_pct
    else:
        minimum = average = maximum = None
        resolved_loss = 100.0 if loss_pct is None else loss_pct
    return {
        "min": minimum,
        "avg": average,
        "max": maximum,
        "loss_pct": round(resolved_loss, 1),
        "count": count,
    }


def ping_host(
    host: str,
    count: int = 4,
    timeout: float = 10.0,
    stop_event: threading.Event | None = None,
) -> dict[str, float | int | None]:
    """Ping a host and return parsed summary values; failures become 100% loss."""
    if sys.platform == "darwin":
        command = ["ping", "-c", str(count), "-W", "2000", host]
    elif sys.platform == "win32":
        command = ["ping", "-n", str(count), "-w", "2000", host]
    else:
        return summarize_rtts([], 100.0)

    try:
        result = (
            _run_command(command, timeout)
            if stop_event is None
            else _run_command_interruptible(command, timeout, stop_event)
        )
    except Exception:
        return summarize_rtts([], 100.0)
    if result is None:
        return summarize_rtts([], 100.0)
    if result.returncode != 0:
        return summarize_rtts([], 100.0)
    output = f"{result.stdout or ''}\n{result.stderr or ''}"
    return summarize_rtts(
        parse_ping_rtts(output),
        parse_ping_loss(output),
    )


def _stop_process(process: subprocess.Popen) -> None:
    try:
        process.kill()
    except OSError:
        pass
    try:
        process.communicate(timeout=0.2)
    except (OSError, subprocess.SubprocessError):
        pass


def _run_command_interruptible(
    command: list[str],
    timeout: float,
    stop_event: threading.Event,
) -> subprocess.CompletedProcess[str] | None:
    """Run a bounded command while checking the stop event every 100 ms."""
    if stop_event.is_set():
        return None
    options = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
    }
    if sys.platform == "win32":
        options["creationflags"] = getattr(
            subprocess, "CREATE_NO_WINDOW", 0x08000000
        )
    process = subprocess.Popen(command, **options)
    started = time.monotonic()
    deadline = started + max(0.0, timeout)
    while True:
        if stop_event.is_set():
            _stop_process(process)
            return None
        remaining = deadline - time.monotonic()
        if remaining <= 0.0:
            _stop_process(process)
            return None
        try:
            stdout, _ = process.communicate(timeout=min(0.1, remaining))
        except subprocess.TimeoutExpired:
            continue
        return subprocess.CompletedProcess(
            command,
            process.returncode,
            stdout or "",
            "",
        )


def ping_once(
    host: str,
    timeout: float = 2.5,
    stop_event: threading.Event | None = None,
) -> float | None:
    """Return one bounded ICMP RTT in milliseconds, or None without a reply."""
    if sys.platform == "darwin":
        command = ["ping", "-c", "1", "-W", "2000", host]
    elif sys.platform == "win32":
        command = ["ping", "-n", "1", "-w", "2000", host]
    else:
        return None

    try:
        result = (
            _run_command(command, timeout)
            if stop_event is None
            else _run_command_interruptible(command, timeout, stop_event)
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result is None or result.returncode != 0:
        return None
    rtts = parse_ping_rtts(result.stdout or "")
    return rtts[0] if rtts else None


def parse_traceroute(output: str) -> list[dict[str, object]]:
    """Parse macOS `traceroute -n` and Windows `tracert -d` hop lines."""
    hops: list[dict[str, object]] = []
    for line in output.splitlines():
        match = re.match(r"^\s*(\d+)\s+(.*)$", line)
        if match is None:
            continue
        hop_number = int(match.group(1))
        details = match.group(2)
        addresses = _IPV4_TOKEN.findall(details)
        rtts = [float(value) for value in _TRACE_RTT.findall(details)]
        hops.append(
            {
                "hop": hop_number,
                "ip": addresses[-1] if addresses else None,
                "rtts_ms": rtts,
            }
        )
    return sorted(hops, key=lambda hop: hop["hop"])


def run_traceroute(
    target: str,
    max_hops: int = 15,
    timeout: float = 30.0,
) -> dict[str, object]:
    """Run a numeric traceroute; return an error or timeout status instead of raising."""
    if sys.platform == "darwin":
        command = [
            "traceroute",
            "-n",
            "-m",
            str(max_hops),
            "-w",
            "1",
            "-q",
            "1",
            target,
        ]
    elif sys.platform == "win32":
        command = [
            "tracert",
            "-d",
            "-h",
            str(max_hops),
            "-w",
            "1000",
            target,
        ]
    else:
        return {"target": target, "status": "error", "hops": []}

    try:
        result = _run_command(command, timeout)
    except subprocess.TimeoutExpired:
        return {"target": target, "status": "timeout", "hops": []}
    except Exception:
        return {"target": target, "status": "error", "hops": []}
    if result.returncode != 0:
        return {"target": target, "status": "error", "hops": []}
    return {
        "target": target,
        "status": "ok",
        "hops": parse_traceroute(result.stdout or ""),
    }


def parse_ssdp_router_info(xml_text: str) -> dict[str, str | None]:
    """Read router identity fields from a namespace-independent UPnP description."""
    info: dict[str, str | None] = {
        "manufacturer": None,
        "model": None,
        "friendly_name": None,
    }
    try:
        root = ET.fromstring(xml_text)
    except (ET.ParseError, TypeError, ValueError):
        return info

    field_names = {
        "manufacturer": "manufacturer",
        "modelName": "model",
        "friendlyName": "friendly_name",
    }
    for element in root.iter():
        key = field_names.get(element.tag.rsplit("}", 1)[-1])
        if key is not None and info[key] is None:
            value = (element.text or "").strip()
            info[key] = value or None
    return info


def _empty_router_info() -> dict[str, str | None]:
    return {
        "manufacturer": None,
        "model": None,
        "friendly_name": None,
        "source": "none",
    }


def _read_url(
    url: str,
    timeout: float,
    limit: int,
) -> tuple[bytes | None, str | None]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read(limit)
            server = response.headers.get("Server")
    except Exception:
        return None, None
    return body, server


def _http_router_info(
    body: bytes | None,
    server_header: str | None,
) -> dict[str, str | None]:
    if not body:
        return {"manufacturer": None, "model": None, "friendly_name": None}
    text = body.decode("utf-8", errors="replace")
    title_match = _HTML_TITLE.search(text)
    title = (
        re.sub(r"<[^>]*>", "", title_match.group(1)).strip()
        if title_match is not None
        else ""
    )
    server = server_header.strip() if server_header else ""
    return {
        "manufacturer": server or None,
        "model": title or None,
        "friendly_name": title or None,
    }


def discover_router_info(
    gateway_ip: str,
    timeout: float = 2.0,
) -> dict[str, str | None]:
    """Best-effort SSDP then gateway-HTTP router identification within a bounded budget."""
    empty = _empty_router_info()
    try:
        budget = max(0.0, float(timeout))
    except (TypeError, ValueError):
        return empty
    if budget <= 0.0:
        return empty

    started = time.monotonic()
    ssdp_deadline = started + budget
    overall_deadline = started + 2.0 * budget
    location = None
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(budget)
        sock.sendto(_MSEARCH, ("239.255.255.250", 1900))
        while True:
            remaining = ssdp_deadline - time.monotonic()
            if remaining <= 0.0:
                break
            sock.settimeout(min(budget, remaining))
            packet, _address = sock.recvfrom(65535)
            response_text = packet.decode("utf-8", errors="replace")
            match = _LOCATION.search(response_text)
            if match is not None:
                location = match.group(1).strip()
                break
    except Exception:
        pass
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass

    if location:
        remaining = overall_deadline - time.monotonic()
        http_timeout = min(budget, remaining / 2.0) if remaining > 0 else 0.0
        if http_timeout > 0.0:
            body, _server = _read_url(location, http_timeout, 65536)
            info = parse_ssdp_router_info(
                body.decode("utf-8", errors="replace") if body else ""
            )
            if any(info.values()):
                return {**info, "source": "ssdp"}

    remaining = overall_deadline - time.monotonic()
    if remaining > 0.0 and _is_ipv4(gateway_ip):
        http_timeout = min(budget, remaining / 2.0)
        body, server = _read_url(
            f"http://{gateway_ip}/",
            http_timeout,
            8192,
        )
        info = _http_router_info(body, server)
        if any(info.values()):
            return {**info, "source": "http"}
    return empty
