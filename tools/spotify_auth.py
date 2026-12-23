"""
=============================================================================
  STΔN studio. Spotify Permanent Pairing Tool
=============================================================================
Authorizes your Spotify account ONCE and saves your permanent Refresh Token
directly to the ESP32 Desk Monitor's SD card (/settings.json).

After this 1-minute setup:
* The desk monitor stays auto-connected to Spotify FOREVER on boot.
* Works seamlessly whether you play music on your PHONE, PC, or iPad.
* You NEVER need to run any scripts on your PC again!
=============================================================================
"""
import argparse
import base64
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "bc80d4154155425a939097ea6079c225")
CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "eb42da8944b74b64be17997b22b7ed42")
DEFAULT_DEVICE_IP = "192.168.0.154"
DEVICE_IP = DEFAULT_DEVICE_IP

# Spotify allows 127.0.0.1 loopback or Vercel redirect
REDIRECT_URI = "https://web-tau-five-60.vercel.app/"
SCOPES = "user-read-currently-playing user-read-playback-state user-modify-playback-state"
DEFAULT_TIMEOUT = 10.0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Authorize Spotify once and push the permanent refresh token to the ESP32 Desk Monitor."
    )
    parser.add_argument(
        "--ip",
        default=DEFAULT_DEVICE_IP,
        help=f"ESP32 Desk Monitor IP address (default: {DEFAULT_DEVICE_IP})",
    )
    parser.add_argument(
        "--redirect-uri",
        default=REDIRECT_URI,
        help=f"Spotify OAuth redirect URI (default: {REDIRECT_URI})",
    )
    parser.add_argument(
        "--code",
        default=None,
        help="Authorization code or full redirect URL (?code=...) to exchange non-interactively.",
    )
    parser.add_argument(
        "--url-only",
        action="store_true",
        help="Print the Spotify authorization URL and exit without opening a browser.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP request timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )
    return parser


def _normalize_target_ip(raw_ip):
    """Strip URL scheme and trailing slashes from a target host/IP string."""
    cleaned = (raw_ip or "").strip()
    for prefix in ("http://", "https://"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix):]
            break
    return cleaned.rstrip("/")


def build_auth_url(client_id=CLIENT_ID, redirect_uri=REDIRECT_URI, scopes=SCOPES):
    params = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "scope": scopes,
        }
    )
    return f"https://accounts.spotify.com/authorize?{params}"


def extract_auth_code(raw_input):
    if not raw_input:
        return None
    text = raw_input.strip()
    if not text:
        return None
    if text.startswith(("http://", "https://")) or "code=" in text:
        query = urllib.parse.urlparse(text).query if "://" in text else text.lstrip("?")
        params = urllib.parse.parse_qs(query)
        code = params.get("code", [None])[0]
        return code.strip() if code and code.strip() else None
    return text


def exchange_code(
    code,
    device_ip=DEFAULT_DEVICE_IP,
    redirect_uri=REDIRECT_URI,
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    timeout=DEFAULT_TIMEOUT,
):
    print("\n[SPOTIFY] Exchanging authorization code for permanent tokens...")
    token_url = "https://accounts.spotify.com/api/token"
    auth_header = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()

    data = urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri
    }).encode()

    req = urllib.request.Request(token_url, data=data, headers={
        "Authorization": f"Basic {auth_header}",
        "Content-Type": "application/x-www-form-urlencoded"
    })

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            tokens = json.loads(resp.read().decode())
            refresh_token = tokens.get("refresh_token")
            if refresh_token:
                print("[SUCCESS] Got permanent Refresh Token from Spotify!")
                save_to_esp32(refresh_token, device_ip=device_ip, timeout=min(timeout, 5.0))
                return True
            print("[ERROR] No refresh token returned:", tokens)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        print(f"[ERROR] Token exchange HTTP {e.code}: {body or e}")
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        print("[ERROR] Token exchange failed:", e)
    return False


def save_to_esp32(refresh_token, device_ip=DEFAULT_DEVICE_IP, timeout=5.0):
    target_ip = _normalize_target_ip(device_ip)
    if not target_ip:
        print("[ERROR] Target ESP32 IP address must be non-empty.", file=sys.stderr)
        return False
    print(f"[DEVICE] Sending permanent token to Desk Monitor at http://{target_ip}/...")
    target_url = f"http://{target_ip}/api/spotify/token"
    data = json.dumps({"refresh_token": refresh_token}).encode()

    req = urllib.request.Request(target_url, data=data, headers={
        "Content-Type": "application/json"
    })

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            json.loads(resp.read().decode())
            print("=" * 60)
            print(" [SUCCESS] PAIRING COMPLETE!")
            print(" Your Desk Monitor is now permanently connected to your Spotify!")
            print(" It will auto-connect every time it powers on.")
            print(" Works with your phone, laptop, or any Spotify app!")
            print("=" * 60)
            return True
    except (urllib.error.URLError, json.JSONDecodeError, OSError):
        print(f"[NOTE] Could not reach Desk Monitor directly on {device_ip}.")
        print("Make sure your PC Wi-Fi is connected to Wann Router 4G.")
        print(f"Your Refresh Token is:\n{refresh_token}\n")
    return False


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        print(f"[ERROR] Timeout must be positive, got {args.timeout}.", file=sys.stderr)
        return 2

    target_ip = _normalize_target_ip(args.ip)
    if not target_ip:
        print("[ERROR] Target --ip must be non-empty.", file=sys.stderr)
        return 2
    args.ip = target_ip

    redirect_uri = (args.redirect_uri or "").strip()
    if not redirect_uri.startswith(("http://", "https://")):
        print(f"[ERROR] Redirect URI must start with http:// or https://, got {args.redirect_uri!r}.", file=sys.stderr)
        return 2
    args.redirect_uri = redirect_uri

    auth_url = build_auth_url(redirect_uri=args.redirect_uri)

    if args.url_only:
        print(auth_url)
        return 0

    if args.code:
        code = extract_auth_code(args.code)
        if not code:
            print("[ERROR] Could not extract an authorization code from --code.")
            return 1
        return 0 if exchange_code(
            code,
            device_ip=args.ip,
            redirect_uri=args.redirect_uri,
            timeout=args.timeout,
        ) else 1

    print("=" * 60)
    print(" STΔN studio. Spotify 1-Click Auto-Connect Setup")
    print("=" * 60)

    print("\nOpening Spotify login in your browser...")
    print("If it doesn't open automatically, click this link:\n" + auth_url + "\n")
    webbrowser.open(auth_url)

    print("-" * 60)
    print("After logging in, your browser will redirect to:")
    print(f"{args.redirect_uri}?code=AQ...")
    print("-" * 60)

    redirected_url = input("\nPaste the full URL (or code) from your browser address bar here:\n> ").strip()
    code = extract_auth_code(redirected_url)
    if code:
        return 0 if exchange_code(
            code,
            device_ip=args.ip,
            redirect_uri=args.redirect_uri,
            timeout=args.timeout,
        ) else 1

    print("[ERROR] Could not find 'code=' in the pasted URL. Please try again.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
