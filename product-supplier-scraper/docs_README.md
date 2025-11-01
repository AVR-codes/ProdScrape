# Documentation Directory

This directory contains all project documentation organized by category.

## Directory Structure

```
docs/
├── api/                    # API References and User Guides
├── implementation/         # Implementation Details and Summaries
├── verification/          # Test Results and Verification Checklists
└── README.md             # This file
```

## File Organization

Documentation files are automatically organized by the `cleanup.py` script based on keywords in their content:

### API Documentation (`api/`)

Files containing keywords: **API**, **REFERENCE**, **GUIDE**, **QUICK_START**

Examples:

- Quick start guides
- API references
- User manuals
- Configuration guides

### Implementation Documentation (`implementation/`)

Files containing keywords: **IMPLEMENTATION**, **COMPLETE**, **SUMMARY**

Examples:

- Feature implementation summaries
- Completion status reports
- Technical implementation details
- Architecture documents

### Verification Documentation (`verification/`)

Files containing keywords: **VERIFICATION**, **TEST**, **CHECKLIST**

Examples:

- Test results
- Verification checklists
- Testing documentation
- QA reports

## Auto-Organization

Run the cleanup script to automatically organize markdown files:

```bash
# Preview organization
python ../cleanup.py --dry-run --docs

# Execute organization
python ../cleanup.py --docs
```

## Manual Organization

If you create new documentation, place it in the appropriate subdirectory:

- User-facing guides → `api/`
- Technical implementation details → `implementation/`
- Test results and verification → `verification/`

Or place it in the project root and let `cleanup.py --docs` organize it automatically based on content.

## Protected Files

The following files are never moved from the project root:

- `README.md` - Main project documentation
- `LICENSE` - Project license

All other markdown files can be organized into subdirectories.

## Current Documentation

To see all documentation files:

```bash
# List all markdown files
ls -R *.md

# List organized docs
ls api/, implementation/, verification/
```

## Contributing

When adding new documentation:

1. Use descriptive filenames (e.g., `BATCH_SCRAPER_GUIDE.md`)
2. Include appropriate keywords for auto-categorization
3. Add to project root or correct subdirectory
4. Run `python cleanup.py --docs` to organize

## See Also

- [PROJECT_AUTOMATION_SUMMARY.md](../PROJECT_AUTOMATION_SUMMARY.md) - Overview of automation tools
- [QUICK_REFERENCE.md](../QUICK_REFERENCE.md) - Quick reference for all tools
- [README.md](../README.md) - Main project README
