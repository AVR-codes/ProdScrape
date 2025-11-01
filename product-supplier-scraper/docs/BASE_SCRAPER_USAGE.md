# Base Scraper Class - Usage Guide

## Overview

The enhanced `BaseScraper` class provides a robust foundation for building web scrapers with the following features:

### Key Features

1. **HTTP Request Management**

   - Uses `requests.Session()` for connection pooling
   - Default timeout of 10 seconds
   - Automatic retry with exponential backoff (3 attempts: 1s, 2s, 4s delays)
   - Comprehensive exception handling (Timeout, ConnectionError, HTTPError)

2. **Rate Limiting**

   - Random delay between requests (2-5 seconds)
   - Mimics human behavior to avoid detection

3. **User-Agent Rotation**

   - Rotates between 5 different realistic browser User-Agent headers
   - Helps avoid bot detection

4. **Comprehensive Logging**

   - Logs every request with URL, status code, and response time
   - Logs errors with full traceback
   - Tracks request statistics (total, failed, average response time)

5. **HTML Parsing**

   - Built-in BeautifulSoup4 parsing method
   - Returns None if parsing fails
   - Error handling included

6. **Abstract Methods**
   - `search_product(product_name)` - Must be implemented by child classes
   - `parse_results(soup)` - Must be implemented by child classes
   - `search(product_query)` - Legacy method (kept for backward compatibility)

## Usage Example

```python
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from src.scrapers.base_scraper import BaseScraper
from src.models import Supplier

class CustomScraper(BaseScraper):
    """Custom scraper implementation."""

    def __init__(self):
        super().__init__(scraper_name='custom_scraper')

    def search_product(self, product_name: str) -> List[Supplier]:
        """
        Search for a product and return suppliers.

        Args:
            product_name: Name of the product to search for

        Returns:
            List of Supplier objects
        """
        # Build search URL
        search_url = f"{self.base_url}/search?q={product_name}"

        # Make request using built-in method with retry logic
        response = self._make_request(search_url)

        if not response:
            self.logger.error(f"Failed to search for {product_name}")
            return []

        # Parse HTML using built-in method
        soup = self.parse_html(response.text)

        if not soup:
            self.logger.error("Failed to parse HTML")
            return []

        # Parse results
        raw_data = self.parse_results(soup)

        # Convert to Supplier objects
        suppliers = []
        for data in raw_data:
            supplier = Supplier(
                company_name=data.get('company_name'),
                email=data.get('email'),
                phone=data.get('phone'),
                website=data.get('website'),
                address=data.get('address'),
                product=product_name,
                source=self.scraper_name
            )
            suppliers.append(supplier)

        return suppliers

    def parse_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """
        Parse search results from BeautifulSoup object.

        Args:
            soup: BeautifulSoup object containing search results

        Returns:
            List of dictionaries containing raw supplier data
        """
        results = []

        # Find all supplier elements (adjust selector as needed)
        supplier_elements = soup.select('.supplier-card')

        for element in supplier_elements:
            try:
                data = {
                    'company_name': element.select_one('.company-name').text.strip(),
                    'email': element.select_one('.email').text.strip(),
                    'phone': element.select_one('.phone').text.strip(),
                    'website': element.select_one('.website')['href'],
                    'address': element.select_one('.address').text.strip(),
                }
                results.append(data)
            except Exception as e:
                self.logger.error(f"Error parsing supplier element: {e}")
                continue

        return results

    # Legacy methods (required for backward compatibility)
    def search(self, product_query: str) -> Optional[str]:
        """Legacy search method - delegates to search_product."""
        suppliers = self.search_product(product_query)
        return None  # Not used in new implementation

    def parse_listing_page(self, html: str) -> List[Dict[str, Any]]:
        """Legacy parsing method."""
        soup = self.parse_html(html)
        if soup:
            return self.parse_results(soup)
        return []

    def extract_supplier_details(self, element) -> Dict[str, Any]:
        """Extract details from single element."""
        return {
            'company_name': element.select_one('.company-name').text.strip(),
            'email': element.select_one('.email').text.strip(),
        }

    def handle_pagination(self, soup: BeautifulSoup) -> Optional[str]:
        """Handle pagination."""
        next_button = soup.select_one('a.next-page')
        if next_button and 'href' in next_button.attrs:
            return next_button['href']
        return None


# Usage
if __name__ == '__main__':
    # Use as context manager (recommended)
    with CustomScraper() as scraper:
        suppliers = scraper.search_product('medical equipment')

        print(f"Found {len(suppliers)} suppliers")

        # Get statistics
        stats = scraper.get_statistics()
        print(f"Statistics: {stats}")

    # Or use manually
    scraper = CustomScraper()
    try:
        suppliers = scraper.search_product('leather goods')
        print(f"Found {len(suppliers)} suppliers")
    finally:
        scraper.close()  # Always close to cleanup resources
```

## Configuration

The base scraper can be configured via `config/scraper_config.yaml`:

```yaml
custom_scraper:
  enabled: true
  base_url: "https://example.com"
  search_endpoint: "/search"
  rate_limit: 2 # Minimum delay between requests
  selectors:
    company_name: ".company-name"
    email: ".email"
    phone: ".phone"
  pagination:
    enabled: true
    max_pages: 10
```

## Built-in Features You Can Use

### 1. Making Requests with Retry Logic

```python
# The _make_request method handles everything:
response = self._make_request(url, method='GET')

# With custom headers
response = self._make_request(
    url,
    method='POST',
    headers={'Custom-Header': 'value'},
    data={'key': 'value'}
)
```

### 2. Rate Limiting

```python
# Automatically applied between requests
self._apply_rate_limit()  # Sleeps 2-5 seconds randomly
```

### 3. User-Agent Rotation

```python
# Automatically rotated on each request
user_agent = self._get_random_user_agent()
```

### 4. HTML Parsing

```python
# Parse HTML with error handling
soup = self.parse_html(html_content)
if soup:
    # Process soup object
    pass
```

### 5. Statistics Tracking

```python
stats = scraper.get_statistics()
# Returns:
# {
#     'scraper_name': 'custom_scraper',
#     'total_suppliers': 50,
#     'total_raw_records': 55,
#     'success_rate': 0.909,
#     'suppliers_with_email': 45,
#     'suppliers_with_phone': 48,
#     'suppliers_with_website': 40,
#     'total_requests': 10,
#     'failed_requests': 1,
#     'average_response_time': 1.23
# }
```

## Error Handling

The base scraper handles common errors automatically:

- **Timeout**: Retries with exponential backoff
- **ConnectionError**: Retries with exponential backoff
- **HTTPError**: Retries with exponential backoff
- **RequestException**: Logs and retries
- **Parsing errors**: Returns None, logs error

All errors are logged with full tracebacks for debugging.

## Constants You Can Override

```python
class CustomScraper(BaseScraper):
    # Override these in your subclass if needed
    MAX_RETRIES = 5  # Default: 3
    RETRY_DELAYS = [1, 2, 4, 8, 16]  # Default: [1, 2, 4]
    DEFAULT_TIMEOUT = 15  # Default: 10
    MIN_DELAY = 3  # Default: 2
    MAX_DELAY = 7  # Default: 5
```

## Best Practices

1. **Always use context manager**: Ensures proper cleanup

   ```python
   with CustomScraper() as scraper:
       # Your code here
       pass
   ```

2. **Check for None**: Methods return None on failure

   ```python
   response = self._make_request(url)
   if response:
       # Process response
       pass
   ```

3. **Log appropriately**: Use self.logger at different levels

   ```python
   self.logger.info("General information")
   self.logger.debug("Detailed debugging info")
   self.logger.warning("Warning messages")
   self.logger.error("Error messages")
   ```

4. **Handle exceptions in parse methods**: Always wrap parsing in try-except
   ```python
   try:
       data = element.select_one('.field').text.strip()
   except Exception as e:
       self.logger.error(f"Error parsing field: {e}")
       data = ""
   ```

## Type Hints

The base scraper uses comprehensive type hints:

```python
from typing import List, Dict, Optional, Any
from bs4 import BeautifulSoup
import requests

def _make_request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
    ...

def parse_html(self, html_content: str) -> Optional[BeautifulSoup]:
    ...

def search_product(self, product_name: str) -> List[Supplier]:
    ...

def parse_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
    ...
```

## Testing

Example test for a custom scraper:

```python
import pytest
from src.scrapers.custom_scraper import CustomScraper

def test_scraper_initialization():
    scraper = CustomScraper()
    assert scraper.scraper_name == 'custom_scraper'
    assert scraper.MAX_RETRIES == 3
    scraper.close()

def test_search_product():
    with CustomScraper() as scraper:
        suppliers = scraper.search_product('test product')
        assert isinstance(suppliers, list)

def test_parse_html():
    with CustomScraper() as scraper:
        html = "<html><body>Test</body></html>"
        soup = scraper.parse_html(html)
        assert soup is not None
        assert soup.body.text == 'Test'
```

## Migration from Old Code

If you have existing scrapers, here's how to migrate:

**Old code:**

```python
response = requests.get(url)
html = response.text
soup = BeautifulSoup(html, 'html.parser')
```

**New code:**

```python
response = self._make_request(url)
if response:
    soup = self.parse_html(response.text)
    if soup:
        # Process soup
        pass
```

Benefits:

- Automatic retries
- User-Agent rotation
- Request logging
- Response time tracking
- Error handling
