# Quick Reference Card - Automation Tools

## Batch Scraper (`batch_scrape.py`)

### Basic Usage

```bash
python batch_scrape.py --input products.txt                    # Basic batch scrape
python batch_scrape.py --input products.txt --sources all      # Use all scrapers
python batch_scrape.py --input products.txt --resume           # Resume from checkpoint
python batch_scrape.py --input products.txt --dry-run          # Test without scraping
```

### Common Options

```bash
--input FILE                Required: Product list file
--output FILE               Output CSV name
--sources SOURCE            indiamart|exportersindia|all (default: all)
--min-quality N             Filter by quality score (0-10)
--max-results-per-product N Limit suppliers per product
--delay-between-products N  Seconds between products (default: 10)
--individual-files          Save per-product CSV files
--output-dir DIR            Directory for individual files
--continue-on-error         Don't stop on failures
--resume                    Resume from checkpoint
--dry-run                   Test mode
--verbose                   Detailed output
--quiet                     Minimal output
```

### Input File Format

```text
# products.txt (one product per line)
goalkeeper gloves
medical equipment
# Lines starting with # are ignored
leather goods
```

### Output Files

- `batch_results_TIMESTAMP.csv` - Master CSV with all suppliers
- `batch_results_TIMESTAMP.xlsx` - Excel with summary sheet (if pandas installed)
- `batch_report_TIMESTAMP.json` - Statistics and metadata
- `data/exports/batch_results/PRODUCT_TIMESTAMP.csv` - Individual files (if --individual-files)
- `.checkpoint_batch_scrape_TIMESTAMP.json` - Resume checkpoint

---

## Cleanup Script (`cleanup.py`)

### Basic Usage

```bash
python cleanup.py                              # Interactive menu
python cleanup.py --all                        # Full cleanup
python cleanup.py --dry-run --all              # Preview full cleanup
python cleanup.py --outputs --docs --tests     # Selective cleanup
python cleanup.py --cache                      # Clean cache only
```

### Common Options

```bash
--all                       Run all cleanup operations
--outputs                   Clean CSV/XLSX from root
--docs                      Organize markdown files
--tests                     Organize test_*.py files
--cache                     Clean Python cache
--logs                      Organize log files
--aggressive                DANGER: Remove all logs, checkpoints, .md files
--dry-run                   Show what would be done
--force                     Skip confirmations
--verbose                   Detailed output
```

### Interactive Menu

```
1. Clean test outputs
2. Organize documentation
3. Organize test files
4. Clean Python cache
5. Organize logs
6. Full cleanup
7. Aggressive cleanup (WARNING!)
8. Create project structure
9. Update .gitignore
0. Exit
```

### Protected Files (Never Touched)

- README.md, requirements.txt, config.py, main.py
- batch_scrape.py, cleanup.py, .gitignore, .git, LICENSE

### Protected Directories (Never Touched)

- .git/, venv/, env/, .venv/, scrapers/, utils/, src/

---

## Quick Workflows

### 1. First Time Batch Scrape

```bash
# Create product list
echo "goalkeeper gloves" > products.txt
echo "medical equipment" >> products.txt

# Test
python batch_scrape.py --input products.txt --dry-run

# Run
python batch_scrape.py --input products.txt --sources all
```

### 2. Resume Interrupted Batch

```bash
python batch_scrape.py --input products.txt --resume
```

### 3. Organize Project

```bash
# Preview
python cleanup.py --dry-run --all

# Execute
python cleanup.py --all
```

### 4. Regular Maintenance

```bash
python cleanup.py --cache --outputs
```

### 5. Before Git Commit

```bash
python cleanup.py --cache --outputs --logs
git add .
git commit -m "Clean commit"
```

---

## Common Issues

### Batch Scraper

**Problem**: Import error
**Fix**: Run from project root directory

**Problem**: Checkpoint not found
**Fix**: Check `.checkpoint_batch_scrape_*.json` exists in current directory

**Problem**: Excel export fails
**Fix**: `pip install pandas openpyxl`

**Problem**: Progress bar doesn't show
**Fix**: `pip install tqdm` (or ignore - it's optional)

### Cleanup Script

**Problem**: UnicodeEncodeError in PowerShell
**Fix**: Run `chcp 65001` first

**Problem**: Files not moving
**Fix**: Check they're not in PROTECTED_FILES list

**Problem**: Dry-run shows 0 files
**Fix**: Project already clean - this is normal

---

## Tips

### Batch Scraper

- ✅ Always test with `--dry-run` first
- ✅ Use checkpoints for large lists (auto-saves every 5 products)
- ✅ Increase delay if getting rate limited
- ✅ Use `--continue-on-error` for reliability
- ✅ Monitor with `--verbose` for troubleshooting

### Cleanup Script

- ✅ Always use `--dry-run` before real operations
- ✅ Review backup in `.backup/cleanup_TIMESTAMP/`
- ✅ Use selective operations for frequent cleanup
- ✅ Check `cleanup_log.txt` for detailed history
- ⚠️ NEVER use `--aggressive` without `--dry-run` first!

---

## One-Liners for Copy-Paste

### Batch Scraper

```bash
# Quick batch scrape with quality filter
python batch_scrape.py --input products.txt --sources all --min-quality 7 --individual-files

# Resume with error tolerance
python batch_scrape.py --input products.txt --resume --continue-on-error

# Full featured batch
python batch_scrape.py --input products.txt --sources all --min-quality 8 --max-results-per-product 50 --individual-files --verbose
```

### Cleanup Script

```bash
# Quick full cleanup (safe)
python cleanup.py --dry-run --all && python cleanup.py --all

# Cache cleanup
python cleanup.py --cache

# Organize everything
python cleanup.py --docs --tests --logs --cache
```

---

## Help Commands

```bash
python batch_scrape.py --help
python cleanup.py --help
```

---

**Last Updated**: October 18, 2025
