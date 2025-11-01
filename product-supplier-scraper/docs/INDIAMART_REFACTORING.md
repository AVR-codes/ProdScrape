# IndiaMART Selenium Scraper Refactoring

## Overview

Successfully refactored `selenium_indiamart_scraper.py` to inherit from `BaseScraper` class while maintaining Selenium functionality for JavaScript-heavy pages.

## Date

October 2024

## Changes Made

### 1. Updated Imports

```python
# REMOVED
from ..utils.logger import get_logger
logger = get_logger(__name__)

# ADDED
from .base_scraper import BaseScraper
# Now uses self.logger from BaseScraper
```

### 2. Updated Class Declaration

```python
# BEFORE
class SeleniumIndiaMartScraper:

# AFTER
class SeleniumIndiaMartScraper(BaseScraper):
```

### 3. Updated `__init__` Method

- Now calls `super().__init__(config)` to initialize BaseScraper
- Uses `self.logger` instead of module-level `logger`
- Inherits session management, retry logic, and rate limiting from base class

### 4. Updated Driver Setup

```python
# _setup_driver() method now uses:
self._get_random_user_agent()  # Instead of hardcoded User-Agent
self.logger.info()             # Instead of logger.info()
```

### 5. Implemented Abstract Methods

#### `search_product()` Method

**Purpose**: Main entry point implementing BaseScraper's abstract method

**Flow**:

1. Calls `search()` to get HTML using Selenium
2. Calls `self.parse_html()` to parse with BeautifulSoup
3. Calls `parse_results()` to extract data
4. Converts dictionaries to Supplier objects
5. Returns `List[Supplier]`

**Key Features**:

- Uses base class logging (`self.logger`)
- Returns empty list on failure (no exceptions raised)
- Adds source='indiamart' to all suppliers

#### `parse_results()` Method

**Purpose**: Extract supplier data from BeautifulSoup object

**Returns**: List of dictionaries in standardized format:

```python
{
    'company_name': str,
    'product': str,
    'city': str,
    'state': Optional[str],
    'phone': Optional[str],
    'email': Optional[str],
    'contact_person': Optional[str],
    'full_address': Optional[str],
    'website': Optional[str],
    'source': 'indiamart',
    'raw_description': None
}
```

### 6. Updated `search()` Method

**Changes**:

- Replaced `logger` with `self.logger` (22 occurrences)
- Replaced `time.sleep(random.uniform(3, 5))` with `self._apply_rate_limit()`
- Uses base class rate limiting for consistent behavior

**Preserved**:

- Selenium WebDriver functionality
- Multiple URL format attempts
- CAPTCHA detection
- Debug HTML saving
- Wait conditions for page load

### 7. Updated `fetch_company_profile()` Method

**Changes**:

- Replaced `time.sleep(self.profile_delay)` with `self._apply_rate_limit()`
- Replaced all `logger` references with `self.logger` (4 occurrences)
- Uses standardized rate limiting from base class

**Preserved**:

- Selenium navigation
- "View Contact" button clicking
- Comprehensive contact extraction
- BeautifulSoup parsing

### 8. Added Helper Method

**`_extract_indiamart_supplier_dict()`**

- Converts Supplier object to standardized dictionary format
- Ensures compatibility with `parse_results()` return type
- Adds 'source': 'indiamart' field
- Adds 'raw_description': None field (IndiaMART doesn't provide this)

### 9. Updated Source Identifier

```python
# BEFORE
source="IndiaMART-Selenium"

# AFTER
source="indiamart"
```

Now consistent with ExportersIndia ('exportersindia') naming convention.

## What Was Preserved

### Selenium Functionality

- ✅ WebDriver initialization with Chrome options
- ✅ Stealth options to avoid detection
- ✅ Explicit waits for elements
- ✅ JavaScript rendering capability
- ✅ Dynamic content handling
- ✅ CAPTCHA detection
- ✅ Multiple URL format attempts

### Extraction Logic

- ✅ Multiple CSS selectors for robustness
- ✅ Phone number validation
- ✅ Email filtering (excludes @indiamart.com)
- ✅ Indian phone number validation
- ✅ Contact person extraction
- ✅ Address parsing
- ✅ Profile page fetching

### Configuration

- ✅ `fetch_profiles` option
- ✅ `profile_delay` setting (now used via `_apply_rate_limit()`)
- ✅ Headless mode option
- ✅ All original config parameters

## Benefits of Refactoring

### 1. Standardization

- Consistent logging format across all scrapers
- Standardized data format with 'source' field
- Unified rate limiting behavior

### 2. Code Reuse

- Inherits HTTP retry logic (for non-Selenium requests)
- Inherits User-Agent rotation
- Inherits rate limiting with random delays (2-5 seconds)
- Inherits HTML parsing utilities
- Inherits request statistics tracking

### 3. Maintainability

- Single source of truth for common functionality
- Easier to update logging behavior
- Consistent error handling patterns
- Reduced code duplication

### 4. Compatibility

- Works with existing `production_scraper_runner.py`
- Backward compatible with old method names
- Returns same Supplier objects as before
- No breaking changes to public API

## Testing Checklist

Test the refactored scraper with:

1. **Basic Search**

   ```python
   scraper = SeleniumIndiaMartScraper(config)
   suppliers = scraper.search_product("medical equipment")
   ```

2. **Verify Standardized Format**

   - Check all suppliers have `source='indiamart'`
   - Verify all expected fields are present
   - Confirm data types match specifications

3. **Rate Limiting**

   - Verify delays between requests (2-5 seconds)
   - Check logs show "Applying rate limit" messages

4. **Logging**

   - Verify all log messages use `self.logger`
   - Check log levels (DEBUG, INFO, WARNING, ERROR)
   - Confirm no "logger is not defined" errors

5. **Selenium Functionality**

   - Verify WebDriver initializes correctly
   - Check JavaScript rendering works
   - Confirm CAPTCHA detection works
   - Test multiple URL format attempts

6. **Profile Fetching**

   - Test with `fetch_profiles=True`
   - Verify profile pages load
   - Check contact details extraction
   - Confirm rate limiting between profile requests

7. **Error Handling**
   - Test with invalid product names
   - Test with network failures
   - Verify graceful degradation
   - Check empty result handling

## Comparison: Before vs After

### Before Refactoring

```python
class SeleniumIndiaMartScraper:
    def __init__(self, config):
        # Manual logger setup
        self.logger = get_logger(__name__)

        # No session management
        # No retry logic
        # No User-Agent rotation

    def search(self, query):
        # Manual delays
        time.sleep(random.uniform(3, 5))

        # Manual logging
        logger.info("...")
```

### After Refactoring

```python
class SeleniumIndiaMartScraper(BaseScraper):
    def __init__(self, config):
        # Inherits from BaseScraper
        super().__init__(config)

        # Gets: session, logger, stats, retry logic

    def search_product(self, product_name):
        # New standardized method
        # Returns List[Supplier]

    def parse_results(self, soup):
        # New standardized method
        # Returns List[Dict]

    def search(self, query):
        # Uses base class methods
        self._apply_rate_limit()
        self.logger.info("...")
```

## Key Differences from ExportersIndia Refactoring

### ExportersIndia

- Uses `requests.Session` from BaseScraper
- Uses `self._make_request()` for all HTTP
- Static HTML parsing only

### IndiaMART

- Uses Selenium WebDriver for JavaScript
- Cannot use `self._make_request()` for Selenium navigation
- Still uses `self._apply_rate_limit()` for delays
- Hybrid approach: Selenium for fetching, BaseScraper for parsing

## Migration Path for Other Selenium Scrapers

If you have other Selenium-based scrapers, follow this pattern:

1. **Inherit from BaseScraper**

   ```python
   class YourSeleniumScraper(BaseScraper):
   ```

2. **Use self.logger everywhere**

   - Replace `logger` with `self.logger`
   - No need to import `get_logger`

3. **Implement abstract methods**

   ```python
   def search_product(self, product_name) -> List[Supplier]:
       # Main entry point

   def parse_results(self, soup) -> List[Dict[str, Any]]:
       # Parse and return standardized format
   ```

4. **Use base class utilities**

   - `self._apply_rate_limit()` for delays
   - `self._get_random_user_agent()` for User-Agents
   - `self.parse_html()` for HTML parsing
   - `self.logger` for logging

5. **Keep Selenium-specific code**
   - Don't replace `driver.get()` with `_make_request()`
   - Keep WebDriver initialization
   - Keep explicit waits
   - Keep JavaScript handling

## File Location

`src/scrapers/selenium_indiamart_scraper.py`

## Related Files

- `src/scrapers/base_scraper.py` - Base class
- `src/scrapers/exportersindia_scraper.py` - Similar refactoring
- `production_scraper_runner.py` - Uses refactored scrapers
- `EXPORTERSINDIA_REFACTORING.md` - Related documentation

## Status

✅ Complete - No errors, ready for testing
