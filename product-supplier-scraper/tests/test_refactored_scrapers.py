"""
Test script for refactored scrapers.

Tests both ExportersIndia and IndiaMART scrapers with the new BaseScraper pattern.
Verifies data format, error handling, and basic functionality.

Usage:
    python test_refactored_scrapers.py
"""

from src.models.supplier import Supplier
from typing import List, Dict, Any
import logging
from src.utils.config import Config
from src.scrapers.selenium_indiamart_scraper import SeleniumIndiamartScraper
from src.scrapers.exportersindia_scraper import ExportersIndiaScraper
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ScraperTester:
    """Test harness for scraper validation."""

    REQUIRED_FIELDS = [
        'company_name',
        'product',
        'city',
        'source'
    ]

    OPTIONAL_FIELDS = [
        'state',
        'phone',
        'email',
        'contact_person',
        'full_address',
        'website',
        'raw_description'
    ]

    def __init__(self):
        """Initialize tester with config."""
        try:
            self.config = Config()
            logger.info("✓ Configuration loaded successfully")
        except Exception as e:
            logger.error(f"✗ Failed to load configuration: {e}")
            raise

    def verify_supplier_fields(self, supplier: Supplier, scraper_name: str) -> bool:
        """
        Verify that a supplier has all required fields.

        Args:
            supplier: Supplier object to verify
            scraper_name: Name of scraper for logging

        Returns:
            bool: True if all required fields present, False otherwise
        """
        missing_fields = []

        # Check required fields
        for field in self.REQUIRED_FIELDS:
            if not hasattr(supplier, field):
                missing_fields.append(field)
            else:
                value = getattr(supplier, field)
                if value is None or value == '':
                    logger.warning(
                        f"  ⚠ {scraper_name}: Field '{field}' is empty")

        if missing_fields:
            logger.error(
                f"  ✗ {scraper_name}: Missing required fields: {missing_fields}")
            return False

        logger.info(f"  ✓ {scraper_name}: All required fields present")
        return True

    def print_supplier_details(self, supplier: Supplier, index: int, scraper_name: str):
        """
        Print supplier details in a formatted way.

        Args:
            supplier: Supplier object to print
            index: Result number
            scraper_name: Name of scraper
        """
        print(f"\n  Result #{index} from {scraper_name}:")
        print(f"    Company: {supplier.company_name}")
        print(f"    Product: {supplier.product}")
        print(f"    Location: {supplier.city}", end='')
        if supplier.state:
            print(f", {supplier.state}")
        else:
            print()

        if supplier.phone:
            print(f"    Phone: {supplier.phone}")
        if supplier.email:
            print(f"    Email: {supplier.email}")
        if supplier.contact_person:
            print(f"    Contact: {supplier.contact_person}")
        if supplier.website:
            print(f"    Website: {supplier.website}")

        print(f"    Source: {supplier.source}")

    def test_scraper(self, scraper_class, scraper_name: str, product_query: str) -> Dict[str, Any]:
        """
        Test a single scraper with error handling.

        Args:
            scraper_class: Scraper class to test
            scraper_name: Name of scraper for logging
            product_query: Product to search for

        Returns:
            Dict with test results
        """
        result = {
            'success': False,
            'scraper': scraper_name,
            'suppliers_found': 0,
            'suppliers': [],
            'errors': []
        }

        print(f"\n{'='*70}")
        print(f"Testing {scraper_name} Scraper")
        print(f"{'='*70}")

        try:
            # Initialize scraper
            logger.info(f"Initializing {scraper_name} scraper...")
            scraper = scraper_class()  # No config parameter
            logger.info(f"✓ {scraper_name} scraper initialized")

            # Verify scraper has required methods
            if not hasattr(scraper, 'search_product'):
                error_msg = f"Scraper missing 'search_product' method"
                logger.error(f"✗ {error_msg}")
                result['errors'].append(error_msg)
                return result

            if not hasattr(scraper, 'parse_results'):
                error_msg = f"Scraper missing 'parse_results' method"
                logger.error(f"✗ {error_msg}")
                result['errors'].append(error_msg)
                return result

            logger.info(f"✓ Required methods present")

            # Perform search
            logger.info(f"Searching for '{product_query}'...")
            print(f"\nSearching for: {product_query}")
            print("Please wait (this may take 10-30 seconds)...\n")

            suppliers = scraper.search_product(product_query)

            if not isinstance(suppliers, list):
                error_msg = f"search_product() returned {type(suppliers)}, expected list"
                logger.error(f"✗ {error_msg}")
                result['errors'].append(error_msg)
                return result

            result['suppliers_found'] = len(suppliers)
            result['suppliers'] = suppliers

            logger.info(f"✓ Found {len(suppliers)} suppliers")
            print(f"✓ Found {len(suppliers)} suppliers for '{product_query}'")

            if len(suppliers) == 0:
                logger.warning(f"⚠ No suppliers found (this may be normal)")
                result['success'] = True
                return result

            # Verify first 2 results
            print(f"\nVerifying data format...")
            for i, supplier in enumerate(suppliers[:2], 1):
                if not isinstance(supplier, Supplier):
                    error_msg = f"Result {i} is {type(supplier)}, expected Supplier object"
                    logger.error(f"✗ {error_msg}")
                    result['errors'].append(error_msg)
                    continue

                # Verify fields
                if self.verify_supplier_fields(supplier, scraper_name):
                    # Print details
                    self.print_supplier_details(supplier, i, scraper_name)

            # Verify source field
            unique_sources = set(
                s.source for s in suppliers if hasattr(s, 'source'))
            if len(unique_sources) == 1:
                expected_source = scraper_name.lower().replace(' ', '')
                actual_source = list(unique_sources)[0]
                if actual_source == expected_source:
                    logger.info(
                        f"✓ All suppliers have correct source: '{actual_source}'")
                else:
                    logger.warning(
                        f"⚠ Source is '{actual_source}', expected '{expected_source}'")
            else:
                logger.warning(
                    f"⚠ Multiple source values found: {unique_sources}")

            result['success'] = True
            logger.info(f"✓ {scraper_name} test completed successfully")

        except KeyboardInterrupt:
            logger.warning(f"⚠ Test interrupted by user")
            result['errors'].append("Interrupted by user")
            raise

        except Exception as e:
            error_msg = f"Error testing {scraper_name}: {str(e)}"
            logger.error(f"✗ {error_msg}")
            result['errors'].append(error_msg)

            # Print traceback for debugging
            import traceback
            logger.debug(traceback.format_exc())

        finally:
            # Cleanup for Selenium scraper
            if hasattr(scraper, '_close_driver'):
                try:
                    scraper._close_driver()
                    logger.info(f"✓ Cleaned up {scraper_name} resources")
                except:
                    pass

        return result

    def print_summary(self, results: List[Dict[str, Any]]):
        """
        Print summary of all test results.

        Args:
            results: List of test result dictionaries
        """
        print(f"\n{'='*70}")
        print("TEST SUMMARY")
        print(f"{'='*70}\n")

        total_tests = len(results)
        successful_tests = sum(1 for r in results if r['success'])
        failed_tests = total_tests - successful_tests
        total_suppliers = sum(r['suppliers_found'] for r in results)

        print(f"Tests Run: {total_tests}")
        print(f"Successful: {successful_tests} ✓")
        print(f"Failed: {failed_tests} {'✗' if failed_tests > 0 else ''}")
        print(f"Total Suppliers Found: {total_suppliers}\n")

        for result in results:
            status = "✓ PASSED" if result['success'] else "✗ FAILED"
            print(
                f"{result['scraper']}: {status} ({result['suppliers_found']} suppliers)")

            if result['errors']:
                for error in result['errors']:
                    print(f"  Error: {error}")

        print(f"\n{'='*70}")

        if failed_tests == 0:
            print("🎉 All tests passed!")
        else:
            print(f"⚠ {failed_tests} test(s) failed. Check logs for details.")

        print(f"{'='*70}\n")

        return failed_tests == 0


def main():
    """Main test execution."""
    print("\n" + "="*70)
    print("SCRAPER REFACTORING TEST SUITE")
    print("="*70)
    print("\nTesting refactored scrapers with BaseScraper pattern")
    print("Product: goalkeeper gloves\n")

    tester = ScraperTester()
    results = []

    # Test configuration
    test_configs = [
        {
            'class': ExportersIndiaScraper,
            'name': 'ExportersIndia',
            'product': 'goalkeeper gloves'
        },
        {
            'class': SeleniumIndiamartScraper,
            'name': 'IndiaMART',
            'product': 'goalkeeper gloves'
        }
    ]

    # Run tests
    for config in test_configs:
        try:
            result = tester.test_scraper(
                scraper_class=config['class'],
                scraper_name=config['name'],
                product_query=config['product']
            )
            results.append(result)
        except KeyboardInterrupt:
            logger.warning("\n⚠ Testing interrupted by user")
            break
        except Exception as e:
            logger.error(f"✗ Unexpected error: {e}")
            results.append({
                'success': False,
                'scraper': config['name'],
                'suppliers_found': 0,
                'suppliers': [],
                'errors': [str(e)]
            })

    # Print summary
    all_passed = tester.print_summary(results)

    # Return appropriate exit code
    return 0 if all_passed else 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠ Tests interrupted by user. Exiting...")
        sys.exit(130)
    except Exception as e:
        logger.error(f"✗ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
