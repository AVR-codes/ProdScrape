"""
Abstract base class for all web scrapers.

This module provides the foundation for building specific scrapers for different
supplier websites. It handles common functionality like HTTP requests, rate limiting,
pagination, data cleaning, and error handling.
"""
import json
import time
import random
import logging
import traceback
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple

import requests
from bs4 import BeautifulSoup
from requests.exceptions import Timeout, ConnectionError, HTTPError, RequestException

from ..models import Supplier
from ..utils import get_logger, Config, HTTPClient
from ..parsers import (
    parse_html, extract_contact_info, standardize_supplier_data,
    validate_extraction, clean_text_content
)

# Import configuration module
try:
    from config import ALL_SETTINGS
except ImportError:
    ALL_SETTINGS = None


class BaseScraper(ABC):
    """
    Abstract base class for web scrapers.

    This class provides the common infrastructure for scraping supplier data
    from different websites. Subclasses must implement the abstract methods
    to handle site-specific parsing logic.

    Features:
    - HTTP request management with connection pooling and retries
    - Rate limiting with random delays
    - User-Agent rotation
    - Comprehensive logging
    - HTML parsing with error handling
    - Abstract methods for site-specific implementation

    Workflow:
    1. Initialize with scraper configuration
    2. Build search URL and get HTML (search method)
    3. Parse listing page to extract supplier elements (parse_listing_page)
    4. Extract individual supplier details (extract_supplier_details)
    5. Handle pagination if needed (handle_pagination)
    6. Clean and standardize data into Supplier objects
    7. Save raw data and return results
    """

    # Default User-Agent headers for rotation (fallback if no config)
    DEFAULT_USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    ]

    # Default request retry configuration (fallback if no config)
    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_DELAYS = [1, 2, 4]  # Exponential backoff in seconds
    DEFAULT_TIMEOUT = 10  # Default timeout in seconds

    # Default rate limiting configuration (fallback if no config)
    DEFAULT_MIN_DELAY = 2  # Minimum delay between requests in seconds
    DEFAULT_MAX_DELAY = 5  # Maximum delay between requests in seconds

    def __init__(self, scraper_name: str, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the base scraper.

        Args:
            scraper_name: Name of the scraper (e.g., 'indiamart', 'dgft')
            config: Optional configuration dictionary. If not provided, will try to load
                   from config module (ALL_SETTINGS) or use default values.
        """
        self.scraper_name = scraper_name
        self.logger = get_logger(f"{__name__}.{scraper_name}")

        # Determine configuration source
        if config is not None:
            # Use provided config
            self.use_new_config = True
            self._config = config
            self.logger.info(
                f"Using provided configuration for {scraper_name}")
        elif ALL_SETTINGS is not None:
            # Use config module
            self.use_new_config = True
            self._config = ALL_SETTINGS
            self.logger.info(f"Using config module for {scraper_name}")
        else:
            # Use old Config class (backward compatibility)
            self.use_new_config = False
            self.config = Config()
            self.scraper_config = self.config.get_scraper_config(scraper_name)
            self.logger.info(f"Using legacy Config class for {scraper_name}")

        # Load configuration values based on config type
        if self.use_new_config:
            # Extract from new config structure
            self._load_new_config_values()
        else:
            # Use old config structure
            if not self.scraper_config:
                raise ValueError(
                    f"Configuration not found for scraper: {scraper_name}")

            if not self.scraper_config.get('enabled', False):
                raise ValueError(
                    f"Scraper '{scraper_name}' is disabled in configuration")

        # Initialize HTTP session with connection pooling
        self.session = requests.Session()
        self.session.timeout = self.timeout

        # Initialize HTTP client (keeping for backward compatibility)
        self.http_client = HTTPClient()

        # Initialize storage
        self.suppliers: List[Supplier] = []
        self.raw_data: List[Dict[str, Any]] = []

        # Request statistics
        self.request_count = 0
        self.failed_requests = 0
        self.total_response_time = 0.0

        # Extract legacy configuration values (only if using old config)
        if not self.use_new_config:
            self.base_url = self.scraper_config.get('base_url', '')
            self.search_endpoint = self.scraper_config.get(
                'search_endpoint', '')
            self.rate_limit = self.scraper_config.get('rate_limit', 2)
            self.selectors = self.scraper_config.get('selectors', {})
            self.pagination_config = self.scraper_config.get('pagination', {})

        # Create data directories
        self._create_data_directories()

        self.logger.info(f"Initialized {scraper_name} scraper")
        if self.use_new_config:
            self.logger.debug(f"Rate limits: {self.min_delay}-{self.max_delay}s, "
                              f"Retries: {self.max_retries}, Timeout: {self.timeout}s")
        else:
            self.logger.debug(f"Configuration: {self.scraper_config}")

    def _load_new_config_values(self) -> None:
        """
        Load configuration values from new config structure.
        Uses fallback to default values if config sections are missing.
        Handles both uppercase (RATE_LIMITING) and lowercase (rate_limiting) keys.
        """
        # Rate limiting settings (try both uppercase and lowercase)
        rate_config = self._config.get(
            'RATE_LIMITING') or self._config.get('rate_limiting', {})
        self.min_delay = rate_config.get('min_delay', self.DEFAULT_MIN_DELAY)
        self.max_delay = rate_config.get('max_delay', self.DEFAULT_MAX_DELAY)

        # Request settings (try both uppercase and lowercase)
        request_config = self._config.get(
            'REQUEST_SETTINGS') or self._config.get('request', {})
        self.timeout = request_config.get('timeout', self.DEFAULT_TIMEOUT)
        self.max_retries = request_config.get(
            'max_retries', self.DEFAULT_MAX_RETRIES)
        self.retry_delays = request_config.get(
            'retry_backoff', self.DEFAULT_RETRY_DELAYS)

        # User agents (try both uppercase and lowercase)
        self.user_agents = self._config.get('USER_AGENTS') or self._config.get(
            'user_agents', self.DEFAULT_USER_AGENTS)

        # Scraper-specific settings (try both uppercase and lowercase)
        scrapers_config = self._config.get(
            'SCRAPERS') or self._config.get('scrapers', {})
        scraper_settings = scrapers_config.get(self.scraper_name, {})

        # Set scraper-specific values (for backward compatibility)
        self.base_url = scraper_settings.get('base_url', '')
        self.search_endpoint = scraper_settings.get('search_endpoint', '')
        self.rate_limit = scraper_settings.get('rate_limit', 2)
        self.selectors = scraper_settings.get('selectors', {})
        self.pagination_config = scraper_settings.get('pagination', {})

        # Check if scraper is enabled
        if not scraper_settings.get('enabled', True):
            raise ValueError(
                f"Scraper '{self.scraper_name}' is disabled in configuration")

        self.logger.info(
            f"Loaded new config - Rate: {self.min_delay}-{self.max_delay}s, "
            f"Timeout: {self.timeout}s, Retries: {self.max_retries}, "
            f"User-Agents: {len(self.user_agents)}"
        )

    def _get_random_user_agent(self) -> str:
        """
        Get a random User-Agent from the rotation list.

        Returns:
            str: Random User-Agent string
        """
        if self.use_new_config:
            return random.choice(self.user_agents)
        else:
            return random.choice(self.DEFAULT_USER_AGENTS)

    def _apply_rate_limit(self) -> None:
        """
        Apply rate limiting with random delay between requests.

        The delay is randomized between min_delay and max_delay seconds
        to mimic human behavior and avoid detection.
        """
        if self.use_new_config:
            delay = random.uniform(self.min_delay, self.max_delay)
        else:
            delay = random.uniform(
                self.DEFAULT_MIN_DELAY, self.DEFAULT_MAX_DELAY)

        self.logger.debug(f"Rate limiting: sleeping for {delay:.2f} seconds")
        time.sleep(delay)

    def _make_request(
        self,
        url: str,
        method: str = 'GET',
        **kwargs
    ) -> Optional[requests.Response]:
        """
        Make HTTP request with retry logic and error handling.

        This method handles:
        - Connection pooling via requests.Session
        - User-Agent rotation
        - Exponential backoff retry on failures
        - Comprehensive error handling and logging
        - Response time tracking

        Args:
            url: URL to request
            method: HTTP method (GET, POST, etc.)
            **kwargs: Additional arguments to pass to requests

        Returns:
            requests.Response object if successful, None otherwise
        """
        start_time = time.time()

        # Get retry settings from config or use defaults
        max_retries = self.max_retries if self.use_new_config else self.DEFAULT_MAX_RETRIES
        retry_delays = self.retry_delays if self.use_new_config else self.DEFAULT_RETRY_DELAYS
        timeout = self.timeout if self.use_new_config else self.DEFAULT_TIMEOUT

        for attempt in range(max_retries):
            try:
                # Set headers with random User-Agent
                headers = kwargs.get('headers', {})
                headers['User-Agent'] = self._get_random_user_agent()
                kwargs['headers'] = headers

                # Set timeout if not provided
                if 'timeout' not in kwargs:
                    kwargs['timeout'] = timeout

                # Log request attempt
                self.logger.info(
                    f"Request attempt {attempt + 1}/{max_retries}: "
                    f"{method} {url}"
                )

                # Make request
                response = self.session.request(method, url, **kwargs)

                # Calculate response time
                response_time = time.time() - start_time
                self.total_response_time += response_time
                self.request_count += 1

                # Raise HTTPError for bad status codes
                response.raise_for_status()

                # Log successful request
                self.logger.info(
                    f"Request successful: {method} {url} - "
                    f"Status: {response.status_code}, "
                    f"Response time: {response_time:.2f}s"
                )

                return response

            except Timeout as e:
                self.logger.warning(
                    f"Timeout on attempt {attempt + 1}/{max_retries} "
                    f"for {url}: {str(e)}"
                )
                self.failed_requests += 1

            except ConnectionError as e:
                self.logger.warning(
                    f"Connection error on attempt {attempt + 1}/{max_retries} "
                    f"for {url}: {str(e)}"
                )
                self.failed_requests += 1

            except HTTPError as e:
                self.logger.warning(
                    f"HTTP error on attempt {attempt + 1}/{max_retries} "
                    f"for {url}: Status {response.status_code}, {str(e)}"
                )
                self.failed_requests += 1

            except RequestException as e:
                self.logger.warning(
                    f"Request exception on attempt {attempt + 1}/{max_retries} "
                    f"for {url}: {str(e)}"
                )
                self.failed_requests += 1

            except Exception as e:
                self.logger.error(
                    f"Unexpected error on attempt {attempt + 1}/{max_retries} "
                    f"for {url}: {str(e)}"
                )
                self.logger.error(f"Full traceback: {traceback.format_exc()}")
                self.failed_requests += 1

            # Apply exponential backoff if not last attempt
            if attempt < max_retries - 1:
                delay = retry_delays[attempt] if attempt < len(
                    retry_delays) else retry_delays[-1]
                self.logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)

        # All retries failed
        self.logger.error(
            f"All {max_retries} request attempts failed for {url}"
        )
        return None

    def parse_html(self, html_content: str) -> Optional[BeautifulSoup]:
        """
        Parse HTML content with BeautifulSoup.

        Args:
            html_content: Raw HTML string to parse

        Returns:
            BeautifulSoup object if successful, None if parsing fails
        """
        try:
            if not html_content:
                self.logger.warning("Empty HTML content provided for parsing")
                return None

            soup = BeautifulSoup(html_content, 'html.parser')

            self.logger.debug(
                f"Successfully parsed HTML content "
                f"({len(html_content)} characters)"
            )

            return soup

        except Exception as e:
            self.logger.error(f"Error parsing HTML content: {str(e)}")
            self.logger.error(f"Full traceback: {traceback.format_exc()}")
            return None

    @abstractmethod
    def search_product(self, product_name: str) -> List[Supplier]:
        """
        Search for a product and return suppliers.

        This method must be implemented by child classes to handle
        site-specific product search logic.

        Args:
            product_name: Name of the product to search for

        Returns:
            List of Supplier objects found for the product
        """
        pass

    @abstractmethod
    def parse_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """
        Parse search results from BeautifulSoup object.

        This method must be implemented by child classes to extract
        supplier data from the parsed HTML.

        Args:
            soup: BeautifulSoup object containing search results

        Returns:
            List of dictionaries containing raw supplier data
        """
        pass

    def _create_data_directories(self) -> None:
        """Create necessary data directories if they don't exist."""
        try:
            data_dir = Path(__file__).parent.parent.parent / "data"
            raw_dir = data_dir / "raw"
            processed_dir = data_dir / "processed"
            exports_dir = data_dir / "exports"

            raw_dir.mkdir(parents=True, exist_ok=True)
            processed_dir.mkdir(parents=True, exist_ok=True)
            exports_dir.mkdir(parents=True, exist_ok=True)

            self.logger.debug("Data directories created/verified")

        except Exception as e:
            self.logger.error(f"Error creating data directories: {e}")

    @abstractmethod
    def search(self, product_query: str) -> Optional[str]:
        """
        Build search URL and return HTML content.

        This method should construct the appropriate search URL for the target
        website using the product query and return the HTML content of the
        search results page.

        NOTE: This is kept for backward compatibility. New implementations
        should use search_product() instead.

        Args:
            product_query: Product to search for

        Returns:
            str: HTML content of search results page, or None if failed
        """
        pass

    @abstractmethod
    def parse_listing_page(self, html: str) -> List[Dict[str, Any]]:
        """
        Parse search results page and extract supplier data.

        This method should parse the HTML content of a search results page
        and extract raw supplier information. It should return a list of
        dictionaries containing the raw supplier data.

        Args:
            html: HTML content of the search results page

        Returns:
            List[Dict]: List of raw supplier data dictionaries
        """
        pass

    @abstractmethod
    def extract_supplier_details(self, element) -> Dict[str, Any]:
        """
        Extract supplier details from a single HTML element.

        This method should extract all available supplier information from
        a single HTML element (typically a BeautifulSoup Tag representing
        one supplier in the search results).

        Args:
            element: BeautifulSoup element containing supplier data

        Returns:
            Dict: Raw supplier data dictionary
        """
        pass

    @abstractmethod
    def handle_pagination(self, soup: BeautifulSoup) -> Optional[str]:
        """
        Handle pagination and return next page URL.

        This method should check if there's a next page available and
        return the URL for the next page if pagination is enabled and
        available.

        Args:
            soup: BeautifulSoup object of current page

        Returns:
            str: URL of next page, or None if no more pages
        """
        pass

    def scrape(self, product_query: str, max_results: int = 100) -> List[Supplier]:
        """
        Orchestrate the complete scraping process.

        This method coordinates the entire scraping workflow:
        1. Search for products
        2. Parse results pages
        3. Handle pagination
        4. Clean and standardize data
        5. Save raw data
        6. Return Supplier objects

        Args:
            product_query: Product to search for
            max_results: Maximum number of results to collect

        Returns:
            List[Supplier]: List of cleaned Supplier objects
        """
        self.logger.info(
            f"Starting scrape for '{product_query}' (max: {max_results} results)")

        try:
            # Clear previous data
            self.suppliers.clear()
            self.raw_data.clear()

            current_page = 1
            total_found = 0

            # Get initial search results
            html_content = self.search(product_query)
            if not html_content:
                self.logger.error("Failed to get initial search results")
                return []

            while html_content and total_found < max_results:
                self.logger.info(f"Processing page {current_page}")

                # Apply rate limiting before parsing
                if current_page > 1:
                    self._apply_rate_limit()

                # Parse the current page
                page_suppliers = self.parse_listing_page(html_content)

                if not page_suppliers:
                    self.logger.warning(
                        f"No suppliers found on page {current_page}")
                    break

                # Add to raw data
                self.raw_data.extend(page_suppliers)

                # Convert to Supplier objects
                for raw_supplier in page_suppliers:
                    if total_found >= max_results:
                        break

                    try:
                        supplier = standardize_supplier_data(
                            raw_supplier, self.scraper_name)
                        if supplier:
                            self.suppliers.append(supplier)
                            total_found += 1
                            self.logger.debug(
                                f"Added supplier: {supplier.company_name}")

                    except Exception as e:
                        self.logger.error(
                            f"Error processing supplier data: {e}")
                        self.logger.debug(f"Raw data: {raw_supplier}")
                        self.logger.error(
                            f"Full traceback: {traceback.format_exc()}")

                self.logger.info(f"Page {current_page} complete. Found {len(page_suppliers)} raw, "
                                 f"{total_found} total processed")

                # Check for pagination
                if total_found < max_results and self.pagination_config.get('enabled', False):
                    soup = self.parse_html(html_content)
                    if soup:
                        next_url = self.handle_pagination(soup)
                        if next_url:
                            self.logger.info(f"Found next page: {next_url}")

                            # Apply rate limiting
                            self._apply_rate_limit()

                            # Get next page using new request method
                            response = self._make_request(next_url)
                            if response:
                                html_content = response.text
                                current_page += 1

                                # Check max pages limit
                                max_pages = self.pagination_config.get(
                                    'max_pages', 10)
                                if current_page > max_pages:
                                    self.logger.info(
                                        f"Reached max pages limit: {max_pages}")
                                    break
                            else:
                                self.logger.warning(
                                    "Failed to fetch next page")
                                break
                        else:
                            self.logger.info("No more pages available")
                            break
                    else:
                        self.logger.error(
                            "Failed to parse HTML for pagination")
                        break
                else:
                    break

            # Save raw data
            if self.raw_data:
                filename = f"{self.scraper_name}_{product_query}_{int(time.time())}.json"
                self.save_raw_data(self.raw_data, filename)

            self.logger.info(f"Scraping complete. Found {len(self.suppliers)} suppliers "
                             f"across {current_page} pages")
            self.logger.info(f"Request statistics: {self.request_count} total, "
                             f"{self.failed_requests} failed, "
                             f"avg response time: {self._get_avg_response_time():.2f}s")

            return self.suppliers

        except Exception as e:
            self.logger.error(f"Error during scraping: {e}")
            self.logger.error(f"Full traceback: {traceback.format_exc()}")
            return []

    def _get_avg_response_time(self) -> float:
        """
        Calculate average response time for requests.

        Returns:
            float: Average response time in seconds
        """
        if self.request_count == 0:
            return 0.0
        return self.total_response_time / self.request_count

    def save_raw_data(self, data: List[Dict[str, Any]], filename: str) -> None:
        """
        Save raw scraped data to JSON file.

        Args:
            data: List of raw supplier data dictionaries
            filename: Name of the file to save
        """
        try:
            raw_dir = Path(__file__).parent.parent.parent / "data" / "raw"
            file_path = raw_dir / filename

            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)

            self.logger.info(f"Saved {len(data)} raw records to {filename}")

        except Exception as e:
            self.logger.error(f"Error saving raw data to {filename}: {e}")

    def get_suppliers(self) -> List[Supplier]:
        """
        Get the list of collected suppliers.

        Returns:
            List[Supplier]: List of collected Supplier objects
        """
        return self.suppliers.copy()

    def get_raw_data(self) -> List[Dict[str, Any]]:
        """
        Get the list of raw scraped data.

        Returns:
            List[Dict]: List of raw supplier data dictionaries
        """
        return self.raw_data.copy()

    def _extract_with_fallback(self, soup: BeautifulSoup, field: str) -> str:
        """
        Extract data using multiple selectors with fallback.

        Args:
            soup: BeautifulSoup object
            field: Field name from selectors config

        Returns:
            str: Extracted text or empty string
        """
        try:
            selectors = self.selectors.get(field, [])

            # Handle single selector or list of selectors
            if isinstance(selectors, str):
                selectors = [selectors]

            for selector in selectors:
                result = extract_contact_info(soup, {field: selector})
                if result.get(field):
                    return result[field]

            # Try fallback selectors if available
            fallback_selectors = self.config.get_setting(
                'fallback_selectors', {})
            if field in fallback_selectors:
                for selector in fallback_selectors[field]:
                    result = extract_contact_info(soup, {field: selector})
                    if result.get(field):
                        return result[field]

            return ""

        except Exception as e:
            self.logger.error(f"Error extracting {field}: {e}")
            return ""

    def validate_extracted_data(self, data: Dict[str, Any]) -> bool:
        """
        Validate that extracted data meets minimum requirements.

        Args:
            data: Extracted supplier data

        Returns:
            bool: True if data is valid, False otherwise
        """
        try:
            required_fields = self.config.get_setting('validation.required_fields',
                                                      ['company_name', 'product'])

            return validate_extraction(data, required_fields)

        except Exception as e:
            self.logger.error(f"Error validating data: {e}")
            return False

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get scraping statistics.

        Returns:
            Dict: Statistics about the scraping session
        """
        return {
            'scraper_name': self.scraper_name,
            'total_suppliers': len(self.suppliers),
            'total_raw_records': len(self.raw_data),
            'success_rate': len(self.suppliers) / len(self.raw_data) if self.raw_data else 0,
            'suppliers_with_email': sum(1 for s in self.suppliers if s.email),
            'suppliers_with_phone': sum(1 for s in self.suppliers if s.phone),
            'suppliers_with_website': sum(1 for s in self.suppliers if s.website),
            'total_requests': self.request_count,
            'failed_requests': self.failed_requests,
            'average_response_time': self._get_avg_response_time(),
        }

    def close(self) -> None:
        """
        Close the HTTP session and cleanup resources.
        """
        try:
            self.session.close()
            self.logger.info("HTTP session closed")
        except Exception as e:
            self.logger.error(f"Error closing session: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

        if hasattr(self.http_client, 'close'):
            self.http_client.close()

        if exc_type:
            self.logger.error(
                f"Scraper exited with exception: {exc_type.__name__}: {exc_val}")
        else:
            self.logger.info("Scraper session completed successfully")
