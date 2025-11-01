"""
Data cleaning utilities for normalizing scraped supplier data.
"""
import re
from typing import Optional, Dict, Any, Tuple
from urllib.parse import urlparse, urlunparse
from ..utils import get_logger
from ..models import Supplier


logger = get_logger(__name__)


def clean_company_name(name: Optional[str]) -> str:
    """
    Clean and standardize company name.

    Args:
        name: Raw company name

    Returns:
        str: Cleaned company name
    """
    try:
        if not name:
            return ""

        # Convert to string and strip whitespace
        cleaned = str(name).strip()

        if not cleaned:
            return ""

        # Remove extra whitespace and normalize spaces
        cleaned = re.sub(r'\s+', ' ', cleaned)

        # Remove common unwanted characters but keep important punctuation
        cleaned = re.sub(r'[^\w\s&.,()-]', '', cleaned)

        # Capitalize first letter of each word (title case)
        cleaned = cleaned.title()

        # Fix common title case issues
        cleaned = re.sub(r'\bAnd\b', 'and', cleaned)
        cleaned = re.sub(r'\bOf\b', 'of', cleaned)
        cleaned = re.sub(r'\bThe\b', 'the', cleaned)
        cleaned = re.sub(r'\bIn\b', 'in', cleaned)
        cleaned = re.sub(r'\bFor\b', 'for', cleaned)

        # Standardize common business suffixes
        suffix_mappings = {
            r'\bPvt\.?\s*Ltd\.?\b': 'Pvt. Ltd.',
            r'\bPrivate\s+Limited\b': 'Pvt. Ltd.',
            r'\bLtd\.?\b': 'Ltd.',
            r'\bLimited\b': 'Ltd.',
            r'\bLlp\.?\b': 'LLP',
            r'\bLlc\.?\b': 'LLC',
            r'\bInc\.?\b': 'Inc.',
            r'\bCorp\.?\b': 'Corp.',
            r'\bCo\.?\b': 'Co.',
            r'\b&\s*Co\.?\b': '& Co.',
        }

        for pattern, replacement in suffix_mappings.items():
            cleaned = re.sub(pattern, replacement,
                             cleaned, flags=re.IGNORECASE)

        # ⭐ NEW: Remove multiple consecutive periods
        cleaned = re.sub(r'\.{2,}', '.', cleaned)

        logger.debug(f"Cleaned company name: '{name}' -> '{cleaned}'")
        return cleaned.strip()

    except Exception as e:
        logger.error(f"Error cleaning company name '{name}': {e}")
        return str(name) if name else ""


def clean_url(url: Optional[str]) -> str:
    """
    Clean and validate URL format.

    Args:
        url: Raw URL string

    Returns:
        str: Cleaned and validated URL
    """
    try:
        if not url:
            return ""

        # Convert to string and strip whitespace
        cleaned = str(url).strip().lower()

        if not cleaned:
            return ""

        # Remove common prefixes that might be incorrectly included
        cleaned = re.sub(r'^(website:|url:|link:)\s*',
                         '', cleaned, flags=re.IGNORECASE)

        # Add protocol if missing
        if not cleaned.startswith(('http://', 'https://')):
            if cleaned.startswith('www.'):
                cleaned = 'https://' + cleaned
            elif '.' in cleaned and not cleaned.startswith(('ftp://', 'mailto:')):
                cleaned = 'https://' + cleaned

        # Parse URL to validate and normalize
        try:
            parsed = urlparse(cleaned)

            # Check if we have a valid domain
            if not parsed.netloc:
                logger.warning(f"Invalid URL format: {url}")
                return ""

            # Reconstruct URL with normalized components
            normalized = urlunparse((
                parsed.scheme or 'https',
                parsed.netloc.lower(),
                parsed.path,
                parsed.params,
                parsed.query,
                parsed.fragment
            ))

            logger.debug(f"Cleaned URL: '{url}' -> '{normalized}'")
            return normalized

        except Exception as parse_error:
            logger.warning(f"Could not parse URL '{cleaned}': {parse_error}")
            return ""

    except Exception as e:
        logger.error(f"Error cleaning URL '{url}': {e}")
        return ""


def clean_email(email: Optional[str]) -> str:
    """
    Validate and normalize email address.

    Args:
        email: Raw email string

    Returns:
        str: Cleaned and validated email
    """
    try:
        if not email:
            return ""

        # Convert to string and strip whitespace
        cleaned = str(email).strip().lower()

        if not cleaned:
            return ""

        # Remove common prefixes
        cleaned = re.sub(r'^(email:|e-mail:|mail:)\s*',
                         '', cleaned, flags=re.IGNORECASE)

        # Basic email validation regex
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

        if re.match(email_pattern, cleaned):
            logger.debug(f"Cleaned email: '{email}' -> '{cleaned}'")
            return cleaned
        else:
            logger.warning(f"Invalid email format: {email}")
            return ""

    except Exception as e:
        logger.error(f"Error cleaning email '{email}': {e}")
        return ""


def clean_phone(phone: Optional[str]) -> str:
    """
    Format Indian phone numbers consistently in +91 format.

    Args:
        phone: Raw phone number string

    Returns:
        str: Cleaned phone number in +91 format
    """
    try:
        if not phone:
            return ""

        # Convert to string and remove all non-digit characters initially
        cleaned = str(phone).strip()

        if not cleaned:
            return ""

        # Remove common prefixes
        cleaned = re.sub(r'^(phone:|ph:|tel:|mobile:|mob:)\s*',
                         '', cleaned, flags=re.IGNORECASE)

        # Extract digits only
        digits = re.sub(r'\D', '', cleaned)

        if not digits:
            return ""

        # Handle different Indian phone number formats
        if len(digits) == 10 and digits[0] in '6789':
            # 10-digit mobile number
            formatted = f"+91 {digits[:5]} {digits[5:]}"
        elif len(digits) == 12 and digits.startswith('91') and digits[2] in '6789':
            # 12-digit with country code
            mobile = digits[2:]
            formatted = f"+91 {mobile[:5]} {mobile[5:]}"
        elif len(digits) == 13 and digits.startswith('91') and digits[3] in '6789':
            # 13-digit with country code (extra digit)
            mobile = digits[3:]
            formatted = f"+91 {mobile[:5]} {mobile[5:]}"
        elif len(digits) >= 10 and len(digits) <= 11 and digits.startswith('0'):
            # Landline with STD code
            if len(digits) == 10:
                formatted = f"+91 {digits[:3]} {digits[3:6]} {digits[6:]}"
            else:
                formatted = f"+91 {digits[:4]} {digits[4:7]} {digits[7:]}"
        elif len(digits) >= 6 and len(digits) <= 8:
            # Short landline number (assume needs STD code)
            formatted = f"+91 {digits}"
        else:
            logger.warning(f"Unrecognized phone format: {phone}")
            return cleaned  # Return original if can't format

        logger.debug(f"Cleaned phone: '{phone}' -> '{formatted}'")
        return formatted

    except Exception as e:
        logger.error(f"Error cleaning phone '{phone}': {e}")
        return str(phone) if phone else ""


def clean_location(location: Optional[str]) -> Tuple[str, str]:
    """
    Parse location string into city and state components.

    Args:
        location: Raw location string (e.g., "Mumbai, Maharashtra")

    Returns:
        Tuple[str, str]: (city, state)
    """
    try:
        if not location:
            return "", ""

        # Convert to string and strip whitespace
        cleaned = str(location).strip()

        if not cleaned:
            return "", ""

        # Remove common prefixes
        cleaned = re.sub(r'^(location:|address:|city:)\s*',
                         '', cleaned, flags=re.IGNORECASE)

        # Split by common separators
        parts = re.split(r'[,;|]', cleaned)

        if len(parts) >= 2:
            city = parts[0].strip().title()
            state = parts[1].strip().title()
        elif len(parts) == 1:
            # Try to identify if it's a known state or city
            part = parts[0].strip().title()

            # Common Indian states (partial list)
            indian_states = {
                'Maharashtra', 'Gujarat', 'Karnataka', 'Tamil Nadu', 'Uttar Pradesh',
                'Rajasthan', 'Madhya Pradesh', 'West Bengal', 'Bihar', 'Andhra Pradesh',
                'Telangana', 'Kerala', 'Haryana', 'Punjab', 'Assam', 'Odisha',
                'Jharkhand', 'Himachal Pradesh', 'Uttarakhand', 'Chhattisgarh',
                'Delhi', 'Goa', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland',
                'Sikkim', 'Tripura', 'Arunachal Pradesh'
            }

            if part in indian_states:
                city, state = "", part
            else:
                city, state = part, ""
        else:
            city, state = "", ""

        logger.debug(
            f"Cleaned location: '{location}' -> city: '{city}', state: '{state}'")
        return city, state

    except Exception as e:
        logger.error(f"Error cleaning location '{location}': {e}")
        return "", ""


def standardize_supplier_data(raw_dict: Dict[str, Any], source: str) -> Optional[Supplier]:
    """
    Convert raw scraped dictionary to cleaned Supplier object.

    Args:
        raw_dict: Raw scraped data dictionary
        source: Source website name

    Returns:
        Supplier: Cleaned Supplier object or None if invalid
    """
    try:
        if not raw_dict:
            logger.warning("Empty raw data dictionary provided")
            return None

        logger.debug(f"Standardizing supplier data from {source}: {raw_dict}")

        # Clean individual fields
        company_name = clean_company_name(raw_dict.get('company_name'))
        product = clean_company_name(raw_dict.get(
            'product'))  # Same cleaning as company
        website = clean_url(raw_dict.get('website'))
        email = clean_email(raw_dict.get('email'))
        phone = clean_phone(raw_dict.get('phone'))

        # Handle location - could be separate city/state or combined
        city = raw_dict.get('city', '')
        state = raw_dict.get('state', '')

        if not city and not state and raw_dict.get('location'):
            city, state = clean_location(raw_dict.get('location'))
        else:
            if city:
                city = clean_company_name(city)
            if state:
                state = clean_company_name(state)

        # Validate required fields
        if not company_name:
            logger.warning("Missing required field: company_name")
            return None

        if not product:
            logger.warning("Missing required field: product")
            return None

        # Create Supplier object
        supplier_data = {
            'company_name': company_name,
            'product': product,
            'city': city or None,
            'state': state or None,
            'website': website or None,
            'email': email or None,
            'phone': phone or None,
            'source': source
        }

        supplier = Supplier(**supplier_data)
        logger.info(
            f"Successfully created Supplier object for: {company_name}")
        return supplier

    except Exception as e:
        logger.error(f"Error standardizing supplier data: {e}")
        logger.debug(f"Raw data that caused error: {raw_dict}")
        return None


def validate_supplier_data(supplier: Supplier) -> Dict[str, bool]:
    """
    Validate supplier data quality and completeness.

    Args:
        supplier: Supplier object to validate

    Returns:
        Dict[str, bool]: Validation results for each field
    """
    try:
        validation_results = {
            'has_company_name': bool(supplier.company_name and supplier.company_name.strip()),
            'has_product': bool(supplier.product and supplier.product.strip()),
            'has_location': bool(supplier.city or supplier.state),
            'has_contact_info': bool(supplier.email or supplier.phone or supplier.website),
            'valid_email': bool(supplier.email and '@' in supplier.email),
            'valid_phone': bool(supplier.phone and '+91' in supplier.phone),
            'valid_website': bool(supplier.website and supplier.website.startswith('http')),
        }

        validation_results['is_complete'] = all([
            validation_results['has_company_name'],
            validation_results['has_product'],
            validation_results['has_contact_info']
        ])

        logger.debug(
            f"Validation results for {supplier.company_name}: {validation_results}")
        return validation_results

    except Exception as e:
        logger.error(f"Error validating supplier data: {e}")
        return {key: False for key in ['has_company_name', 'has_product', 'has_location',
                                       'has_contact_info', 'valid_email', 'valid_phone',
                                       'valid_website', 'is_complete']}


def clean_text_content(text: Optional[str]) -> str:
    """
    General text cleaning utility.

    Args:
        text: Raw text content

    Returns:
        str: Cleaned text
    """
    try:
        if not text:
            return ""

        # Convert to string and handle encoding issues
        cleaned = str(text).strip()

        # Remove excessive whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)

        # Remove invisible characters and control characters
        cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', cleaned)

        # Remove common HTML entities that might have been missed
        html_entities = {
            '&amp;': '&',
            '&lt;': '<',
            '&gt;': '>',
            '&quot;': '"',
            '&#39;': "'",
            '&nbsp;': ' '
        }

        for entity, replacement in html_entities.items():
            cleaned = cleaned.replace(entity, replacement)

        return cleaned.strip()

    except Exception as e:
        logger.error(f"Error cleaning text content: {e}")
        return str(text) if text else ""
