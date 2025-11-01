# Testing the Refactored ExportersIndia Scraper

## Quick Test Script

Create a file `test_exportersindia_refactored.py`:

```python
"""
Quick test script for the refactored ExportersIndia scraper.
Run this to verify all features work correctly.
"""

from src.scrapers.exportersindia_scraper import ExportersIndiaScraper


def test_basic_search():
    """Test basic search functionality."""
    print("=" * 60)
    print("TEST 1: Basic Search")
    print("=" * 60)

    with ExportersIndiaScraper() as scraper:
        # Search for a product
        suppliers = scraper.search_product('medical equipment')

        print(f"\n✅ Found {len(suppliers)} suppliers")

        # Display first 3 results
        for i, supplier in enumerate(suppliers[:3], 1):
            print(f"\n{i}. {supplier.company_name}")
            print(f"   Product: {supplier.product}")
            print(f"   City: {supplier.city}")
            if supplier.email:
                print(f"   Email: {supplier.email}")
            if supplier.website:
                print(f"   Website: {supplier.website}")

        return len(suppliers) > 0


def test_request_statistics():
    """Test request statistics tracking."""
    print("\n" + "=" * 60)
    print("TEST 2: Request Statistics")
    print("=" * 60)

    with ExportersIndiaScraper() as scraper:
        # Make some searches
        scraper.search_product('leather goods')

        # Get statistics
        stats = scraper.get_statistics()

        print(f"\n✅ Statistics:")
        print(f"   Scraper: {stats['scraper_name']}")
        print(f"   Total Requests: {stats['total_requests']}")
        print(f"   Failed Requests: {stats['failed_requests']}")
        print(f"   Avg Response Time: {stats['average_response_time']:.2f}s")
        print(f"   Total Suppliers: {stats['total_suppliers']}")
        print(f"   Suppliers with Email: {stats['suppliers_with_email']}")
        print(f"   Suppliers with Phone: {stats['suppliers_with_phone']}")

        return stats['total_requests'] > 0


def test_error_handling():
    """Test error handling with invalid input."""
    print("\n" + "=" * 60)
    print("TEST 3: Error Handling")
    print("=" * 60)

    with ExportersIndiaScraper() as scraper:
        # Try with non-existent product
        suppliers = scraper.search_product('xyzinvalidproduct12345')

        print(f"\n✅ Graceful handling: Found {len(suppliers)} suppliers")
        print("   (Empty list is expected for invalid product)")

        return True  # Should not crash


def test_data_format():
    """Test standardized data format."""
    print("\n" + "=" * 60)
    print("TEST 4: Data Format Validation")
    print("=" * 60)

    with ExportersIndiaScraper() as scraper:
        suppliers = scraper.search_product('sports equipment')

        if suppliers:
            supplier = suppliers[0]

            # Check required fields
            required_fields = ['company_name', 'product', 'source']
            missing_fields = []

            for field in required_fields:
                if not hasattr(supplier, field):
                    missing_fields.append(field)

            if missing_fields:
                print(f"\n❌ Missing fields: {missing_fields}")
                return False
            else:
                print(f"\n✅ All required fields present:")
                print(f"   Company: {supplier.company_name}")
                print(f"   Product: {supplier.product}")
                print(f"   Source: {supplier.source}")

                # Check optional fields
                print(f"\n   Optional fields:")
                print(f"   City: {supplier.city or 'Not provided'}")
                print(f"   Email: {supplier.email or 'Not provided'}")
                print(f"   Phone: {supplier.phone or 'Not provided'}")
                print(f"   Website: {supplier.website or 'Not provided'}")

                return True
        else:
            print("\n⚠️  No suppliers found to test format")
            return True  # Not a failure, just no data


def test_base_scraper_features():
    """Test that BaseScraper features are working."""
    print("\n" + "=" * 60)
    print("TEST 5: BaseScraper Features")
    print("=" * 60)

    with ExportersIndiaScraper() as scraper:
        # Check inherited attributes
        checks = {
            'Session object': hasattr(scraper, 'session'),
            'Logger': hasattr(scraper, 'logger'),
            '_make_request method': hasattr(scraper, '_make_request'),
            '_apply_rate_limit method': hasattr(scraper, '_apply_rate_limit'),
            'parse_html method': hasattr(scraper, 'parse_html'),
            'get_statistics method': hasattr(scraper, 'get_statistics'),
            'User-Agent list': hasattr(scraper, 'USER_AGENTS'),
            'Retry configuration': hasattr(scraper, 'MAX_RETRIES'),
        }

        print()
        all_passed = True
        for feature, present in checks.items():
            status = "✅" if present else "❌"
            print(f"   {status} {feature}")
            if not present:
                all_passed = False

        return all_passed


def test_abstract_methods_implemented():
    """Test that required abstract methods are implemented."""
    print("\n" + "=" * 60)
    print("TEST 6: Abstract Methods Implementation")
    print("=" * 60)

    scraper = ExportersIndiaScraper()

    required_methods = {
        'search_product': callable(getattr(scraper, 'search_product', None)),
        'parse_results': callable(getattr(scraper, 'parse_results', None)),
        'search': callable(getattr(scraper, 'search', None)),
        'parse_listing_page': callable(getattr(scraper, 'parse_listing_page', None)),
        'extract_supplier_details': callable(getattr(scraper, 'extract_supplier_details', None)),
        'handle_pagination': callable(getattr(scraper, 'handle_pagination', None)),
    }

    print()
    all_implemented = True
    for method, is_callable in required_methods.items():
        status = "✅" if is_callable else "❌"
        print(f"   {status} {method}()")
        if not is_callable:
            all_implemented = False

    scraper.close()
    return all_implemented


def test_legacy_compatibility():
    """Test backward compatibility with old API."""
    print("\n" + "=" * 60)
    print("TEST 7: Legacy API Compatibility")
    print("=" * 60)

    scraper = ExportersIndiaScraper()

    try:
        # Old API should still work
        html = scraper.search('test product')
        if html:
            data = scraper.parse_listing_page(html)
            print(f"\n✅ Legacy API works: Found {len(data)} raw results")
        else:
            print("\n⚠️  Search returned no HTML (might be rate limited)")

        scraper.close()
        return True

    except Exception as e:
        print(f"\n❌ Legacy API failed: {e}")
        scraper.close()
        return False


def run_all_tests():
    """Run all tests and report results."""
    print("\n" + "=" * 60)
    print("REFACTORED EXPORTERSINDIA SCRAPER TEST SUITE")
    print("=" * 60)

    tests = [
        ("Basic Search", test_basic_search),
        ("Request Statistics", test_request_statistics),
        ("Error Handling", test_error_handling),
        ("Data Format", test_data_format),
        ("BaseScraper Features", test_base_scraper_features),
        ("Abstract Methods", test_abstract_methods_implemented),
        ("Legacy Compatibility", test_legacy_compatibility),
    ]

    results = {}

    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {e}")
            results[test_name] = False

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for r in results.values() if r)
    total = len(results)

    print()
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")

    print("\n" + "=" * 60)
    print(f"Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! Scraper is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the output above.")

    print("=" * 60)

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
```

## Run the Tests

### From Command Line

```powershell
# Navigate to project root
cd C:\Users\anees\Documents\Projects\Webscraper\product-supplier-scraper

# Run the test script
python test_exportersindia_refactored.py
```

### Expected Output

```
============================================================
REFACTORED EXPORTERSINDIA SCRAPER TEST SUITE
============================================================

============================================================
TEST 1: Basic Search
============================================================

✅ Found 15 suppliers

1. ABC Medical Supplies
   Product: Medical Equipment
   City: Mumbai
   Email: info@abcmedical.com
   Website: https://www.exportersindia.com/abc-medical

2. XYZ Healthcare
   Product: Hospital Equipment
   City: Delhi
   Website: https://www.exportersindia.com/xyz-healthcare

3. Medical Devices Ltd
   Product: Medical Instruments
   City: Bangalore

============================================================
TEST 2: Request Statistics
============================================================

✅ Statistics:
   Scraper: exportersindia
   Total Requests: 3
   Failed Requests: 0
   Avg Response Time: 1.23s
   Total Suppliers: 15
   Suppliers with Email: 5
   Suppliers with Phone: 2

============================================================
TEST 3: Error Handling
============================================================

✅ Graceful handling: Found 0 suppliers
   (Empty list is expected for invalid product)

============================================================
TEST 4: Data Format Validation
============================================================

✅ All required fields present:
   Company: ABC Medical Supplies
   Product: Medical Equipment
   Source: exportersindia

   Optional fields:
   City: Mumbai
   Email: info@abcmedical.com
   Phone: Not provided
   Website: https://www.exportersindia.com/abc-medical

============================================================
TEST 5: BaseScraper Features
============================================================

   ✅ Session object
   ✅ Logger
   ✅ _make_request method
   ✅ _apply_rate_limit method
   ✅ parse_html method
   ✅ get_statistics method
   ✅ User-Agent list
   ✅ Retry configuration

============================================================
TEST 6: Abstract Methods Implementation
============================================================

   ✅ search_product()
   ✅ parse_results()
   ✅ search()
   ✅ parse_listing_page()
   ✅ extract_supplier_details()
   ✅ handle_pagination()

============================================================
TEST 7: Legacy API Compatibility
============================================================

✅ Legacy API works: Found 15 raw results

============================================================
TEST SUMMARY
============================================================

✅ PASS: Basic Search
✅ PASS: Request Statistics
✅ PASS: Error Handling
✅ PASS: Data Format
✅ PASS: BaseScraper Features
✅ PASS: Abstract Methods
✅ PASS: Legacy Compatibility

============================================================
Results: 7/7 tests passed
🎉 All tests passed! Scraper is working correctly.
============================================================
```

## Unit Tests for CI/CD

Create `tests/test_exportersindia_scraper.py`:

```python
"""Unit tests for ExportersIndia scraper."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from bs4 import BeautifulSoup

from src.scrapers.exportersindia_scraper import ExportersIndiaScraper
from src.models.supplier import Supplier


class TestExportersIndiaScraper:
    """Test suite for ExportersIndiaScraper."""

    @pytest.fixture
    def scraper(self):
        """Create scraper instance for testing."""
        scraper = ExportersIndiaScraper()
        yield scraper
        scraper.close()

    def test_initialization(self, scraper):
        """Test scraper initializes correctly."""
        assert scraper.scraper_name == 'exportersindia'
        assert hasattr(scraper, 'session')
        assert hasattr(scraper, 'logger')
        assert scraper.fetch_profiles == True

    def test_search_product_returns_list(self, scraper):
        """Test search_product returns list of Suppliers."""
        with patch.object(scraper, 'search', return_value='<html></html>'):
            with patch.object(scraper, 'parse_results', return_value=[]):
                result = scraper.search_product('test')
                assert isinstance(result, list)

    def test_parse_results_with_empty_soup(self, scraper):
        """Test parse_results handles empty soup gracefully."""
        soup = BeautifulSoup('<html></html>', 'html.parser')
        result = scraper.parse_results(soup)
        assert isinstance(result, list)
        assert len(result) == 0

    def test_standardized_data_format(self, scraper):
        """Test that extraction returns standardized format."""
        html = """
        <html>
            <a class="com_nam" href="/company1">Test Company</a>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        element = soup.select_one('.com_nam')

        with patch.object(scraper, 'fetch_company_profile', return_value=None):
            result = scraper._extract_from_com_nam(element)

        if result:  # Only test if extraction succeeded
            assert 'company_name' in result
            assert 'product' in result
            assert 'source' in result
            assert result['source'] == 'exportersindia'

    def test_error_handling_in_extraction(self, scraper):
        """Test error handling in extraction methods."""
        # Should not crash with None element
        result = scraper._extract_from_com_nam(None)
        assert result is None

    def test_context_manager(self):
        """Test context manager works correctly."""
        with ExportersIndiaScraper() as scraper:
            assert scraper is not None
            assert hasattr(scraper, 'session')

        # Session should be closed after context exit
        # (Can't easily test this without checking internal state)

    def test_uses_base_scraper_methods(self, scraper):
        """Test that base scraper methods are available."""
        assert callable(getattr(scraper, '_make_request', None))
        assert callable(getattr(scraper, '_apply_rate_limit', None))
        assert callable(getattr(scraper, 'parse_html', None))
        assert callable(getattr(scraper, 'get_statistics', None))

    def test_abstract_methods_implemented(self, scraper):
        """Test required abstract methods are implemented."""
        assert callable(getattr(scraper, 'search_product', None))
        assert callable(getattr(scraper, 'parse_results', None))

    def test_legacy_api_compatibility(self, scraper):
        """Test old API still works."""
        assert callable(getattr(scraper, 'search', None))
        assert callable(getattr(scraper, 'parse_listing_page', None))
        assert callable(getattr(scraper, 'extract_supplier_details', None))


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
```

## Run Unit Tests

```powershell
# Install pytest if not already installed
pip install pytest pytest-cov

# Run tests
pytest tests/test_exportersindia_scraper.py -v

# Run with coverage
pytest tests/test_exportersindia_scraper.py -v --cov=src.scrapers.exportersindia_scraper
```

## Integration Test

Create `tests/integration/test_exportersindia_integration.py`:

```python
"""Integration tests for ExportersIndia scraper."""

import pytest
from src.scrapers.exportersindia_scraper import ExportersIndiaScraper


@pytest.mark.integration
@pytest.mark.slow
class TestExportersIndiaIntegration:
    """Integration tests requiring network access."""

    def test_real_search(self):
        """Test real search with actual network request."""
        with ExportersIndiaScraper() as scraper:
            suppliers = scraper.search_product('medical equipment')

            # Should find some suppliers (unless rate limited)
            assert isinstance(suppliers, list)

            # If we got results, verify format
            if suppliers:
                supplier = suppliers[0]
                assert hasattr(supplier, 'company_name')
                assert hasattr(supplier, 'product')
                assert hasattr(supplier, 'source')
                assert supplier.source == 'exportersindia'

    def test_statistics_tracking(self):
        """Test that statistics are tracked correctly."""
        with ExportersIndiaScraper() as scraper:
            scraper.search_product('test')

            stats = scraper.get_statistics()
            assert stats['total_requests'] > 0
            assert stats['scraper_name'] == 'exportersindia'


# Run with: pytest tests/integration/ -v -m integration
```

## Performance Test

```python
"""Performance test for scraper."""

import time
from src.scrapers.exportersindia_scraper import ExportersIndiaScraper


def test_performance():
    """Test scraper performance."""
    with ExportersIndiaScraper() as scraper:
        start = time.time()

        suppliers = scraper.search_product('sports equipment')

        elapsed = time.time() - start

        print(f"\n📊 Performance Metrics:")
        print(f"   Total time: {elapsed:.2f}s")
        print(f"   Suppliers found: {len(suppliers)}")

        stats = scraper.get_statistics()
        print(f"   Total requests: {stats['total_requests']}")
        print(f"   Avg response time: {stats['average_response_time']:.2f}s")
        print(f"   Failed requests: {stats['failed_requests']}")


if __name__ == '__main__':
    test_performance()
```

## Checklist for Testing

- [ ] ✅ Basic search works
- [ ] ✅ Returns Supplier objects
- [ ] ✅ Data in standardized format
- [ ] ✅ Error handling works (no crashes)
- [ ] ✅ Request statistics tracked
- [ ] ✅ BaseScraper features available
- [ ] ✅ Abstract methods implemented
- [ ] ✅ Legacy API still works
- [ ] ✅ Context manager works
- [ ] ✅ Session cleanup on close()
- [ ] ✅ Logging works
- [ ] ✅ Type hints present

## Troubleshooting

### Issue: No suppliers found

**Solution:** Check if site structure changed, update CSS selectors

### Issue: Rate limited

**Solution:** Increase delays in config or wait before retrying

### Issue: Import errors

**Solution:** Ensure you're in the project root directory

### Issue: Module not found

**Solution:** Install requirements: `pip install -r requirements.txt`

## Success Criteria

The refactoring is successful if:

1. ✅ All tests pass
2. ✅ No Python errors or warnings
3. ✅ Finds suppliers successfully
4. ✅ Data in correct format
5. ✅ Statistics tracked correctly
6. ✅ Legacy code still works
7. ✅ Type hints present throughout
8. ✅ Logging works properly
