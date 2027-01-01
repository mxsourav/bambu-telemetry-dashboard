#!/usr/bin/env python3
"""
tools/gen_pwa_header.py
Packs web PWA manifest, service worker, and icon assets into src/pwa_assets.h.
"""

import argparse
import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_WEB_DIR = os.path.join(REPO_ROOT, "web")
DEFAULT_OUTPUT = os.path.join(REPO_ROOT, "src", "pwa_assets.h")


def _format_c_array(macro_name, var_name, data):
    """Formats binary asset bytes as a PROGMEM uint8_t C-array with length macro."""
    parts = [
        f"#define {macro_name} {len(data)}\n",
        f"static const uint8_t {var_name}[] PROGMEM = {{\n  ",
    ]
    for i, b in enumerate(data):
        parts.append(f"0x{b:02x},")
        if (i + 1) % 16 == 0:
            parts.append("\n  ")
    parts.append("\n};\n")
    return "".join(parts)


def generate_pwa_header(web_dir=DEFAULT_WEB_DIR, output_path=DEFAULT_OUTPUT, dry_run=False, check_only=False):
    if not str(output_path or "").strip():
        raise ValueError("Output header path must not be empty")
    manifest_path = os.path.join(web_dir, "manifest.json")
    sw_path = os.path.join(web_dir, "sw.js")
    icon_svg_path = os.path.join(web_dir, "icon.svg")
    icon192_path = os.path.join(web_dir, "icon-192.png")
    icon512_path = os.path.join(web_dir, "icon-512.png")

    for p in [manifest_path, sw_path, icon_svg_path, icon192_path, icon512_path]:
        if not os.path.isfile(p):
            raise FileNotFoundError(f"Required PWA asset not found: {p}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = f.read()
    try:
        parsed_manifest = json.loads(manifest)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in manifest {manifest_path}: {exc}") from exc
    if not isinstance(parsed_manifest, dict):
        raise ValueError(f"Manifest {manifest_path} must be a JSON object")

    with open(sw_path, "r", encoding="utf-8") as f:
        sw = f.read()

    with open(icon_svg_path, "r", encoding="utf-8") as f:
        icon_svg = f.read()

    for label, text in (("manifest.json", manifest), ("sw.js", sw), ("icon.svg", icon_svg)):
        if ")rawliteral\"" in text:
            raise ValueError(f"Asset {label} contains reserved C++ rawliteral delimiter")

    with open(icon192_path, "rb") as f:
        icon192 = f.read()

    with open(icon512_path, "rb") as f:
        icon512 = f.read()

    png_magic = b"\x89PNG\r\n\x1a\n"
    for label, raw_icon in (("icon-192.png", icon192), ("icon-512.png", icon512)):
        if not raw_icon.startswith(png_magic):
            raise ValueError(f"Asset {label} is not a valid PNG file")

    full_header = "".join([
        "/* Auto-generated PWA assets for STΔN studio. */\n",
        "#pragma once\n",
        "#include <Arduino.h>\n\n",
        'static const char PWA_MANIFEST[] PROGMEM = R"rawliteral(' + manifest.strip() + ')rawliteral";\n\n',
        'static const char PWA_SW[] PROGMEM = R"rawliteral(' + sw.strip() + ')rawliteral";\n\n',
        'static const char PWA_ICON_SVG[] PROGMEM = R"rawliteral(' + icon_svg.strip() + ')rawliteral";\n\n',
        _format_c_array("PWA_ICON_192_LEN", "PWA_ICON_192", icon192),
        "\n",
        _format_c_array("PWA_ICON_512_LEN", "PWA_ICON_512", icon512),
    ])

    if check_only:
        if os.path.exists(output_path):
            with open(output_path, "r", encoding="utf-8") as f:
                existing = f.read()
            if existing == full_header:
                print(f"[CHECK] {output_path} is up to date with {web_dir}.")
                return True
            print(f"[CHECK] {output_path} differs from current assets in {web_dir}.")
            return False
        print(f"[CHECK] {output_path} does not exist.")
        return False

    if not dry_run:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(full_header)

    action = "[DRY-RUN] Verified" if dry_run else "Generated"
    print(f"{action} {output_path}: icon192={len(icon192)}B, icon512={len(icon512)}B")
    return True


def build_parser():
    parser = argparse.ArgumentParser(description="Pack web/ PWA assets into Arduino C-header")
    parser.add_argument("--web-dir", default=DEFAULT_WEB_DIR, help="Path to web directory containing manifest and icons")
    parser.add_argument("--output", "-o", default=DEFAULT_OUTPUT, help="Path to output header file")
    parser.add_argument("--dry-run", action="store_true", help="Validate assets without writing header")
    parser.add_argument("--check", action="store_true", help="Verify output header matches current assets without writing")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        ok = generate_pwa_header(
            web_dir=args.web_dir,
            output_path=args.output,
            dry_run=args.dry_run,
            check_only=args.check,
        )
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2
    if args.check and not ok:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
