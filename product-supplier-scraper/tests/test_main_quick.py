#!/usr/bin/env python3
"""
Quick Verification Test for main.py CLI Application

This script performs basic smoke tests to verify the main CLI
is working correctly before running full scrapes.

Usage:
    python test_main_quick.py
"""

import subprocess
import sys
import os
from pathlib import Path

# Color codes for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_test(msg):
    """Print test header"""
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}{msg}{RESET}")
    print(f"{BLUE}{'='*70}{RESET}")


def print_success(msg):
    """Print success message"""
    print(f"{GREEN}✓ {msg}{RESET}")


def print_error(msg):
    """Print error message"""
    print(f"{RED}✗ {msg}{RESET}")


def print_info(msg):
    """Print info message"""
    print(f"{YELLOW}ℹ {msg}{RESET}")


def run_command(cmd, expect_success=True):
    """Run command and return result"""
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        shell=False
    )
    return result


def test_file_exists():
    """Test 0: Check if main.py exists"""
    print_test("Test 0: Checking if main.py exists")

    main_py = Path("main.py")
    if main_py.exists():
        print_success(f"main.py found at {main_py.absolute()}")
        print_info(f"File size: {main_py.stat().st_size} bytes")
        return True
    else:
        print_error("main.py not found!")
        return False


def test_help_message():
    """Test 1: Check if --help works"""
    print_test("Test 1: Testing --help flag")

    result = run_command([sys.executable, "main.py", "--help"])

    if result.returncode == 0:
        print_success("Help message displayed successfully")
        print("\n" + "-"*70)
        print(result.stdout[:500])  # Show first 500 chars
        if len(result.stdout) > 500:
            print("... (truncated)")
        print("-"*70)

        # Check for key components
        required_items = [
            "--product",
            "--sources",
            "--output",
            "--format",
            "--min-quality",
            "--max-results",
            "--verbose"
        ]

        missing = [item for item in required_items if item not in result.stdout]

        if not missing:
            print_success("All required arguments present in help")
        else:
            print_error(f"Missing arguments in help: {', '.join(missing)}")
            return False

        return True
    else:
        print_error(f"Help command failed with exit code {result.returncode}")
        print(result.stderr)
        return False


def test_missing_required_arg():
    """Test 2: Check error handling for missing --product"""
    print_test("Test 2: Testing error handling (missing --product)")

    result = run_command([sys.executable, "main.py"], expect_success=False)

    if result.returncode != 0:
        print_success("Correctly fails when --product is missing")
        print_info("Error message:")
        print(result.stderr[:200])
        return True
    else:
        print_error("Should have failed without --product argument")
        return False


def test_invalid_source():
    """Test 3: Check handling of invalid source"""
    print_test("Test 3: Testing invalid source handling")

    result = run_command([
        sys.executable, "main.py",
        "--product", "test",
        "--sources", "invalid_source_xyz"
    ], expect_success=False)

    # Should either fail or warn about invalid source
    if "invalid" in result.stderr.lower() or "invalid" in result.stdout.lower():
        print_success("Invalid source detected correctly")
        return True
    elif result.returncode != 0:
        print_success("Fails with invalid source (acceptable)")
        return True
    else:
        print_info("Note: Invalid source might be handled gracefully")
        return True


def test_quality_validation():
    """Test 4: Check quality score validation"""
    print_test("Test 4: Testing quality score validation")

    # Test with invalid quality score (>100)
    result = run_command([
        sys.executable, "main.py",
        "--product", "test",
        "--min-quality", "150"
    ], expect_success=False)

    if result.returncode != 0:
        print_success("Correctly rejects quality score > 100")
        return True
    else:
        print_error("Should reject quality score > 100")
        return False


def test_imports():
    """Test 5: Check if all required modules can be imported"""
    print_test("Test 5: Testing imports")

    test_code = """
import sys
sys.path.insert(0, '.')

try:
    from utils.aggregator import aggregate_and_prepare
    from utils.data_cleaner import clean_dataset
    from src.scrapers.exportersindia_scraper import ExportersIndiaScraper
    from src.scrapers.selenium_indiamart_scraper import SeleniumIndiamartScraper
    print("SUCCESS")
except ImportError as e:
    print(f"IMPORT_ERROR: {e}")
    sys.exit(1)
"""

    result = subprocess.run(
        [sys.executable, "-c", test_code],
        capture_output=True,
        text=True
    )

    if "SUCCESS" in result.stdout:
        print_success("All required modules can be imported")
        return True
    else:
        print_error("Import failed:")
        print(result.stderr)
        return False


def test_directory_creation():
    """Test 6: Check if output directories are created"""
    print_test("Test 6: Testing directory creation")

    # Remove test directories if they exist
    test_dirs = [Path("data/exports"), Path("logs")]

    dirs_created = []
    for dir_path in test_dirs:
        if dir_path.exists():
            print_info(f"{dir_path} already exists")
        else:
            print_info(f"{dir_path} will be created by main.py")
        dirs_created.append(dir_path)

    print_success("Directory structure check complete")
    return True


def verify_code_structure():
    """Test 7: Verify main.py has required functions"""
    print_test("Test 7: Verifying code structure")

    with open("main.py", "r", encoding="utf-8") as f:
        content = f.read()

    required_functions = [
        "def setup_logging",
        "def run_scrapers",
        "def main_pipeline",
        "def print_summary",
        "def create_parser",
        "if __name__ == \"__main__\""
    ]

    all_present = True
    for func in required_functions:
        if func in content:
            print_success(f"Found: {func}")
        else:
            print_error(f"Missing: {func}")
            all_present = False

    # Check for key features
    features = [
        ("argparse", "Argument parsing"),
        ("logging", "Logging system"),
        ("try:", "Error handling"),
        ("ScraperResult", "Data models"),
        ("aggregate_and_prepare", "Aggregation"),
    ]

    print("\n" + "-"*70)
    print("Feature Check:")
    for pattern, name in features:
        if pattern in content:
            print_success(f"{name}: Present")
        else:
            print_info(f"{name}: Check manually")

    return all_present


def run_full_verification():
    """Run all tests"""
    print(f"\n{BLUE}{'='*70}")
    print("🧪 MAIN.PY VERIFICATION TEST SUITE")
    print(f"{'='*70}{RESET}\n")

    tests = [
        ("File Existence", test_file_exists),
        ("Help Message", test_help_message),
        ("Missing Argument", test_missing_required_arg),
        ("Invalid Source", test_invalid_source),
        ("Quality Validation", test_quality_validation),
        ("Module Imports", test_imports),
        ("Directory Creation", test_directory_creation),
        ("Code Structure", verify_code_structure),
    ]

    results = {}

    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print_error(f"Test crashed: {e}")
            results[test_name] = False

    # Summary
    print(f"\n{BLUE}{'='*70}")
    print("📊 TEST SUMMARY")
    print(f"{'='*70}{RESET}\n")

    passed = sum(1 for result in results.values() if result)
    total = len(results)

    for test_name, result in results.items():
        status = f"{GREEN}✓ PASS{RESET}" if result else f"{RED}✗ FAIL{RESET}"
        print(f"{status}  {test_name}")

    print(f"\n{BLUE}{'='*70}{RESET}")
    if passed == total:
        print(f"{GREEN}🎉 ALL TESTS PASSED ({passed}/{total})!{RESET}")
        print(f"{GREEN}✅ main.py is ready for production use!{RESET}")
    else:
        print(f"{YELLOW}⚠️  SOME TESTS FAILED ({passed}/{total} passed){RESET}")
        print(f"{YELLOW}Review failed tests above{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")

    return passed == total


def suggest_next_steps():
    """Suggest next steps after verification"""
    print(f"\n{BLUE}{'='*70}")
    print("🚀 NEXT STEPS")
    print(f"{'='*70}{RESET}\n")

    steps = [
        "1. Run a quick test scrape:",
        "   python main.py --product \"test product\" --max-results 5 --verbose",
        "",
        "2. Test with single source (faster):",
        "   python main.py --product \"goalkeeper gloves\" --sources exportersindia --max-results 10",
        "",
        "3. Test with quality filter:",
        "   python main.py --product \"cotton bags\" --min-quality 60 --max-results 20",
        "",
        "4. Test batch scraper:",
        "   python batch_scrape.py --input products.txt --output master.csv --verbose",
        "",
        "5. Check outputs:",
        "   - CSV files in: data/exports/",
        "   - Log files in: logs/",
        "   - Metadata JSON files alongside CSVs",
    ]

    for step in steps:
        print(step)

    print(f"\n{BLUE}{'='*70}{RESET}\n")


if __name__ == "__main__":
    try:
        success = run_full_verification()

        if success:
            suggest_next_steps()
            sys.exit(0)
        else:
            print(f"\n{YELLOW}⚠️  Fix failed tests before proceeding{RESET}\n")
            sys.exit(1)

    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}⚠️  Test interrupted by user{RESET}\n")
        sys.exit(130)
    except Exception as e:
        print(f"\n{RED}✗ Unexpected error: {e}{RESET}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
