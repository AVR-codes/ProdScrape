"""
Quick test script for refactored scrapers.

Simplified version for rapid testing during development.

Usage:
    python test_quick.py
"""

from src.utils.config import Config
from src.scrapers.selenium_indiamart_scraper import SeleniumIndiamartScraper
from src.scrapers.exportersindia_scraper import ExportersIndiaScraper
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def test_exportersindia():
    """Quick test for ExportersIndia scraper."""
    print("\n" + "="*60)
    print("Testing ExportersIndia Scraper")
    print("="*60)

    try:
        config = Config()
        scraper = ExportersIndiaScraper()  # No config parameter

        print("Searching for: goalkeeper gloves")
        suppliers = scraper.search_product("goalkeeper gloves")

        print(f"\n✓ Found {len(suppliers)} suppliers")

        if suppliers:
            print(f"✓ Source: {suppliers[0].source}")
            assert suppliers[0].source == 'exportersindia', f"Wrong source: {suppliers[0].source}"

            print("\nFirst result:")
            print(f"  Company: {suppliers[0].company_name}")
            print(f"  City: {suppliers[0].city}")
            print(f"  Product: {suppliers[0].product}")

        print("\n✓ ExportersIndia test PASSED!\n")
        return True

    except Exception as e:
        print(f"\n✗ ExportersIndia test FAILED: {e}\n")
        return False


def test_indiamart():
    """Quick test for IndiaMART scraper."""
    print("\n" + "="*60)
    print("Testing IndiaMART Scraper")
    print("="*60)

    try:
        config = Config()
        scraper = SeleniumIndiamartScraper()  # No config parameter

        print("Searching for: goalkeeper gloves")
        print("(This uses Selenium, may take longer...)")
        suppliers = scraper.search_product("goalkeeper gloves")

        print(f"\n✓ Found {len(suppliers)} suppliers")

        if suppliers:
            print(f"✓ Source: {suppliers[0].source}")
            assert suppliers[0].source == 'indiamart', f"Wrong source: {suppliers[0].source}"

            print("\nFirst result:")
            print(f"  Company: {suppliers[0].company_name}")
            print(f"  City: {suppliers[0].city}")
            print(f"  Product: {suppliers[0].product}")

        # Cleanup
        scraper._close_driver()

        print("\n✓ IndiaMART test PASSED!\n")
        return True

    except Exception as e:
        print(f"\n✗ IndiaMART test FAILED: {e}\n")
        return False


if __name__ == "__main__":
    print("\n🧪 Quick Scraper Tests\n")

    results = []

    # Test both scrapers
    results.append(("ExportersIndia", test_exportersindia()))
    results.append(("IndiaMART", test_indiamart()))

    # Summary
    print("="*60)
    print("SUMMARY")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{name}: {status}")

    print(f"\n{passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed!\n")
        sys.exit(0)
    else:
        print("⚠ Some tests failed!\n")
        sys.exit(1)
