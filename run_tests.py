#!/usr/bin/env python3
"""
run_tests.py
Automated test runner for STΔN studio & Bambu Telemetry Dashboard.
Runs unit and integration test suites in tests/ with formatted summary.
"""

import argparse
import os
import sys
import time
import unittest

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def _iter_tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _iter_tests(item)
        else:
            yield item


def build_parser():
    parser = argparse.ArgumentParser(
        description="Automated test runner for STΔN studio & Bambu Telemetry Dashboard."
    )
    parser.add_argument(
        "--pattern", "-p",
        default="test_*.py",
        help="Filename pattern for test discovery (default: test_*.py)",
    )
    parser.add_argument(
        "--filter", "-k",
        action="append",
        dest="name_patterns",
        help="Only run test methods matching substring/glob pattern (repeatable).",
    )
    parser.add_argument(
        "--failfast", "-f",
        action="store_true",
        help="Stop on first test failure or error.",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Use minimal test output verbosity.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List matching tests without executing them.",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    loader = unittest.TestLoader()
    if args.name_patterns:
        loader.testNamePatterns = [
            p if ("*" in p or "?" in p) else f"*{p}*"
            for p in args.name_patterns
        ]

    suite = loader.discover(start_dir=os.path.join(REPO_ROOT, "tests"), pattern=args.pattern)

    if args.list:
        tests = list(_iter_tests(suite))
        for test in tests:
            print(test.id())
        print(f"Total discovered tests: {len(tests)}")
        return 0

    print("=" * 70)
    print(" STΔN studio - Automated Test Suite Runner")
    print("=" * 70)

    start_time = time.time()
    verbosity = 1 if args.quiet else 2
    runner = unittest.TextTestRunner(verbosity=verbosity, failfast=args.failfast)
    result = runner.run(suite)
    duration = time.time() - start_time

    print("=" * 70)
    print(f" Tests Run:   {result.testsRun}")
    print(f" Errors:      {len(result.errors)}")
    print(f" Failures:    {len(result.failures)}")
    print(f" Time Taken:  {duration:.2f} seconds")
    print("=" * 70)

    if result.wasSuccessful():
        print(" [PASS] All test suites completed successfully!")
        return 0
    else:
        print(" [FAIL] Test suite encountered errors or failures.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
