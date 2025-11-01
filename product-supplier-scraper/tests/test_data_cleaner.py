"""
Test suite for data_cleaner module.

Tests all functions in the data cleaning and validation module to ensure
proper functionality, edge case handling, and data quality processing.

Run with: python -m pytest test_data_cleaner.py -v
Or: python test_data_cleaner.py
"""

from utils.data_cleaner import (
    clean_company_name,
    clean_text,
    validate_email,
    validate_url,
    standardize_phone,
    standardize_location,
    calculate_quality_score,
    assign_quality_label,
    find_duplicates,
    remove_duplicates,
    validate_record,
    clean_record,
    clean_dataset,
    get_data_quality_summary,
)
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


def test_clean_company_name():
    """Test company name cleaning."""
    print("\n" + "="*70)
    print("TEST: clean_company_name")
    print("="*70)

    # Test cases
    tests = [
        ("  ABC PVT LTD  ", "ABC Pvt Ltd"),
        ("xyz\ncompany\t(india)", "XYZ Company (India)"),
        ("ABC COMPANY PVT. LTD.", "ABC Company Pvt. Ltd."),
        ("  multiple   spaces  ", "Multiple Spaces"),
        ("TEST & COMPANY LLC", "Test & Company LLC"),
        ("ISO 9001 certified", "ISO 9001 Certified"),
        (None, ""),
        ("", ""),
        ("123 ABC", "123 ABC"),
    ]

    passed = 0
    for input_val, expected in tests:
        result = clean_company_name(input_val)
        status = "✓" if result == expected else "✗"
        print(f"{status} clean_company_name({repr(input_val)}) = {repr(result)} (expected: {repr(expected)})")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_clean_text():
    """Test general text cleaning."""
    print("\n" + "="*70)
    print("TEST: clean_text")
    print("="*70)

    tests = [
        ("Hello&nbsp;&amp;&nbsp;World", "Hello & World"),
        ("  Multiple   spaces  ", "Multiple spaces"),
        ("Line1\nLine2\rLine3", "Line1 Line2 Line3"),
        ("\tTabbed\tText\t", "Tabbed Text"),
        (None, ""),
        ("", ""),
    ]

    passed = 0
    for input_val, expected in tests:
        result = clean_text(input_val)
        status = "✓" if result == expected else "✗"
        print(f"{status} clean_text({repr(input_val)}) = {repr(result)}")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_validate_email():
    """Test email validation."""
    print("\n" + "="*70)
    print("TEST: validate_email")
    print("="*70)

    valid_emails = [
        "test@example.com",
        "user.name@company.co.in",
        "name+tag@domain.org",
        "email123@test-domain.com",
    ]

    invalid_emails = [
        "invalid.email",
        "@example.com",
        "test@",
        "test @example.com",
        "test@.com",
        None,
        "",
        "test@@example.com",
    ]

    passed = 0
    total = len(valid_emails) + len(invalid_emails)

    for email in valid_emails:
        result = validate_email(email)
        status = "✓" if result else "✗"
        print(f"{status} validate_email({repr(email)}) = {result} (expected: True)")
        if result:
            passed += 1

    for email in invalid_emails:
        result = validate_email(email)
        status = "✓" if not result else "✗"
        print(f"{status} validate_email({repr(email)}) = {result} (expected: False)")
        if not result:
            passed += 1

    print(f"\nPassed: {passed}/{total}")
    return passed == total


def test_validate_url():
    """Test URL validation and standardization."""
    print("\n" + "="*70)
    print("TEST: validate_url")
    print("="*70)

    tests = [
        ("example.com", "https://example.com"),
        ("http://example.com/", "http://example.com"),
        ("https://www.example.co.in", "https://www.example.co.in"),
        ("www.example.com", "https://www.example.com"),
        ("not a url", None),
        (None, None),
        ("", None),
        ("https://sub.domain.example.com", "https://sub.domain.example.com"),
    ]

    passed = 0
    for input_val, expected in tests:
        result = validate_url(input_val)
        status = "✓" if result == expected else "✗"
        print(
            f"{status} validate_url({repr(input_val)}) = {repr(result)} (expected: {repr(expected)})")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_standardize_phone():
    """Test phone number standardization."""
    print("\n" + "="*70)
    print("TEST: standardize_phone")
    print("="*70)

    tests = [
        ("9876543210", "+91-9876543210"),
        ("919876543210", "+91-9876543210"),
        ("09876543210", "+91-9876543210"),
        ("+91-9876543210", "+91-9876543210"),
        ("(91) 9876543210", "+91-9876543210"),
        ("987-654-3210", "+91-9876543210"),
        ("12345", None),
        (None, None),
        ("", None),
        ("1234567890", None),  # Doesn't start with 6, 7, 8, or 9
    ]

    passed = 0
    for input_val, expected in tests:
        result = standardize_phone(input_val)
        status = "✓" if result == expected else "✗"
        print(f"{status} standardize_phone({repr(input_val)}) = {repr(result)} (expected: {repr(expected)})")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_standardize_location():
    """Test location standardization."""
    print("\n" + "="*70)
    print("TEST: standardize_location")
    print("="*70)

    tests = [
        (("mumbai", "MH"), ("Mumbai", "Maharashtra")),
        (("NEW DELHI", "DL"), ("New Delhi", "Delhi")),
        (("bangalore", "KA"), ("Bangalore", "Karnataka")),
        (("pune", "Maharashtra"), ("Pune", "Maharashtra")),
        (("", ""), ("", "")),
        ((None, None), ("", "")),
    ]

    passed = 0
    for (city, state), expected in tests:
        result = standardize_location(city, state)
        status = "✓" if result == expected else "✗"
        print(f"{status} standardize_location({repr(city)}, {repr(state)}) = {result} (expected: {expected})")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_calculate_quality_score():
    """Test quality score calculation."""
    print("\n" + "="*70)
    print("TEST: calculate_quality_score")
    print("="*70)

    tests = [
        ({'email': 'test@example.com'}, 30),
        ({'email': 'test@example.com', 'website': 'example.com'}, 55),
        ({'email': 'a@b.c', 'website': 'x.com', 'phone': '1234567890',
         'description': 'test description here'}, 100),
        ({}, 0),
        # Short description doesn't count
        ({'phone': '123', 'description': 'short'}, 25),
    ]

    passed = 0
    for record, expected in tests:
        result = calculate_quality_score(record)
        status = "✓" if result == expected else "✗"
        print(
            f"{status} calculate_quality_score({record}) = {result} (expected: {expected})")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_assign_quality_label():
    """Test quality label assignment."""
    print("\n" + "="*70)
    print("TEST: assign_quality_label")
    print("="*70)

    tests = [
        (90, "High"),
        (80, "High"),
        (79, "Medium"),
        (50, "Medium"),
        (49, "Low"),
        (0, "Low"),
        (100, "High"),
    ]

    passed = 0
    for score, expected in tests:
        result = assign_quality_label(score)
        status = "✓" if result == expected else "✗"
        print(
            f"{status} assign_quality_label({score}) = {repr(result)} (expected: {repr(expected)})")
        if result == expected:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_find_duplicates():
    """Test duplicate detection."""
    print("\n" + "="*70)
    print("TEST: find_duplicates")
    print("="*70)

    records = [
        {'company_name': 'ABC Ltd', 'city': 'Mumbai'},
        {'company_name': 'ABC Limited', 'city': 'Mumbai'},
        {'company_name': 'XYZ Corp', 'city': 'Delhi'},
        # Exact duplicate of index 0
        {'company_name': 'ABC Ltd', 'city': 'Mumbai'},
    ]

    duplicates = find_duplicates(records)
    print(f"Found {len(duplicates)} duplicate pairs:")
    for i, j in duplicates:
        print(
            f"  [{i}] {records[i]['company_name']} ~ [{j}] {records[j]['company_name']}")

    # Should find at least the fuzzy match between 'ABC Ltd' and 'ABC Limited'
    # and the exact match between index 0 and 3
    has_fuzzy = any((i == 0 and j == 1) or (i == 1 and j == 0)
                    for i, j in duplicates)
    has_exact = any((i == 0 and j == 3) or (i == 3 and j == 0)
                    for i, j in duplicates)

    print(f"\n✓ Found fuzzy duplicate (0, 1): {has_fuzzy}")
    print(f"✓ Found exact duplicate (0, 3): {has_exact}")

    return len(duplicates) >= 2


def test_remove_duplicates():
    """Test duplicate removal."""
    print("\n" + "="*70)
    print("TEST: remove_duplicates")
    print("="*70)

    records = [
        {'company_name': 'ABC Ltd', 'city': 'Mumbai', 'quality_score': 80},
        {'company_name': 'ABC Ltd', 'city': 'Mumbai', 'quality_score': 90},
        {'company_name': 'XYZ Corp', 'city': 'Delhi', 'quality_score': 70},
    ]

    # Test keep='best'
    result = remove_duplicates(records, keep='best')
    print(f"Original: {len(records)} records")
    print(f"After deduplication (keep=best): {len(result)} records")

    # Should have 2 records (ABC Ltd with score 90, XYZ Corp)
    has_abc = any(r['company_name'] == 'ABC Ltd' for r in result)
    has_xyz = any(r['company_name'] == 'XYZ Corp' for r in result)
    abc_score = next((r['quality_score']
                     for r in result if r['company_name'] == 'ABC Ltd'), 0)

    print(f"✓ Has ABC Ltd: {has_abc}")
    print(f"✓ Has XYZ Corp: {has_xyz}")
    print(f"✓ ABC Ltd quality_score: {abc_score} (expected: 90)")

    return len(result) == 2 and abc_score == 90


def test_validate_record():
    """Test record validation."""
    print("\n" + "="*70)
    print("TEST: validate_record")
    print("="*70)

    tests = [
        ({'company_name': 'ABC Ltd', 'source': 'test'}, True),
        ({'company_name': '', 'source': 'test'}, False),
        ({'source': 'test'}, False),  # Missing company_name
        ({'company_name': 'ABC', 'source': 'test', 'email': 'invalid'}, False),
        ({'company_name': 'ABC', 'source': 'test',
         'quality_score': 150}, False),  # Invalid score
    ]

    passed = 0
    for record, expected_valid in tests:
        is_valid, errors = validate_record(record)
        status = "✓" if is_valid == expected_valid else "✗"
        print(f"{status} validate_record({record})")
        print(f"   Valid: {is_valid}, Errors: {errors}")
        if is_valid == expected_valid:
            passed += 1

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def test_clean_record():
    """Test single record cleaning."""
    print("\n" + "="*70)
    print("TEST: clean_record")
    print("="*70)

    record = {
        'company_name': '  ABC PVT LTD  ',
        'email': 'test@example.com',
        'phone': '9876543210',
        'website': 'example.com',
        'city': 'mumbai',
        'state': 'MH',
        'description': 'Test  description   with   spaces',
        'source': 'test'
    }

    cleaned = clean_record(record)

    checks = [
        (cleaned['company_name'] == 'ABC Pvt Ltd', "Company name cleaned"),
        (cleaned['email'] == 'test@example.com', "Email validated"),
        (cleaned['phone'] == '+91-9876543210', "Phone standardized"),
        (cleaned['website'] == 'https://example.com', "Website validated"),
        (cleaned['city'] == 'Mumbai', "City standardized"),
        (cleaned['state'] == 'Maharashtra', "State expanded"),
        ('quality_score' in cleaned, "Quality score added"),
        ('data_quality' in cleaned, "Data quality label added"),
    ]

    print(f"Original record: {record}")
    print(f"\nCleaned record:")
    for key, value in cleaned.items():
        print(f"  {key}: {repr(value)}")

    print(f"\nChecks:")
    passed = 0
    for check, description in checks:
        status = "✓" if check else "✗"
        print(f"  {status} {description}")
        if check:
            passed += 1

    print(f"\nPassed: {passed}/{len(checks)}")
    return passed == len(checks)


def test_clean_dataset():
    """Test batch dataset cleaning."""
    print("\n" + "="*70)
    print("TEST: clean_dataset")
    print("="*70)

    records = [
        {'company_name': '  ABC PVT LTD  ',
            'email': 'test@example.com', 'source': 'test'},
        {'company_name': 'XYZ Corp', 'website': 'xyz.com',
            'phone': '9876543210', 'source': 'test'},
        {'company_name': 'ABC PVT LTD', 'email': 'test@example.com',
            'source': 'test'},  # Duplicate
        {'company_name': '', 'source': 'test'},  # Invalid
        {'company_name': 'DEF Ltd', 'email': 'def@test.com', 'website': 'def.com',
            'phone': '8765432109', 'description': 'High quality record', 'source': 'test'},
    ]

    print(f"Original dataset: {len(records)} records")

    cleaned = clean_dataset(records)

    print(f"\nCleaned dataset: {len(cleaned)} records")
    print(f"\nTop 3 records (by quality):")
    for i, record in enumerate(cleaned[:3], 1):
        print(
            f"  {i}. {record['company_name']} - Score: {record['quality_score']} ({record['data_quality']})")

    # Get summary
    summary = get_data_quality_summary(cleaned)
    print(f"\nQuality Summary:")
    print(f"  Total: {summary['total_records']}")
    print(f"  Average Score: {summary['average_score']:.1f}")
    print(f"  High Quality: {summary['high_quality']}")
    print(f"  Medium Quality: {summary['medium_quality']}")
    print(f"  Low Quality: {summary['low_quality']}")
    print(f"  Has Email: {summary['has_email']}")
    print(f"  Has Website: {summary['has_website']}")
    print(f"  Has Phone: {summary['has_phone']}")

    checks = [
        (len(cleaned) < len(records), "Duplicates and invalid records removed"),
        (cleaned[0]['quality_score'] >= cleaned[-1]
         ['quality_score'], "Sorted by quality"),
        (all('quality_score' in r for r in cleaned),
         "All records have quality_score"),
        (all('data_quality' in r for r in cleaned),
         "All records have data_quality label"),
    ]

    passed = 0
    for check, description in checks:
        status = "✓" if check else "✗"
        print(f"\n{status} {description}")
        if check:
            passed += 1

    return passed == len(checks)


def test_edge_cases():
    """Test edge cases and error handling."""
    print("\n" + "="*70)
    print("TEST: Edge Cases")
    print("="*70)

    tests = [
        (lambda: clean_company_name(None), "", "clean_company_name with None"),
        (lambda: clean_text(""), "", "clean_text with empty string"),
        (lambda: validate_email("@"), False, "validate_email with invalid format"),
        (lambda: validate_url(""), None, "validate_url with empty string"),
        (lambda: standardize_phone("abc"), None, "standardize_phone with letters"),
        (lambda: calculate_quality_score({}), 0,
         "calculate_quality_score with empty dict"),
        (lambda: clean_record({}), dict,
         "clean_record with empty dict (returns dict)"),
        (lambda: clean_dataset([]), list,
         "clean_dataset with empty list (returns list)"),
    ]

    passed = 0
    for func, expected, description in tests:
        try:
            result = func()
            if isinstance(expected, type):
                check = isinstance(result, expected)
            else:
                check = result == expected
            status = "✓" if check else "✗"
            print(f"{status} {description}: {result}")
            if check:
                passed += 1
        except Exception as e:
            print(f"✗ {description}: ERROR - {e}")

    print(f"\nPassed: {passed}/{len(tests)}")
    return passed == len(tests)


def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("DATA CLEANER MODULE - COMPREHENSIVE TEST SUITE")
    print("="*70)

    tests = [
        ("Company Name Cleaning", test_clean_company_name),
        ("Text Cleaning", test_clean_text),
        ("Email Validation", test_validate_email),
        ("URL Validation", test_validate_url),
        ("Phone Standardization", test_standardize_phone),
        ("Location Standardization", test_standardize_location),
        ("Quality Score Calculation", test_calculate_quality_score),
        ("Quality Label Assignment", test_assign_quality_label),
        ("Duplicate Detection", test_find_duplicates),
        ("Duplicate Removal", test_remove_duplicates),
        ("Record Validation", test_validate_record),
        ("Single Record Cleaning", test_clean_record),
        ("Batch Dataset Cleaning", test_clean_dataset),
        ("Edge Cases", test_edge_cases),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ ERROR in {name}: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")

    print("\n" + "="*70)
    print(f"TOTAL: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("="*70)

    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
