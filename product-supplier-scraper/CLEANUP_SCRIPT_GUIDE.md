# Cleanup Script Guide

## Overview

The `cleanup.py` script is a comprehensive project organization and maintenance tool that helps keep your webscraper project clean and well-structured.

## Features

### 1. **Test Output Cleaning** (`--outputs`)

- Removes CSV, XLSX, and XLS files from project root
- Protects files in subdirectories (data/exports/)
- Tracks removed files by type

### 2. **Documentation Organization** (`--docs`)

- Automatically categorizes markdown files into:
  - `docs/implementation/` - Files with IMPLEMENTATION, COMPLETE, SUMMARY keywords
  - `docs/verification/` - Files with VERIFICATION, TEST, CHECKLIST keywords
  - `docs/api/` - Files with API, REFERENCE, GUIDE keywords
- Preserves README.md in project root
- Creates proper directory structure

### 3. **Test File Organization** (`--tests`)

- Moves all `test_*.py` files to `tests/` directory
- Handles duplicate files (keeps newer version)
- Maintains file timestamps

### 4. **Log Organization** (`--logs`)

- Moves `.log` files to `logs/` directory
- Removes old logs (>30 days by default)
- Asks for confirmation before deletion

### 5. **Cache Cleaning** (`--cache`)

- Recursively removes:
  - `__pycache__/` directories
  - `*.pyc` and `*.pyo` files
  - `.pytest_cache/` directories
  - `.checkpoint` files
- Tracks space freed

### 6. **Output Organization** (`--organize-output`)

- Creates structured subdirectories:
  - `data/exports/single_searches/`
  - `data/exports/batch_results/`
- Removes empty files (0 bytes)

### 7. **Project Structure Creation**

- Ensures all required directories exist:
  - `src/scrapers/`, `src/utils/`, `src/models/`, `src/parsers/`, `src/exporters/`
  - `tests/`
  - `data/exports/`, `data/raw/`, `data/processed/`
  - `logs/`
  - `docs/implementation/`, `docs/verification/`, `docs/api/`
  - `config/`
- Adds `.gitkeep` to empty directories

### 8. **Gitignore Generation**

- Creates comprehensive `.gitignore` with rules for:
  - Python cache files
  - Virtual environments
  - IDE files (.vscode, .idea, .DS_Store)
  - Log files
  - Output files (CSV, XLSX)
  - Temporary files
  - Testing artifacts
  - Backup directories
  - OS-specific files

## Safety Features

### Protected Files

The following files are never deleted or moved:

- `README.md`
- `requirements.txt`
- `config.py`
- `main.py`
- `batch_scrape.py`
- `cleanup.py`
- `.gitignore`
- `.git`
- `LICENSE`

### Protected Directories

These directories are never touched:

- `.git/`
- `venv/`, `env/`, `.venv/`
- `scrapers/`, `utils/`, `src/`

### Backup System

- Creates `.backup/cleanup_TIMESTAMP/` before operations
- Copies files before moving them
- Enables recovery if needed

### Confirmation Prompts

- Asks before removing old logs
- Confirms aggressive operations
- Can be skipped with `--force`

## Usage

### Interactive Mode

```bash
python cleanup.py
```

Presents a menu with 10 options:

1. Clean test outputs
2. Organize documentation
3. Organize test files
4. Clean Python cache
5. Organize logs
6. Full cleanup (all operations)
7. Aggressive cleanup (removes ALL logs, checkpoints, non-README .md files)
8. Create project structure
9. Update .gitignore
10. Exit

### Command Line Options

#### Operations

```bash
# Run all cleanup operations
python cleanup.py --all

# Selective operations
python cleanup.py --outputs --docs
python cleanup.py --tests --cache
python cleanup.py --logs

# Aggressive cleanup (WARNING: removes all logs and checkpoints)
python cleanup.py --aggressive
```

#### Modifiers

```bash
# Dry run (show what would be done)
python cleanup.py --dry-run --all

# Skip confirmations
python cleanup.py --all --force

# Verbose output
python cleanup.py --all --verbose
```

### Common Workflows

#### 1. **First-time Project Organization**

```bash
# See what would be done
python cleanup.py --dry-run --all

# If acceptable, run it
python cleanup.py --all
```

#### 2. **Regular Maintenance**

```bash
# Clean cache and organize outputs
python cleanup.py --cache --outputs
```

#### 3. **Before Committing to Git**

```bash
# Remove temporary files and organize
python cleanup.py --cache --outputs --logs
```

#### 4. **Deep Clean**

```bash
# WARNING: This removes ALL logs and checkpoints
python cleanup.py --aggressive --force
```

#### 5. **Safe Exploration**

```bash
# Always use dry-run first to preview
python cleanup.py --dry-run --aggressive
```

## Output

### Summary Report

After cleanup, you'll see:

```
═══════════════════════════════════════════════════════════════
Cleanup Complete!
═══════════════════════════════════════════════════════════════

Files Removed:
  • CSV files: 12
  • Cache directories: 7
  • Cache files: 23
  • Empty files: 1

Files Moved:
  • Documentation: 42
  • Test files: 6

Directories Created:
  • docs/implementation/
  • docs/verification/
  • docs/api/

Space Freed: 2.5 MB

Backup created: .backup/cleanup_20251018_214444

Project Structure:
  ✓ All core files in place
  ✓ Organized directory structure
  ✓ .gitignore updated
═══════════════════════════════════════════════════════════════
```

### Log File

Detailed operations are logged to `cleanup_log.txt`:

- Timestamps for all operations
- Files removed/moved with full paths
- Errors encountered
- Statistics

## Recommended Project Structure

After running cleanup, your project will have this structure:

```
project-supplier-scraper/
├── .git/                          # Version control
├── .gitignore                     # Generated ignore rules
├── .backup/                       # Cleanup backups
│   └── cleanup_TIMESTAMP/
├── README.md                      # Main documentation
├── requirements.txt               # Dependencies
├── main.py                        # Main CLI
├── batch_scrape.py                # Batch processor
├── cleanup.py                     # This script
├── config/                        # Configuration files
│   ├── scraper_config.yaml
│   └── settings.yaml
├── src/                           # Source code
│   ├── scrapers/
│   ├── parsers/
│   ├── exporters/
│   ├── models/
│   └── utils/
├── utils/                         # Utilities
│   ├── aggregator.py
│   ├── config_loader.py
│   └── data_cleaner.py
├── tests/                         # All test files
│   ├── test_scrapers.py
│   ├── test_parsers.py
│   └── test_exporters.py
├── docs/                          # Documentation
│   ├── api/                       # API references and guides
│   ├── implementation/            # Implementation details
│   └── verification/              # Test results and verification
├── data/                          # Data files
│   ├── exports/                   # Output files
│   │   ├── single_searches/
│   │   └── batch_results/
│   ├── raw/                       # Raw scraper data
│   └── processed/                 # Processed data
├── logs/                          # Log files
│   └── scraper_TIMESTAMP.log
└── scripts/                       # Utility scripts
    └── add_new_scraper.py
```

## Tips & Best Practices

1. **Always use --dry-run first** to see what will happen
2. **Review the backup directory** before running again
3. **Commit changes to git** before aggressive cleanup
4. **Run regularly** to keep project organized
5. **Use selective operations** for targeted cleanup
6. **Check cleanup_log.txt** for detailed operation history
7. **Keep README.md updated** - it's protected for a reason
8. **Verify backups** after major cleanup operations

## Troubleshooting

### Issue: "UnicodeEncodeError" in PowerShell

**Solution**: Run `chcp 65001` before running cleanup to enable UTF-8 encoding

### Issue: Files not moving

**Check**:

- File is not in PROTECTED_FILES list
- Parent directory is not in PROTECTED_DIRS
- You have write permissions
- Files are not locked by another process

### Issue: Dry-run shows 0 files

**Reason**: Project is already clean or files are in correct locations

### Issue: Want to restore backed up files

**Solution**: Files are in `.backup/cleanup_TIMESTAMP/` - copy them back manually

## Exit Codes

- `0`: Success (all operations completed)
- Non-zero: Error occurred (check cleanup_log.txt)

## Dependencies

- Python 3.7+
- Standard library only (no external packages required)
- Optional: `colorama` for colored output (gracefully falls back if not available)

## Version History

- **1.0.0** (Oct 18, 2025): Initial release with all features

## Support

For issues or questions:

1. Check `cleanup_log.txt` for detailed error messages
2. Review this guide's Troubleshooting section
3. Run with `--verbose` for more detailed output
4. Use `--dry-run` to preview operations safely
