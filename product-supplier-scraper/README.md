# 🔍 Product Supplier Scraper

An automated web scraper to find manufacturers and suppliers from Indian trade and export portals. Get clean, organized lists of suppliers with contact information in CSV or Excel format.

## ✨ Features

- 🎯 **Multi-Source Scraping**: Automatically searches multiple Indian trade portals
  - IndiaMART (commercial B2B marketplace)
  - Indian Trade Portal (government portal)
  - DGFT (Directorate General of Foreign Trade)
- 📊 **Clean Data Export**: Results in CSV or Excel with formatting
- 🔄 **Duplicate Removal**: Automatically deduplicates suppliers
- ⚙️ **Configurable**: Easy-to-update YAML configuration
- 🚀 **Scalable**: Add new sources without code changes
- 📝 **Detailed Logging**: Track scraping progress and debug issues
- 🎨 **Beautiful Output**: Excel files with multiple sheets and statistics

## 📋 Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Configuration](#configuration)
- [Adding New Scrapers](#adding-new-scrapers)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Legal & Ethics](#legal--ethics)

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. **Clone or download this repository**

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure settings (optional)**

   ```bash
   cp .env.example .env
   # Edit .env with your preferences
   ```

4. **Verify installation**
   ```bash
   python main.py --help
   ```

## ⚡ Quick Start

Search for suppliers across all sources:

```bash
python main.py --product "goalkeeper gloves"
```

This will:

- Search all enabled sources
- Extract supplier information
- Remove duplicates
- Export to both CSV and Excel
- Save to `data/exports/` directory

## 📖 Usage

### Basic Commands

**Search all sources:**

```bash
python main.py --product "cotton bags"
```

**Search specific sources:**

```bash
python main.py --product "sports equipment" --sources indiamart,dgft
```

**Export to CSV only:**

```bash
python main.py --product "gloves" --output csv
```

**Limit results:**

```bash
python main.py --product "bags" --max-results 50
```

**Custom filename:**

```bash
python main.py --product "test" --output-file my_suppliers
```

### Command-Line Arguments

| Argument        | Description                         | Default        | Required |
| --------------- | ----------------------------------- | -------------- | -------- |
| `--product`     | Product to search for               | -              | ✅ Yes   |
| `--sources`     | Comma-separated sources or "all"    | all            | ❌ No    |
| `--output`      | Output format: csv, excel, or both  | both           | ❌ No    |
| `--max-results` | Maximum results per source          | 100            | ❌ No    |
| `--output-file` | Custom filename (without extension) | Auto-generated | ❌ No    |

### Available Sources

- `indiamart` - IndiaMART.com
- `indiantradeportal` - Indian Trade Portal
- `dgft` - DGFT (Directorate General of Foreign Trade)

## ⚙️ Configuration

### Main Settings (`config/settings.yaml`)

```yaml
request_timeout: 30
default_rate_limit: 2
max_retries: 3
user_agent: "Mozilla/5.0..."
enable_logging: true
log_level: INFO
output_format: both
max_results_per_source: 100
```

### Scraper Configuration (`config/scraper_config.yaml`)

Each scraper has its own configuration:

```yaml
indiamart:
  enabled: true
  base_url: "https://www.indiamart.com"
  rate_limit: 2
  selectors:
    company_name: ".company-name, .seller-name"
    product: ".product-name, .prd-name"
    # ... more selectors
```

To update selectors:

1. Inspect the target website's HTML
2. Update CSS selectors in config file
3. Test with a small query

### Environment Variables (`.env`)

Copy `.env.example` to `.env` and customize:

```bash
DEBUG=false
LOG_LEVEL=INFO
REQUEST_TIMEOUT=30
DEFAULT_RATE_LIMIT=2
```

## 🔧 Adding New Scrapers

Use the interactive helper script:

```bash
python scripts/add_new_scraper.py
```

This will guide you through:

1. Setting up scraper configuration
2. Creating the scraper class file
3. Updating the factory registry
4. Testing instructions

### Manual Steps

1. **Create scraper file**: `src/scrapers/yoursite_scraper.py`
2. **Update config**: Add entry to `config/scraper_config.yaml`
3. **Register scraper**: Add to `src/scrapers/scraper_factory.py`
4. **Test**: Run with `--sources yoursite`

## 📁 Project Structure

```
product-supplier-scraper/
├── main.py                     # Main application entry point
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
├── README.md                  # This file
│
├── config/                    # Configuration files
│   ├── settings.yaml         # Global application settings
│   └── scraper_config.yaml   # Scraper-specific configuration
│
├── src/                      # Source code
│   ├── scrapers/            # Web scraper implementations
│   │   ├── base_scraper.py  # Abstract base class
│   │   ├── indiamart_scraper.py
│   │   ├── dgft_scraper.py
│   │   └── scraper_factory.py
│   │
│   ├── models/              # Data models
│   │   └── supplier.py      # Supplier data structure
│   │
│   ├── exporters/           # Data export functionality
│   │   ├── csv_exporter.py  # CSV export
│   │   └── excel_exporter.py # Excel export with formatting
│   │
│   ├── parsers/             # HTML parsing utilities
│   │   ├── html_parser.py   # HTML parsing helpers
│   │   └── data_cleaner.py  # Data cleaning utilities
│   │
│   └── utils/               # Utility modules
│       ├── config.py        # Configuration management
│       ├── logger.py        # Logging setup
│       └── http_client.py   # HTTP request handling
│
├── data/                    # Data directory
│   ├── exports/            # Exported files (CSV/Excel)
│   ├── raw/                # Raw scraped data (optional)
│   └── processed/          # Processed data (optional)
│
├── logs/                   # Log files
│   └── scraper.log        # Application logs
│
├── scripts/               # Utility scripts
│   └── add_new_scraper.py # Helper script for adding scrapers
│
└── tests/                 # Test files
    ├── test_scrapers.py   # Scraper tests
    ├── test_exporters.py  # Export functionality tests
    └── test_parsers.py    # Parser tests
```

## 🛠️ Troubleshooting

### Common Issues

**No results found:**

- Check if the product name is spelled correctly
- Try different search terms or synonyms
- Verify target websites are accessible
- Check scraper configuration selectors

**Slow performance:**

- Increase `rate_limit` in config to be more respectful
- Reduce `max_results` for testing
- Check your internet connection
- Some sites may have anti-bot measures

**Permission errors:**

- Ensure you have write access to `data/exports/`
- Check if Excel files are open in another program
- Run with appropriate user permissions

**Import errors:**

- Verify all dependencies are installed: `pip install -r requirements.txt`
- Check Python version: `python --version` (needs 3.8+)
- Activate virtual environment if using one

### Debug Mode

Enable detailed logging:

```bash
# Set in .env file
DEBUG=true
LOG_LEVEL=DEBUG

# Or temporarily
python main.py --product "test" --debug
```

### Testing Scrapers

Test individual scrapers:

```bash
# Test specific scraper
python main.py --product "test" --sources indiamart --max-results 5

# Check logs
tail -f logs/scraper.log
```

## 📊 Output Files

### CSV Export

- Clean, structured data in CSV format
- Ready for import into Excel or databases
- Filename: `suppliers_YYYYMMDD_HHMMSS.csv`

### Excel Export

- **Summary Sheet**: Statistics and overview
- **All Suppliers**: Combined results from all sources
- **Individual Sheets**: Results by source
- **Formatted**: Headers, colors, auto-sizing
- Filename: `suppliers_YYYYMMDD_HHMMSS.xlsx`

### Data Fields

Each supplier record contains:

- Company name
- Product/service description
- City and state
- Website URL
- Email address
- Phone number
- Data source

## 🤝 Contributing

### Development Setup

1. Fork the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   ```
3. Install development dependencies:
   ```bash
   pip install -r requirements.txt
   pip install pytest pytest-cov black flake8
   ```

### Code Style

- Use `black` for code formatting
- Follow PEP 8 guidelines
- Add docstrings to functions and classes
- Include type hints where appropriate

### Testing

Run tests:

```bash
pytest tests/ -v --cov=src
```

### Pull Requests

1. Create a feature branch
2. Make your changes
3. Add tests if applicable
4. Ensure all tests pass
5. Update documentation if needed
6. Submit a pull request

## ⚖️ Legal & Ethics

### Responsible Scraping

- **Respect robots.txt**: Check each site's robots.txt file
- **Rate limiting**: Built-in delays to avoid overwhelming servers
- **User agent**: Identifies requests transparently
- **Public data only**: Only scrapes publicly available information

### Compliance

- **Review terms of service** for each target website
- **Consider API alternatives** when available
- **Respect intellectual property** rights
- **Follow local laws** regarding data collection

### Data Privacy

- **No personal data**: Focuses on business contact information
- **Public business listings**: Only collects publicly available data
- **No storage of sensitive data**: Does not store payment or private information

### Disclaimer

This tool is for research and business development purposes. Users are responsible for:

- Complying with website terms of service
- Following applicable laws and regulations
- Using data ethically and responsibly
- Respecting intellectual property rights

## 📞 Support

### Getting Help

- **Issues**: Report bugs or request features on GitHub Issues
- **Documentation**: Check this README and code comments
- **Configuration**: Review config files and `.env.example`

### Performance Tips

- Start with small queries to test configuration
- Monitor logs for errors or rate limiting
- Adjust rate limits based on website response
- Use specific product terms for better results

---

**Made with ❤️ for business development and supplier research**

_Happy scraping! 🚀_
