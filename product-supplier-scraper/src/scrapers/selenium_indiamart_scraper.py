"""
Enhanced IndiaMART scraper using Selenium for dynamic content and bot protection handling.

This scraper inherits from BaseScraper and implements site-specific logic
for scraping supplier data from IndiaMART. It uses Selenium for JavaScript-heavy
pages while leveraging the base class for HTTP requests, rate limiting, and logging.
"""

import time
import random
import re
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from urllib.parse import quote_plus

from .base_scraper import BaseScraper
from ..models.supplier import Supplier


class SeleniumIndiamartScraper(BaseScraper):
    """
    Enhanced IndiaMART scraper using Selenium for JavaScript-heavy content.

    Inherits from BaseScraper to leverage:
    - Rate limiting with random delays
    - Comprehensive logging
    - Session management
    - Statistics tracking

    Uses Selenium for:
    - JavaScript rendering
    - Dynamic content loading
    - CAPTCHA/bot detection handling
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Selenium IndiaMART scraper with configuration."""
        super().__init__('indiamart_selenium', config=config)
        self.driver = None
        self.wait = None
        self.fetch_profiles = True  # Enable profile fetching for contact details
        self.logger.info(
            "SeleniumIndiamartScraper initialized with BaseScraper features")

    def _setup_driver(self):
        """Set up Chrome WebDriver with stealth options."""
        self.logger.info(
            "Setting up Chrome WebDriver with stealth configuration...")

        chrome_options = Options()

        # Stealth options to avoid detection
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument(
            "--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option(
            "excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Use random User-Agent from base class
        user_agent = self._get_random_user_agent()
        chrome_options.add_argument(f"--user-agent={user_agent}")

        # Window size and other browser-like settings
        chrome_options.add_argument("--window-size=1920,1080")

        # For debugging, comment out the headless line
        # chrome_options.add_argument("--headless")

        try:
            # Install and setup ChromeDriver automatically
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(
                service=service, options=chrome_options)

            # Execute script to remove webdriver property
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            self.wait = WebDriverWait(self.driver, 15)
            self.logger.info("Chrome WebDriver setup successful")

        except Exception as e:
            self.logger.error(f"Failed to setup Chrome WebDriver: {e}")
            self.driver = None
            self.wait = None

    def _close_driver(self):
        """Clean up WebDriver resources."""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("WebDriver closed successfully")
            except Exception as e:
                self.logger.warning(f"Error closing WebDriver: {e}")
            finally:
                self.driver = None
                self.wait = None

    def search(self, product_query: str) -> Optional[str]:
        """
        Search IndiaMART using Selenium and return HTML content.

        Uses Selenium for JavaScript rendering while applying
        base class rate limiting between requests.

        Args:
            product_query: Product/service to search for

        Returns:
            str: HTML content of search results page, or None if failed
        """
        self.logger.info(
            f"Starting Selenium IndiaMART search for: {product_query}")

        try:
            self._setup_driver()

            if not self.driver:
                self.logger.error("Failed to setup WebDriver")
                return None

            # Format the query
            formatted_query = product_query.strip()
            encoded_query = quote_plus(formatted_query)

            # Try different IndiaMART URL formats
            url_formats = [
                f"https://dir.indiamart.com/search.mp?ss={encoded_query}",
                f"https://www.indiamart.com/search.mp?ss={encoded_query}",
                f"https://www.indiamart.com/search.mp?ss={encoded_query}&catid=0",
            ]

            for i, url in enumerate(url_formats, 1):
                try:
                    # Recreate driver for each attempt to avoid session issues
                    if i > 1:
                        self._close_driver()
                        self._setup_driver()
                        if not self.driver:
                            continue

                    self.logger.info(
                        f"Trying Selenium URL format {i}/{len(url_formats)}: {url}")

                    # Navigate to the URL
                    self.driver.get(url)

                    # Apply rate limiting using base class method
                    self._apply_rate_limit()

                    # Wait for page to load and check for content
                    try:
                        self.wait.until(
                            EC.any_of(
                                EC.presence_of_element_located(
                                    (By.CLASS_NAME, "cardbody")),
                                EC.presence_of_element_located(
                                    (By.CLASS_NAME, "companyname")),
                                EC.presence_of_element_located(
                                    (By.CLASS_NAME, "search-card")),
                                EC.presence_of_element_located(
                                    (By.XPATH, "//div[contains(text(), 'No results')]"))
                            )
                        )
                        self.logger.info("Page loaded successfully")

                    except Exception as wait_error:
                        self.logger.warning(
                            f"Timeout waiting for page elements: {wait_error}")

                    # Check if we need to handle CAPTCHA or login prompts
                    page_source = self.driver.page_source

                    if "captcha" in page_source.lower():
                        self.logger.warning("CAPTCHA detected on page")
                        continue

                    if "login" in page_source.lower() and len(page_source) < 10000:
                        self.logger.warning("Login prompt detected")
                        continue

                    # Save debug HTML
                    debug_filename = f"debug_selenium_indiamart_format{i}_page1.html"
                    try:
                        with open(debug_filename, 'w', encoding='utf-8') as f:
                            f.write(page_source)
                        self.logger.debug(
                            f"HTML saved to {debug_filename} ({len(page_source)} characters)")
                    except Exception as e:
                        self.logger.warning(f"Could not save debug HTML: {e}")

                    # Check if we have substantial content
                    if len(page_source) > 20000:
                        self.logger.info(
                            f"Successfully retrieved {len(page_source)} characters")
                        return page_source
                    else:
                        self.logger.warning(
                            f"URL format {i} returned insufficient content ({len(page_source)} chars)")
                        continue

                except Exception as e:
                    self.logger.error(f"Error with URL format {i}: {e}")
                    continue

            self.logger.error("All Selenium URL formats failed")
            return None

        except Exception as e:
            self.logger.error(f"Selenium search failed: {e}")
            return None

        finally:
            # Keep driver open for potential follow-up requests
            pass

    def search_product(self, product_name: str) -> List[Supplier]:
        """
        Search for a product and return suppliers (implements abstract method).

        This is the main entry point using the new BaseScraper pattern.

        Args:
            product_name: Name of the product to search for

        Returns:
            List of Supplier objects found for the product
        """
        self.logger.info(f"Searching for product: {product_name}")

        # Get HTML content using Selenium
        html_content = self.search(product_name)

        if not html_content:
            self.logger.error("Failed to retrieve search results")
            return []

        # Parse HTML using base class method
        soup = self.parse_html(html_content)

        if not soup:
            self.logger.error("Failed to parse HTML content")
            return []

        # Parse results to get raw data
        raw_results = self.parse_results(soup)

        # Convert to Supplier objects
        suppliers = []
        for raw_data in raw_results:
            try:
                supplier = Supplier(
                    company_name=raw_data.get('company_name', 'Unknown'),
                    product=raw_data.get('product', product_name),
                    city=raw_data.get('city', 'Not specified'),
                    state=raw_data.get('state'),
                    phone=raw_data.get('phone'),
                    email=raw_data.get('email'),
                    website=raw_data.get('website'),
                    contact_person=raw_data.get('contact_person'),
                    full_address=raw_data.get('full_address'),
                    source='indiamart'
                )
                suppliers.append(supplier)
            except Exception as e:
                self.logger.error(f"Error creating Supplier object: {e}")
                continue

        self.logger.info(
            f"Found {len(suppliers)} suppliers for {product_name}")
        return suppliers

    def parse_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """
        Parse search results from BeautifulSoup object (implements abstract method).

        Extracts supplier data from the parsed HTML and returns it in
        standardized format.

        Args:
            soup: BeautifulSoup object containing search results

        Returns:
            List of dictionaries containing raw supplier data in standardized format
        """
        suppliers = []

        # IndiaMART-specific selectors
        selectors_to_try = [
            '.cardbody',
            '.search-card',
            '.company-dtl',
            '.listing-item',
            '.product-card',
            '.supplier-card'
        ]

        supplier_elements = []
        used_selector = None

        # Try each selector to find elements
        for selector in selectors_to_try:
            elements = soup.select(selector)
            self.logger.info(
                f"Selector '{selector}' found {len(elements)} matches")
            if elements:
                supplier_elements = elements
                used_selector = selector
                self.logger.info(f"Using selector: {selector}")
                break

        if not supplier_elements:
            self.logger.warning("No supplier elements found with any selector")
            return []

        # Track unique suppliers to avoid duplicates
        seen_suppliers = set()

        for element in supplier_elements:
            try:
                supplier_data = self._extract_indiamart_supplier_dict(element)

                if supplier_data and supplier_data.get('company_name'):
                    company_name = supplier_data['company_name']

                    if company_name not in seen_suppliers:
                        suppliers.append(supplier_data)
                        seen_suppliers.add(company_name)

            except Exception as e:
                self.logger.error(f"Error extracting supplier details: {e}")
                continue

        return suppliers

    def parse_listing_page(self, html: str) -> List[Dict[str, Any]]:
        """
        Parse listing page HTML (implements abstract method for backward compatibility).

        Args:
            html: HTML content of search results

        Returns:
            List of dictionaries with supplier data
        """
        soup = self.parse_html(html)
        if not soup:
            return []
        return self.parse_results(soup)

    def extract_supplier_details(self, element) -> Dict[str, Any]:
        """
        Extract supplier details from element (implements abstract method).

        Args:
            element: BeautifulSoup element containing supplier data

        Returns:
            Dictionary with supplier data
        """
        return self._extract_indiamart_supplier_dict(element)

    def _extract_indiamart_supplier(self, element) -> Optional[Supplier]:
        """Extract supplier information from IndiaMART listing element"""

        # Get company name
        company_selectors = [
            '.companyname', '.company-name', '.supplier-name',
            'h3 a', 'h2 a', '.seller-name', '.vendor-name'
        ]

        company_name = None
        for selector in company_selectors:
            company_elem = element.select_one(selector)
            if company_elem:
                company_name = company_elem.get_text(strip=True)
                if company_name and len(company_name) > 3:
                    break

        if not company_name:
            return None

        # Get product information
        product_selectors = [
            '.producttitle', '.elps.elps2', '.product-name',
            '.product-title', '.item-title', '.prd-title'
        ]

        product = "Not specified"
        for selector in product_selectors:
            prod_elem = element.select_one(selector)
            if prod_elem:
                product = prod_elem.get_text(strip=True)
                if product:
                    break

        # Get location and parse city/state
        location_selectors = [
            '.newLocationUi', '.location', '.city', '.loc',
            '.company-location', '.address'
        ]

        location = "Not specified"
        city = "Not specified"
        state = None

        for selector in location_selectors:
            loc_elem = element.select_one(selector)
            if loc_elem:
                location = loc_elem.get_text(strip=True)
                if location:
                    # Parse "City, State" format if present
                    if ',' in location:
                        parts = location.split(',')
                        city = parts[0].strip()
                        if len(parts) > 1:
                            state = parts[1].strip()
                    else:
                        city = location
                    break

        # Extract phone number from listing
        phone = self._extract_phone_from_listing(element)

        # Extract email from listing
        email = self._extract_email_from_listing(element)

        # Extract contact person if available
        contact_person = self._extract_contact_person_from_listing(element)

        # Extract full address if available
        full_address = None
        address_selectors = ['.address', '.full-address', '.company-address']
        for selector in address_selectors:
            addr_elem = element.select_one(selector)
            if addr_elem:
                addr_text = addr_elem.get_text(strip=True)
                if len(addr_text) > 20:  # Valid address should be substantial
                    full_address = addr_text
                    break

        # Get website URL (company profile link)
        website_selectors = [
            'a.company-url', 'a[href*="website"]', '.website a',
            'a[href*="indiamart.com"]', 'a[title*="website"]',
            'h2 a', 'h3 a',  # Company name links
            '.companyname', '.company-name'  # Company name elements that might have links
        ]

        website = None
        company_profile_url = None

        for selector in website_selectors:
            website_elem = element.select_one(selector)
            if website_elem and website_elem.get('href'):
                href = website_elem.get('href')
                if href.startswith('http') or href.startswith('/'):
                    url = href if href.startswith(
                        'http') else f"https://www.indiamart.com{href}"

                    # Check if it's a company profile URL (not a product page)
                    if 'indiamart.com' in url and 'proddetail' not in url:
                        company_profile_url = url

                    if not website:
                        website = url

                    if company_profile_url:
                        break

        # Fetch detailed contact information from company profile if enabled
        if self.fetch_profiles and company_profile_url:
            self.logger.debug(
                f"Attempting to fetch profile: {company_profile_url}")
            contact_details = self.fetch_company_profile(company_profile_url)
            if contact_details:
                # Update with profile data if we got better information
                if contact_details.get('phone') and not phone:
                    phone = contact_details.get('phone')
                if contact_details.get('email') and not email:
                    email = contact_details.get('email')
                if contact_details.get('contact_person') and not contact_person:
                    contact_person = contact_details.get('contact_person')
                if contact_details.get('full_address') and not full_address:
                    full_address = contact_details.get('full_address')
                if contact_details.get('city') and city == "Not specified":
                    city = contact_details.get('city')
                if contact_details.get('state') and not state:
                    state = contact_details.get('state')

        return Supplier(
            company_name=company_name,
            product=product,
            city=city,
            state=state,
            phone=phone,
            email=email,
            contact_person=contact_person,
            full_address=full_address,
            website=website,
            source="indiamart"
        )

    def _extract_indiamart_supplier_dict(self, element) -> Optional[Dict[str, Any]]:
        """
        Extract supplier information from IndiaMART listing element.

        Returns data in standardized dictionary format for BaseScraper compatibility.

        Args:
            element: BeautifulSoup element containing supplier data

        Returns:
            Dict with standardized supplier data or None if extraction failed
        """
        # Use existing extraction logic
        supplier = self._extract_indiamart_supplier(element)

        if not supplier:
            return None

        # Convert Supplier object to standardized dictionary format
        return {
            'company_name': supplier.company_name,
            'product': supplier.product,
            'city': supplier.city,
            'state': supplier.state,
            'phone': supplier.phone,
            'email': supplier.email,
            'contact_person': supplier.contact_person,
            'full_address': supplier.full_address,
            'website': str(supplier.website) if supplier.website else None,
            'source': 'indiamart',
            'raw_description': None  # IndiaMART doesn't provide raw description in listings
        }

    def _extract_phone_from_listing(self, element) -> Optional[str]:
        """Extract phone number from listing card."""
        # Look for phone in common elements
        phone_selectors = [
            '.phone', '.mobile', '.contact-number', '.tel',
            'a[href^="tel:"]', '[class*="phone"]', '[class*="mobile"]'
        ]

        for selector in phone_selectors:
            phone_elem = element.select_one(selector)
            if phone_elem:
                # Check for tel: link first
                if phone_elem.get('href') and 'tel:' in phone_elem.get('href'):
                    phone = phone_elem.get('href').replace('tel:', '').strip()
                else:
                    phone = phone_elem.get_text(strip=True)

                if phone:
                    clean_phone = self._clean_phone_number(phone)
                    if self._is_valid_indian_phone(clean_phone):
                        return clean_phone

        # Search in all text content for phone patterns
        text_content = element.get_text()
        return self._extract_phone_from_text(text_content)

    def _extract_email_from_listing(self, element) -> Optional[str]:
        """Extract email from listing card, filtering IndiaMART generic emails."""
        # Look for mailto links (but skip IndiaMART generic ones)
        email_links = element.select('a[href^="mailto:"]')
        for link in email_links:
            email = link.get('href').replace('mailto:', '').strip()
            # Skip IndiaMART emails
            if '@indiamart.com' in email.lower():
                continue
            if self._is_valid_business_email(email):
                return email

        # Look in common email elements (but skip IndiaMART)
        email_selectors = [
            '.email', '.mail', '[class*="email"]', '[class*="mail"]'
        ]

        for selector in email_selectors:
            email_elem = element.select_one(selector)
            if email_elem:
                email = email_elem.get_text(strip=True)
                # Skip IndiaMART emails
                if '@indiamart.com' in email.lower():
                    continue
                if self._is_valid_business_email(email):
                    return email

        # Search in text content (will also filter IndiaMART)
        text_content = element.get_text()
        return self._extract_email_from_text(text_content)

    def _extract_contact_person_from_listing(self, element) -> Optional[str]:
        """Extract contact person name from listing card."""
        contact_selectors = [
            '.contact-person', '.contact-name', '.person-name',
            '[class*="contact-person"]', '[class*="owner"]'
        ]

        for selector in contact_selectors:
            contact_elem = element.select_one(selector)
            if contact_elem:
                contact_name = contact_elem.get_text(strip=True)
                if contact_name and len(contact_name) > 2:
                    return contact_name

        return None

    def _extract_phone_from_text(self, text: str) -> Optional[str]:
        """Extract phone number from text using regex patterns."""
        # Indian phone number patterns
        phone_patterns = [
            r'\+91[\s-]?\d{10}',  # +91 with 10 digits
            r'91[\s-]?\d{10}',    # 91 with 10 digits
            r'\b\d{10}\b',        # 10 digits standalone
            r'\(\d{3,4}\)\s?\d{6,8}',  # (STD) number format
            r'\d{3,4}[\s-]\d{6,8}',    # STD-number format
        ]

        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            for phone in matches:
                clean_phone = self._clean_phone_number(phone)
                if self._is_valid_indian_phone(clean_phone):
                    return clean_phone

        return None

    def _extract_email_from_text(self, text: str) -> Optional[str]:
        """Extract email from text using regex patterns, filtering IndiaMART emails."""
        # Comprehensive email regex pattern
        email_patterns = [
            r'\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b',
        ]

        for pattern in email_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for email in matches:
                # Clean up the email (remove extra spaces)
                clean_email = re.sub(r'\s+', '', email)

                # Skip IndiaMART generic emails
                if '@indiamart.com' in clean_email.lower():
                    continue

                # Extract just the email part (remove any trailing text like "call")
                email_match = re.match(
                    r'^([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})', clean_email)
                if email_match:
                    clean_email = email_match.group(1)

                if self._is_valid_business_email(clean_email):
                    return clean_email

        return None

    def _clean_phone_number(self, phone: str) -> str:
        """Clean and standardize phone number format."""
        # Remove all non-digit characters except +
        clean = re.sub(r'[^\d+]', '', phone)

        # Standardize format
        if clean.startswith('+91'):
            return clean
        elif clean.startswith('91') and len(clean) == 12:
            return f"+{clean}"
        elif len(clean) == 10:
            return f"+91{clean}"

        return clean

    def _is_valid_indian_phone(self, phone: str) -> bool:
        """Validate if phone number is a valid Indian number."""
        if not phone:
            return False

        # Remove all non-digits for validation
        digits_only = re.sub(r'[^\d]', '', phone)

        # Valid Indian mobile: starts with 6,7,8,9 and has 10 digits
        # Valid Indian landline: varies by city but typically 8-11 digits
        if len(digits_only) == 10 and digits_only[0] in '6789':
            return True
        elif len(digits_only) == 12 and digits_only.startswith('91') and digits_only[2] in '6789':
            return True
        elif len(digits_only) >= 8 and len(digits_only) <= 11:
            return True

        return False

    def _is_valid_business_email(self, email: str) -> bool:
        """
        Validate if the email is a legitimate business email.

        Args:
            email: Email address to validate

        Returns:
            True if it's a valid business email
        """
        if not email or '@' not in email:
            return False

        # Basic format validation
        email_pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
        if not re.match(email_pattern, email):
            return False

        email_lower = email.lower()

        # Filter out generic/invalid emails
        invalid_patterns = [
            'noreply@',
            'no-reply@',
            'donotreply@',
            'test@',
            'example@',
            'sample@',
            'admin@localhost',
            'root@localhost',
            '@localhost',
            '@test.',
            '@example.',
        ]

        for pattern in invalid_patterns:
            if pattern in email_lower:
                return False

        # Check for overly generic emails (but keep some legitimate ones)
        generic_prefixes = ['info@', 'contact@',
                            'sales@', 'support@', 'admin@']
        domain = email_lower.split('@')[1] if '@' in email_lower else ''

        # Handle generic prefixes separately
        if any(prefix in email_lower for prefix in generic_prefixes):
            # Generic prefix detected (info@, contact@, etc.)
            free_domains = ['gmail.com', 'yahoo.com',
                            'hotmail.com', 'outlook.com', 'aol.com']
            if domain in free_domains:
                return False  # Reject info@gmail.com, sales@yahoo.com, etc.
            # Allow generic@businessdomain.com
            return True

        # For non-generic emails, allow everything (including personal emails)
        # This allows john.smith@gmail.com but rejects info@gmail.com

        # Length validation
        if len(email) < 5 or len(email) > 100:
            return False

        return True

    def fetch_company_profile(self, profile_url: str) -> Optional[Dict[str, Any]]:
        """
        Fetch detailed contact information from a company profile page using Selenium.

        Args:
            profile_url: URL to the company profile page

        Returns:
            Dict with contact details or None if failed
        """
        try:
            self.logger.debug(f"Fetching company profile: {profile_url}")

            # Apply base class rate limiting
            self._apply_rate_limit()

            # Navigate to profile page using existing driver
            if not self.driver:
                self.logger.warning(
                    "Driver not available, cannot fetch profile")
                return None

            self.driver.get(profile_url)
            time.sleep(2)  # Wait for page to load

            # Get page source and parse with BeautifulSoup
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            contact_details = {
                'phone': None,
                'email': None,
                'full_address': None,
                'contact_person': None,
                'city': None,
                'state': None
            }

            # Try to click "View Contact" button if present
            try:
                view_contact_buttons = self.driver.find_elements(By.CSS_SELECTOR,
                                                                 'button[class*="view"], button[class*="contact"], a[class*="view-number"]')

                for button in view_contact_buttons:
                    try:
                        if button.is_displayed():
                            button.click()
                            time.sleep(1)  # Wait for contact info to appear
                            # Refresh soup with updated page
                            page_source = self.driver.page_source
                            soup = BeautifulSoup(page_source, 'html.parser')
                            break
                    except:
                        continue
            except Exception as e:
                self.logger.debug(f"Could not click view contact button: {e}")

            # Extract contact person
            contact_person_selectors = [
                '.contact-person', '.person-name', '.owner-name',
                '[class*="contact-name"]', '[class*="person"]'
            ]

            for selector in contact_person_selectors:
                elem = soup.select_one(selector)
                if elem:
                    text = elem.get_text(strip=True)
                    if text and len(text) > 2 and len(text) < 50:
                        contact_details['contact_person'] = text
                        break

            # Extract full address
            address_selectors = [
                '.address', '.company-address', '.full-address',
                '[class*="address"]', '[itemprop="address"]'
            ]

            for selector in address_selectors:
                elem = soup.select_one(selector)
                if elem:
                    addr_text = elem.get_text(strip=True)
                    if len(addr_text) > 20:
                        contact_details['full_address'] = addr_text
                        # Try to extract city and state from address
                        self._extract_location_from_address(
                            addr_text, contact_details)
                        break

            # Extract phone using comprehensive method
            contact_details['phone'] = self._extract_phone_from_page(
                soup, page_source)

            # Extract email using comprehensive method
            contact_details['email'] = self._extract_email_from_page(
                soup, page_source)

            return contact_details

        except Exception as e:
            self.logger.error(
                f"Error fetching company profile {profile_url}: {e}")
            return None

    def _extract_phone_from_page(self, soup: BeautifulSoup, page_source: str) -> Optional[str]:
        """Extract phone from profile page with multiple strategies."""

        # Strategy 1: Look for tel: links
        tel_links = soup.find_all('a', href=lambda x: x and 'tel:' in x)
        for link in tel_links:
            phone = link.get('href').replace('tel:', '').strip()
            clean_phone = self._clean_phone_number(phone)
            if self._is_valid_indian_phone(clean_phone):
                return clean_phone

        # Strategy 2: Look in phone/mobile elements
        phone_selectors = [
            '.phone', '.mobile', '.contact-number', '[class*="phone"]',
            '[class*="mobile"]', '[class*="contact-no"]', '[id*="phone"]'
        ]

        for selector in phone_selectors:
            elem = soup.select_one(selector)
            if elem:
                phone = elem.get_text(strip=True)
                clean_phone = self._clean_phone_number(phone)
                if self._is_valid_indian_phone(clean_phone):
                    return clean_phone

        # Strategy 3: Search visible text
        for script in soup(["script", "style"]):
            script.decompose()

        visible_text = soup.get_text()
        phone = self._extract_phone_from_text(visible_text)
        if phone:
            return phone

        # Strategy 4: Search in page source for JavaScript variables
        phone_patterns = [
            r'["\'](\+?91[\s-]?\d{10})["\']',
            r'phone["\']?\s*[:=]\s*["\']?(\+?91[\s-]?\d{10})',
            r'mobile["\']?\s*[:=]\s*["\']?(\+?91[\s-]?\d{10})',
        ]

        for pattern in phone_patterns:
            matches = re.finditer(pattern, page_source, re.IGNORECASE)
            for match in matches:
                phone = match.group(1)
                clean_phone = self._clean_phone_number(phone)
                if self._is_valid_indian_phone(clean_phone):
                    return clean_phone

        return None

    def _extract_email_from_page(self, soup: BeautifulSoup, page_source: str) -> Optional[str]:
        """Extract email from profile page with multiple strategies, filtering out IndiaMART generic emails."""

        # Blacklist of IndiaMART generic emails to ignore
        indiamart_generic_emails = [
            'oncustomercare@indiamart.com',
            'customercare@indiamart.com',
            'support@indiamart.com',
            'help@indiamart.com',
            'care@indiamart.com'
        ]

        # Strategy 1: mailto links (but skip IndiaMART generic ones)
        mailto_links = soup.find_all('a', href=lambda x: x and 'mailto:' in x)
        for link in mailto_links:
            email = link.get('href').replace('mailto:', '').strip()
            # Skip IndiaMART generic emails
            if email.lower() in indiamart_generic_emails:
                continue
            if '@indiamart.com' in email.lower():
                continue  # Skip all IndiaMART domain emails
            if self._is_valid_business_email(email):
                return email

        # Strategy 2: Email elements (look for company emails, not IndiaMART)
        email_selectors = [
            '.email', '[class*="email"]', '[id*="email"]',
            '[class*="mail"]', '[itemprop="email"]',
            '[data-email]', 'span.emlid', 'a.emailid'
        ]

        for selector in email_selectors:
            elem = soup.select_one(selector)
            if elem:
                email = elem.get_text(strip=True)
                # Skip IndiaMART generic emails
                if '@indiamart.com' in email.lower():
                    continue
                if self._is_valid_business_email(email):
                    return email

        # Strategy 3: Search visible text (with better filtering)
        for script in soup(["script", "style"]):
            script.decompose()

        visible_text = soup.get_text()
        email = self._extract_email_from_text_filtered(visible_text)
        if email:
            return email

        # Strategy 4: Search in page source for company emails (not IndiaMART)
        email_pattern = r'\b([A-Za-z0-9._%+-]+@(?!indiamart\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b'
        matches = re.finditer(email_pattern, page_source, re.IGNORECASE)
        for match in matches:
            email = match.group(1)
            # Double check it's not an IndiaMART email
            if '@indiamart.com' not in email.lower():
                if self._is_valid_business_email(email):
                    return email

        return None

    def _extract_email_from_text_filtered(self, text: str) -> Optional[str]:
        """Extract email from text with IndiaMART filtering."""
        # Comprehensive email regex pattern
        email_patterns = [
            r'\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b',
        ]

        for pattern in email_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for email in matches:
                # Clean up the email (remove extra spaces)
                clean_email = re.sub(r'\s+', '', email)

                # Skip IndiaMART emails
                if '@indiamart.com' in clean_email.lower():
                    continue

                # Skip if it has extra text attached (like "comcall")
                # Extract just the email part
                email_match = re.match(
                    r'^([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})', clean_email)
                if email_match:
                    clean_email = email_match.group(1)

                if self._is_valid_business_email(clean_email):
                    return clean_email

        return None

    def _extract_location_from_address(self, address: str, contact_details: Dict[str, Any]):
        """Extract city and state from address text."""
        # Common Indian states
        states = [
            'Gujarat', 'Maharashtra', 'Delhi', 'Tamil Nadu', 'Karnataka',
            'Punjab', 'Haryana', 'Rajasthan', 'Uttar Pradesh', 'West Bengal',
            'Andhra Pradesh', 'Telangana', 'Kerala', 'Madhya Pradesh', 'Bihar'
        ]

        cities = [
            'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad',
            'Pune', 'Ahmedabad', 'Surat', 'Rajkot', 'Vadodara', 'Nashik',
            'Jaipur', 'Lucknow', 'Kanpur', 'Nagpur', 'Indore', 'Bhopal'
        ]

        for state in states:
            if state in address:
                contact_details['state'] = state
                break

        for city in cities:
            if city in address:
                contact_details['city'] = city
                break

    def handle_pagination(self, soup) -> Optional[str]:
        """Handle pagination for IndiaMART search results"""

        # Look for next page link
        next_selectors = [
            '.pagination .next',
            'a[rel="next"]',
            '.next-page',
            '.pagination a[aria-label="Next"]',
            'a[title*="next"]'
        ]

        for selector in next_selectors:
            next_link = soup.select_one(selector)
            if next_link and next_link.get('href'):
                href = next_link.get('href')
                if href.startswith('http'):
                    return href
                elif href.startswith('/'):
                    return f"https://www.indiamart.com{href}"

        return None

    def __del__(self):
        """Cleanup when scraper is destroyed"""
        self._close_driver()
