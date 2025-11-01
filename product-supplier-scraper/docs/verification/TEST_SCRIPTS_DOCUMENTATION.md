# Test Scripts Documentation

## Overview

Two test scripts are provided to validate the refactored scrapers:

1. **test_refactored_scrapers.py** - Comprehensive test suite with detailed validation
2. **test_quick.py** - Quick sanity check for rapid development testing

## Test Scripts

### 1. Comprehensive Test Suite

**File**: `test_refactored_scrapers.py`

**Purpose**: Full validation of refactored scrapers with detailed reporting

**Features**:

- ✅ Tests both ExportersIndia and IndiaMART scrapers
- ✅ Verifies all required fields exist
- ✅ Validates data format and types
- ✅ Prints detailed results (first 2 suppliers from each)
- ✅ Handles errors gracefully with detailed logging
- ✅ Provides comprehensive test summary
- ✅ Returns appropriate exit codes
- ✅ Proper resource cleanup (closes Selenium driver)

**Usage**:

```powershell
python test_refactored_scrapers.py
```

**Expected Output**:

```
======================================================================
SCRAPER REFACTORING TEST SUITE
======================================================================

Testing refactored scrapers with BaseScraper pattern
Product: goalkeeper gloves

======================================================================
Testing ExportersIndia Scraper
======================================================================

Searching for: goalkeeper gloves
Please wait (this may take 10-30 seconds)...

✓ Found 25 suppliers for 'goalkeeper gloves'

Verifying data format...

  Result #1 from ExportersIndia:
    Company: ABC Sports Equipment
    Product: Goalkeeper Gloves
    Location: Jalandhar, Punjab
    Phone: 9876543210
    Email: contact@abcsports.com
    Website: https://www.abcsports.com
    Source: exportersindia

  Result #2 from ExportersIndia:
    Company: XYZ Gloves Ltd
    Product: Professional Goalkeeper Gloves
    Location: Meerut, Uttar Pradesh
    Source: exportersindia

======================================================================
Testing IndiaMART Scraper
======================================================================

Searching for: goalkeeper gloves
Please wait (this may take 10-30 seconds)...

✓ Found 30 suppliers for 'goalkeeper gloves'

Verifying data format...

  Result #1 from IndiaMART:
    Company: Sports Pro India
    Product: Goalkeeper Gloves
    Location: Mumbai, Maharashtra
    Phone: 9123456789
    Source: indiamart

======================================================================
TEST SUMMARY
======================================================================

Tests Run: 2
Successful: 2 ✓
Failed: 0
Total Suppliers Found: 55

ExportersIndia: ✓ PASSED (25 suppliers)
IndiaMART: ✓ PASSED (30 suppliers)

======================================================================
🎉 All tests passed!
======================================================================
```

**Exit Codes**:

- `0` - All tests passed
- `1` - One or more tests failed
- `130` - Interrupted by user (Ctrl+C)

**What It Tests**:

1. **Configuration Loading**

   - Verifies Config() initializes correctly
   - Checks scraper configurations are valid

2. **Scraper Initialization**

   - Tests scraper class instantiation
   - Verifies required methods exist (`search_product`, `parse_results`)

3. **Search Functionality**

   - Executes search for "goalkeeper gloves"
   - Verifies return type is `List[Supplier]`
   - Handles empty results gracefully

4. **Data Validation**

   - Checks all required fields exist:
     - `company_name` (required)
     - `product` (required)
     - `city` (required)
     - `source` (required)
   - Verifies optional fields when present:
     - `state`
     - `phone`
     - `email`
     - `contact_person`
     - `full_address`
     - `website`
     - `raw_description`

5. **Source Verification**

   - ExportersIndia: `source='exportersindia'`
   - IndiaMART: `source='indiamart'`

6. **Error Handling**

   - Catches and logs all exceptions
   - Continues testing even if one scraper fails
   - Provides detailed error messages

7. **Resource Cleanup**
   - Closes Selenium WebDriver after IndiaMART test
   - Prevents memory leaks

### 2. Quick Test Script

**File**: `test_quick.py`

**Purpose**: Rapid sanity check during development

**Features**:

- ✅ Fast execution
- ✅ Minimal output
- ✅ Tests both scrapers
- ✅ Basic validation only
- ✅ Perfect for CI/CD pipelines

**Usage**:

```powershell
python test_quick.py
```

**Expected Output**:

```
🧪 Quick Scraper Tests

============================================================
Testing ExportersIndia Scraper
============================================================
Searching for: goalkeeper gloves

✓ Found 25 suppliers
✓ Source: exportersindia

First result:
  Company: ABC Sports Equipment
  City: Jalandhar
  Product: Goalkeeper Gloves

✓ ExportersIndia test PASSED!

============================================================
Testing IndiaMART Scraper
============================================================
Searching for: goalkeeper gloves
(This uses Selenium, may take longer...)

✓ Found 30 suppliers
✓ Source: indiamart

First result:
  Company: Sports Pro India
  City: Mumbai
  Product: Goalkeeper Gloves

✓ IndiaMART test PASSED!

============================================================
SUMMARY
============================================================
ExportersIndia: ✓ PASSED
IndiaMART: ✓ PASSED

2/2 tests passed
🎉 All tests passed!
```

**Exit Codes**:

- `0` - All tests passed
- `1` - One or more tests failed

## Comparison

| Feature              | Comprehensive     | Quick              |
| -------------------- | ----------------- | ------------------ |
| **Execution Time**   | 30-60 seconds     | 20-40 seconds      |
| **Output Detail**    | Verbose           | Minimal            |
| **Field Validation** | All fields        | Required only      |
| **Error Details**    | Full traceback    | Basic message      |
| **Results Shown**    | First 2 from each | First 1 from each  |
| **Logging**          | Full logging      | Minimal            |
| **Use Case**         | Final validation  | Development        |
| **CI/CD**            | Pre-deployment    | Continuous testing |

## When to Use Which

### Use Comprehensive Test (`test_refactored_scrapers.py`)

- ✅ Before committing code
- ✅ Before deploying to production
- ✅ After refactoring scrapers
- ✅ When debugging data format issues
- ✅ When validating all fields
- ✅ For test reports/documentation

### Use Quick Test (`test_quick.py`)

- ✅ During active development
- ✅ After small code changes
- ✅ In CI/CD pipelines (fast feedback)
- ✅ For basic sanity checks
- ✅ When time is limited
- ✅ For automated testing

## Running Tests

### PowerShell (Windows)

```powershell
# Comprehensive test
python test_refactored_scrapers.py

# Quick test
python test_quick.py

# With verbose logging
$env:LOG_LEVEL="DEBUG"; python test_refactored_scrapers.py

# Check exit code
python test_refactored_scrapers.py
echo "Exit code: $LASTEXITCODE"
```

### Bash (Linux/Mac)

```bash
# Comprehensive test
python test_refactored_scrapers.py

# Quick test
python test_quick.py

# With verbose logging
LOG_LEVEL=DEBUG python test_refactored_scrapers.py

# Check exit code
python test_refactored_scrapers.py
echo "Exit code: $?"
```

## Troubleshooting

### Issue: Import Errors

**Error**:

```
ModuleNotFoundError: No module named 'src'
```

**Solution**:

```powershell
# Ensure you're in the project root
cd c:\Users\anees\Documents\Projects\Webscraper\product-supplier-scraper

# Run from project root
python test_refactored_scrapers.py
```

### Issue: Config Not Found

**Error**:

```
FileNotFoundError: config/scraper_config.yaml
```

**Solution**:
Ensure you're running from project root where `config/` folder exists.

### Issue: Selenium WebDriver Error

**Error**:

```
selenium.common.exceptions.WebDriverException
```

**Solution**:

```powershell
# Install/update ChromeDriver
pip install --upgrade webdriver-manager selenium
```

### Issue: No Results Found

**Warning**:

```
⚠ Found 0 suppliers for 'goalkeeper gloves'
```

**Possible Causes**:

1. Network connectivity issue
2. Website structure changed
3. Rate limiting/IP block
4. CAPTCHA triggered (IndiaMART)

**Debug**:

```powershell
# Check debug HTML files
dir debug_*.html

# View saved HTML
code debug_selenium_indiamart_format1_page1.html
```

### Issue: Tests Timeout

**Symptom**: Tests hang or take too long

**Solution**:

```powershell
# Press Ctrl+C to interrupt
# Check network connection
# Try again with single scraper

# Test just ExportersIndia
python -c "from test_quick import test_exportersindia; test_exportersindia()"

# Test just IndiaMART
python -c "from test_quick import test_indiamart; test_indiamart()"
```

## Customization

### Test Different Products

Edit the test scripts:

```python
# In test_refactored_scrapers.py, line ~230
test_configs = [
    {
        'class': ExportersIndiaScraper,
        'name': 'ExportersIndia',
        'product': 'medical equipment'  # Change here
    },
    # ...
]
```

Or create a custom test:

```python
from src.scrapers.exportersindia_scraper import ExportersIndiaScraper
from src.utils.config import Config

config = Config()
scraper = ExportersIndiaScraper(config)

# Test with your product
suppliers = scraper.search_product("leather goods")
print(f"Found: {len(suppliers)} suppliers")
```

### Test Specific Scraper

```python
# Test only ExportersIndia
python -c "from test_refactored_scrapers import ScraperTester; from src.scrapers.exportersindia_scraper import ExportersIndiaScraper; from src.utils.config import Config; tester = ScraperTester(); result = tester.test_scraper(ExportersIndiaScraper, 'ExportersIndia', 'goalkeeper gloves'); print('Success!' if result['success'] else 'Failed!')"
```

### Add Custom Validation

```python
# In test_refactored_scrapers.py, add to ScraperTester class

def verify_phone_format(self, supplier: Supplier) -> bool:
    """Verify phone number is valid Indian format."""
    if not supplier.phone:
        return True  # Optional field

    import re
    # Indian phone: 10 digits
    pattern = r'^\d{10}$'
    if re.match(pattern, supplier.phone):
        logger.info(f"  ✓ Valid phone format: {supplier.phone}")
        return True
    else:
        logger.warning(f"  ⚠ Invalid phone format: {supplier.phone}")
        return False
```

## Integration with CI/CD

### GitHub Actions

```yaml
# .github/workflows/test-scrapers.yml
name: Test Scrapers

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v2

      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: "3.9"

      - name: Install dependencies
        run: |
          pip install -r requirements.txt

      - name: Run quick tests
        run: |
          python test_quick.py

      - name: Run comprehensive tests
        run: |
          python test_refactored_scrapers.py
```

### Jenkins

```groovy
// Jenkinsfile
pipeline {
    agent any

    stages {
        stage('Test') {
            steps {
                sh 'python test_quick.py'
            }
        }

        stage('Full Test') {
            when {
                branch 'main'
            }
            steps {
                sh 'python test_refactored_scrapers.py'
            }
        }
    }
}
```

## Performance Metrics

### Typical Execution Times

| Scraper        | Quick Test    | Comprehensive Test |
| -------------- | ------------- | ------------------ |
| ExportersIndia | 10-15 sec     | 15-20 sec          |
| IndiaMART      | 15-25 sec     | 20-30 sec          |
| **Total**      | **25-40 sec** | **35-50 sec**      |

_Times vary based on:_

- Network speed
- Website response time
- Number of results
- Rate limiting delays (2-5 seconds between requests)

## Best Practices

1. **Run before committing**

   ```powershell
   python test_refactored_scrapers.py
   git commit -m "Update scrapers"
   ```

2. **Run after pulling changes**

   ```powershell
   git pull
   python test_quick.py
   ```

3. **Test with different products**

   - Medical equipment
   - Leather goods
   - Sports equipment
   - Goalkeeper gloves

4. **Check logs for warnings**

   - Empty fields
   - Invalid formats
   - Network issues

5. **Monitor debug HTML files**
   - Verify page structure
   - Check for CAPTCHAs
   - Identify selector issues

## Success Criteria

A successful test run should show:

✅ **All tests passed** (2/2)  
✅ **Both scrapers found results**  
✅ **All required fields present**  
✅ **Correct source identifiers**  
✅ **No exceptions thrown**  
✅ **Exit code 0**

## Next Steps After Testing

1. ✅ Tests passed → Ready for production
2. ⚠️ Tests failed → Check error messages
3. 📊 Low results → Verify search terms
4. 🐛 Errors → Check logs and debug HTML
5. 🚀 Success → Deploy to production

## Files Created

- `test_refactored_scrapers.py` - Comprehensive test suite
- `test_quick.py` - Quick sanity check
- `TEST_SCRIPTS_DOCUMENTATION.md` - This file

## Related Documentation

- `REFACTORING_QUICK_START.md` - How to use refactored scrapers
- `TESTING_EXPORTERSINDIA.md` - ExportersIndia testing guide
- `TESTING_INDIAMART.md` - IndiaMART testing guide
- `SCRAPER_REFACTORING_SUMMARY.md` - Complete refactoring overview

---

**Created**: October 18, 2024  
**Version**: 1.0  
**Status**: ✅ Ready for use
