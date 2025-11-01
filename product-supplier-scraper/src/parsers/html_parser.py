"""
HTML parsing utilities using BeautifulSoup4.
"""
import re
from typing import List, Optional, Union
from bs4 import BeautifulSoup, Tag, NavigableString
from ..utils import get_logger


logger = get_logger(__name__)


def parse_html(html_content: str, parser: str = 'lxml') -> Optional[BeautifulSoup]:
    """
    Parse HTML content and return BeautifulSoup object.

    Args:
        html_content: Raw HTML content string
        parser: Parser to use ('lxml', 'html.parser', 'html5lib')

    Returns:
        BeautifulSoup: Parsed HTML object or None on failure
    """
    try:
        if not html_content or not html_content.strip():
            logger.warning("Empty HTML content provided")
            return None

        soup = BeautifulSoup(html_content, parser)
        logger.debug(
            f"Successfully parsed HTML content ({len(html_content)} chars)")
        return soup

    except Exception as e:
        logger.error(f"Error parsing HTML content: {e}")
        return None


def extract_text(soup: BeautifulSoup, selector: str) -> Optional[str]:
    """
    Extract text content from CSS selector.

    Args:
        soup: BeautifulSoup object
        selector: CSS selector string

    Returns:
        str: Extracted text or None if not found
    """
    try:
        element = soup.select_one(selector)
        if element:
            text = element.get_text(strip=True)
            logger.debug(f"Extracted text from '{selector}': {text[:50]}...")
            return text

        logger.debug(f"No element found for selector: {selector}")
        return None

    except Exception as e:
        logger.error(f"Error extracting text with selector '{selector}': {e}")
        return None


def extract_attribute(soup: BeautifulSoup, selector: str, attribute: str) -> Optional[str]:
    """
    Extract attribute value from element matching CSS selector.

    Args:
        soup: BeautifulSoup object
        selector: CSS selector string
        attribute: Attribute name (e.g., 'href', 'src', 'data-id')

    Returns:
        str: Attribute value or None if not found
    """
    try:
        element = soup.select_one(selector)
        if element and element.has_attr(attribute):
            value = element.get(attribute)
            logger.debug(f"Extracted {attribute} from '{selector}': {value}")
            return value

        logger.debug(
            f"No {attribute} attribute found for selector: {selector}")
        return None

    except Exception as e:
        logger.error(
            f"Error extracting {attribute} with selector '{selector}': {e}")
        return None


def extract_all(soup: BeautifulSoup, selector: str) -> List[Tag]:
    """
    Extract all elements matching CSS selector.

    Args:
        soup: BeautifulSoup object
        selector: CSS selector string

    Returns:
        List[Tag]: List of matching elements
    """
    try:
        elements = soup.select(selector)
        logger.debug(
            f"Found {len(elements)} elements for selector: {selector}")
        return elements

    except Exception as e:
        logger.error(
            f"Error extracting all elements with selector '{selector}': {e}")
        return []


def safe_extract(soup: BeautifulSoup, selector: str, default: str = "") -> str:
    """
    Safely extract text with default value if selector not found.

    Args:
        soup: BeautifulSoup object
        selector: CSS selector string
        default: Default value to return if extraction fails

    Returns:
        str: Extracted text or default value
    """
    try:
        text = extract_text(soup, selector)
        if text:
            return clean_whitespace(text)

        logger.debug(
            f"Using default value for selector '{selector}': {default}")
        return default

    except Exception as e:
        logger.error(f"Error in safe_extract with selector '{selector}': {e}")
        return default


def extract_email(text: str) -> List[str]:
    """
    Extract email addresses from text using regex.

    Args:
        text: Text content to search

    Returns:
        List[str]: List of found email addresses
    """
    try:
        if not text:
            return []

        # Comprehensive email regex pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)

        # Remove duplicates while preserving order
        unique_emails = list(dict.fromkeys(emails))

        if unique_emails:
            logger.debug(
                f"Found {len(unique_emails)} email(s): {unique_emails}")

        return unique_emails

    except Exception as e:
        logger.error(f"Error extracting emails from text: {e}")
        return []


def extract_phone(text: str) -> List[str]:
    """
    Extract Indian phone numbers from text using regex.

    Args:
        text: Text content to search

    Returns:
        List[str]: List of found phone numbers
    """
    try:
        if not text:
            return []

        phone_numbers = []

        # Indian phone number patterns
        patterns = [
            # +91-XXXXX-XXXXX or +91 XXXXX XXXXX
            r'\+91[-\s]?[6-9]\d{4}[-\s]?\d{5}',
            # 0XX-XXXX-XXXX (STD codes)
            r'0\d{2,4}[-\s]?\d{3,4}[-\s]?\d{4}',
            # 10-digit mobile numbers (starting with 6-9)
            r'\b[6-9]\d{9}\b',
            # International format
            r'\+91[-\s]?\d{10}',
            # With country code without +
            r'91[-\s]?[6-9]\d{9}',
            # Landline with area code
            r'\b0\d{2,4}[-\s]?\d{6,8}\b'
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            phone_numbers.extend(matches)

        # Clean and normalize phone numbers
        cleaned_numbers = []
        for number in phone_numbers:
            # Remove common separators and spaces
            cleaned = re.sub(r'[-\s()]', '', number)
            # Remove leading +91 or 91 for consistency
            cleaned = re.sub(r'^(\+?91)', '', cleaned)

            # Validate length (should be 10 digits for mobile, 6-11 for landline)
            if len(cleaned) >= 6 and len(cleaned) <= 11:
                cleaned_numbers.append(number)  # Keep original format

        # Remove duplicates while preserving order
        unique_numbers = list(dict.fromkeys(cleaned_numbers))

        if unique_numbers:
            logger.debug(
                f"Found {len(unique_numbers)} phone number(s): {unique_numbers}")

        return unique_numbers

    except Exception as e:
        logger.error(f"Error extracting phone numbers from text: {e}")
        return []


def clean_whitespace(text: str) -> str:
    """
    Clean text by removing extra whitespace and newlines.

    Args:
        text: Text to clean

    Returns:
        str: Cleaned text
    """
    try:
        if not text:
            return ""

        # Replace multiple whitespace characters with single space
        cleaned = re.sub(r'\s+', ' ', text)

        # Strip leading and trailing whitespace
        cleaned = cleaned.strip()

        return cleaned

    except Exception as e:
        logger.error(f"Error cleaning whitespace from text: {e}")
        return text if text else ""


def extract_contact_info(soup: BeautifulSoup, selectors: dict) -> dict:
    """
    Extract all contact information using provided selectors.

    Args:
        soup: BeautifulSoup object
        selectors: Dictionary of field names to CSS selectors

    Returns:
        dict: Dictionary of extracted contact information
    """
    contact_info = {}

    try:
        for field, selector in selectors.items():
            if isinstance(selector, list):
                # Try multiple selectors until one works
                for sel in selector:
                    value = safe_extract(soup, sel)
                    if value:
                        contact_info[field] = value
                        break
                else:
                    contact_info[field] = ""
            else:
                contact_info[field] = safe_extract(soup, selector)

        # Extract emails and phones from all text content if not found
        if not contact_info.get('email'):
            all_text = soup.get_text()
            emails = extract_email(all_text)
            contact_info['email'] = emails[0] if emails else ""

        if not contact_info.get('phone'):
            all_text = soup.get_text()
            phones = extract_phone(all_text)
            contact_info['phone'] = phones[0] if phones else ""

        logger.debug(f"Extracted contact info: {contact_info}")
        return contact_info

    except Exception as e:
        logger.error(f"Error extracting contact info: {e}")
        return {}


def validate_extraction(data: dict, required_fields: List[str]) -> bool:
    """
    Validate that required fields have been extracted.

    Args:
        data: Dictionary of extracted data
        required_fields: List of required field names

    Returns:
        bool: True if all required fields are present and non-empty
    """
    try:
        for field in required_fields:
            if not data.get(field) or not data[field].strip():
                logger.warning(f"Required field '{field}' is missing or empty")
                return False

        logger.debug("All required fields validated successfully")
        return True

    except Exception as e:
        logger.error(f"Error validating extraction: {e}")
        return False
