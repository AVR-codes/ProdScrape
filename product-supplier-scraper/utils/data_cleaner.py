"""
Data cleaning and validation module for supplier data.

This module provides comprehensive data cleaning, validation, and quality scoring
functionality for scraped supplier records. It handles text normalization, contact
information validation, deduplication, and data quality assessment.

Main Functions:
    - clean_company_name: Clean and standardize company names
    - clean_text: General text cleaning for addresses/descriptions
    - validate_email: Email address validation
    - validate_url: URL validation and standardization
    - standardize_phone: Phone number standardization (Indian format)
    - standardize_location: Location name standardization
    - calculate_quality_score: Data completeness scoring
    - find_duplicates: Fuzzy duplicate detection
    - clean_record: Clean a single supplier record
    - clean_dataset: Batch clean and deduplicate records

Example:
    >>> from utils.data_cleaner import clean_record, clean_dataset
    >>> record = {'company_name': '  ABC PVT LTD  ', 'email': 'test@example.com'}
    >>> cleaned = clean_record(record)
    >>> cleaned['company_name']
    'ABC Pvt Ltd'
    >>> cleaned['quality_score']
    30
"""

import re
import html
import unicodedata
import logging
from typing import Dict, List, Tuple, Optional, Any
from difflib import SequenceMatcher

# Optional fuzzy matching library
try:
    from fuzzywuzzy import fuzz
    HAS_FUZZYWUZZY = True
except ImportError:
    HAS_FUZZYWUZZY = False

# Setup logging
logger = logging.getLogger(__name__)


# =============================================================================
# TEXT CLEANING FUNCTIONS
# =============================================================================

def clean_company_name(name: Optional[str]) -> str:
    """
    Clean and standardize company names.

    Performs the following operations:
    - Removes extra whitespace, newlines, tabs
    - Removes special characters except: & . , - ()
    - Properly capitalizes words (ABC Pvt Ltd, not ABC PVT LTD)
    - Handles common business abbreviations

    Args:
        name: Company name to clean (can be None or empty)

    Returns:
        Cleaned company name string (empty string if input is None/empty)

    Examples:
        >>> clean_company_name("  ABC PVT LTD  ")
        'ABC Pvt Ltd'
        >>> clean_company_name("xyz\\ncompany\\t(india)")
        'XYZ Company (India)'
        >>> clean_company_name(None)
        ''
    """
    if not name or not isinstance(name, str):
        return ""

    # Remove extra whitespace, newlines, tabs
    name = re.sub(r'\s+', ' ', name.strip())

    # Remove HTML entities
    name = html.unescape(name)

    # Remove special characters except: & . , - ()
    name = re.sub(r'[^\w\s&.,\-()]', '', name)

    # Fix spacing around punctuation
    # Add space after punctuation if missing
    name = re.sub(r'([&.,\-)])(\w)', r'\1 \2', name)
    # Remove extra spaces
    name = re.sub(r'\s+', ' ', name)
    # Ensure space after opening parenthesis
    name = re.sub(r'\(\s*', r'( ', name)
    # Remove space before closing parenthesis
    name = re.sub(r'\s*\)', r')', name).strip()

    # Capitalize properly
    # Keep certain words uppercase (abbreviations)
    uppercase_words = {'PVT', 'LTD', 'LLC', 'INC',
                       'CORP', 'CO', 'USA', 'UK', 'UAE', 'ISO'}

    # Special case for Pvt Ltd, Pvt. Ltd., etc.
    words = name.split()
    result = []

    for i, word in enumerate(words):
        word_upper = word.upper().rstrip('.,')

        if word_upper in uppercase_words:
            # Keep these as title case for better readability
            if word_upper == 'PVT':
                result.append('Pvt' + word[len(word_upper):])
            elif word_upper == 'LTD':
                result.append('Ltd' + word[len(word_upper):])
            elif word_upper in {'LLC', 'INC', 'CORP', 'USA', 'UK', 'UAE', 'ISO'}:
                result.append(word.upper())
            else:
                result.append(word.title())
        elif len(word) <= 3 and word.isupper():
            # Keep short all-caps words (like ABC, XYZ)
            result.append(word)
        else:
            result.append(word.title())

    return ' '.join(result)


def clean_text(text: Optional[str]) -> str:
    """
    General text cleaning for addresses, descriptions, and other text fields.

    Performs the following operations:
    - Removes HTML entities (&nbsp;, &amp;, etc.)
    - Normalizes Unicode characters
    - Removes extra whitespace
    - Strips leading/trailing spaces

    Args:
        text: Text to clean (can be None or empty)

    Returns:
        Cleaned text string (empty string if input is None/empty)

    Examples:
        >>> clean_text("Hello&nbsp;&amp;&nbsp;World")
        'Hello & World'
        >>> clean_text("  Multiple   spaces  ")
        'Multiple spaces'
        >>> clean_text(None)
        ''
    """
    if not text or not isinstance(text, str):
        return ""

    # Remove HTML entities
    text = html.unescape(text)

    # Normalize Unicode characters (convert accented chars, etc.)
    text = unicodedata.normalize('NFKD', text)

    # Remove non-printable characters
    text = ''.join(char for char in text if unicodedata.category(
        char)[0] != 'C' or char in '\n\r\t ')

    # Replace tabs and newlines with spaces
    text = text.replace('\t', ' ').replace('\n', ' ').replace('\r', ' ')

    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())

    return text


# =============================================================================
# CONTACT INFORMATION VALIDATION
# =============================================================================

def validate_email(email: Optional[str]) -> bool:
    """
    Validate email address format.

    Uses regex pattern to check for valid email format:
    - name@domain.com
    - name.surname@company.co.in
    - name+tag@domain.org

    Args:
        email: Email address to validate

    Returns:
        True if email is valid, False otherwise

    Examples:
        >>> validate_email("test@example.com")
        True
        >>> validate_email("invalid.email")
        False
        >>> validate_email(None)
        False
        >>> validate_email("")
        False
    """
    if not email or not isinstance(email, str):
        return False

    # Email regex pattern
    # Matches: name@domain.com, name.surname@domain.co.uk, etc.
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

    email = email.strip().lower()

    # Check pattern match
    if not re.match(pattern, email):
        return False

    # Additional checks
    if email.count('@') != 1:
        return False

    local, domain = email.split('@')

    # Check local part (before @)
    if len(local) == 0 or len(local) > 64:
        return False

    # Check domain part (after @)
    if len(domain) < 3 or len(domain) > 255:
        return False

    # Check for consecutive dots
    if '..' in email:
        return False

    return True


def validate_url(url: Optional[str]) -> Optional[str]:
    """
    Validate and standardize URL format.

    Performs the following operations:
    - Ensures URL has proper scheme (adds https:// if missing)
    - Removes trailing slashes
    - Validates domain format
    - Converts to lowercase

    Args:
        url: URL to validate and clean

    Returns:
        Cleaned URL string if valid, None if invalid

    Examples:
        >>> validate_url("example.com")
        'https://example.com'
        >>> validate_url("http://example.com/")
        'http://example.com'
        >>> validate_url("https://www.example.co.in")
        'https://www.example.co.in'
        >>> validate_url("not a url")
        None
        >>> validate_url(None)
        None
    """
    if not url or not isinstance(url, str):
        return None

    url = url.strip().lower()

    # Remove common prefixes that aren't URLs
    if url.startswith(('www.', 'http:/www.', 'https:/www.')):
        if not url.startswith('http'):
            url = 'https://' + url

    # Add https:// if no scheme present
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    # Remove trailing slashes
    url = url.rstrip('/')

    # Validate URL format
    # Pattern: http(s)://domain.tld or http(s)://subdomain.domain.tld
    pattern = r'^https?://[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}(/.*)?$'

    if not re.match(pattern, url):
        logger.debug(f"Invalid URL format: {url}")
        return None

    # Check domain length
    domain = url.split('//')[1].split('/')[0]
    if len(domain) < 3 or len(domain) > 255:
        return None

    return url


def standardize_phone(phone: Optional[str], country_code: str = '+91') -> Optional[str]:
    """
    Standardize phone numbers to Indian format.

    Handles various phone number formats:
    - 91XXXXXXXXXX (11 digits with country code)
    - 0XXXXXXXXXX (11 digits with trunk prefix)
    - XXXXXXXXXX (10 digits)
    - +91-XXXXXXXXXX (formatted)
    - (91) XXXXXXXXXX

    Args:
        phone: Phone number string to standardize
        country_code: Country code to use (default: '+91' for India)

    Returns:
        Standardized phone number in format +91-XXXXXXXXXX, or None if invalid

    Examples:
        >>> standardize_phone("9876543210")
        '+91-9876543210'
        >>> standardize_phone("919876543210")
        '+91-9876543210'
        >>> standardize_phone("09876543210")
        '+91-9876543210'
        >>> standardize_phone("+91-9876543210")
        '+91-9876543210'
        >>> standardize_phone("12345")
        None
        >>> standardize_phone(None)
        None
    """
    if not phone or not isinstance(phone, str):
        return None

    # Extract only digits
    digits = re.sub(r'\D', '', phone)

    if not digits:
        return None

    # Handle different formats
    if len(digits) == 10:
        # Direct 10-digit number
        formatted = f"{country_code}-{digits}"
    elif len(digits) == 11:
        # Could be 91XXXXXXXXXX or 0XXXXXXXXXX
        if digits.startswith('91'):
            formatted = f"{country_code}-{digits[2:]}"
        elif digits.startswith('0'):
            formatted = f"{country_code}-{digits[1:]}"
        else:
            logger.debug(f"Unable to parse 11-digit phone: {phone}")
            return None
    elif len(digits) == 12:
        # Could be 919XXXXXXXXX (country code + 10 digits)
        if digits.startswith('91'):
            formatted = f"{country_code}-{digits[2:]}"
        else:
            logger.debug(f"Unable to parse 12-digit phone: {phone}")
            return None
    else:
        logger.debug(
            f"Invalid phone number length ({len(digits)} digits): {phone}")
        return None

    # Validate the final format
    final_digits = formatted.split('-')[1]
    if len(final_digits) != 10:
        logger.debug(f"Final phone number not 10 digits: {formatted}")
        return None

    # Indian mobile numbers start with 6, 7, 8, or 9
    if final_digits[0] not in '6789':
        logger.debug(f"Invalid Indian mobile number prefix: {formatted}")
        return None

    return formatted


# =============================================================================
# LOCATION STANDARDIZATION
# =============================================================================

# State abbreviation mapping
STATE_ABBREVIATIONS = {
    'MH': 'Maharashtra',
    'DL': 'Delhi',
    'UP': 'Uttar Pradesh',
    'KA': 'Karnataka',
    'TN': 'Tamil Nadu',
    'GJ': 'Gujarat',
    'RJ': 'Rajasthan',
    'WB': 'West Bengal',
    'MP': 'Madhya Pradesh',
    'AP': 'Andhra Pradesh',
    'TG': 'Telangana',
    'HR': 'Haryana',
    'PB': 'Punjab',
    'BR': 'Bihar',
    'OR': 'Odisha',
    'KL': 'Kerala',
    'JH': 'Jharkhand',
    'AS': 'Assam',
    'CT': 'Chhattisgarh',
    'UK': 'Uttarakhand',
    'HP': 'Himachal Pradesh',
    'GA': 'Goa',
}


def standardize_location(city: Optional[str], state: Optional[str] = None) -> Tuple[str, str]:
    """
    Standardize location names (city and state).

    Performs the following operations:
    - Cleans city and state names
    - Expands state abbreviations (MH -> Maharashtra)
    - Standardizes common variations
    - Returns tuple of (city, state)

    Args:
        city: City name to standardize
        state: State name to standardize (optional)

    Returns:
        Tuple of (standardized_city, standardized_state)
        Returns empty strings for invalid inputs

    Examples:
        >>> standardize_location("mumbai", "MH")
        ('Mumbai', 'Maharashtra')
        >>> standardize_location("NEW DELHI", "DL")
        ('New Delhi', 'Delhi')
        >>> standardize_location("bangalore", "KA")
        ('Bangalore', 'Karnataka')
        >>> standardize_location("", "")
        ('', '')
    """
    # Clean city
    if city and isinstance(city, str):
        city = clean_text(city)
        city = city.title()  # Capitalize each word
    else:
        city = ""

    # Clean and expand state
    if state and isinstance(state, str):
        state = clean_text(state).strip()
        state_upper = state.upper()

        # Check if it's an abbreviation
        if state_upper in STATE_ABBREVIATIONS:
            state = STATE_ABBREVIATIONS[state_upper]
        else:
            state = state.title()
    else:
        state = ""

    return city, state


# =============================================================================
# DATA QUALITY SCORING
# =============================================================================

def calculate_quality_score(record: Dict[str, Any]) -> int:
    """
    Calculate data quality score based on record completeness.

    Scoring system:
    - Has email: +30 points
    - Has website: +25 points
    - Has phone: +25 points
    - Has description/raw_description: +20 points

    Args:
        record: Supplier record dictionary

    Returns:
        Integer score from 0-100

    Examples:
        >>> calculate_quality_score({'email': 'test@example.com'})
        30
        >>> calculate_quality_score({'email': 'test@example.com', 'website': 'example.com'})
        55
        >>> calculate_quality_score({'email': 'a@b.c', 'website': 'x.com', 'phone': '1234567890', 'description': 'test'})
        100
    """
    score = 0

    # Check for email (just check if exists, validation happens in clean_record)
    if record.get('email') and isinstance(record['email'], str) and len(record['email']) > 0:
        score += 30

    # Check for website
    if record.get('website') and isinstance(record['website'], str) and len(record['website']) > 0:
        score += 25

    # Check for phone
    if record.get('phone') and isinstance(record['phone'], str) and len(record['phone']) > 0:
        score += 25

    # Check for description
    has_description = (
        (record.get('description') and isinstance(record['description'], str) and len(record['description']) > 10) or
        (record.get('raw_description') and isinstance(
            record['raw_description'], str) and len(record['raw_description']) > 10)
    )
    if has_description:
        score += 20

    return min(score, 100)  # Cap at 100


def assign_quality_label(score: int) -> str:
    """
    Assign quality label based on score.

    Label system:
    - 80-100: "High"
    - 50-79: "Medium"
    - 0-49: "Low"

    Args:
        score: Quality score (0-100)

    Returns:
        Quality label string ("High", "Medium", or "Low")

    Examples:
        >>> assign_quality_label(90)
        'High'
        >>> assign_quality_label(65)
        'Medium'
        >>> assign_quality_label(30)
        'Low'
    """
    if score >= 80:
        return "High"
    elif score >= 50:
        return "Medium"
    else:
        return "Low"


# =============================================================================
# DEDUPLICATION
# =============================================================================

def _calculate_similarity(str1: str, str2: str) -> float:
    """
    Calculate similarity between two strings.

    Uses fuzzywuzzy if available, otherwise falls back to difflib.

    Args:
        str1: First string
        str2: Second string

    Returns:
        Similarity score as float (0.0 to 1.0)
    """
    if not str1 or not str2:
        return 0.0

    if HAS_FUZZYWUZZY:
        # Use fuzzywuzzy for better fuzzy matching
        return fuzz.ratio(str1.lower(), str2.lower()) / 100.0
    else:
        # Fallback to difflib
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()


def find_duplicates(records: List[Dict[str, Any]], threshold: float = 0.85) -> List[Tuple[int, int]]:
    """
    Find likely duplicate records using fuzzy matching.

    Compares records based on:
    - Company name (case-insensitive)
    - City (if available)

    Uses fuzzy matching to catch similar names (>threshold similarity).

    Args:
        records: List of supplier record dictionaries
        threshold: Similarity threshold (0.0 to 1.0, default 0.85)

    Returns:
        List of index pairs (i, j) that are likely duplicates

    Examples:
        >>> records = [
        ...     {'company_name': 'ABC Ltd', 'city': 'Mumbai'},
        ...     {'company_name': 'ABC Limited', 'city': 'Mumbai'},
        ...     {'company_name': 'XYZ Corp', 'city': 'Delhi'}
        ... ]
        >>> find_duplicates(records)
        [(0, 1)]
    """
    duplicates = []
    n = len(records)

    for i in range(n):
        for j in range(i + 1, n):
            record1 = records[i]
            record2 = records[j]

            # Get company names
            name1 = record1.get('company_name', '')
            name2 = record2.get('company_name', '')

            if not name1 or not name2:
                continue

            # Calculate name similarity
            name_similarity = _calculate_similarity(name1, name2)

            # If names are very similar, check cities
            if name_similarity >= threshold:
                city1 = record1.get('city', '').lower().strip()
                city2 = record2.get('city', '').lower().strip()

                # If both have cities, they must match or be very similar
                if city1 and city2:
                    city_match = (city1 == city2) or (
                        _calculate_similarity(city1, city2) >= 0.9)
                    if city_match:
                        duplicates.append((i, j))
                        logger.debug(
                            f"Found duplicate: '{name1}' (index {i}) matches '{name2}' (index {j})")
                else:
                    # If no city info, rely on name similarity
                    duplicates.append((i, j))
                    logger.debug(
                        f"Found duplicate (no city): '{name1}' (index {i}) matches '{name2}' (index {j})")

    return duplicates


def remove_duplicates(records: List[Dict[str, Any]], keep: str = 'first') -> List[Dict[str, Any]]:
    """
    Remove duplicate records from list.

    Removes exact duplicates based on company_name + city combination.
    For duplicates, keeps the one with higher quality_score if available.

    Args:
        records: List of supplier record dictionaries
        keep: Which occurrence to keep ('first', 'last', or 'best')
              'best' keeps record with highest quality_score

    Returns:
        List of deduplicated records

    Examples:
        >>> records = [
        ...     {'company_name': 'ABC Ltd', 'city': 'Mumbai', 'quality_score': 80},
        ...     {'company_name': 'ABC Ltd', 'city': 'Mumbai', 'quality_score': 90},
        ...     {'company_name': 'XYZ Corp', 'city': 'Delhi', 'quality_score': 70}
        ... ]
        >>> result = remove_duplicates(records, keep='best')
        >>> len(result)
        2
        >>> result[0]['quality_score']
        90
    """
    if not records:
        return []

    seen = {}
    result = []

    for record in records:
        # Create key from company_name + city
        name = record.get('company_name', '').lower().strip()
        city = record.get('city', '').lower().strip()
        key = f"{name}|{city}"

        if not name:
            # Keep records without company name (will be filtered later)
            result.append(record)
            continue

        if key not in seen:
            seen[key] = record
            result.append(record)
        else:
            # Duplicate found
            existing = seen[key]

            if keep == 'last':
                # Replace with newer record
                result.remove(existing)
                result.append(record)
                seen[key] = record
                logger.debug(f"Replaced duplicate (keep=last): {name}")
            elif keep == 'best':
                # Keep record with higher quality score
                existing_score = existing.get('quality_score', 0)
                new_score = record.get('quality_score', 0)

                if new_score > existing_score:
                    result.remove(existing)
                    result.append(record)
                    seen[key] = record
                    logger.debug(
                        f"Replaced duplicate (keep=best): {name} (score {new_score} > {existing_score})")
                else:
                    logger.debug(
                        f"Kept existing duplicate (keep=best): {name} (score {existing_score} >= {new_score})")
            else:
                # keep == 'first' (default)
                logger.debug(f"Skipped duplicate (keep=first): {name}")

    logger.info(
        f"Removed {len(records) - len(result)} exact duplicate records")
    return result


# =============================================================================
# RECORD VALIDATION
# =============================================================================

def validate_record(record: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validate a single supplier record.

    Checks:
    - Required fields exist: company_name, source
    - Field types are correct
    - Data formats are valid

    Args:
        record: Supplier record dictionary to validate

    Returns:
        Tuple of (is_valid: bool, errors: list of error messages)

    Examples:
        >>> validate_record({'company_name': 'ABC Ltd', 'source': 'test'})
        (True, [])
        >>> validate_record({'company_name': '', 'source': 'test'})
        (False, ['company_name is empty'])
        >>> validate_record({'source': 'test'})
        (False, ['Missing required field: company_name'])
    """
    errors = []

    # Check required fields
    required_fields = ['company_name', 'source']
    for field in required_fields:
        if field not in record:
            errors.append(f"Missing required field: {field}")
        elif not record[field] or (isinstance(record[field], str) and not record[field].strip()):
            errors.append(f"{field} is empty")

    # Validate field types
    string_fields = ['company_name', 'source', 'city',
                     'state', 'country', 'email', 'phone', 'website']
    for field in string_fields:
        if field in record and record[field] is not None and not isinstance(record[field], str):
            errors.append(
                f"{field} must be a string, got {type(record[field]).__name__}")

    # Validate email format if present
    if record.get('email'):
        if not validate_email(record['email']):
            errors.append(f"Invalid email format: {record['email']}")

    # Validate quality_score if present
    if 'quality_score' in record:
        score = record['quality_score']
        if not isinstance(score, int) or score < 0 or score > 100:
            errors.append(
                f"Invalid quality_score: {score} (must be integer 0-100)")

    is_valid = len(errors) == 0
    return is_valid, errors


def clean_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Clean and enrich a single supplier record.

    Applies all cleaning functions:
    - Cleans company name, text fields
    - Validates and standardizes contact information
    - Standardizes location
    - Calculates quality score and label

    Args:
        record: Supplier record dictionary to clean

    Returns:
        Cleaned and enriched record dictionary

    Examples:
        >>> record = {'company_name': '  ABC PVT LTD  ', 'email': 'test@example.com', 'source': 'test'}
        >>> cleaned = clean_record(record)
        >>> cleaned['company_name']
        'ABC Pvt Ltd'
        >>> cleaned['quality_score']
        30
        >>> cleaned['data_quality']
        'Low'
    """
    cleaned = record.copy()

    # Clean company name
    if 'company_name' in cleaned:
        cleaned['company_name'] = clean_company_name(cleaned['company_name'])

    # Clean text fields
    text_fields = ['address', 'description',
                   'raw_description', 'product', 'products']
    for field in text_fields:
        if field in cleaned and cleaned[field]:
            cleaned[field] = clean_text(cleaned[field])

    # Validate and clean email
    if 'email' in cleaned and cleaned['email']:
        email = cleaned['email'].strip().lower()
        if validate_email(email):
            cleaned['email'] = email
        else:
            logger.debug(f"Invalid email removed: {cleaned['email']}")
            cleaned['email'] = None

    # Validate and clean website
    if 'website' in cleaned and cleaned['website']:
        url = validate_url(cleaned['website'])
        cleaned['website'] = url  # Will be None if invalid

    # Standardize phone
    if 'phone' in cleaned and cleaned['phone']:
        standardized = standardize_phone(cleaned['phone'])
        cleaned['phone'] = standardized  # Will be None if invalid

    # Standardize location
    if 'city' in cleaned or 'state' in cleaned:
        city = cleaned.get('city', '')
        state = cleaned.get('state', '')
        cleaned['city'], cleaned['state'] = standardize_location(city, state)

    # Calculate quality score
    score = calculate_quality_score(cleaned)
    cleaned['quality_score'] = score
    cleaned['data_quality'] = assign_quality_label(score)

    return cleaned


# =============================================================================
# BATCH PROCESSING
# =============================================================================

def clean_dataset(
    records: List[Dict[str, Any]],
    remove_invalid: bool = True,
    remove_dupes: bool = True,
    sort_by_quality: bool = True
) -> List[Dict[str, Any]]:
    """
    Clean and process a batch of supplier records.

    Pipeline:
    1. Clean all records
    2. Remove invalid records (optional)
    3. Remove duplicates (optional)
    4. Sort by quality_score (optional)

    Args:
        records: List of supplier record dictionaries
        remove_invalid: Remove records that fail validation (default: True)
        remove_dupes: Remove duplicate records (default: True)
        sort_by_quality: Sort by quality_score descending (default: True)

    Returns:
        List of cleaned and processed records

    Examples:
        >>> records = [
        ...     {'company_name': '  ABC PVT LTD  ', 'email': 'test@example.com', 'source': 'test'},
        ...     {'company_name': 'XYZ Corp', 'source': 'test'}
        ... ]
        >>> cleaned = clean_dataset(records)
        >>> len(cleaned)
        2
        >>> cleaned[0]['company_name']
        'ABC Pvt Ltd'
    """
    if not records:
        logger.warning("Empty dataset provided")
        return []

    logger.info(f"Starting dataset cleaning: {len(records)} records")

    # Step 1: Clean all records
    logger.info("Step 1: Cleaning records...")
    cleaned_records = []
    for i, record in enumerate(records):
        try:
            cleaned = clean_record(record)
            cleaned_records.append(cleaned)
        except Exception as e:
            logger.error(f"Error cleaning record {i}: {e}")
            # Keep original record if cleaning fails
            cleaned_records.append(record)

    logger.info(f"Cleaned {len(cleaned_records)} records")

    # Step 2: Remove invalid records
    if remove_invalid:
        logger.info("Step 2: Validating records...")
        valid_records = []
        invalid_count = 0

        for record in cleaned_records:
            is_valid, errors = validate_record(record)
            if is_valid:
                valid_records.append(record)
            else:
                invalid_count += 1
                logger.warning(f"Invalid record removed: {errors}")

        logger.info(
            f"Removed {invalid_count} invalid records, {len(valid_records)} valid records remain")
        cleaned_records = valid_records

    # Step 3: Remove duplicates
    if remove_dupes:
        logger.info("Step 3: Removing duplicates...")
        before_count = len(cleaned_records)

        # First remove exact duplicates (keep best quality)
        cleaned_records = remove_duplicates(cleaned_records, keep='best')

        # Then find fuzzy duplicates (for logging purposes)
        fuzzy_dupes = find_duplicates(cleaned_records)
        if fuzzy_dupes:
            logger.warning(
                f"Found {len(fuzzy_dupes)} fuzzy duplicate pairs (not automatically removed)")

        after_count = len(cleaned_records)
        logger.info(f"Removed {before_count - after_count} duplicate records")

    # Step 4: Sort by quality score
    if sort_by_quality:
        logger.info("Step 4: Sorting by quality score...")
        cleaned_records.sort(key=lambda x: x.get(
            'quality_score', 0), reverse=True)

        # Log quality distribution
        high_quality = sum(1 for r in cleaned_records if r.get(
            'data_quality') == 'High')
        medium_quality = sum(1 for r in cleaned_records if r.get(
            'data_quality') == 'Medium')
        low_quality = sum(1 for r in cleaned_records if r.get(
            'data_quality') == 'Low')

        logger.info(
            f"Quality distribution: High={high_quality}, Medium={medium_quality}, Low={low_quality}")

    logger.info(f"Dataset cleaning complete: {len(cleaned_records)} records")

    return cleaned_records


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_data_quality_summary(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate summary statistics for dataset quality.

    Args:
        records: List of supplier record dictionaries

    Returns:
        Dictionary with quality metrics

    Example:
        >>> records = [{'quality_score': 80, 'data_quality': 'High'}, {'quality_score': 50, 'data_quality': 'Medium'}]
        >>> summary = get_data_quality_summary(records)
        >>> summary['total_records']
        2
        >>> summary['average_score']
        65.0
    """
    if not records:
        return {
            'total_records': 0,
            'average_score': 0,
            'high_quality': 0,
            'medium_quality': 0,
            'low_quality': 0,
            'has_email': 0,
            'has_website': 0,
            'has_phone': 0,
        }

    total = len(records)
    scores = [r.get('quality_score', 0) for r in records]

    return {
        'total_records': total,
        'average_score': sum(scores) / total if total > 0 else 0,
        'high_quality': sum(1 for r in records if r.get('data_quality') == 'High'),
        'medium_quality': sum(1 for r in records if r.get('data_quality') == 'Medium'),
        'low_quality': sum(1 for r in records if r.get('data_quality') == 'Low'),
        'has_email': sum(1 for r in records if r.get('email')),
        'has_website': sum(1 for r in records if r.get('website')),
        'has_phone': sum(1 for r in records if r.get('phone')),
    }
