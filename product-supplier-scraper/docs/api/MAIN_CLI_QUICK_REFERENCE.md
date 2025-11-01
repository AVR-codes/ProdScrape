# Main CLI - Quick Reference Guide

## 🚀 Quick Start

```bash
# Basic search
python main_cli.py --product "goalkeeper gloves"

# With specific sources
python main_cli.py --product "cotton bags" --sources exportersindia,indiamart

# With quality filter
python main_cli.py --product "leather shoes" --min-quality 60 --max-results 50
```

---

## 📋 Command Syntax

```bash
python main_cli.py --product "PRODUCT_NAME" [OPTIONS]
```

---

## 🎯 Common Use Cases

### 1. Search All Sources (Default)

```bash
python main_cli.py --product "medical equipment"
```

### 2. Search Specific Sources

```bash
python main_cli.py --product "sports gear" --sources exportersindia,indiamart
```

### 3. High-Quality Results Only

```bash
python main_cli.py --product "gloves" --min-quality 70
```

### 4. Limited Number of Results

```bash
python main_cli.py --product "bags" --max-results 25
```

### 5. Custom Output Filename

```bash
python main_cli.py --product "equipment" --output my_suppliers.csv
```

### 6. Different Export Formats

```bash
# Simple (essential fields)
python main_cli.py --product "gloves" --format simple

# Detailed (all metrics) - DEFAULT
python main_cli.py --product "gloves" --format detailed

# Report (with summary row)
python main_cli.py --product "gloves" --format report
```

### 7. Verbose Logging

```bash
python main_cli.py --product "bags" --verbose
```

### 8. Quiet Mode (Minimal Output)

```bash
python main_cli.py --product "shoes" --quiet
```

### 9. Skip Deduplication

```bash
python main_cli.py --product "equipment" --no-dedupe
```

### 10. Production Run

```bash
python main_cli.py \
  --product "surgical instruments" \
  --sources exportersindia,indiamart \
  --min-quality 75 \
  --max-results 100 \
  --format detailed \
  --output exports/surgical_$(date +%Y%m%d).csv \
  --verbose
```

---

## 🎛️ All Arguments

| Argument        | Short | Type         | Default         | Description         |
| --------------- | ----- | ------------ | --------------- | ------------------- |
| `--product`     | -     | **required** | -               | Product to search   |
| `--sources`     | -     | string       | `all`           | Scrapers to use     |
| `--output`      | -     | string       | auto            | Output filename     |
| `--format`      | -     | choice       | `detailed`      | Export format       |
| `--min-quality` | -     | int          | `0`             | Min quality (0-100) |
| `--max-results` | -     | int          | unlimited       | Max results         |
| `--no-dedupe`   | -     | flag         | `False`         | Skip dedup          |
| `--output-dir`  | -     | string       | `data/exports/` | Output directory    |
| `--verbose`     | `-v`  | flag         | `False`         | DEBUG logging       |
| `--quiet`       | `-q`  | flag         | `False`         | Errors only         |

---

## 📊 Export Formats

### Simple (10 columns)

```
rank, company_name, product, contact_person, email, phone,
mobile, website, city, state
```

### Detailed (20 columns) - DEFAULT

```
rank, company_name, product, contact_person, email, phone, mobile,
website, city, state, address, products_offered, quality_score,
data_completeness, confidence_level, multi_source, verified_contacts,
rank_score, sources, date_added
```

### Report (Detailed + Summary Row)

All detailed columns plus summary row at top with totals and averages.

---

## 🔍 Available Sources

| Name             | Website            | Status            |
| ---------------- | ------------------ | ----------------- |
| `exportersindia` | ExportersIndia.com | ✅ Available      |
| `indiamart`      | IndiaMart.com      | ✅ Available      |
| `tradeindia`     | TradeIndia.com     | ⚠️ If implemented |
| `all`            | All sources        | ✅ Available      |

---

## 📁 Output Files

### Per Run:

1. **CSV/Excel**: `suppliers_{product}_{timestamp}.csv`
2. **Metadata**: `{output_name}_metadata.json`
3. **Log File**: `logs/scraper_run_{timestamp}.log`

### Locations:

- CSV/Excel: `data/exports/` (or custom `--output-dir`)
- Metadata: Same directory as CSV
- Logs: `logs/`

---

## 🎨 Console Output (with colorama)

### Colors:

- 🟢 Green: Success, completion
- 🟡 Yellow: Warnings, notices
- 🔴 Red: Errors, failures
- 🔵 Cyan: Headers, labels
- 🟣 Magenta: Statistics
- ⚪ White/Bright: Values

### Example Summary:

```
============================================================
  🎉 SCRAPING COMPLETE! 🎉
============================================================

Product: goalkeeper gloves
Sources: exportersindia, indiamart

Results:
  • Total found: 45 suppliers
  • Final count: 35 suppliers
  • Multi-source: 8 (23%)
  • Avg quality: 72.5/100

Quality Distribution:
  • High: 15 (43%)
  • Medium: 18 (51%)
  • Low: 2 (6%)

Performance:
  • Execution time: 24.5s

Output:
  • File: data/exports/suppliers_goalkeeper_gloves_20241018_143022.csv
```

---

## 🛠️ Troubleshooting

### Problem: "No valid scrapers specified"

**Solution:** Check source names (lowercase, correct spelling)

```bash
# Correct
python main_cli.py --product "bags" --sources exportersindia,indiamart

# Incorrect
python main_cli.py --product "bags" --sources ExportersIndia,IndiaMART
```

### Problem: "All scrapers failed"

**Solution:**

1. Check internet connection
2. Verify websites are accessible
3. Check logs: `cat logs/scraper_run_*.log`

### Problem: "No suppliers found matching criteria"

**Solution:** Lower quality filter or increase max results

```bash
# Too strict
python main_cli.py --product "bags" --min-quality 95 --max-results 5

# Better
python main_cli.py --product "bags" --min-quality 50 --max-results 50
```

### Problem: Import errors

**Solution:** Install dependencies

```bash
pip install pyyaml python-dateutil
pip install tqdm colorama pandas openpyxl  # Optional but recommended
```

---

## 🔥 Pro Tips

### 1. Use tqdm for Progress

```bash
pip install tqdm
python main_cli.py --product "gloves"  # Shows progress bar
```

### 2. Use colorama for Better Output

```bash
pip install colorama
python main_cli.py --product "bags"  # Colorized output
```

### 3. Check Logs for Details

```bash
python main_cli.py --product "shoes" --verbose
tail -f logs/scraper_run_*.log
```

### 4. Save Output with Timestamp

```bash
python main_cli.py --product "equipment" \
  --output exports/equipment_$(date +%Y%m%d_%H%M%S).csv
```

### 5. Pipe to File for Debugging

```bash
python main_cli.py --product "bags" --verbose 2>&1 | tee debug.log
```

### 6. Test New Scraper

```bash
python main_cli.py --product "test" --sources newscraper --verbose --max-results 5
```

---

## ⌨️ Keyboard Shortcuts

| Key             | Action                                    |
| --------------- | ----------------------------------------- |
| `Ctrl+C`        | Graceful shutdown (saves partial results) |
| `Ctrl+Z` (Unix) | Suspend process                           |

---

## 🚦 Exit Codes

| Code  | Meaning                    |
| ----- | -------------------------- |
| `0`   | Success ✅                 |
| `1`   | Error ❌                   |
| `130` | User cancelled (Ctrl+C) ⚠️ |

---

## 📦 Dependencies

### Required:

```bash
pip install pyyaml python-dateutil
```

### Optional (Recommended):

```bash
pip install tqdm colorama pandas openpyxl
```

### Check Installation:

```bash
python -c "import yaml, dateutil, tqdm, colorama, pandas; print('All dependencies installed!')"
```

---

## 🔄 Comparison with Old main.py

| Feature             | Old main.py  | New main_cli.py   |
| ------------------- | ------------ | ----------------- |
| Data Aggregation    | ❌ Basic     | ✅ Advanced       |
| Deduplication       | ✅ Simple    | ✅ Fuzzy matching |
| Quality Filtering   | ❌ No        | ✅ Yes            |
| Ranking             | ❌ No        | ✅ Yes            |
| Enrichment          | ❌ No        | ✅ Yes (4 fields) |
| Export Formats      | ✅ CSV/Excel | ✅ 3 formats      |
| Progress Bar        | ❌ No        | ✅ Yes (tqdm)     |
| Colorized Output    | ✅ Basic     | ✅ Advanced       |
| Metadata Export     | ❌ No        | ✅ JSON           |
| Multi-level Logging | ✅ Basic     | ✅ Advanced       |
| Signal Handling     | ✅ Basic     | ✅ Graceful       |
| Verbose Mode        | ❌ No        | ✅ Yes            |
| Quiet Mode          | ❌ No        | ✅ Yes            |

---

## 🔗 Related Documentation

- **Full Documentation**: `MAIN_CLI_DOCUMENTATION.md`
- **Aggregator Documentation**: `AGGREGATOR_DOCUMENTATION.md`
- **Aggregator Summary**: `AGGREGATOR_SUMMARY.md`
- **Test Results**: `AGGREGATOR_TEST_RESULTS.md`
- **Data Cleaner Documentation**: `DATA_CLEANER_DOCUMENTATION.md`

---

## 📝 Example Workflows

### Daily Production Run

```bash
#!/bin/bash
# daily_scrape.sh

DATE=$(date +%Y%m%d)
PRODUCT="medical equipment"

python main_cli.py \
  --product "$PRODUCT" \
  --sources exportersindia,indiamart \
  --min-quality 70 \
  --max-results 100 \
  --format detailed \
  --output "exports/daily_${DATE}.csv" \
  --verbose

echo "Scraping completed: exports/daily_${DATE}.csv"
```

### Quality Check Run

```bash
# High-quality suppliers only
python main_cli.py \
  --product "surgical instruments" \
  --min-quality 80 \
  --format report \
  --output quality_check.csv \
  --verbose
```

### Comparison Run

```bash
# Compare sources
python main_cli.py --product "gloves" --sources exportersindia --output ei.csv
python main_cli.py --product "gloves" --sources indiamart --output im.csv

# Analyze differences
diff ei.csv im.csv
```

---

## ✅ Checklist Before Running

- [ ] Product name is specific enough
- [ ] Sources are correctly spelled (lowercase)
- [ ] Output directory exists (if using --output-dir)
- [ ] Dependencies installed (at least pyyaml, python-dateutil)
- [ ] Internet connection active
- [ ] Disk space available for logs and exports
- [ ] Config file present (optional but recommended)

---

## 🎯 Best Practices

1. **Start with defaults** - Test with basic command first
2. **Add filters gradually** - Start broad, refine with quality filters
3. **Use verbose for testing** - Always use `--verbose` when testing new features
4. **Check logs regularly** - Review logs to understand scraper behavior
5. **Save metadata** - Metadata JSON helps audit and reproduce runs
6. **Limit results initially** - Use `--max-results 10` for testing
7. **Use progress bars** - Install tqdm for better experience
8. **Colorize output** - Install colorama for readable output

---

**Created**: October 18, 2024  
**Version**: 1.0.0  
**Author**: AI Assistant
