# Batch Scraper Documentation

## Overview

`batch_scrape.py` is an automated batch processing tool that reads a list of products from a file, scrapes each one using the main CLI, aggregates all results into a master file, and generates comprehensive comparison reports.

## Features

✅ **Automated Processing**

- Reads products from text file (one per line)
- Runs main_cli.py for each product
- Handles errors gracefully
- Configurable delays between products

✅ **Data Aggregation**

- Combines all individual CSV files
- Adds batch metadata to each record
- Generates master CSV with all suppliers

✅ **Comprehensive Reporting**

- Execution summary (success rates, timing)
- Product-by-product comparison
- Supplier analysis (contacts, multi-source)
- Quality distribution analysis
- Geographic distribution (cities, states)
- Source analysis (which scrapers found most)
- Actionable recommendations

✅ **Multiple Output Formats**

- Master CSV file (all suppliers)
- Text report (human-readable)
- JSON report (machine-readable)
- Individual product CSV files
- Detailed log file

## Installation

No additional dependencies beyond main_cli.py requirements.

## Usage

### Basic Usage

```bash
python batch_scrape.py --input products.txt --output master_suppliers.csv
```

### With Quality Filter

```bash
python batch_scrape.py \
  --input products.txt \
  --output high_quality_suppliers.csv \
  --min-quality 70 \
  --max-results 50
```

### Specific Sources Only

```bash
python batch_scrape.py \
  --input products.txt \
  --output exportersindia_only.csv \
  --sources exportersindia
```

### With Custom Delay

```bash
python batch_scrape.py \
  --input products.txt \
  --output results.csv \
  --delay 10 \
  --verbose
```

## Input File Format

Create a text file with one product per line:

```
# products.txt - Sample product list
goalkeeper gloves
cotton bags
leather shoes
# sports equipment (commented out)
medical supplies
office furniture
```

**Rules:**

- One product per line
- Lines starting with `#` are comments (ignored)
- Empty lines are ignored
- Whitespace is trimmed

## Output Files

### 1. Master CSV File

**Location**: As specified by `--output` argument

**Content**: All suppliers from all products with additional fields:

- `batch_product` - Which product this supplier was found for
- `batch_timestamp` - Batch run timestamp
- All standard supplier fields

### 2. Individual Product CSV Files

**Location**: `data/batch_exports/`

**Format**: `suppliers_{product}_{timestamp}.csv`

**Content**: Results for individual product (same as main_cli.py output)

### 3. Comparison Report (Text)

**Location**: `data/batch_reports/comparison_report_{timestamp}.txt`

**Sections:**

1. **Execution Summary**

   - Success/failure rates
   - Total execution time
   - Product-by-product results

2. **Product Comparison**

   - Supplier counts per product
   - Average quality scores
   - Top cities for each product

3. **Supplier Analysis**

   - Total suppliers vs unique companies
   - Multi-source supplier percentage
   - Contact information completeness

4. **Quality Analysis**

   - Average, min, max quality scores
   - Distribution (High/Medium/Low)

5. **Source Analysis**

   - Suppliers found by each scraper
   - Source effectiveness comparison

6. **Geographic Distribution**

   - Top 10 cities
   - Top 10 states

7. **Recommendations**
   - Best product for supplier coverage
   - Quality alerts and suggestions
   - Multi-source coverage recommendations

### 4. Comparison Report (JSON)

**Location**: `data/batch_reports/comparison_report_{timestamp}.json`

**Content**: Machine-readable version with:

- Batch metadata
- Summary statistics
- Per-product analysis
- Complete run statistics

### 5. Batch Log File

**Location**: `logs/batch_scrape.log`

**Content**: Detailed execution log with timestamps

## Arguments

### Required

| Argument       | Description                        |
| -------------- | ---------------------------------- |
| `-i, --input`  | Input file containing product list |
| `-o, --output` | Master output CSV file             |

### Optional

| Argument        | Default   | Description                       |
| --------------- | --------- | --------------------------------- |
| `--sources`     | `all`     | Comma-separated scrapers or "all" |
| `--min-quality` | `0`       | Minimum quality score (0-100)     |
| `--max-results` | unlimited | Max results per product           |
| `--delay`       | `5`       | Delay between products (seconds)  |
| `-v, --verbose` | `False`   | Enable verbose logging            |

## Examples

### Example 1: Simple Batch Scrape

```bash
# Create products file
echo "goalkeeper gloves" > products.txt
echo "cotton bags" >> products.txt
echo "leather shoes" >> products.txt

# Run batch scraper
python batch_scrape.py -i products.txt -o all_suppliers.csv
```

**Output:**

- `all_suppliers.csv` - Master file with all suppliers
- `data/batch_reports/comparison_report_*.txt` - Report
- Individual CSV files in `data/batch_exports/`

### Example 2: High-Quality Suppliers Only

```bash
python batch_scrape.py \
  --input products.txt \
  --output premium_suppliers.csv \
  --min-quality 80 \
  --max-results 20
```

**Result:** Only suppliers with quality ≥80, max 20 per product

### Example 3: ExportersIndia Only

```bash
python batch_scrape.py \
  --input products.txt \
  --output exportersindia_suppliers.csv \
  --sources exportersindia \
  --verbose
```

**Result:** Only data from ExportersIndia scraper

### Example 4: Production Daily Run

```bash
#!/bin/bash
# daily_scrape.sh

DATE=$(date +%Y%m%d)

python batch_scrape.py \
  --input daily_products.txt \
  --output "daily_exports/suppliers_${DATE}.csv" \
  --min-quality 70 \
  --sources all \
  --delay 10 \
  --verbose
```

Schedule with cron:

```
0 2 * * * /path/to/daily_scrape.sh
```

## Understanding the Report

### Execution Summary

Shows overall batch performance:

- How many products succeeded/failed
- Total and average execution time
- Product-by-product results

**Example:**

```
EXECUTION SUMMARY
--------------------------------------------------------------------------------
Total Products: 5
Successful: 4 (80.0%)
Failed: 1 (20.0%)
Total Execution Time: 342.5s (5.7 minutes)
Average Time per Product: 68.5s
```

### Product Comparison

Compare suppliers found across products:

**Example:**

```
PRODUCT COMPARISON
--------------------------------------------------------------------------------
Product                                   Suppliers  Avg Quality  Top City
--------------------------------------------------------------------------------
goalkeeper gloves                                10         78.5  Delhi
cotton bags                                      15         82.3  Mumbai
leather shoes                                     8         75.2  Bangalore
```

**Insights:**

- Which products have most suppliers
- Quality variations between products
- Geographic patterns

### Quality Analysis

Understand data quality:

**Example:**

```
QUALITY ANALYSIS
--------------------------------------------------------------------------------
Average Quality Score: 77.8/100
Range: 45.2 - 95.8

Quality Distribution:
  High (≥80): 45 (56.3%)
  Medium (60-79): 28 (35.0%)
  Low (<60): 7 (8.8%)
```

**Actions:**

- If avg < 70: Consider increasing min-quality filter
- High % of low quality: Target specific high-quality sources

### Recommendations

Actionable suggestions based on data:

**Example:**

```
RECOMMENDATIONS
--------------------------------------------------------------------------------
1. Best Product Coverage: 'cotton bags' with 15 suppliers
2. Quality is good (77.8/100)
3. Low Multi-Source Coverage: Consider enabling all scrapers for better overlap
```

## Advanced Usage

### Custom Product List Generation

```python
# generate_products.py
import json

# Load from database, API, etc.
products = get_products_from_db()

with open('products.txt', 'w') as f:
    for product in products:
        f.write(f"{product}\n")
```

### Processing Report Data

```python
import json

# Load JSON report
with open('data/batch_reports/comparison_report_*.json') as f:
    report = json.load(f)

# Analyze
best_product = max(
    report['products'].items(),
    key=lambda x: x[1]['supplier_count']
)

print(f"Best product: {best_product[0]} with {best_product[1]['supplier_count']} suppliers")
```

### Filtering Master CSV

```python
import pandas as pd

# Load master file
df = pd.read_csv('master_suppliers.csv')

# Filter high-quality suppliers with complete contact info
premium = df[
    (df['quality_score'] >= 80) &
    (df['email'].notna()) &
    (df['phone'].notna()) &
    (df['website'].notna())
]

# Save filtered
premium.to_csv('premium_suppliers.csv', index=False)
```

## Troubleshooting

### Issue: "No products found in input file"

**Cause:** File is empty or only has comments

**Solution:**

```bash
# Check file content
cat products.txt

# Ensure at least one uncommented line
echo "test product" >> products.txt
```

### Issue: All products failing

**Cause:** main_cli.py not working

**Solution:**

```bash
# Test main CLI first
python main_cli.py --product "test" --max-results 5

# Check dependencies
pip install -r requirements.txt
```

### Issue: Timeout errors

**Cause:** Products taking >10 minutes

**Solution:**

- Reduce `--max-results` per product
- Increase timeout in batch_scrape.py (line 178)
- Use `--sources` to limit scrapers

### Issue: Memory errors with large batches

**Cause:** Too many suppliers in memory

**Solution:**

- Process in smaller batches
- Increase `--delay` to free memory between runs
- Add `--max-results` limit

## Performance Tips

1. **Use Delays**: Set `--delay 5` or higher to avoid rate limiting
2. **Limit Results**: Use `--max-results 50` for faster processing
3. **Quality Filter**: Use `--min-quality 60` to reduce data volume
4. **Specific Sources**: Use `--sources exportersindia` for faster single-source runs
5. **Run Overnight**: Long batches work best as scheduled jobs

## Integration with Workflows

### Daily Automated Scraping

```bash
# cron job: Run every day at 2 AM
0 2 * * * cd /path/to/scraper && python batch_scrape.py -i daily_products.txt -o daily_$(date +\%Y\%m\%d).csv
```

### Email Reports

```python
import smtplib
from email.mime.text import MIMEText

# Read report
with open('data/batch_reports/comparison_report_*.txt') as f:
    report = f.read()

# Send email
msg = MIMEText(report)
msg['Subject'] = 'Daily Scraping Report'
msg['From'] = 'scraper@company.com'
msg['To'] = 'team@company.com'

smtp = smtplib.SMTP('smtp.company.com')
smtp.send_message(msg)
smtp.quit()
```

### Database Integration

```python
import sqlite3
import csv

# Load master CSV
conn = sqlite3.connect('suppliers.db')
cursor = conn.cursor()

with open('master_suppliers.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        cursor.execute("""
            INSERT INTO suppliers (company_name, product, city, ...)
            VALUES (?, ?, ?, ...)
        """, (row['company_name'], row['product'], row['city'], ...))

conn.commit()
conn.close()
```

## Best Practices

1. **Start Small**: Test with 2-3 products first
2. **Use Comments**: Document your products.txt file
3. **Monitor Logs**: Check `logs/batch_scrape.log` regularly
4. **Review Reports**: Use comparison reports to optimize
5. **Set Realistic Limits**: Don't scrape everything at once
6. **Respect Rate Limits**: Use appropriate delays
7. **Backup Results**: Archive master files regularly
8. **Version Control**: Keep products.txt in version control

## Related Documentation

- `MAIN_CLI_DOCUMENTATION.md` - Main CLI reference
- `MAIN_CLI_QUICK_REFERENCE.md` - Quick start guide
- `CLI_FIXES_OCT18.md` - Recent fixes
- `examples/test_main.py` - Test script with mock data

---

**Created**: October 18, 2025  
**Version**: 1.0.0  
**Status**: Production-Ready ✅
