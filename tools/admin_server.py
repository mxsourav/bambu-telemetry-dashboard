#!/usr/bin/env python3
"""
tools/admin_server.py
Standalone Localhost Admin Web Server & Reverse Proxy for STΔN studio Desk Station.

1. Automatically discovers active ESP32 Desk Monitor IP on the local network (or accepts CLI override).
2. Serves the web dashboard from web/ at http://localhost:3000/.
3. Provides /esp/* reverse proxy with full CORS and Private Network Access headers.
4. Auto-opens the default browser directly to the dashboard (can be disabled via --no-browser).
"""

import sys
import os
import json
import time
import socket
import argparse
import urllib.error
import urllib.request
import urllib.parse
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn

try:
    from net_utils import (
        discover_devices_from_arp,
        is_valid_port,
        normalize_target_ip as _normalize_target_ip,
    )
except ImportError:
    from tools.net_utils import (
        discover_devices_from_arp,
        is_valid_port,
        normalize_target_ip as _normalize_target_ip,
    )

DEFAULT_CANDIDATE_IPS = [
    "192.168.137.140",
    "192.168.137.35",
    "192.168.0.154",
    "192.168.1.35",
    "192.168.0.35",
    "192.168.1.154"
]
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.environ.get("STAN_WEB_DIR", os.path.join(REPO_ROOT, "web"))
MAX_PROXY_BODY_BYTES = 16 * 1024 * 1024
_SKIP_PROXY_HEADERS = {
    "content-length",
    "transfer-encoding",
    "connection",
    "access-control-allow-origin",
    "access-control-allow-methods",
    "access-control-allow-headers",
    "access-control-allow-private-network",
    "cache-control",
}

g_target_ip = "192.168.137.140"
g_printer_ip = "192.168.137.171"
g_candidate_ips = list(DEFAULT_CANDIDATE_IPS)


def find_devices_from_arp():
    """Parses local ARP cache to find ESP32 and Bambu Lab printer MAC addresses."""
    return discover_devices_from_arp(timeout=2)


def sync_printer_ip_to_esp(esp_ip, printer_ip):
    """Pushes discovered printer IP to ESP32 /api/printer/ip."""
    clean_esp = _normalize_target_ip(esp_ip)
    clean_printer = _normalize_target_ip(printer_ip)
    if not clean_esp or not clean_printer:
        return False
    try:
        url = f"http://{clean_esp}/api/printer/ip"
        payload = json.dumps({"ip": clean_printer}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


def probe_esp_ip(candidates=None):
    """Probes candidate IPs and ARP table to discover an active ESP32 desk station."""
    global g_target_ip, g_printer_ip
    arp_esp, arp_printer = find_devices_from_arp()
    if arp_printer:
        g_printer_ip = arp_printer
        print(f" Discovered Bambu Printer via ARP: {g_printer_ip}")

    probe_list = []
    if arp_esp:
        probe_list.append(arp_esp)
    if candidates:
        for raw_ip in candidates:
            norm_ip = _normalize_target_ip(raw_ip)
            if norm_ip and norm_ip not in probe_list:
                probe_list.append(norm_ip)
    else:
        for ip in DEFAULT_CANDIDATE_IPS:
            if ip not in probe_list:
                probe_list.append(ip)

    for ip in probe_list:
        try:
            req = urllib.request.Request(f"http://{ip}/api/status", headers={"User-Agent": "AdminProbe/1.0"})
            with urllib.request.urlopen(req, timeout=1.2) as resp:
                if resp.status == 200:
                    g_target_ip = ip
                    if g_printer_ip:
                        sync_printer_ip_to_esp(g_target_ip, g_printer_ip)
                    return ip
        except Exception:
            pass
    return g_target_ip


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class AdminRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def log_message(self, format, *args):
        # Keep console output minimal and clean
        if len(args) > 0:
            first_arg = str(args[0])
            if "/api/control/screen_rle" in first_arg or "/api/status" in first_arg:
                return
        super().log_message(format, *args)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, PUT, DELETE")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def _write_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _proxy_to_esp(self, method="GET", body=None, timeout=3.5):
        subpath = self.path[5:].lstrip("/")
        target_url = f"http://{g_target_ip}/{subpath}"
        headers = {"User-Agent": "AdminProxy/1.0"}
        if method == "POST":
            for k, v in self.headers.items():
                if k.lower() in ["content-type", "accept", "user-agent"]:
                    headers[k] = v
        try:
            req = urllib.request.Request(target_url, data=body, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                resp_data = resp.read()
                self.send_response(resp.status)
                for k, v in resp.headers.items():
                    if k.lower() not in _SKIP_PROXY_HEADERS:
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(resp_data)))
                self.end_headers()
                self.wfile.write(resp_data)
        except urllib.error.HTTPError as e:
            resp_data = e.read()
            self.send_response(e.code)
            for k, v in e.headers.items():
                if k.lower() not in _SKIP_PROXY_HEADERS:
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(resp_data)))
            self.end_headers()
            self.wfile.write(resp_data)
        except Exception as e:
            label = "ESP32 POST failed" if method == "POST" else "ESP32 unreachable"
            self._write_json(502, {"error": f"{label} at {g_target_ip}: {e}"})

    def do_GET(self):
        clean_path = self.path.split("?")[0]

        if clean_path in ["/api/device/ip", "/api/ip"]:
            self._write_json(200, {
                "device_ip": g_target_ip,
                "printer_ip": g_printer_ip,
                "status": "online"
            })
            return

        if clean_path in ["/api/discover", "/api/rescan"]:
            probe_esp_ip(g_candidate_ips)
            self._write_json(200, {
                "device_ip": g_target_ip,
                "printer_ip": g_printer_ip,
                "status": "discovered"
            })
            return

        # Reverse proxy: /esp/... -> http://{g_target_ip}/...
        if clean_path.startswith("/esp/"):
            self._proxy_to_esp(method="GET", timeout=3.5)
            return

        return super().do_GET()

    def do_POST(self):
        clean_path = self.path.split("?")[0]
        # Reverse proxy for POST actions
        if clean_path.startswith("/esp/"):
            try:
                length = int(self.headers.get("Content-Length", 0))
            except (TypeError, ValueError):
                self._write_json(400, {"error": "Invalid Content-Length header"})
                return
            if length < 0:
                self._write_json(400, {"error": "Negative Content-Length header"})
                return
            if length > MAX_PROXY_BODY_BYTES:
                self._write_json(413, {"error": "Request payload too large"})
                return
            body = self.rfile.read(length) if length > 0 else b""
            self._proxy_to_esp(method="POST", body=body, timeout=4.5)
            return

        self.send_response(404)
        self.end_headers()


def build_parser():
    """Builds the argument parser for the admin server."""
    parser = argparse.ArgumentParser(
        description="STΔN studio Local Admin Web Server & Reverse Proxy",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("--port", "-p", type=int, default=3000, help="Initial port to bind to (will scan up to +10)")
    parser.add_argument("--host", "-H", default="0.0.0.0", help="Host interface to bind to")
    parser.add_argument("--ip", type=str, default=None, help="Explicit ESP32 device IP address (bypasses auto-probe)")
    parser.add_argument("--candidates", type=str, default=None, help="Comma-separated candidate IPs to probe")
    parser.add_argument("--no-probe", action="store_true", help="Skip LAN probing and use default/specified IP")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically launch the web browser")
    parser.add_argument("--no-pna", action="store_true", help="Skip applying Windows Private Network Access policies")
    return parser


def run_server(args=None):
    global g_target_ip, g_candidate_ips

    if args is None:
        parser = build_parser()
        args = parser.parse_args()

    if not is_valid_port(args.port):
        print(f" Error: Port must be between 1 and 65535, got {args.port}.", file=sys.stderr)
        return 2

    bind_host = (args.host or "").strip()
    if not bind_host:
        print(" Error: Host interface (--host) must be non-empty.", file=sys.stderr)
        return 2
    args.host = bind_host

    if args.ip is not None:
        normalized_ip = _normalize_target_ip(args.ip)
        if not normalized_ip:
            print(" Error: Target --ip must be non-empty.", file=sys.stderr)
            return 2
        args.ip = normalized_ip

    print("=" * 65)
    print(" STΔN studio. Local Admin Web Server & Reverse Proxy")
    print("=" * 65)

    if args.ip is not None:
        g_target_ip = args.ip
        print(f" Target Device (explicit): http://{g_target_ip}/")
    elif args.no_probe:
        print(f" Probing skipped. Using default target: http://{g_target_ip}/")
    else:
        if args.candidates is not None:
            candidates = [
                c for c in (_normalize_target_ip(item) for item in args.candidates.split(",")) if c
            ]
            if not candidates:
                print(" Error: --candidates must include at least one non-empty IP.", file=sys.stderr)
                return 2
        else:
            candidates = list(DEFAULT_CANDIDATE_IPS)
        g_candidate_ips = list(candidates)
        print(" Probing for ESP32 Desk Monitor...")
        g_target_ip = probe_esp_ip(candidates)
        print(f" Target Device: http://{g_target_ip}/")

    if not args.no_pna:
        try:
            from setup_vercel_pna import apply_browser_policies
            apply_browser_policies(target_ip=g_target_ip)
        except Exception:
            pass

    server = None
    bound_port = args.port
    max_port = min(args.port + 10, 65536)
    for p in range(args.port, max_port):
        try:
            server = ThreadedHTTPServer((args.host, p), AdminRequestHandler)
            bound_port = p
            break
        except OSError:
            continue

    if not server:
        print(f" Error: Unable to bind to any port between {args.port} and {max_port - 1}.", file=sys.stderr)
        return 1

    url = f"http://localhost:{bound_port}/?ip={g_target_ip}"
    print(f" Admin Panel live at: {url}")
    print(f" Direct Device URL:   http://{g_target_ip}/")
    if not args.no_browser:
        print(" Opening dashboard in default browser...")
        try:
            webbrowser.open(url)
        except Exception:
            pass
    print(" Press Ctrl+C to stop.")
    print("=" * 65)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n Shutting down admin server.")
        server.server_close()
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return run_server(args)


if __name__ == "__main__":
    sys.exit(main())
