# Testing IndiaMART Refactored Scraper

## Quick Test Script

```python
from src.scrapers.selenium_indiamart_scraper import SeleniumIndiaMartScraper
from src.utils.config import Config

# Load configuration
config = Config()

# Initialize scraper
scraper = SeleniumIndiaMartScraper(config)

# Test search
product = "medical equipment"
suppliers = scraper.search_product(product)

print(f"Found {len(suppliers)} suppliers for '{product}'")

# Display results
for supplier in suppliers:
    print(f"\nCompany: {supplier.company_name}")
    print(f"Product: {supplier.product}")
    print(f"Location: {supplier.city}, {supplier.state}")
    print(f"Phone: {supplier.phone}")
    print(f"Email: {supplier.email}")
    print(f"Source: {supplier.source}")
```

## Expected Output

```
INFO - Starting Selenium IndiaMART search for: medical equipment
INFO - Applying rate limit: 3.42 seconds
INFO - Trying Selenium URL format 1/3: https://dir.indiamart.com/search.mp?ss=medical+equipment
INFO - Page loaded successfully
INFO - Successfully retrieved 45023 characters
INFO - Selector '.cardbody' found 25 matches
INFO - Using selector: .cardbody
INFO - Found 25 suppliers for medical equipment

Company: ABC Medical Supplies
Product: Medical Equipment
Location: Mumbai, Maharashtra
Phone: 9876543210
Email: contact@abcmedical.com
Source: indiamart
```

## Verification Points

### 1. Check Standardized Format

```python
# All suppliers should have these fields
assert hasattr(supplier, 'company_name')
assert hasattr(supplier, 'product')
assert hasattr(supplier, 'city')
assert hasattr(supplier, 'source')
assert supplier.source == 'indiamart'
```

### 2. Check Rate Limiting

Look for log messages:

```
INFO - Applying rate limit: X.XX seconds
```

Where X.XX is between 2.00 and 5.00 seconds.

### 3. Check Logging

All log messages should use proper format:

```
2024-10-18 11:30:45 - selenium_indiamart_scraper - INFO - ...
```

No errors like:

```
NameError: name 'logger' is not defined
```

### 4. Check User-Agent Rotation

Look for:

```
DEBUG - Random User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)...
```

### 5. Check Selenium Functionality

```python
# Verify WebDriver is created
assert scraper.driver is not None

# Verify waits are configured
assert scraper.wait is not None

# Check headless mode
assert scraper.headless == True  # or False based on config
```

## Common Issues & Solutions

### Issue: "logger is not defined"

**Solution**: All logger references should use `self.logger`

```python
# ❌ WRONG
logger.info("message")

# ✅ CORRECT
self.logger.info("message")
```

### Issue: No results returned

**Possible Causes**:

1. CAPTCHA detected - Check logs for "CAPTCHA detected"
2. Login prompt - Check logs for "Login prompt detected"
3. Invalid selectors - Check logs for "No supplier elements found"

**Debug**:

```python
# Check debug HTML files
# Look for: debug_selenium_indiamart_format1_page1.html
```

### Issue: WebDriver not starting

**Solution**: Ensure ChromeDriver is installed

```bash
pip install webdriver-manager
```

### Issue: Rate limiting not working

**Check**: Base class method is called

```python
# In search() method:
self._apply_rate_limit()  # Should be present
```

## Performance Testing

### Test Multiple Searches

```python
products = ["medical equipment", "surgical instruments", "hospital furniture"]

for product in products:
    print(f"\nSearching for: {product}")
    suppliers = scraper.search_product(product)
    print(f"Found: {len(suppliers)} suppliers")
```

**Expected**:

- Delays of 2-5 seconds between searches
- Consistent logging format
- No memory leaks (driver cleanup)

### Test Profile Fetching

```python
# Enable profile fetching
config_dict = config.to_dict()
config_dict['scrapers']['indiamart']['fetch_profiles'] = True
config = Config.from_dict(config_dict)

scraper = SeleniumIndiaMartScraper(config)
suppliers = scraper.search_product("medical equipment")

# Check if profiles were fetched
for supplier in suppliers:
    if supplier.contact_person:
        print(f"Profile fetched for: {supplier.company_name}")
```

## Integration Testing

### Test with Scraper Runner

```python
from production_scraper_runner import ScraperRunner

runner = ScraperRunner(config)
results = runner.run_scrapers("medical equipment", ['indiamart'])

print(f"Total suppliers: {len(results['indiamart'])}")
```

### Test Export Functionality

```python
from production_csv_exporter import CSVExporter

exporter = CSVExporter()
suppliers = scraper.search_product("medical equipment")

filename = exporter.export_to_csv(suppliers, "medical_equipment")
print(f"Exported to: {filename}")
```

## Comparison Test (Before vs After)

### Old Method (Deprecated)

```python
# This should still work for backward compatibility
html = scraper.search("medical equipment")
if html:
    soup = BeautifulSoup(html, 'html.parser')
    results = scraper.parse_listing_page(html)
```

### New Method (Recommended)

```python
# This is the new standardized way
suppliers = scraper.search_product("medical equipment")
```

**Both should return same data**, but new method:

- Uses standardized format
- Has better error handling
- Includes source='indiamart'
- Returns Supplier objects directly

## Unit Tests

### Test 1: Basic Initialization

```python
def test_initialization():
    config = Config()
    scraper = SeleniumIndiaMartScraper(config)

    assert scraper.logger is not None
    assert scraper.config is not None
    assert hasattr(scraper, '_apply_rate_limit')
    assert hasattr(scraper, '_get_random_user_agent')
```

### Test 2: Search Product

```python
def test_search_product():
    config = Config()
    scraper = SeleniumIndiaMartScraper(config)

    suppliers = scraper.search_product("test product")

    assert isinstance(suppliers, list)
    if suppliers:
        assert all(s.source == 'indiamart' for s in suppliers)
```

### Test 3: Parse Results

```python
def test_parse_results():
    from bs4 import BeautifulSoup

    html = "<html>...</html>"  # Sample HTML
    soup = BeautifulSoup(html, 'html.parser')

    scraper = SeleniumIndiaMartScraper(Config())
    results = scraper.parse_results(soup)

    assert isinstance(results, list)
    if results:
        assert 'company_name' in results[0]
        assert 'source' in results[0]
        assert results[0]['source'] == 'indiamart'
```

### Test 4: Rate Limiting

```python
import time

def test_rate_limiting():
    config = Config()
    scraper = SeleniumIndiaMartScraper(config)

    start = time.time()
    scraper._apply_rate_limit()
    elapsed = time.time() - start

    assert 2.0 <= elapsed <= 5.5  # Allow small margin
```

## Regression Testing

Test these scenarios that should still work:

1. ✅ Headless mode configuration
2. ✅ Profile fetching with fetch_profiles=True
3. ✅ Email filtering (@indiamart.com excluded)
4. ✅ Phone number validation (Indian numbers only)
5. ✅ Multiple URL format attempts on failure
6. ✅ CAPTCHA detection
7. ✅ Login prompt detection
8. ✅ Debug HTML file saving
9. ✅ Contact person extraction
10. ✅ Address parsing with city/state

## Clean-up After Testing

```python
# Always close driver after testing
scraper._close_driver()

# Or use context manager (if implemented)
with SeleniumIndiaMartScraper(config) as scraper:
    suppliers = scraper.search_product("medical equipment")
# Driver auto-closes when exiting context
```

## Success Criteria

✅ No "logger is not defined" errors  
✅ Rate limiting works (2-5 second delays)  
✅ All suppliers have source='indiamart'  
✅ Selenium WebDriver initializes correctly  
✅ Search results are parsed correctly  
✅ Backward compatibility maintained  
✅ Logging format is consistent  
✅ No memory leaks (driver cleanup)  
✅ User-Agent rotation works  
✅ Profile fetching works (if enabled)

## Next Steps After Testing

1. Update `production_scraper_runner.py` if needed
2. Update any integration tests
3. Document any new configuration options
4. Create user guide for new methods
5. Archive old documentation (if deprecated)
