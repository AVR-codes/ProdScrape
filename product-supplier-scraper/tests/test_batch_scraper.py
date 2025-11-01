# Batch Scraper Quick Test Script
# Tests the new comprehensive batch scraper

import subprocess
import sys
from pathlib import Path


def run_test(name, command):
    """Run a test command and print results."""
    print(f"\n{'='*70}")
    print(f"TEST: {name}")
    print(f"{'='*70}")
    print(f"Command: {command}")
    print()

    result = subprocess.run(
        command,
        shell=True,
        capture_output=False,
        text=True
    )

    if result.returncode == 0:
        print(f"\n✓ TEST PASSED: {name}")
        return True
    else:
        print(f"\n✗ TEST FAILED: {name} (exit code {result.returncode})")
        return False


def main():
    """Run batch scraper tests."""
    print("\n🎯 Batch Scraper Test Suite")
    print("=" * 70)

    tests_passed = 0
    tests_total = 0

    # Test 1: Help message
    tests_total += 1
    if run_test(
        "Help Message",
        "python batch_scrape.py --help"
    ):
        tests_passed += 1

    # Test 2: Dry run
    tests_total += 1
    if run_test(
        "Dry Run Mode",
        "python batch_scrape.py --input products.txt --dry-run"
    ):
        tests_passed += 1

    # Test 3: Missing input file
    tests_total += 1
    if run_test(
        "Missing Input File (should fail)",
        "python batch_scrape.py --input nonexistent.txt --dry-run"
    ):
        # This should fail, so we invert the logic
        tests_passed += 0  # Expected to fail
    else:
        tests_passed += 1  # Correctly failed
        print("  (Expected failure - correct behavior)")

    # Print summary
    print(f"\n{'='*70}")
    print(f"TEST RESULTS: {tests_passed}/{tests_total} tests passed")
    print(f"{'='*70}\n")

    if tests_passed == tests_total:
        print("✅ ALL TESTS PASSED!")
        return 0
    else:
        print(f"⚠️  {tests_total - tests_passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
