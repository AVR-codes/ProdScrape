# Configuration Management System - Testing Guide

## Quick Test

Run the config loader self-test:

```powershell
python utils/config_loader.py
```

Expected output:

```
Loading configuration...
✓ Configuration loaded successfully

Enabled scrapers:
  - exportersindia (priority: 1, max_results: 100)
  - indiamart (priority: 2, max_results: 100)

Rate limiting:
  - Min delay: 2s
  - Max delay: 5s

Request settings:
  - Timeout: 10s
  - Max retries: 3
  - Retry backoff: [1, 2, 4]

Output settings:
  - Output directory: data/exports/
  - Add timestamp: True

Logging settings:
  - Log level: INFO
  - Log directory: logs/

✓ All configuration checks passed!
```

## Usage in Code

### Basic Usage

```python
from utils.config_loader import load_config, get_enabled_scrapers, get_scraper_settings

# Load full configuration
config = load_config()

# Get enabled scrapers
scrapers = get_enabled_scrapers()
print(scrapers)  # ['exportersindia', 'indiamart']

# Get settings for specific scraper
settings = get_scraper_settings('exportersindia')
print(settings['max_results'])  # 100
```

### Advanced Usage

```python
from utils.config_loader import ConfigLoader

# Create config loader
loader = ConfigLoader()

# Check if scraper is enabled
if loader.is_scraper_enabled('exportersindia'):
    print("ExportersIndia is enabled")

# Get scrapers by priority
scrapers = loader.get_scrapers_by_priority()
print(scrapers)  # Sorted by priority

# Get rate limiting settings
rate_limit = loader.get_rate_limiting_settings()
print(f"Delay: {rate_limit['min_delay']}-{rate_limit['max_delay']}s")

# Get user agents
user_agents = loader.get_user_agents()
print(f"Available user agents: {len(user_agents)}")
```

### Environment Variable Overrides

Create a `.env` file:

```env
EXPORTERSINDIA_ENABLED=false
INDIAMART_ENABLED=true
RATE_LIMIT_MIN_DELAY=3
RATE_LIMIT_MAX_DELAY=7
LOG_LEVEL=DEBUG
DEBUG_MODE=true
```

Then use in code:

```python
from utils.config_loader import load_config

config = load_config()
# Settings will be overridden by .env values
```

## Install Dependencies

```powershell
pip install python-decouple
```

## Integration with Existing Scrapers

Update your scrapers to use the new config system:

```python
from utils.config_loader import get_scraper_settings, ConfigLoader

class ExportersIndiaScraper(BaseScraper):
    def __init__(self):
        super().__init__('exportersindia')

        # Load scraper-specific settings
        loader = ConfigLoader()
        self.settings = loader.get_scraper_settings('exportersindia')
        self.max_results = self.settings['max_results']
        self.fetch_profiles = self.settings.get('fetch_profiles', True)
```

## Configuration Validation

The config loader automatically validates:

- ✅ All required sections exist
- ✅ Scraper settings are complete
- ✅ min_delay < max_delay
- ✅ Timeout values are positive
- ✅ Retry backoff list matches max_retries
- ✅ Log level is valid

## Error Handling

```python
from utils.config_loader import load_config, ConfigurationError

try:
    config = load_config()
except ConfigurationError as e:
    print(f"Configuration error: {e}")
    # Handle error
```

## Files Created

1. `config.py` - Main configuration file with all settings
2. `utils/config_loader.py` - Config loader with validation and env support
3. `.env.example` - Example environment file (copy to .env)

## Next Steps

1. ✅ Test the config loader: `python utils/config_loader.py`
2. ✅ Install python-decouple: `pip install python-decouple`
3. ✅ Copy .env.example to .env for custom settings
4. ✅ Update scrapers to use new config system
