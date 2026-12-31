#!/usr/bin/env python3
"""
tools/update_web_ui.py
Redesigns web/index.html:
1. PWA installable (manifest, service worker, meta tags, install prompt button)
2. Removes emojis and replaces them with clean SVG icons / typography
3. Fixes mobile paddings, grid alignment, and touch targets
4. Optionally rebuilds src/web_ui.h gzipped array
"""

import argparse
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_HTML_PATH = os.path.join(REPO_ROOT, "web", "index.html")
DEFAULT_HEADER_PATH = os.path.join(REPO_ROOT, "src", "web_ui.h")

OLD_HEAD = '<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">'
NEW_HEAD = """<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#08080a">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="BambuDesk">
<link rel="manifest" href="/manifest.json">
<link rel="icon" type="image/svg+xml" href="/icon.svg">
<link rel="apple-touch-icon" href="/icon-192.png">"""

OLD_BODY_CSS = """body{
  background:var(--bg);
  color:var(--txt);
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",Roboto,sans-serif;
  min-height:100vh;
  display:flex;
  flex-direction:column;
  align-items:center;
  padding:12px 10px 48px;
}
.app{width:100%;max-width:440px;display:flex;flex-direction:column;gap:14px;}"""

NEW_BODY_CSS = """body{
  background:var(--bg);
  color:var(--txt);
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",Roboto,sans-serif;
  min-height:100vh;
  display:flex;
  flex-direction:column;
  align-items:center;
  padding:14px 12px calc(48px + env(safe-area-inset-bottom));
  margin:0;
}
.app{width:100%;max-width:440px;display:flex;flex-direction:column;gap:12px;}
.tele-val{font-variant-numeric:tabular-nums;}
.pwa-btn{
  background:rgba(255,255,255,0.06);
  border:1px solid rgba(255,255,255,0.12);
  color:#fff;
  border-radius:999px;
  padding:4px 10px;
  font-size:0.68rem;
  font-weight:600;
  display:inline-flex;
  align-items:center;
  gap:5px;
  cursor:pointer;
  transition:all 0.15s;
}
.pwa-btn:hover{background:rgba(255,255,255,0.14);border-color:rgba(255,255,255,0.25);}
.pwa-btn:active{transform:scale(0.96);}"""

OLD_HEADER = """  <!-- Header -->
  <div class="header">
    <div class="brand">STΔN <span>studio.</span></div>
    <div class="badge" onclick="openIpModal()">
      <div class="dot" id="cDot"></div>
      <span id="cIp">192.168.0.154</span>
    </div>
  </div>"""

NEW_HEADER = """  <!-- Header -->
  <div class="header">
    <div class="brand">STΔN <span>studio.</span></div>
    <div style="display:flex;align-items:center;gap:6px;">
      <button id="pwaInstallBtn" class="pwa-btn" style="display:none;" onclick="installPwa()" title="Install as Web App">
        <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor"><path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM17 13l-5 5-5-5h3V9h4v4h3z"/></svg>
        <span>Install App</span>
      </button>
      <div class="badge" onclick="openIpModal()">
        <div class="dot" id="cDot"></div>
        <span id="cIp">192.168.0.154</span>
      </div>
    </div>
  </div>"""

OLD_FILE_ROW = "row.innerHTML = `<div class=\"file-name\"><span>${f.dir?'📁':'📄'}</span><span>${f.name}</span><span style=\"color:var(--txt-muted);font-size:0.65rem;\">(${sizeStr})</span></div>"
NEW_FILE_ROW = "row.innerHTML = `<div class=\"file-name\"><span>${f.dir ? '<svg viewBox=\"0 0 24 24\" width=\"14\" height=\"14\" fill=\"var(--cyan)\" style=\"vertical-align:middle;margin-right:4px;\"><path d=\"M10 4H4c-1.1 0-2 .9-2 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z\"/></svg>' : '<svg viewBox=\"0 0 24 24\" width=\"14\" height=\"14\" fill=\"var(--txt-muted)\" style=\"vertical-align:middle;margin-right:4px;\"><path d=\"M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z\"/></svg>'}</span><span>${f.name}</span><span style=\"color:var(--txt-muted);font-size:0.65rem;\">(${sizeStr})</span></div>"

PWA_SCRIPT = """
// --- PWA Installation & Service Worker ---
let deferredPrompt = null;
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredPrompt = e;
  const btn = document.getElementById('pwaInstallBtn');
  if (btn) btn.style.display = 'inline-flex';
});

function installPwa() {
  if (deferredPrompt) {
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then((choice) => {
      if (choice.outcome === 'accepted') {
        const btn = document.getElementById('pwaInstallBtn');
        if (btn) btn.style.display = 'none';
      }
      deferredPrompt = null;
    });
  } else {
    alert('To install BambuDesk:\\n• Android/Chrome: Tap ⋮ menu > Add to Home screen / Install app\\n• iOS/Safari: Tap Share > Add to Home Screen');
  }
}

window.addEventListener('appinstalled', () => {
  const btn = document.getElementById('pwaInstallBtn');
  if (btn) btn.style.display = 'none';
  deferredPrompt = null;
});

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  });
}
"""

SIMPLE_REPLACEMENTS = [
    (
        "<span>⚠️ Browser HTTPS Restriction</span>",
        """<svg viewBox="0 0 24 24" width="14" height="14" fill="#F87171"><path d="M12 2L1 21h22L12 2zm0 3.99L19.53 19H4.47L12 5.99zM11 10v4h2v-4h-2zm0 6v2h2v-2h-2z"/></svg><span>Browser HTTPS Restriction</span>""",
    ),
    (
        'style="background:none;border:none;color:var(--txt-muted);cursor:pointer;font-size:0.9rem;">✕</button>',
        'style="background:none;border:none;color:var(--txt-muted);cursor:pointer;display:flex;align-items:center;padding:4px;"><svg viewBox="0 0 24 24" width="14" height="14" stroke="currentColor" fill="none" stroke-width="2.5"><path d="M18 6L6 18M6 6l12 12"/></svg></button>',
    ),
    (
        '👉 Open Local Monitor (http://<span class="bannerDirectIp">192.168.0.154</span>)',
        '<span>Open Local Monitor (http://<span class="bannerDirectIp">192.168.0.154</span>)</span><svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor"><path d="M5 13h11.86l-5.43 5.43 1.42 1.42L21.14 12l-8.29-7.85-1.42 1.42L16.86 11H5v2z"/></svg>',
    ),
    (
        '👉 Open Direct Link (http://<span class="bannerDirectIp">192.168.0.154</span>)',
        '<span>Open Direct Link (http://<span class="bannerDirectIp">192.168.0.154</span>)</span>',
    ),
    ('title="Up (▲)"', 'title="Up"'),
    ('title="Left (◀)"', 'title="Left"'),
    ('title="Right (▶)"', 'title="Right"'),
    ('title="Down (▼)"', 'title="Down"'),
    ("🚨 Siren", "Siren"),
    ("🤒 Sick", "Sick"),
    ("🌡️ Fever", "Fever"),
    ("😤 Angry", "Angry"),
    ("😢 Sad", "Sad"),
    ("😭 Cry", "Cry"),
    ("🕺 Dance", "Dance"),
    ("🎉 Party", "Party"),
    ("💊 Treat", "Treat"),
    ('"✓ Connected! (RSSI: "', '"Connected (RSSI: "'),
    ('"✓ Connected"', '"Connected"'),
    ('"❌ "', '""'),
    ("'⚠️ Please tap above to select a file first!'", "'Please select a file first.'"),
    ("`✓ Uploaded ${f.name} successfully!`", "`Uploaded ${f.name} successfully.`"),
    ('"⏳ Pushing image to display..."', '"Pushing image to display..."'),
    ('"⏳ Retrying push..."', '"Retrying push..."'),
    ('"✓ Pushed image to display successfully!"', '"Pushed image to display successfully."'),
    ('"❌ Push failed: "', '"Push failed: "'),
    ('"✓ Display reset to live UI"', '"Display reset to live UI"'),
    (OLD_FILE_ROW, NEW_FILE_ROW),
]


def transform_web_ui_html(html):
    """Apply PWA tags, SVG icon cleanup, and layout CSS refinements idempotently."""
    if OLD_HEAD in html:
        html = html.replace(OLD_HEAD, NEW_HEAD)

    if OLD_BODY_CSS in html:
        html = html.replace(OLD_BODY_CSS, NEW_BODY_CSS)

    if OLD_HEADER in html and 'id="pwaInstallBtn"' not in html:
        html = html.replace(OLD_HEADER, NEW_HEADER)

    for old, new in SIMPLE_REPLACEMENTS:
        html = html.replace(old, new)

    if "navigator.serviceWorker.register" not in html:
        html = html.replace("pollStatus();\n</script>", "pollStatus();\n" + PWA_SCRIPT + "\n</script>")

    return html


def update_web_ui(
    html_path=DEFAULT_HTML_PATH,
    header_path=DEFAULT_HEADER_PATH,
    rebuild_header=False,
    dry_run=False,
):
    """Update the web UI HTML file and optionally rebuild src/web_ui.h."""
    if not os.path.isfile(html_path):
        raise FileNotFoundError(f"Web UI HTML file not found: {html_path}")

    with open(html_path, "r", encoding="utf-8") as f:
        original = f.read()

    if not original.strip():
        raise ValueError(f"Web UI HTML file is empty: {html_path}")

    updated = transform_web_ui_html(original)
    changed = updated != original

    if not dry_run and changed:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(updated)

    if rebuild_header:
        try:
            from build_web_ui_header import build_web_ui_header
        except ImportError:
            from tools.build_web_ui_header import build_web_ui_header
        build_web_ui_header(input_path=html_path, output_path=header_path, dry_run=dry_run)

    status = "dry-run" if dry_run else ("updated" if changed else "unchanged")
    print(f"Web UI {status}: {html_path}")
    return changed


def build_parser():
    parser = argparse.ArgumentParser(description="Apply PWA and SVG UI refinements to web/index.html")
    parser.add_argument("--input", "-i", default=DEFAULT_HTML_PATH, help="Path to web/index.html")
    parser.add_argument("--output-header", default=DEFAULT_HEADER_PATH, help="Path to src/web_ui.h")
    parser.add_argument("--rebuild-header", action="store_true", help="Also rebuild src/web_ui.h after updating HTML")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        update_web_ui(
            html_path=args.input,
            header_path=args.output_header,
            rebuild_header=args.rebuild_header,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
