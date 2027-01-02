#!/usr/bin/env python3
"""
tools/net_utils.py
Shared networking, IP normalization, ARP discovery, and CLI validation helpers
for STΔN studio developer tools.
"""

import math
import subprocess
import sys
import urllib.parse

ESP32_MAC_PREFIX = "b0:cb:d8"
ESP32_MAC_EXACT = "b0:cb:d8:0a:a9:54"
BAMBU_MAC_PREFIX = "80:45:6b"
BAMBU_MAC_EXACT = "80:45:6b:33:57:14"

WMO_FOG_CODES = {45, 48}
WMO_RAIN_CODES = {51, 53, 55, 61, 63, 65, 80, 81, 82}
WMO_SNOW_CODES = {71, 73, 75, 77, 85, 86}


def normalize_target_ip(raw_ip):
    """Strip whitespace, http(s) scheme, and any path/query/fragment suffixes from host/IP."""
    if not isinstance(raw_ip, str):
        return ""
    cleaned = raw_ip.strip()
    for prefix in ("http://", "https://"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix):]
            break
    # Drop any accidental path, query, or fragment suffix such as /api/status, ?x=1, or trailing '/'
    for sep in ("/", "?", "#"):
        cleaned = cleaned.split(sep, 1)[0]
    return cleaned.strip()


def is_valid_port(port):
    """Return True when port is an integer TCP/UDP port in 1..65535."""
    return isinstance(port, int) and not isinstance(port, bool) and (1 <= port <= 65535)


def is_positive_timeout(timeout):
    """Return True when timeout is a finite positive number."""
    return isinstance(timeout, (int, float)) and not isinstance(timeout, bool) and math.isfinite(timeout) and timeout > 0


def is_valid_http_url(url):
    """Return True when url is a well-formed http(s) URL with a non-empty host and valid port."""
    if not isinstance(url, str):
        return False
    cleaned = url.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return False
    try:
        parsed = urllib.parse.urlsplit(cleaned)
        port = parsed.port
    except ValueError:
        return False
    if port is not None and not is_valid_port(port):
        return False
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.hostname)


def parse_arp_devices(arp_output):
    """Parse `arp -a` output and return (esp_ip, printer_ip) if matching MACs exist."""
    esp_ip = None
    printer_ip = None
    for line in (arp_output or "").splitlines():
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        ip = parts[0]
        mac = parts[1].lower().replace("-", ":")
        if mac.startswith(ESP32_MAC_PREFIX) or mac == ESP32_MAC_EXACT:
            esp_ip = ip
        elif mac.startswith(BAMBU_MAC_PREFIX) or mac == BAMBU_MAC_EXACT:
            printer_ip = ip
    return esp_ip, printer_ip


def read_arp_table(timeout=2):
    """Silently invoke `arp -a` and return decoded stdout, or '' on failure."""
    safe_timeout = timeout if is_positive_timeout(timeout) else 2
    try:
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        raw = subprocess.check_output(["arp", "-a"], timeout=safe_timeout, creationflags=creationflags)
        return raw.decode("latin1", errors="ignore")
    except Exception:
        return ""


def discover_devices_from_arp(timeout=2):
    """Read local ARP cache and return (esp_ip, printer_ip)."""
    return parse_arp_devices(read_arp_table(timeout=timeout))


def build_esp_probe_candidates(base_candidates, arp_output=None, timeout=2):
    """Merge default candidate IPs with ARP-discovered ESP32 and 192.168.* dynamic hosts."""
    candidates = []
    for raw_ip in base_candidates or ():
        norm_ip = normalize_target_ip(raw_ip)
        if norm_ip and norm_ip not in candidates:
            candidates.append(norm_ip)

    arp_text = read_arp_table(timeout=timeout) if arp_output is None else arp_output
    arp_esp, _ = parse_arp_devices(arp_text)
    if arp_esp and arp_esp not in candidates:
        candidates.append(arp_esp)

    for line in (arp_text or "").splitlines():
        lowered = line.lower()
        if "b0-cb-d8" in lowered or "b0:cb:d8" in lowered or "dynamic" in lowered:
            parts = line.split()
            if parts and parts[0].startswith("192.168.") and parts[0] not in candidates:
                candidates.append(parts[0])
    return candidates


def map_wmo_weather_code(wcode):
    """Map an Open-Meteo WMO weather code integer to a concise display label."""
    if not isinstance(wcode, int) or isinstance(wcode, bool):
        return "CLEAR"
    if wcode in (1, 2, 3):
        return "CLOUDY"
    if wcode in WMO_FOG_CODES:
        return "FOG"
    if wcode in WMO_RAIN_CODES:
        return "RAIN"
    if wcode in WMO_SNOW_CODES:
        return "SNOW"
    if wcode >= 95:
        return "STORM"
    return "CLEAR"
