import socket
import subprocess
import threading

import lan_diag


def _process_result(stdout="", returncode=0):
    return subprocess.CompletedProcess(
        args=[],
        returncode=returncode,
        stdout=stdout,
        stderr="",
    )


def test_parse_gateway_macos():
    output = (
        "   route to: default\n"
        "destination: default\n"
        "gateway: 192.168.1.1\n"
        "interface: en0\n"
    )
    assert lan_diag.parse_gateway_macos(output) == "192.168.1.1"
    assert (
        lan_diag.parse_gateway_macos(
            "destination: default\ngateway: fe80::1%en0\n"
        )
        is None
    )


def test_parse_gateway_windows_requires_default_ipv4_route():
    output = (
        "IPv4 Route Table\n"
        "Network Destination        Netmask          Gateway\n"
        "          0.0.0.0          0.0.0.0      192.168.1.1"
        "     192.168.1.100     25\n"
        "        10.0.0.0        255.0.0.0      10.0.0.1"
        "     192.168.1.100     35\n"
    )
    assert lan_diag.parse_gateway_windows(output) == "192.168.1.1"
    assert lan_diag.parse_gateway_windows(
        "Network Destination Netmask Gateway\n10.0.0.0 255.0.0.0 10.0.0.1\n"
    ) is None


def test_get_default_gateway_uses_platform_route_command(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return _process_result("gateway: 192.168.1.1\n")

    monkeypatch.setattr(lan_diag.sys, "platform", "darwin")
    monkeypatch.setattr(lan_diag.subprocess, "run", fake_run)

    assert lan_diag.get_default_gateway(timeout=3.0) == "192.168.1.1"
    assert calls == [
        (
            ["route", "-n", "get", "default"],
            {"capture_output": True, "text": True, "timeout": 3.0},
        )
    ]


def test_get_default_gateway_windows_and_failures(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return _process_result(
            "0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.100 25\n"
        )

    monkeypatch.setattr(lan_diag.sys, "platform", "win32")
    monkeypatch.setattr(lan_diag.subprocess, "run", fake_run)
    assert lan_diag.get_default_gateway() == "192.168.1.1"
    assert calls == [
        (
            ["route", "print", "-4"],
            {
                "capture_output": True,
                "text": True,
                "timeout": 5.0,
                "creationflags": getattr(
                    lan_diag.subprocess, "CREATE_NO_WINDOW", 0x08000000
                ),
            },
        )
    ]

    monkeypatch.setattr(
        lan_diag.subprocess,
        "run",
        lambda *args, **kwargs: _process_result(returncode=1),
    )
    assert lan_diag.get_default_gateway() is None
    monkeypatch.setattr(
        lan_diag.subprocess,
        "run",
        lambda *args, **kwargs: (_ for _ in ()).throw(FileNotFoundError()),
    )
    assert lan_diag.get_default_gateway() is None


def test_parse_ping_rtts_across_platform_formats():
    macos = (
        "64 bytes from 192.168.1.1: icmp_seq=0 ttl=64 time=0.845 ms\n"
        "64 bytes from 192.168.1.1: icmp_seq=1 ttl=64 time=1.234 ms\n"
    )
    windows = (
        "Reply from 192.168.1.1: bytes=32 time=1ms TTL=64\n"
        "Reply from 192.168.1.1: bytes=32 time<1ms TTL=64\n"
    )
    windows_zh = (
        "來自 192.168.1.1 的回覆: 時間<1ms\n"
        "來自 192.168.1.1 的回覆: 時間=2ms\n"
    )
    assert lan_diag.parse_ping_rtts(macos) == [0.845, 1.234]
    assert lan_diag.parse_ping_rtts(windows) == [1.0, 1.0]
    assert lan_diag.parse_ping_rtts(windows_zh) == [1.0, 2.0]


def test_parse_ping_loss_and_summarize_rtts():
    assert lan_diag.parse_ping_loss("(0% loss)") == 0.0
    assert lan_diag.parse_ping_loss("(0% 遺失)") == 0.0
    assert lan_diag.parse_ping_loss("no packet summary") is None

    assert lan_diag.summarize_rtts([], None) == {
        "min": None,
        "avg": None,
        "max": None,
        "loss_pct": 100.0,
        "count": 0,
    }
    assert lan_diag.summarize_rtts([1.0, 2.0, 3.0], 12.34) == {
        "min": 1.0,
        "avg": 2.0,
        "max": 3.0,
        "loss_pct": 12.3,
        "count": 3,
    }


def test_ping_host_uses_exact_macos_command(monkeypatch):
    calls = []
    output = (
        "64 bytes from 192.168.1.1: time=0.8 ms\n"
        "64 bytes from 192.168.1.1: time=1.2 ms\n"
        "2 packets transmitted, 2 received (0% loss)\n"
    )

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return _process_result(output)

    monkeypatch.setattr(lan_diag.sys, "platform", "darwin")
    monkeypatch.setattr(lan_diag.subprocess, "run", fake_run)

    assert lan_diag.ping_host("192.168.1.1") == {
        "min": 0.8,
        "avg": 1.0,
        "max": 1.2,
        "loss_pct": 0.0,
        "count": 2,
    }
    assert calls == [
        (
            ["ping", "-c", "4", "-W", "2000", "192.168.1.1"],
            {"capture_output": True, "text": True, "timeout": 10.0},
        )
    ]


def test_ping_host_uses_windows_command_and_fails_closed(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return _process_result("Reply: time<1ms\n(0% loss)\n")

    monkeypatch.setattr(lan_diag.sys, "platform", "win32")
    monkeypatch.setattr(lan_diag.subprocess, "run", fake_run)
    assert lan_diag.ping_host("192.168.1.1", count=2) == {
        "min": 1.0,
        "avg": 1.0,
        "max": 1.0,
        "loss_pct": 0.0,
        "count": 1,
    }
    assert calls == [
        (
            ["ping", "-n", "2", "-w", "2000", "192.168.1.1"],
            {
                "capture_output": True,
                "text": True,
                "timeout": 10.0,
                "creationflags": getattr(
                    lan_diag.subprocess, "CREATE_NO_WINDOW", 0x08000000
                ),
            },
        )
    ]

    monkeypatch.setattr(
        lan_diag.subprocess,
        "run",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            subprocess.TimeoutExpired("ping", 1)
        ),
    )
    assert lan_diag.ping_host("192.168.1.1") == lan_diag.summarize_rtts(
        [], 100.0
    )


def test_ping_once_uses_single_bounded_platform_probe(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return _process_result(
            "Reply from 192.168.1.1: bytes=32 time=2ms TTL=64\n"
        )

    monkeypatch.setattr(lan_diag.sys, "platform", "win32")
    monkeypatch.setattr(lan_diag.subprocess, "run", fake_run)

    assert lan_diag.ping_once("192.168.1.1", timeout=1.5) == 2.0
    assert calls == [
        (
            ["ping", "-n", "1", "-w", "2000", "192.168.1.1"],
            {
                "capture_output": True,
                "text": True,
                "timeout": 1.5,
                "creationflags": getattr(
                    lan_diag.subprocess, "CREATE_NO_WINDOW", 0x08000000
                ),
            },
        )
    ]


def test_ping_once_kills_subprocess_when_stopped(monkeypatch):
    stop_event = threading.Event()
    processes = []

    class FakeProcess:
        returncode = None

        def __init__(self):
            self.killed = False
            self.calls = 0

        def communicate(self, timeout):
            self.calls += 1
            if self.calls == 1:
                stop_event.set()
                raise subprocess.TimeoutExpired("ping", timeout)
            return "", ""

        def kill(self):
            self.killed = True
            self.returncode = -9

    def fake_popen(*_args, **_kwargs):
        process = FakeProcess()
        processes.append(process)
        return process

    monkeypatch.setattr(lan_diag.sys, "platform", "win32")
    monkeypatch.setattr(lan_diag.subprocess, "Popen", fake_popen)

    assert (
        lan_diag.ping_once(
            "192.168.1.1",
            timeout=2.0,
            stop_event=stop_event,
        )
        is None
    )
    assert processes[0].killed


def test_parse_traceroute_macos_and_windows_fixtures():
    macos = (
        "traceroute to host.example (203.0.113.1), 4 hops max\n"
        " 1  192.168.1.1  1.234 ms\n"
        " 2  * * *\n"
        " 3  10.0.0.1  5.000 ms  4.500 ms  6 ms\n"
        " 4  203.0.113.1  10 ms\n"
    )
    windows = (
        "Tracing route to host.example over a maximum of 4 hops\n"
        "  1    <1 ms    2 ms    3 ms  192.168.1.1\n"
        "  2     *  *  *  Request timed out.\n"
        "  3    10 ms   12 ms  10.0.0.1\n"
        "  4    20 ms  203.0.113.1\n"
    )
    expected_macos = [
        {"hop": 1, "ip": "192.168.1.1", "rtts_ms": [1.234]},
        {"hop": 2, "ip": None, "rtts_ms": []},
        {"hop": 3, "ip": "10.0.0.1", "rtts_ms": [5.0, 4.5, 6.0]},
        {"hop": 4, "ip": "203.0.113.1", "rtts_ms": [10.0]},
    ]
    expected_windows = [
        {"hop": 1, "ip": "192.168.1.1", "rtts_ms": [1.0, 2.0, 3.0]},
        {"hop": 2, "ip": None, "rtts_ms": []},
        {"hop": 3, "ip": "10.0.0.1", "rtts_ms": [10.0, 12.0]},
        {"hop": 4, "ip": "203.0.113.1", "rtts_ms": [20.0]},
    ]
    assert lan_diag.parse_traceroute(macos) == expected_macos
    assert lan_diag.parse_traceroute(windows) == expected_windows


def test_run_traceroute_uses_exact_platform_commands(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return _process_result(" 1  192.168.1.1  1 ms\n")

    monkeypatch.setattr(lan_diag.sys, "platform", "darwin")
    monkeypatch.setattr(lan_diag.subprocess, "run", fake_run)
    assert lan_diag.run_traceroute(
        "example.com", max_hops=10, timeout=7.0
    ) == {
        "target": "example.com",
        "status": "ok",
        "hops": [{"hop": 1, "ip": "192.168.1.1", "rtts_ms": [1.0]}],
    }
    assert calls == [
        (
            [
                "traceroute",
                "-n",
                "-m",
                "10",
                "-w",
                "1",
                "-q",
                "1",
                "example.com",
            ],
            {"capture_output": True, "text": True, "timeout": 7.0},
        )
    ]

    monkeypatch.setattr(lan_diag.sys, "platform", "win32")
    calls.clear()
    assert lan_diag.run_traceroute("example.com")["status"] == "ok"
    assert calls[0][0] == [
        "tracert",
        "-d",
        "-h",
        "15",
        "-w",
        "1000",
        "example.com",
    ]
    assert calls[0][1] == {
        "capture_output": True,
        "text": True,
        "timeout": 30.0,
        "creationflags": getattr(
            lan_diag.subprocess, "CREATE_NO_WINDOW", 0x08000000
        ),
    }


def test_run_traceroute_timeout_and_launch_error(monkeypatch):
    monkeypatch.setattr(lan_diag.sys, "platform", "darwin")
    monkeypatch.setattr(
        lan_diag.subprocess,
        "run",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            subprocess.TimeoutExpired("traceroute", 1)
        ),
    )
    assert lan_diag.run_traceroute("example.com") == {
        "target": "example.com",
        "status": "timeout",
        "hops": [],
    }
    monkeypatch.setattr(
        lan_diag.subprocess,
        "run",
        lambda *args, **kwargs: (_ for _ in ()).throw(FileNotFoundError()),
    )
    assert lan_diag.run_traceroute("example.com")["status"] == "error"


def test_parse_ssdp_router_info_namespaces_and_malformed_xml():
    xml_text = (
        '<root xmlns="urn:schemas-upnp-org:device-1-0"><device>'
        "<manufacturer>Net Maker</manufacturer>"
        "<modelName>Router 1000</modelName>"
        "<friendlyName>Living Room</friendlyName>"
        "</device></root>"
    )
    assert lan_diag.parse_ssdp_router_info(xml_text) == {
        "manufacturer": "Net Maker",
        "model": "Router 1000",
        "friendly_name": "Living Room",
    }
    assert lan_diag.parse_ssdp_router_info("not xml") == {
        "manufacturer": None,
        "model": None,
        "friendly_name": None,
    }


class _FakeSocket:
    def __init__(self, packets=None, error=None):
        self.packets = list(packets or [])
        self.error = error
        self.sent = []
        self.timeouts = []
        self.closed = False

    def settimeout(self, value):
        self.timeouts.append(value)

    def sendto(self, data, address):
        self.sent.append((data, address))

    def recvfrom(self, _size):
        if self.error is not None:
            raise self.error
        if self.packets:
            return self.packets.pop(0), ("192.168.1.1", 1900)
        raise socket.timeout()

    def close(self):
        self.closed = True


class _FakeResponse:
    def __init__(self, body, headers=None):
        self.body = body
        self.headers = headers or {}
        self.limit = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, limit):
        self.limit = limit
        return self.body


def test_discover_router_info_prefers_ssdp_description(monkeypatch):
    response = (
        b"HTTP/1.1 200 OK\r\n"
        b"LOCATION: http://192.168.1.1/device.xml\r\n\r\n"
    )
    fake_socket = _FakeSocket([response])
    fake_response = _FakeResponse(
        b"<root><manufacturer>Acme</manufacturer>"
        b"<modelName>Home Router</modelName>"
        b"<friendlyName>Gateway</friendlyName></root>"
    )
    url_calls = []

    monkeypatch.setattr(
        lan_diag.socket, "socket", lambda *_args: fake_socket
    )

    def fake_urlopen(url, timeout):
        url_calls.append((url, timeout))
        return fake_response

    monkeypatch.setattr(lan_diag.urllib.request, "urlopen", fake_urlopen)

    assert lan_diag.discover_router_info("192.168.1.1", timeout=1.0) == {
        "manufacturer": "Acme",
        "model": "Home Router",
        "friendly_name": "Gateway",
        "source": "ssdp",
    }
    assert fake_socket.sent[0][1] == ("239.255.255.250", 1900)
    assert b"InternetGatewayDevice:1" in fake_socket.sent[0][0]
    assert fake_socket.closed
    assert url_calls[0][0] == "http://192.168.1.1/device.xml"
    assert fake_response.limit == 65536


def test_discover_router_info_falls_back_to_gateway_http(monkeypatch):
    fake_socket = _FakeSocket(error=socket.timeout())
    fake_response = _FakeResponse(
        b"<html><title>Router Admin</title></html>",
        headers={"Server": "router-server"},
    )
    url_calls = []

    monkeypatch.setattr(
        lan_diag.socket, "socket", lambda *_args: fake_socket
    )

    def fake_urlopen(url, timeout):
        url_calls.append((url, timeout))
        return fake_response

    monkeypatch.setattr(lan_diag.urllib.request, "urlopen", fake_urlopen)

    assert lan_diag.discover_router_info(
        "192.168.1.1", timeout=1.0
    ) == {
        "manufacturer": "router-server",
        "model": "Router Admin",
        "friendly_name": "Router Admin",
        "source": "http",
    }
    assert url_calls[0][0] == "http://192.168.1.1/"
    assert fake_response.limit == 8192


def test_discover_router_info_returns_none_when_network_calls_fail(monkeypatch):
    monkeypatch.setattr(
        lan_diag.socket,
        "socket",
        lambda *_args: (_ for _ in ()).throw(OSError("offline")),
    )
    monkeypatch.setattr(
        lan_diag.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("offline")),
    )

    assert lan_diag.discover_router_info("192.168.1.1", timeout=0.1) == {
        "manufacturer": None,
        "model": None,
        "friendly_name": None,
        "source": "none",
    }
