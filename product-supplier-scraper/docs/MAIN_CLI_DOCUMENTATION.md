# Main CLI Application Documentation

## Overview

`main_cli.py` is a comprehensive command-line interface that orchestrates the entire web scraping pipeline, from multi-source data collection to aggregation, cleaning, and export.

## Features

### ✨ Core Capabilities

1. **Multi-Source Scraping**: Dynamically import and run scrapers from multiple sources
2. **Data Aggregation**: Merge results, remove duplicates, enrich data, and rank suppliers
3. **Flexible Export**: Output to CSV or Excel in multiple formats
4. **Quality Filtering**: Filter results by quality score
5. **Progress Tracking**: Visual progress bars (with tqdm) and colorized output (with colorama)
6. **Robust Error Handling**: Graceful handling of scraper failures and user interruptions
7. **Comprehensive Logging**: Multi-level logging to console and file
8. **Metadata Generation**: Save run metadata as JSON for audit trail

---

## Installation

### Required Dependencies

```bash
pip install pyyaml python-dateutil
```

### Optional Dependencies (Recommended)

```bash
pip install tqdm colorama pandas openpyxl
```

- **tqdm**: Progress bars during scraping
- **colorama**: Colorized console output
- **pandas + openpyxl**: Excel export support

---

## Usage

### Basic Usage

```bash
# Search for a product using all available scrapers
python main_cli.py --product "goalkeeper gloves"
```

### Specify Sources

```bash
# Use specific scrapers only
python main_cli.py --product "cotton bags" --sources exportersindia,indiamart

# Use all scrapers explicitly
python main_cli.py --product "medical equipment" --sources all
```

### Quality Filtering

```bash
# Only include suppliers with quality score >= 60
python main_cli.py --product "leather shoes" --min-quality 60

# Combine with result limits
python main_cli.py --product "sports equipment" --min-quality 70 --max-results 50
```

### Export Formats

```bash
# Simple format (essential fields only)
python main_cli.py --product "gloves" --format simple

# Detailed format (all fields with metrics) - DEFAULT
python main_cli.py --product "gloves" --format detailed

# Report format (with summary row)
python main_cli.py --product "gloves" --format report
```

### Custom Output

```bash
# Custom filename
python main_cli.py --product "bags" --output my_results.csv

# Custom output directory
python main_cli.py --product "gloves" --output-dir "exports/2024/"

# Both custom filename and directory
python main_cli.py --product "equipment" --output exports/equipment_search.csv
```

### Advanced Options

```bash
# Skip deduplication (keep all records)
python main_cli.py --product "gloves" --no-dedupe

# Verbose logging (DEBUG level)
python main_cli.py --product "bags" --verbose

# Quiet mode (errors only)
python main_cli.py --product "shoes" --quiet

# Combine options
python main_cli.py --product "medical supplies" \
  --sources exportersindia,indiamart \
  --min-quality 70 \
  --max-results 100 \
  --format detailed \
  --output medical_suppliers.csv \
  --verbose
```

---

## Command-Line Arguments

### Required Arguments

| Argument    | Type   | Description                           |
| ----------- | ------ | ------------------------------------- |
| `--product` | string | Product name or keyword to search for |

### Optional Arguments

| Argument          | Type   | Default         | Description                                      |
| ----------------- | ------ | --------------- | ------------------------------------------------ |
| `--sources`       | string | `all`           | Comma-separated list of scrapers or `all`        |
| `--output`        | string | auto-generated  | Output filename (with extension)                 |
| `--format`        | choice | `detailed`      | Export format: `simple`, `detailed`, or `report` |
| `--min-quality`   | int    | `0`             | Minimum quality score (0-100)                    |
| `--max-results`   | int    | `None`          | Maximum number of results                        |
| `--no-dedupe`     | flag   | `False`         | Skip deduplication                               |
| `--output-dir`    | string | `data/exports/` | Output directory                                 |
| `--verbose`, `-v` | flag   | `False`         | Enable DEBUG logging                             |
| `--quiet`, `-q`   | flag   | `False`         | Suppress non-error output                        |

---

## Available Sources

| Source Name      | Description            | Scraper Class           |
| ---------------- | ---------------------- | ----------------------- |
| `exportersindia` | ExportersIndia.com     | `ExportersIndiaScraper` |
| `indiamart`      | IndiaMart.com          | `IndiaMART_Scraper`     |
| `tradeindia`     | TradeIndia.com         | `TradeIndiaScraper`     |
| `all`            | All available scrapers | N/A                     |

---

## Export Formats

### Simple Format (10 columns)

Essential information only:

- Rank, Company Name, Product, Contact Person
- Email, Phone, Mobile, Website
- City, State

### Detailed Format (20 columns) - DEFAULT

All fields including quality metrics:

- All simple format fields
- Address, Products Offered
- Quality Score, Data Completeness, Confidence Level
- Multi-Source Flag, Verified Contacts
- Rank Score, Sources, Date Added

### Report Format (21 columns)

Detailed format plus summary row at top with aggregated statistics.

---

## Output Files

Each run generates multiple files:

1. **CSV/Excel File**: Main output with supplier data

   - Filename: `suppliers_{product}_{timestamp}.{ext}`
   - Location: `data/exports/` or custom directory

2. **Metadata JSON**: Run information and statistics

   - Filename: `{output_name}_metadata.json`
   - Contains: Arguments, filters, summary, timestamps

3. **Log File**: Detailed execution log
   - Filename: `scraper_run_{timestamp}.log`
   - Location: `logs/`
   - Contains: DEBUG level logs, error traces

---

## Pipeline Stages

The CLI orchestrates these stages:

1. **Argument Validation**: Check all inputs are valid
2. **Logging Setup**: Configure multi-level logging
3. **Scraper Import**: Dynamically import requested scrapers
4. **Data Collection**: Run scrapers in sequence (with progress bar)
5. **Data Cleaning**: Clean and validate scraped data
6. **Deduplication**: Remove duplicate suppliers (fuzzy matching)
7. **Enrichment**: Add computed fields (quality, completeness, confidence)
8. **Ranking**: Score and rank suppliers
9. **Filtering**: Apply quality and result limit filters
10. **Export Preparation**: Format data for export
11. **File Writing**: Save to CSV/Excel
12. **Metadata Generation**: Create JSON metadata file
13. **Summary Display**: Print human-readable summary

---

## Error Handling

### Scraper Failures

- Individual scraper failures don't stop the pipeline
- Failed scrapers are logged and skipped
- Pipeline continues with successful scrapers
- If ALL scrapers fail, pipeline exits with error

### User Interruption (Ctrl+C)

- Graceful shutdown initiated
- Partial results saved where possible
- Cleanup operations performed
- Exit code: 130

### Validation Errors

- Invalid arguments caught early
- Helpful error messages displayed
- No data is collected if validation fails
- Exit code: 1

---

## Logging

### Console Logging

**Normal Mode** (default):

- INFO level messages
- Format: `LEVEL: message`

**Verbose Mode** (`--verbose`):

- DEBUG level messages
- Format: `timestamp [LEVEL] module: message`

**Quiet Mode** (`--quiet`):

- WARNING+ level only
- Minimal output

### File Logging

Always DEBUG level to file:

- Location: `logs/scraper_run_{timestamp}.log`
- Format: `timestamp [LEVEL] module - message`
- Includes full stack traces for errors

---

## Console Output

### Colorized Output (with colorama)

- 🎉 **Green**: Success messages, completion
- ⚠️ **Yellow**: Warnings, notices
- ❌ **Red**: Errors, failures
- 📊 **Cyan**: Headers, field labels
- 🔢 **Magenta**: Statistics, details
- ⚪ **White/Bright**: Emphasized values

### Summary Display

```
============================================================
  🎉 SCRAPING COMPLETE! 🎉
============================================================

Product: goalkeeper gloves
Sources: exportersindia, indiamart
Timestamp: 2024-10-18 14:30:22

Results:
  • Total found: 45 suppliers
  • After cleaning: 42 suppliers
  • After dedup: 38 suppliers
  • Final count: 35 suppliers
  • Multi-source: 8 suppliers (23%)
  • Avg quality: 72.5/100

Quality Distribution:
  • High: 15 suppliers (43%)
  • Medium: 18 suppliers (51%)
  • Low: 2 suppliers (6%)

Performance:
  • Execution time: 24.5s

Output:
  • File: data/exports/suppliers_goalkeeper_gloves_20241018_143022.csv

============================================================
```

### Verbose Details (with `--verbose`)

Additional information shown:

- Top 5 ranked suppliers with scores
- Contact completeness percentages
- Top 5 cities distribution
- Execution time breakdown

---

## Integration with Existing Code

### Scraper Requirements

Scrapers must implement:

```python
class MyScraper:
    def __init__(self, config: Optional[Dict] = None):
        """Initialize with optional config."""
        pass

    def search_product(self, product: str) -> List[Dict]:
        """
        Search for product and return list of supplier dicts.

        Returns:
            List of dicts with keys: company_name, product, city, etc.
        """
        pass
```

### Adding New Scrapers

Update `SCRAPER_MAP` in `main_cli.py`:

```python
SCRAPER_MAP = {
    'exportersindia': ('src.scrapers.exportersindia_scraper', 'ExportersIndiaScraper'),
    'indiamart': ('src.scrapers.indiamart_scraper', 'IndiaMART_Scraper'),
    'mynewscraper': ('src.scrapers.mynew_scraper', 'MyNewScraper'),  # Add here
}
```

---

## Configuration

### Config File (Optional)

Load configuration from `config/ALL_SETTINGS`:

```python
ALL_SETTINGS = {
    'rate_limit_delay': 2.0,
    'timeout': 30,
    'max_retries': 3,
    'user_agents': [...],
    # ... other settings
}
```

If no config file found, scrapers use defaults.

---

## Performance Optimization

### Progress Indicators

- Install `tqdm` for progress bars
- Shows scraper execution progress
- Updates in real-time

### Parallel Execution (Future)

Currently sequential. Future enhancement:

- Run scrapers in parallel using ThreadPoolExecutor
- Reduce total execution time by ~50-70%

---

## Troubleshooting

### "No valid scrapers specified"

- Check source names (case-sensitive, lowercase)
- Verify scraper modules exist
- Check SCRAPER_MAP configuration

### "Failed to import scraper class"

- Verify scraper module path is correct
- Check class name matches SCRAPER_MAP
- Ensure all dependencies installed

### "All scrapers failed"

- Check internet connection
- Verify website accessibility
- Review logs for detailed errors
- Try individual scrapers separately

### "No suppliers found matching criteria"

- Quality filter too strict (lower `--min-quality`)
- Max results too low (increase `--max-results`)
- No results found for product (try different keywords)

---

## Exit Codes

| Code | Meaning                              |
| ---- | ------------------------------------ |
| 0    | Success                              |
| 1    | Error (validation, scraping, export) |
| 130  | User interruption (Ctrl+C)           |

---

## Examples

### Production Use Case

```bash
# High-quality suppliers only, limited results, verbose logging
python main_cli.py \
  --product "surgical gloves" \
  --sources exportersindia,indiamart \
  --min-quality 75 \
  --max-results 100 \
  --format detailed \
  --output exports/surgical_gloves_$(date +%Y%m%d).csv \
  --verbose
```

### Quick Search

```bash
# Fast search with defaults
python main_cli.py --product "cotton bags"
```

### Testing New Scraper

```bash
# Test single scraper with verbose output
python main_cli.py \
  --product "test product" \
  --sources mynewscraper \
  --verbose \
  --output test_output.csv
```

---

## Future Enhancements

### Planned Features

1. **Parallel Scraping**: Run scrapers concurrently
2. **Resume Support**: Resume interrupted scrapes
3. **Database Export**: Direct export to SQLite/PostgreSQL
4. **API Mode**: REST API for programmatic access
5. **Scheduling**: Cron-like scheduled scraping
6. **Webhooks**: Notifications on completion
7. **Custom Filters**: User-defined filter expressions
8. **Data Visualization**: Generate charts and reports

---

## Support

### Logging Details

Check log file for detailed information:

```bash
# View latest log
ls -lt logs/ | head -n 1

# Tail log in real-time
tail -f logs/scraper_run_*.log
```

### Debug Mode

```bash
# Maximum verbosity
python main_cli.py --product "test" --verbose 2>&1 | tee debug.log
```

---

## Related Files

- `utils/aggregator.py`: Data aggregation module
- `utils/data_cleaner.py`: Data cleaning functions
- `src/scrapers/base_scraper.py`: Base scraper class
- `config/scraper_config.yaml`: Configuration file

---

## Version History

- **v1.0.0** (2024-10-18): Initial release
  - Multi-source scraping
  - Data aggregation pipeline
  - CSV/Excel export
  - Quality filtering
  - Progress tracking
  - Comprehensive logging

---

## License

See project LICENSE file.

---

## Author

AI Assistant - October 2024
