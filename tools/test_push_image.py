#!/usr/bin/env python3
"""
tools/test_push_image.py
Test utility to push 160x128 16-bit RGB565 raw image buffers to the ESP32 /api/display/image endpoint.
Supports solid test colors, RGB565 gradient test patterns, and --dry-run validation.
"""

import os
import sys
import argparse
import urllib.request
import urllib.error

try:
    from net_utils import (
        is_positive_timeout,
        is_valid_port,
        normalize_target_ip as _normalize_target_ip,
    )
except ImportError:
    from tools.net_utils import (
        is_positive_timeout,
        is_valid_port,
        normalize_target_ip as _normalize_target_ip,
    )

DEFAULT_IP = os.environ.get("ESP32_IP", "192.168.137.35")
DEFAULT_PORT = 80
DEFAULT_BOUNDARY = "----STANBoundary7MA4YWxkTrZu0gW"
WIDTH = 160
HEIGHT = 128

COLOR_MAP = {
    "red": (0xF8, 0x00),
    "green": (0x07, 0xE0),
    "blue": (0x00, 0x1F),
    "white": (0xFF, 0xFF),
    "black": (0x00, 0x00),
    "cyan": (0x07, 0xFF),
    "yellow": (0xFF, 0xE0),
    "magenta": (0xF8, 0x1F),
}
SUPPORTED_COLORS = list(COLOR_MAP.keys()) + ["gradient"]


def create_rgb565_buffer(color="red", width=WIDTH, height=HEIGHT):
    """Generates raw 16-bit RGB565 (big-endian) pixel buffer for the ST7735 display."""
    if (
        not isinstance(width, int) or isinstance(width, bool)
        or not isinstance(height, int) or isinstance(height, bool)
        or width <= 0 or height <= 0
    ):
        raise ValueError(f"Display dimensions must be positive integers, got {width}x{height}")
    if not isinstance(color, str):
        raise ValueError(f"Unsupported color pattern: {color!r}")

    color_key = color.lower().strip()
    if color_key == "gradient":
        pixels = bytearray(width * height * 2)
        for y in range(height):
            for x in range(width):
                r = (x * 31) // width
                g = (y * 63) // height
                b = ((width - x) * 31) // width
                val = (r << 11) | (g << 5) | b
                idx = (y * width + x) * 2
                pixels[idx] = (val >> 8) & 0xFF
                pixels[idx + 1] = val & 0xFF
        return pixels

    if color_key not in COLOR_MAP:
        raise ValueError(f"Unsupported color pattern: {color!r}")

    hi, lo = COLOR_MAP[color_key]
    return bytearray(bytes((hi, lo)) * (width * height))


def build_multipart_payload(pixel_bytes, boundary=DEFAULT_BOUNDARY):
    """Builds multipart/form-data payload with screen.bin attachment using an ASCII boundary."""
    if not boundary or any(ch in boundary for ch in ("\r", "\n")):
        raise ValueError("Multipart boundary must be non-empty and single-line")
    try:
        boundary_bytes = boundary.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("Multipart boundary must be 7-bit ASCII for HTTP headers") from exc

    body = bytearray()
    body.extend(b"--" + boundary_bytes + b"\r\n")
    body.extend(b'Content-Disposition: form-data; name="file"; filename="screen.bin"\r\n')
    body.extend(b"Content-Type: application/octet-stream\r\n\r\n")
    body.extend(pixel_bytes)
    body.extend(b"\r\n--" + boundary_bytes + b"--\r\n")
    return bytes(body), boundary


def push_image(ip=DEFAULT_IP, port=DEFAULT_PORT, color="gradient", timeout=5.0, dry_run=False):
    normalized_ip = _normalize_target_ip(ip)
    if not normalized_ip:
        raise ValueError("Target IP address must be non-empty")
    if not is_valid_port(port):
        raise ValueError(f"Port must be between 1 and 65535, got {port}")
    if not is_positive_timeout(timeout):
        raise ValueError(f"Timeout must be a positive finite number, got {timeout}")

    pixels = create_rgb565_buffer(color=color)
    body, boundary = build_multipart_payload(pixels)

    target_url = f"http://{normalized_ip}:{port}/api/display/image"
    print(f"[TEST IMAGE] Target URL: {target_url}")
    print(f"[TEST IMAGE] Color/Pattern: {color} ({WIDTH}x{HEIGHT}, {len(pixels)} raw bytes, {len(body)} multipart bytes)")

    if dry_run:
        print("[TEST IMAGE] --dry-run active. Payload constructed and verified successfully without sending.")
        return True

    req = urllib.request.Request(
        target_url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = resp.read().decode("utf-8", errors="replace")
            print(f"[TEST IMAGE] Upload SUCCESS! Status: {resp.status}, Response: {content}")
            return True
    except urllib.error.URLError as e:
        print(f"[TEST IMAGE] Upload FAILED (URLError): {e}")
        return False
    except Exception as e:
        print(f"[TEST IMAGE] Upload ERROR: {e}")
        return False


def build_parser():
    parser = argparse.ArgumentParser(description="Push test RGB565 image to STΔN ESP32 TFT screen")
    parser.add_argument("--ip", default=DEFAULT_IP, help=f"Target ESP32 IP address (default: {DEFAULT_IP})")
    parser.add_argument("--port", "-p", type=int, default=DEFAULT_PORT, help="Target HTTP port (default: 80)")
    parser.add_argument(
        "--color", "-c",
        choices=SUPPORTED_COLORS,
        default="gradient",
        help="Test pattern color"
    )
    parser.add_argument("--timeout", "-t", type=float, default=5.0, help="Connection timeout in seconds")
    parser.add_argument("--dry-run", action="store_true", help="Construct and validate payload without transmitting")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        ok = push_image(ip=args.ip, port=args.port, color=args.color, timeout=args.timeout, dry_run=args.dry_run)
    except ValueError as exc:
        print(f"[TEST IMAGE] Invalid argument: {exc}", file=sys.stderr)
        return 2
    return 0 if (ok or args.dry_run) else 1


if __name__ == "__main__":
    sys.exit(main())
