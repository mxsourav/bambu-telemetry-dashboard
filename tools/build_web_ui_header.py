#!/usr/bin/env python3
"""
tools/build_web_ui_header.py
Packs and compresses web/index.html into a PROGMEM C-array (src/web_ui.h)
for flashing directly to ESP32 SPIFFS or flash memory.
"""

import gzip
import os
import sys
import argparse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INPUT = os.path.join(REPO_ROOT, "web", "index.html")
DEFAULT_OUTPUT = os.path.join(REPO_ROOT, "src", "web_ui.h")


def build_web_ui_header(input_path=DEFAULT_INPUT, output_path=DEFAULT_OUTPUT, check_only=False, dry_run=False):
    if not str(output_path or "").strip():
        raise ValueError("Output header path must not be empty")
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input HTML file not found: {input_path}")

    with open(input_path, "rb") as f:
        raw_html = f.read()

    if not raw_html.strip():
        raise ValueError(f"Input HTML file is empty: {input_path}")

    # Gzip compress with max compression and fixed mtime
    gz_data = gzip.compress(raw_html, compresslevel=9, mtime=0)

    header_content = (
        "/* Auto-generated gzipped Web UI header for STΔN studio */\n"
        "#pragma once\n"
        "#include <Arduino.h>\n\n"
        f"const uint32_t WEB_UI_GZ_LEN = {len(gz_data)};\n"
        f"const uint32_t WEB_UI_HTML_GZ_LEN = {len(gz_data)};\n"
        "const uint8_t WEB_UI_GZ[] PROGMEM = {\n  "
    )

    lines = []
    for i, b in enumerate(gz_data):
        part = f"0x{b:02X},"
        if (i + 1) % 16 == 0:
            part += "\n  "
        elif (i + 1) % 8 == 0:
            part += " "
        lines.append(part)

    header_content += "".join(lines)
    header_content += "\n};\n"

    if check_only:
        if os.path.exists(output_path):
            with open(output_path, "r", encoding="utf-8") as f:
                existing = f.read()
            if existing == header_content:
                print(f"[CHECK] {output_path} is up to date with {input_path}.")
                return True
            else:
                print(f"[CHECK] {output_path} differs from current {input_path}.")
                return False
        else:
            print(f"[CHECK] {output_path} does not exist.")
            return False

    if not dry_run:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(header_content)

    ratio = len(gz_data) * 100 // len(raw_html) if len(raw_html) else 0
    action = "[DRY-RUN] Verified" if dry_run else "Generated"
    print(f"{action} {output_path}: raw={len(raw_html)} bytes -> gzipped={len(gz_data)} bytes ({ratio}%)")
    return True


def build_parser():
    parser = argparse.ArgumentParser(description="Compile web/index.html to compressed C-header for ESP32")
    parser.add_argument("--input", "-i", default=DEFAULT_INPUT, help="Path to input HTML file")
    parser.add_argument("--output", "-o", default=DEFAULT_OUTPUT, help="Path to output .h file")
    parser.add_argument("--check", action="store_true", help="Check whether output matches current input without writing")
    parser.add_argument("--dry-run", action="store_true", help="Compress and validate HTML without writing header")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        success = build_web_ui_header(
            args.input,
            args.output,
            check_only=args.check,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    if args.check and not success:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
