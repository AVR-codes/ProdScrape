"""
ExportersIndia scraper implementation.

This scraper inherits from BaseScraper and implements site-specific logic
for scraping supplier data from ExportersIndia.com. It leverages the base
class for HTTP requests, rate limiting, retry logic, and session management.
"""

import re
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from ..models.supplier import Supplier


class ExportersIndiaScraper(BaseScraper):
    """
    Scraper for ExportersIndia.com

    Inherits from BaseScraper to leverage:
    - HTTP request management with retries and exponential backoff
    - User-Agent rotation
    - Rate limiting with random delays
    - Session management with connection pooling
    - Comprehensive logging
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize ExportersIndia scraper with configuration."""
        super().__init__('exportersindia', config=config)
        self.fetch_profiles = True  # Enable profile fetching for complete contact details
        self.logger.info(
            "ExportersIndiaScraper initialized with BaseScraper features")

    def search(self, product_query: str) -> Optional[str]:
        """
        Search ExportersIndia for suppliers and return HTML content.

        Uses the base class _make_request() method which includes:
        - Automatic retries with exponential backoff
        - User-Agent rotation
        - Request logging
        - Error handling

        Args:
            product_query: Product/service to search for

        Returns:
            str: HTML content of search results page, or None if failed
        """
        self.logger.info(
            f"Starting ExportersIndia search for: {product_query}")

        # Format the query for URL encoding - use + for spaces as required by ExportersIndia
        formatted_query = product_query.strip()
        encoded_query = formatted_query.replace(' ', '+')

        # Try different URL formats prioritizing the correct ExportersIndia format
        url_formats = [
            f"https://www.exportersindia.com/search.php?srch_catg_ty=prod&term={encoded_query}&cont=IN&ss_status=N",
            f"https://www.exportersindia.com/search.php?term={encoded_query}&page=1",
            f"https://www.exportersindia.com/search.php?keyword={encoded_query}&page=1",
            f"https://www.exportersindia.com/search/{encoded_query}",
        ]

        for i, url in enumerate(url_formats, 1):
            try:
                self.logger.info(
                    f"Trying URL format {i}/{len(url_formats)}: {url}")

                # Use base class method with automatic retry and logging
                response = self._make_request(url, timeout=30)

                if response and response.status_code == 200:
                    # Save debug HTML for analysis
                    debug_filename = f"debug_exportersindia_format{i}_page1.html"
                    try:
                        with open(debug_filename, 'w', encoding='utf-8') as f:
                            f.write(response.text)
                        self.logger.debug(
                            f"HTML saved to {debug_filename} ({len(response.text)} characters)")
                    except Exception as e:
                        self.logger.warning(f"Could not save debug HTML: {e}")

                    # Quick validation that we have supplier data
                    if len(response.text) > 50000:  # Substantial content
                        self.logger.info(
                            f"Successfully retrieved search results ({len(response.text)} characters)")
                        return response.text
                    else:
                        self.logger.warning(
                            f"Response too short: {len(response.text)} characters")

                else:
                    self.logger.warning(
                        f"URL format {i} failed with status: {response.status_code if response else 'No response'}")

            except Exception as e:
                self.logger.error(f"Error with URL format {i}: {e}")
                continue

        self.logger.error("All URL formats failed")
        return None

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

        # Get HTML content using the search method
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
                    source='exportersindia'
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

        # ExportersIndia has different structures, prioritize .com_nam for company links
        selectors_to_try = [
            # Company name elements with proper links (highest priority)
            '.com_nam',
            'div.clsProDet',      # Product search results container
            'ul.pp_list li',      # Category browsing - Popular Products section
            '.pp_iteam',          # Individual product items
            '.popular_products li',
            '.product-item',
            '.listing-item',
            '.search-result'
        ]

        supplier_elements = []
        used_selector = None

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
                supplier_data = self._extract_supplier_from_element(
                    element, used_selector)

                if supplier_data and supplier_data.get('company_name'):
                    company_name = supplier_data['company_name']

                    if company_name not in seen_suppliers:
                        suppliers.append(supplier_data)
                        seen_suppliers.add(company_name)

            except Exception as e:
                self.logger.error(f"Error extracting supplier details: {e}")
                continue

        return suppliers

    def _extract_supplier_from_element(
        self,
        element: BeautifulSoup,
        selector_used: str = None
    ) -> Optional[Dict[str, Any]]:
        """
        Extract supplier information from listing element.

        Returns data in standardized format as specified in requirements.

        Args:
            element: BeautifulSoup element containing supplier data
            selector_used: Which selector was used to find this element

        Returns:
            Dictionary with standardized supplier data or None if extraction failed
        """
        try:
            # Handle different selectors
            if selector_used == '.com_nam':
                return self._extract_from_com_nam(element)
            elif selector_used == 'div.clsProDet':
                return self._extract_from_search_results(element)
            else:
                return self._extract_from_category_page(element)

        except Exception as e:
            self.logger.error(f"Error in _extract_supplier_from_element: {e}")
            return None

    def parse_listing_page(self, html: str) -> List[Dict[str, Any]]:
        """
        Parse supplier listings from search results page (legacy method).

        This method is kept for backward compatibility with the base class.
        New code should use parse_results() instead.

        Args:
            html: Raw HTML string to parse

        Returns:
            List of dictionaries containing supplier data
        """
        soup = self.parse_html(html)
        if soup:
            return self.parse_results(soup)
        return []

    def _extract_from_com_nam(self, element: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """
        Extract supplier info from .com_nam elements (direct company links).

        Returns data in standardized format.

        Args:
            element: BeautifulSoup element with class .com_nam

        Returns:
            Dictionary with standardized supplier data or None if extraction failed
        """
        try:
            # The element itself is the company link with proper href
            company_name = element.get_text(strip=True)
            company_url = element.get('href')

            if not company_name or not company_url:
                return None

            # Ensure the URL is absolute
            if company_url.startswith('/'):
                company_url = f"{self.base_url}{company_url}"
            elif not company_url.startswith('http'):
                company_url = f"{self.base_url}/{company_url}"

            # For .com_nam elements, we need to find the associated product info
            product = "Not specified"

            # Try to find product info in parent containers or siblings
            parent_container = element.find_parent()
            if parent_container:
                product_elem = parent_container.select_one('h3 a')
                if product_elem:
                    product = product_elem.get_text(strip=True)

            # Fetch detailed contact information from company profile if enabled
            contact_details = {}
            if self.fetch_profiles and company_url:
                contact_details = self.fetch_company_profile(company_url) or {}

            # Return standardized format
            return {
                'company_name': company_name,
                'product': product,
                'city': contact_details.get('city') or "Not specified",
                'state': contact_details.get('state'),
                'website': company_url,
                'email': contact_details.get('email'),
                'phone': contact_details.get('phone'),
                'contact_person': contact_details.get('contact_person'),
                'full_address': contact_details.get('full_address'),
                'source': 'exportersindia',
                'raw_description': None
            }

        except Exception as e:
            self.logger.error(f"Error extracting from .com_nam: {e}")
            return None

    def _extract_from_search_results(self, element: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """
        Extract supplier info from product search results (term= search).

        Returns data in standardized format.

        Args:
            element: BeautifulSoup element from search results

        Returns:
            Dictionary with standardized supplier data or None if extraction failed
        """
        try:
            # Get product name from h3 > a title or text
            product_elem = element.select_one('h3 a')
            product = product_elem.get_text(
                strip=True) if product_elem else "Not specified"

            # Get company name from the associated com_address section
            parent_container = element.find_parent()
            company_elem = None

            if parent_container:
                company_elem = parent_container.select_one('.com_nam')
                if not company_elem:
                    # Try looking in nearby elements
                    siblings = parent_container.find_next_siblings()
                    for sibling in siblings:
                        company_elem = sibling.select_one('.com_nam')
                        if company_elem:
                            break

            if not company_elem:
                return None

            company_name = company_elem.get_text(strip=True)
            company_url = company_elem.get(
                'href') if company_elem.get('href') else None

            # Ensure absolute URL
            if company_url:
                if company_url.startswith('/'):
                    company_url = f"{self.base_url}{company_url}"
                elif not company_url.startswith('http'):
                    company_url = f"{self.base_url}/{company_url}"

            # Look for location info
            location = "Not specified"
            location_elem = parent_container.select_one(
                '.location, .city, .address') if parent_container else None
            if location_elem:
                location = location_elem.get_text(strip=True)

            # Return standardized format
            return {
                'company_name': company_name,
                'product': product,
                'city': location,
                'state': None,
                'website': company_url,
                'email': None,
                'phone': None,
                'source': 'exportersindia',
                'raw_description': None
            }

        except Exception as e:
            self.logger.error(f"Error extracting from search results: {e}")
            return None

    def _extract_from_category_page(self, element: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """
        Extract supplier info from category page format (pp_list).

        Returns data in standardized format.

        Args:
            element: BeautifulSoup element from category page

        Returns:
            Dictionary with standardized supplier data or None if extraction failed
        """
        try:
            # Extract company name
            name_selectors = [
                '.pp_supplier',
                '.company-name',
                '.business-name',
                '.supplier-name',
                '.profile-title',
                '.listing-title',
                'h3 a', 'h2 a', 'h4 a',
                'a[title]', 'strong', 'b'
            ]

            name = None
            for selector in name_selectors:
                name_elem = element.select_one(selector)
                if name_elem:
                    name = name_elem.get_text(strip=True)
                    if name and len(name) > 3:
                        break

            if not name:
                return None

            # Extract product information
            product_selectors = [
                '.pp_title',
                '.product-name',
                '.service-name',
                '.product-category',
                '.listing-title'
            ]

            product = "Not specified"
            for selector in product_selectors:
                prod_elem = element.select_one(selector)
                if prod_elem:
                    product = prod_elem.get_text(strip=True)
                    if product:
                        break

            # Try to find location
            location_selectors = [
                '.location', '.address', '.city', '.place',
                '.company-location', '.supplier-location'
            ]

            location = "Not specified"
            for selector in location_selectors:
                loc_elem = element.select_one(selector)
                if loc_elem:
                    location = loc_elem.get_text(strip=True)
                    if location:
                        break

            # Try to find profile URL
            url_selectors = ['a[href]',
                             '[href*="profile"]', '[href*="company"]']

            url = None
            for selector in url_selectors:
                url_elem = element.select_one(selector)
                if url_elem and url_elem.get('href'):
                    href = url_elem.get('href')
                    if href.startswith('http') or href.startswith('/'):
                        url = href if href.startswith(
                            'http') else f"{self.base_url}{href}"
                        break

            # Return standardized format
            return {
                'company_name': name,
                'product': product,
                'city': location,
                'state': None,
                'website': url,
                'email': None,
                'phone': None,
                'source': 'exportersindia',
                'raw_description': None
            }

        except Exception as e:
            self.logger.error(f"Error extracting from category page: {e}")
            return None

    def handle_pagination(self, soup: BeautifulSoup) -> Optional[str]:
        """
        Handle pagination for ExportersIndia.

        Args:
            soup: BeautifulSoup object of current page

        Returns:
            str: URL of next page, or None if no more pages
        """
        try:
            # Look for next page link
            next_links = (
                soup.find_all(class_=lambda x: x and 'next' in x.lower() and 'disabled' not in x.lower() if x else False) +
                soup.find_all('a', rel='next') +
                soup.find_all('a', string=lambda text: text and any(
                    keyword in text for keyword in ['Next', '>']) if text else False)
            )

            for next_link in next_links:
                if next_link.get('href'):
                    href = next_link.get('href')
                    if href.startswith('http'):
                        return href
                    elif href.startswith('/'):
                        return f"{self.base_url}{href}"

            return None

        except Exception as e:
            self.logger.error(f"Error handling pagination: {e}")
            return None

    def extract_supplier_details(self, element, selector_used: str = None) -> Optional[Supplier]:
        """
        Extract supplier details from a single HTML element (legacy method).

        This method is kept for backward compatibility with the base class.
        New code should use _extract_supplier_from_element() instead.

        Args:
            element: BeautifulSoup element containing supplier data
            selector_used: Which selector was used to find this element

        Returns:
            Supplier object or None if extraction failed
        """
        supplier_data = self._extract_supplier_from_element(
            element, selector_used)

        if supplier_data:
            try:
                return Supplier(
                    company_name=supplier_data.get('company_name', 'Unknown'),
                    product=supplier_data.get('product', 'Not specified'),
                    city=supplier_data.get('city', 'Not specified'),
                    state=supplier_data.get('state'),
                    phone=supplier_data.get('phone'),
                    email=supplier_data.get('email'),
                    website=supplier_data.get('website'),
                    contact_person=supplier_data.get('contact_person'),
                    full_address=supplier_data.get('full_address'),
                    source='exportersindia'
                )
            except Exception as e:
                self.logger.error(f"Error creating Supplier from data: {e}")
                return None

        return None

    def fetch_company_profile(self, profile_url: str) -> Optional[Dict[str, Any]]:
        """
        Fetch detailed contact information from a company profile page.

        Uses base class _make_request() for automatic retry and rate limiting.

        Args:
            profile_url: URL to the company profile page

        Returns:
            Dict with contact details or None if failed
        """
        try:
            self.logger.debug(f"Fetching company profile: {profile_url}")

            # Apply rate limiting before profile fetch
            self._apply_rate_limit()

            # Use base class request method with automatic retry
            response = self._make_request(profile_url, timeout=15)

            if not response or response.status_code != 200:
                self.logger.warning(
                    f"Failed to fetch profile: {profile_url} "
                    f"(Status: {response.status_code if response else 'No response'})")
                return None

            # Parse HTML using base class method
            soup = self.parse_html(response.text)

            if not soup:
                self.logger.error("Failed to parse profile HTML")
                return None

            contact_details = {
                'phone': None,
                'email': None,
                'full_address': None,
                'contact_person': None,
                'city': None,
                'state': None
            }

            # Extract contact person
            contact_person_elems = soup.find_all(
                ['h2', 'strong', 'b'],
                string=lambda text: text and any(
                    keyword in text for keyword in
                    ['Contact', 'Proprietor', 'Director',
                        'Manager', 'Contact Person']
                )
            )

            for elem in contact_person_elems:
                text = elem.get_text(strip=True)
                if ':' in text:
                    contact_details['contact_person'] = text.split(':', 1)[
                        1].strip()
                elif '(' in text:
                    contact_details['contact_person'] = text.split('(')[
                        0].strip()
                else:
                    contact_details['contact_person'] = text
                break

            # Extract full address
            address_elements = (
                soup.find_all(class_=lambda x: x and any(
                    keyword in x.lower() for keyword in ['address', 'location']
                )) +
                soup.find_all(
                    ['div', 'p'], string=lambda text: text and 'Address' in text)
            )

            for elem in address_elements:
                addr_text = elem.get_text(strip=True)
                if len(addr_text) > 20:  # Valid address should be substantial
                    contact_details['full_address'] = addr_text
                    # Extract city and state from address
                    self._extract_location_from_address(
                        addr_text, contact_details)
                    break

            # Phone extraction disabled - ExportersIndia provides fake numbers
            contact_details['phone'] = None

            # Enhanced email extraction
            contact_details['email'] = self._extract_email_comprehensive(
                soup, response.text)

            # Try to reveal any hidden contact information
            revealed_info = self._try_reveal_contact_info(soup, profile_url)
            if not contact_details['phone'] and revealed_info['phone']:
                contact_details['phone'] = revealed_info['phone']
            if not contact_details['email'] and revealed_info['email']:
                contact_details['email'] = revealed_info['email']

            return contact_details

        except Exception as e:
            self.logger.error(
                f"Error fetching company profile {profile_url}: {e}")
            return None

    def _extract_email_comprehensive(self, soup: BeautifulSoup, page_text: str) -> Optional[str]:
        """
        Comprehensive email extraction with multiple strategies.

        Args:
            soup: BeautifulSoup object of the page
            page_text: Raw HTML text

        Returns:
            Email address or None if not found
        """
        # Strategy 1: Direct mailto links
        email_links = soup.find_all('a', href=lambda x: x and 'mailto:' in x)
        for link in email_links:
            email = link.get('href').replace('mailto:', '').strip()
            if self._is_valid_business_email(email):
                return email

        # Strategy 2: Look for "View Contact" or "Show Email" buttons and nearby content
        # Use find_all with lambda instead of :contains() which isn't supported
        contact_buttons = (
            soup.find_all('a', string=lambda text: text and any(keyword in text for keyword in ['View Contact', 'Show Email', 'Contact'])) +
            soup.find_all('button', string=lambda text: text and 'Contact' in text if text else False) +
            soup.find_all(class_=lambda x: x and any(keyword in x.lower()
                          for keyword in ['contact-btn', 'view-contact', 'show-email']))
        )

        for button in contact_buttons:
            # Look for email in nearby elements or data attributes
            parent = button.find_parent()
            if parent:
                email = self._extract_email_from_element(parent)
                if email:
                    return email

            # Check for data attributes that might contain email
            for attr in button.attrs:
                if 'email' in attr.lower() or 'mail' in attr.lower():
                    email = button.get(attr)
                    if email and self._is_valid_business_email(email):
                        return email

        # Strategy 3: Look in contact information sections
        contact_sections = soup.find_all(['div', 'section', 'span'],
                                         class_=lambda x: x and any(keyword in x.lower()
                                                                    for keyword in ['contact', 'email', 'mail', 'reach']))

        for section in contact_sections:
            email = self._extract_email_from_element(section)
            if email:
                return email

        # Strategy 4: Search for email patterns in visible text (excluding scripts/styles)
        # Remove script and style content first
        for script in soup(["script", "style"]):
            script.decompose()

        visible_text = soup.get_text()
        email = self._extract_email_from_text(visible_text)
        if email:
            return email

        # Strategy 5: Search in HTML source for obfuscated emails
        # Look for patterns like "user [at] domain [dot] com"
        obfuscated_patterns = [
            r'(\w+)\s*\[at\]\s*(\w+)\s*\[dot\]\s*(\w+)',
            r'(\w+)\s*@\s*(\w+)\s*\.\s*(\w+)',
            r'(\w+)\s*AT\s*(\w+)\s*DOT\s*(\w+)',
        ]

        for pattern in obfuscated_patterns:
            matches = re.finditer(pattern, page_text, re.IGNORECASE)
            for match in matches:
                if len(match.groups()) >= 3:
                    email = f"{match.group(1)}@{match.group(2)}.{match.group(3)}"
                    if self._is_valid_business_email(email):
                        return email

        return None

    def _extract_email_from_element(self, element) -> Optional[str]:
        """Extract email from a BeautifulSoup element."""
        if not element:
            return None

        # Check element text
        text = element.get_text()
        email = self._extract_email_from_text(text)
        if email:
            return email

        # Check data attributes
        for attr_name, attr_value in element.attrs.items():
            if isinstance(attr_value, str) and '@' in attr_value:
                if self._is_valid_business_email(attr_value):
                    return attr_value

        return None

    def _extract_email_from_text(self, text: str) -> Optional[str]:
        """Extract email from text using regex patterns."""
        # Comprehensive email regex pattern
        email_patterns = [
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            r'\b[A-Za-z0-9._%+-]+\s*@\s*[A-Za-z0-9.-]+\s*\.\s*[A-Za-z]{2,}\b',
        ]

        for pattern in email_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for email in matches:
                # Clean up the email (remove extra spaces)
                clean_email = re.sub(r'\s+', '', email)
                if self._is_valid_business_email(clean_email):
                    return clean_email

        return None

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

    def _extract_phone_comprehensive(self, soup: BeautifulSoup, page_text: str) -> Optional[str]:
        """
        Enhanced phone number extraction with multiple strategies.

        Args:
            soup: BeautifulSoup object of the page
            page_text: Raw HTML text

        Returns:
            Phone number or None if not found
        """
        # Strategy 1: Look for tel: links
        phone_links = soup.find_all('a', href=lambda x: x and 'tel:' in x)
        for link in phone_links:
            phone = link.get('href').replace('tel:', '').strip()
            if self._is_valid_indian_phone(phone):
                return phone

        # Strategy 2: Look in contact sections
        contact_sections = soup.find_all(['div', 'section', 'span'],
                                         class_=lambda x: x and any(keyword in x.lower()
                                                                    for keyword in ['contact', 'phone', 'mobile', 'call']))

        for section in contact_sections:
            phone = self._extract_phone_from_element(section)
            if phone:
                return phone

        # Strategy 3: Look for "View Contact" buttons and nearby content
        contact_buttons = (
            soup.find_all('a', string=lambda text: text and 'View Contact' in text if text else False) +
            soup.find_all('button', string=lambda text: text and 'Contact' in text if text else False) +
            soup.find_all(
                class_=lambda x: x and 'contact' in x.lower() if x else False)
        )
        for button in contact_buttons:
            parent = button.find_parent()
            if parent:
                phone = self._extract_phone_from_element(parent)
                if phone:
                    return phone

        # Strategy 4: Search visible text
        for script in soup(["script", "style"]):
            script.decompose()

        visible_text = soup.get_text()
        phone = self._extract_phone_from_text(visible_text)
        if phone:
            return phone

        return None

    def _extract_phone_from_element(self, element) -> Optional[str]:
        """Extract phone number from a BeautifulSoup element."""
        if not element:
            return None

        text = element.get_text()
        return self._extract_phone_from_text(text)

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

    def _try_reveal_contact_info(self, soup: BeautifulSoup, profile_url: str) -> Dict[str, Any]:
        """
        Attempt to reveal hidden contact information by simulating button clicks.
        This is a placeholder for future enhancement with Selenium if needed.

        Args:
            soup: BeautifulSoup object of the page
            profile_url: URL of the profile page

        Returns:
            Dictionary with any revealed contact info
        """
        revealed_info = {'phone': None, 'email': None}

        # Look for contact reveal patterns in the HTML
        # Check for JavaScript variables or hidden elements that might contain contact info
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string:
                script_content = script.string

                # Look for phone patterns in JavaScript
                phone_matches = re.findall(
                    r'["\'](\+?91[\s-]?\d{10})["\']', script_content)
                for phone in phone_matches:
                    if self._is_valid_indian_phone(phone):
                        revealed_info['phone'] = self._clean_phone_number(
                            phone)
                        break

                # Look for email patterns in JavaScript
                email_matches = re.findall(
                    r'["\']([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})["\']', script_content)
                for email in email_matches:
                    if self._is_valid_business_email(email):
                        revealed_info['email'] = email
                        break

        # Check for hidden form fields or data attributes
        hidden_inputs = soup.find_all('input', type='hidden')
        for input_field in hidden_inputs:
            value = input_field.get('value', '')
            name = input_field.get('name', '').lower()

            if 'phone' in name or 'mobile' in name:
                if self._is_valid_indian_phone(value):
                    revealed_info['phone'] = self._clean_phone_number(value)
            elif 'email' in name or 'mail' in name:
                if self._is_valid_business_email(value):
                    revealed_info['email'] = value

        return revealed_info

    def _extract_location_from_address(self, address: str, contact_details: Dict[str, Any]):
        """Extract city and state from address text."""
        # Common Indian states and cities
        states = [
            'Gujarat', 'Maharashtra', 'Delhi', 'Tamil Nadu', 'Karnataka',
            'Punjab', 'Haryana', 'Rajasthan', 'Uttar Pradesh', 'West Bengal'
        ]

        cities = [
            'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad',
            'Pune', 'Ahmedabad', 'Surat', 'Rajkot', 'Vadodara', 'Nashik'
        ]

        for state in states:
            if state in address:
                contact_details['state'] = state
                break

        for city in cities:
            if city in address:
                contact_details['city'] = city
                break
