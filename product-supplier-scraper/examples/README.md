# Examples Directory

This directory contains example scripts and demonstrations for the web scraping pipeline.

## 📁 Files

### `test_main.py`

Comprehensive test script that demonstrates `main_cli.py` usage with mock data.

**Purpose:**

- Shows expected output for different CLI arguments
- Demonstrates 4 main scenarios + 5 bonus scenarios
- Uses mock data (no actual web scraping)
- Safe to run without internet connection

**Usage:**

```bash
# Run the test script
python examples/test_main.py

# Or from project root
cd product-supplier-scraper
python examples/test_main.py
```

**What It Demonstrates:**

1. **Scenario 1: Minimal Arguments**

   ```bash
   python main_cli.py --product "goalkeeper gloves"
   ```

   - Uses all available scrapers (default)
   - Detailed format (default)
   - No quality filter
   - Full deduplication

2. **Scenario 2: Specific Sources**

   ```bash
   python main_cli.py --product "cotton bags" --sources exportersindia
   ```

   - Single scraper only
   - Demonstrates source selection

3. **Scenario 3: Quality Filter + Result Limit**

   ```bash
   python main_cli.py --product "sports equipment" --min-quality 60 --max-results 30
   ```

   - Filters low-quality suppliers
   - Limits results to top 30
   - Shows filter impact

4. **Scenario 4: Verbose Mode**

   ```bash
   python main_cli.py --product "leather goods" --verbose
   ```

   - DEBUG level logging
   - Detailed execution trace
   - Extended summary with top suppliers

5. **Bonus Scenarios:**
   - Different export formats (simple/detailed/report)
   - Custom output paths
   - Skip deduplication
   - Quiet mode
   - Production run example

**Mock Data Included:**

- Goalkeeper gloves (5 suppliers)
- Cotton bags (3 suppliers)
- Sports equipment (50 suppliers)
- Leather goods (4 suppliers)

**Output Shown:**

- Console output with colorization markers
- CSV file structure examples
- Metadata JSON format
- Log file locations

---

## 🚀 Running the Actual CLI

After reviewing the test script output, you can run the actual CLI:

### Prerequisites

```bash
# Install required dependencies
pip install pyyaml python-dateutil

# Install optional dependencies (recommended)
pip install tqdm colorama pandas openpyxl
```

### Basic Commands

```bash
# Help
python main_cli.py --help

# Simple search
python main_cli.py --product "goalkeeper gloves"

# With filters
python main_cli.py --product "leather shoes" --min-quality 60 --max-results 50

# Specific sources
python main_cli.py --product "cotton bags" --sources exportersindia,indiamart

# Verbose output
python main_cli.py --product "medical equipment" --verbose

# Custom output
python main_cli.py --product "sports gear" --output my_results.csv

# Production run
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

## 📊 Understanding the Output

### Console Output Structure

1. **Header**: Pipeline title and configuration
2. **Progress**: Scraper execution with progress bars (if tqdm installed)
3. **Summary**: Comprehensive results breakdown
   - Total found, after cleaning, after dedup, final count
   - Multi-source supplier count
   - Average quality score
   - Quality distribution (High/Medium/Low)
4. **Performance**: Execution time
5. **Output**: File paths

### Files Generated

Each run creates 3 files:

1. **CSV/Excel**: Main supplier data

   - Location: `data/exports/`
   - Format: `suppliers_{product}_{timestamp}.csv`

2. **Metadata JSON**: Run details

   - Location: Same as CSV
   - Format: `{csv_name}_metadata.json`

3. **Log File**: Execution logs
   - Location: `logs/`
   - Format: `scraper_run_{timestamp}.log`

---

## 🎯 Common Use Cases

### Daily Production Scrape

```bash
#!/bin/bash
# daily_scrape.sh
DATE=$(date +%Y%m%d)
python main_cli.py \
  --product "medical equipment" \
  --sources exportersindia,indiamart \
  --min-quality 70 \
  --format detailed \
  --output "exports/daily_${DATE}.csv" \
  --verbose
```

### Quality Check

```bash
# Get only high-quality suppliers
python main_cli.py \
  --product "surgical instruments" \
  --min-quality 80 \
  --format report \
  --output quality_check.csv
```

### Quick Test

```bash
# Fast test with limited results
python main_cli.py \
  --product "test product" \
  --max-results 10 \
  --verbose
```

### Compare Sources

```bash
# Run each source separately
python main_cli.py --product "gloves" --sources exportersindia --output ei.csv
python main_cli.py --product "gloves" --sources indiamart --output im.csv

# Compare results
diff ei.csv im.csv
```

---

## 🔍 Troubleshooting

### "No module named 'utils.aggregator'"

**Solution:** Run from project root directory

```bash
cd product-supplier-scraper
python examples/test_main.py
```

### "Failed to import scraper class"

**Solution:** Check SCRAPER_MAP in main_cli.py matches actual scraper files

```python
SCRAPER_MAP = {
    'exportersindia': ('src.scrapers.exportersindia_scraper', 'ExportersIndiaScraper'),
    'indiamart': ('src.scrapers.indiamart_scraper', 'IndiaMART_Scraper'),
}
```

### Progress bar not showing

**Solution:** Install tqdm

```bash
pip install tqdm
```

### Colors not showing

**Solution:** Install colorama

```bash
pip install colorama
```

### Excel export fails

**Solution:** Install pandas and openpyxl

```bash
pip install pandas openpyxl
```

---

## 📚 Related Documentation

- **Main CLI Documentation**: `../MAIN_CLI_DOCUMENTATION.md` (650+ lines)
- **Quick Reference**: `../MAIN_CLI_QUICK_REFERENCE.md` (500+ lines)
- **Implementation Summary**: `../MAIN_CLI_IMPLEMENTATION_SUMMARY.md` (700+ lines)
- **Aggregator Documentation**: `../AGGREGATOR_DOCUMENTATION.md`
- **Data Cleaner Documentation**: `../DATA_CLEANER_DOCUMENTATION.md`

---

## 💡 Tips

1. **Start with test_main.py** to see expected output
2. **Use --verbose** for debugging and understanding pipeline
3. **Use --quiet** for automated scripts
4. **Check logs** for detailed error information
5. **Review metadata JSON** for run statistics
6. **Install tqdm and colorama** for better user experience

---

## 📝 Next Steps

1. Review `test_main.py` output
2. Install dependencies
3. Run actual CLI with `--verbose` first
4. Start with simple searches
5. Add filters as needed
6. Integrate into your workflow

---

**Created**: October 18, 2024  
**Author**: AI Assistant  
**Purpose**: Testing and demonstration
