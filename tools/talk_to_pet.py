"""
talk_to_pet.py - Interactive CLI interface to converse with the Desk Companion AI
Queries the local Pet AI Cortex or direct NVIDIA NIM inference microservice.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request

try:
    from net_utils import is_positive_timeout, is_valid_http_url
except ImportError:
    from tools.net_utils import is_positive_timeout, is_valid_http_url

DEFAULT_API_URL = "http://127.0.0.1:8765/api/ai/ask"
DEFAULT_TIMEOUT = 12.0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Interactive CLI interface to converse with the STΔN Desk Companion AI."
    )
    parser.add_argument(
        "prompt",
        nargs="*",
        help="Optional one-shot prompt; omit to launch interactive console.",
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_API_URL,
        help=f"Pet AI Cortex endpoint URL (default: {DEFAULT_API_URL})",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP request timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print raw JSON response in one-shot prompt mode.",
    )
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="Exit with error instead of falling back to local PetAICortex if HTTP request fails.",
    )
    return parser


def _load_cortex_class():
    try:
        from pet_ai_cortex import PetAICortex
    except ImportError:
        from tools.pet_ai_cortex import PetAICortex
    return PetAICortex


def query_cortex(prompt, api_url=DEFAULT_API_URL, timeout=DEFAULT_TIMEOUT, allow_fallback=True):
    payload = json.dumps({"prompt": prompt}).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError):
        if not allow_fallback:
            raise
        # If background daemon isn't running, times out, or returns invalid JSON, run direct inference
        PetAICortex = _load_cortex_class()
        cortex = PetAICortex()
        res = cortex.generate_response(prompt)
        cortex.actuate(res)
        return res


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not is_positive_timeout(args.timeout):
        print(f"[ERROR] Timeout must be positive, got {args.timeout}.", file=sys.stderr)
        return 2
    api_url = (args.url or "").strip()
    if not is_valid_http_url(api_url):
        print(
            f"[ERROR] URL must start with http:// or https:// and include a host, got {args.url!r}.",
            file=sys.stderr,
        )
        return 2
    args.url = api_url
    allow_fallback = not args.no_fallback
    if args.prompt:
        query = " ".join(args.prompt)
        try:
            res = query_cortex(
                query,
                api_url=args.url,
                timeout=args.timeout,
                allow_fallback=allow_fallback,
            )
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            print(f"[ERROR] Failed to reach Pet AI Cortex at {args.url}: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"\n[YOU]: {query}")
            print(f"[STAN]: {res.get('reply', '')}")
            print(f"[SCREEN BANNER]: {res.get('display_msg', '')} (Mood: {res.get('mood', 'neutral')})")
        return 0

    print("=" * 60)
    print("  STΔN studio. Autonomous Desk Pet AI Console")
    print("  Type your question/command or 'exit' to quit.")
    print("=" * 60)

    while True:
        try:
            user_input = input("\n[YOU] > ").strip()
            if not user_input or user_input.lower() in ["exit", "quit", "q"]:
                break
            res = query_cortex(
                user_input,
                api_url=args.url,
                timeout=args.timeout,
                allow_fallback=allow_fallback,
            )
            print(f"[STAN]: {res.get('reply', '')}")
            print(f"[SCREEN BANNER]: {res.get('display_msg', '')} (Mood: {res.get('mood', 'neutral')})")
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            print(f"[ERROR] Failed to reach Pet AI Cortex at {args.url}: {exc}", file=sys.stderr)
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
