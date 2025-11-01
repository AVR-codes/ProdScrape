# Base Scraper - Quick Reference

## Class Constants

```python
MAX_RETRIES = 3              # Number of retry attempts
RETRY_DELAYS = [1, 2, 4]     # Exponential backoff (seconds)
DEFAULT_TIMEOUT = 10         # Request timeout (seconds)
MIN_DELAY = 2                # Min rate limit delay (seconds)
MAX_DELAY = 5                # Max rate limit delay (seconds)
```

## Key Methods

### HTTP Requests

```python
# Make request with automatic retry and User-Agent rotation
response = self._make_request(url, method='GET', **kwargs)
```

### HTML Parsing

```python
# Parse HTML with error handling
soup = self.parse_html(html_content)
```

### Rate Limiting

```python
# Apply random delay (2-5 seconds)
self._apply_rate_limit()
```

### User-Agent

```python
# Get random User-Agent
user_agent = self._get_random_user_agent()
```

## Abstract Methods (Must Implement)

```python
@abstractmethod
def search_product(self, product_name: str) -> List[Supplier]:
    """Search for product and return suppliers."""
    pass

@abstractmethod
def parse_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """Parse search results from soup."""
    pass
```

## Statistics

```python
stats = scraper.get_statistics()
# Returns:
# {
#     'scraper_name': str,
#     'total_suppliers': int,
#     'total_raw_records': int,
#     'success_rate': float,
#     'suppliers_with_email': int,
#     'suppliers_with_phone': int,
#     'suppliers_with_website': int,
#     'total_requests': int,
#     'failed_requests': int,
#     'average_response_time': float
# }
```

## Minimal Implementation

```python
from src.scrapers.base_scraper import BaseScraper
from typing import List, Dict, Any
from bs4 import BeautifulSoup

class MinimalScraper(BaseScraper):
    def __init__(self):
        super().__init__(scraper_name='minimal')

    def search_product(self, product_name: str) -> List[Supplier]:
        url = f"{self.base_url}/search?q={product_name}"
        response = self._make_request(url)
        if response:
            soup = self.parse_html(response.text)
            if soup:
                return self.parse_results(soup)
        return []

    def parse_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        results = []
        for element in soup.select('.supplier'):
            results.append({
                'company_name': element.select_one('.name').text,
                'email': element.select_one('.email').text,
            })
        return results

# Usage
with MinimalScraper() as scraper:
    suppliers = scraper.search_product('product name')
```

## Error Handling

All methods return `None` or empty list on failure:

```python
response = self._make_request(url)
if response:  # Check for None
    # Process response
    pass

soup = self.parse_html(html)
if soup:  # Check for None
    # Process soup
    pass
```

## Logging Levels

```python
self.logger.debug("Detailed info")     # Debug details
self.logger.info("General info")       # Normal operation
self.logger.warning("Warning msg")     # Non-critical issues
self.logger.error("Error msg")         # Critical errors
```

## Context Manager (Recommended)

```python
# Automatically calls close() on exit
with MyScaper() as scraper:
    results = scraper.search_product('product')
```

## Manual Resource Management

```python
scraper = MyScraper()
try:
    results = scraper.search_product('product')
finally:
    scraper.close()  # Always close!
```
