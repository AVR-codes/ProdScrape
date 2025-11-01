# Test Scripts - Quick Reference

## 🧪 Two Test Scripts Available

### 1. Quick Test (Fast)

```powershell
python test_quick.py
```

- ⚡ Takes 25-40 seconds
- ✅ Basic validation only
- 📊 Shows first result from each scraper
- 🎯 Perfect for development

### 2. Comprehensive Test (Detailed)

```powershell
python test_refactored_scrapers.py
```

- 🔍 Takes 35-50 seconds
- ✅ Full field validation
- 📊 Shows first 2 results from each scraper
- 🎯 Perfect for production validation

## What Gets Tested

Both ExportersIndia and IndiaMART scrapers:

- ✅ Search for "goalkeeper gloves"
- ✅ Count results found
- ✅ Verify required fields exist
- ✅ Check source identifier
- ✅ Handle errors gracefully

## Expected Results

```
ExportersIndia: ✓ PASSED (20-30 suppliers)
IndiaMART: ✓ PASSED (25-40 suppliers)
```

## Required Fields Checked

- `company_name` ✅ Required
- `product` ✅ Required
- `city` ✅ Required
- `source` ✅ Required ('exportersindia' or 'indiamart')

## Optional Fields Checked

- `state`
- `phone`
- `email`
- `contact_person`
- `full_address`
- `website`
- `raw_description`

## Success Criteria

✅ Both scrapers initialize correctly  
✅ Both scrapers find results  
✅ All required fields present  
✅ Correct source identifiers  
✅ No exceptions thrown

## Troubleshooting

### No results found

- Check network connection
- Try different search term
- Check debug HTML files

### Import errors

```powershell
# Make sure you're in project root
cd c:\Users\anees\Documents\Projects\Webscraper\product-supplier-scraper
python test_quick.py
```

### Selenium errors

```powershell
pip install --upgrade webdriver-manager selenium
```

## More Info

See `TEST_SCRIPTS_DOCUMENTATION.md` for complete details.

## Exit Codes

- `0` = All tests passed ✅
- `1` = Tests failed ❌
- `130` = Interrupted (Ctrl+C) ⚠️

---

**Quick Start**: Just run `python test_quick.py` 🚀
