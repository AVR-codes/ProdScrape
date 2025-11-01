# AI Coding Agent Instructions

This workspace contains two interconnected projects for finding and scraping supplier data from Indian B2B portals.

## Architecture Overview

### 1. Backend: `product-supplier-scraper/` (Python)

Web scraping engine that extracts supplier data from IndiaMART, ExportersIndia, and other B2B portals.

**Key Components:**

- `src/scrapers/base_scraper.py` - Abstract base with retry logic, rate limiting, User-Agent rotation
- `src/scrapers/exportersindia_scraper.py` & `selenium_indiamart_scraper.py` - Site-specific implementations
- `utils/aggregator.py` - Cross-source deduplication, quality scoring (0-100), supplier ranking
- `src/models/supplier.py` - Pydantic model with flexible validation (phone/email/website can be None)
- `config/scraper_config.yaml` - CSS selectors, pagination settings per scraper

**Data Flow:**

1. CLI (`main.py`) → 2. Scraper factory → 3. Site scraper → 4. Parser → 5. Aggregator → 6. Exporter (CSV/Excel)

### 2. Frontend: `supplier-finder-web/prod-hunt-ai/` (React + TypeScript + Vite)

Web UI built with Lovable.dev for searching suppliers (currently uses mock data).

**Stack:**

- React 18 + TypeScript + Vite
- shadcn/ui components (Radix UI primitives)
- TanStack Query for state management
- Tailwind CSS with custom theme support
- React Router v6 for navigation

**Key Pages:**

- `src/pages/SearchNew.tsx` - Main search interface with filters (quality score, max results, sources)
- `src/pages/BatchSearch.tsx` - Batch product search
- `src/pages/History.tsx` - Search history tracking
- `src/components/Header.tsx` - Navigation with theme toggle

## Critical Development Workflows

### Python Backend

**Running scrapers:**

```bash
# Single product search
python main.py --product "goalkeeper gloves"

# Specific sources with quality filter
python main.py --product "medical equipment" --sources indiamart,exportersindia --min-quality 70

# Batch scraping from file (one product per line)
python batch_scrape.py --input products.txt --sources all --resume
```

**Testing:**

```bash
# Run tests (pytest used but not in requirements.txt by default)
python -m pytest tests/ -v

# Quick test individual scrapers
python test_refactored_scrapers.py
```

**Project maintenance:**

```bash
# Interactive cleanup menu (organizes outputs, logs, docs)
python cleanup.py

# Full cleanup with preview
python cleanup.py --all --dry-run
```

### React Frontend

**Development:**

```bash
cd supplier-finder-web/prod-hunt-ai
npm install
npm run dev          # Start dev server (Vite)
npm run build        # Production build
npm run build:dev    # Development build
```

**Lovable Integration:**

- Changes via [Lovable UI](https://lovable.dev/projects/89f6102a-9f4a-4a32-8407-11327898e3c5) auto-commit to repo
- Local changes pushed to git sync back to Lovable

## Project-Specific Conventions

### Python Code Patterns

**Scraper inheritance pattern:**
All scrapers extend `BaseScraper` and must implement:

- `build_search_url(product: str) -> str`
- `parse_listing_page(html: str) -> List[Dict]`
- `extract_supplier_details(element) -> Dict`
- `search_product(product: str) -> List[Supplier]` (orchestrator method)

**Configuration loading:**

```python
# Scrapers use YAML config, NOT config.py
from src.utils.config import Config
config = Config()  # Loads from config/scraper_config.yaml
scraper = ExportersIndiaScraper(config)
```

**Quality scoring in aggregator:**
Score = (completeness × 0.6) + (contact_info × 0.4), normalized to 0-100 scale. See `utils/aggregator.py:rank_suppliers()`.

**Checkpoint/resume pattern:**
Batch scraper saves `.checkpoint_batch_scrape_{timestamp}.json` every 5 products. Resume with `--resume` flag.

### React/TypeScript Patterns

**Component structure:**

- UI primitives in `src/components/ui/` (shadcn/ui - don't edit directly)
- Page components in `src/pages/`
- Shared components like `Header.tsx`, `ThemeProvider.tsx` in `src/components/`

**State management:**

- Use `useState` for local state
- TanStack Query (`@tanstack/react-query`) for server state (configured in `App.tsx`)
- Theme stored in Zustand store (`useAppStore`)

**Styling:**

- Tailwind utility classes (configured in `tailwind.config.ts`)
- Component variants via `class-variance-authority`
- Theme tokens: CSS variables in `src/index.css`

**Routing:**
React Router v6 setup in `App.tsx`. Add new routes ABOVE the catch-all `*` route.

## Integration Points

### Backend → Frontend Data Contract

Frontend expects this supplier structure (see `SearchNew.tsx` mockResults):

```typescript
{
  company: string;
  product: string;
  city: string;
  state: string;
  quality: number;    // 0-100 score from aggregator
  rank: number;       // Position in results
  email: string;
  phone: string;
  website: string;
  sources: string[];  // ["IndiaMart", "ExportersIndia"]
}
```

Backend outputs via `prepare_export_data()` in `utils/aggregator.py`. Map `company_name` → `company`, `source` → `sources[]`.

### Missing Integration

Frontend currently uses **mock data** - no actual API connection to backend. Need to:

1. Add FastAPI or Flask backend wrapper
2. Expose `/api/search` endpoint calling `main_pipeline()`
3. Update `SearchNew.tsx` to call API instead of mock data

## File Organization Rules

**Protected files** (never delete):

- `README.md`, `requirements.txt`, `config.py`, `main.py`, `batch_scrape.py`, `cleanup.py`

**Output locations:**

- Scraper results: `data/exports/`
- Batch results: `data/batch_exports/`
- Logs: `logs/`
- Raw HTML: `data/raw/`

**Documentation:**

- User-facing: Root `README.md`, `QUICK_REFERENCE.md`
- Technical: `docs/` directory (architecture, API docs, verification)

## Common Pitfalls

1. **Selenium dependency**: IndiaMART requires Selenium + ChromeDriver. ExportersIndia uses requests only.
2. **Rate limiting**: Scrapers add 2-5 second delays. Don't disable without understanding consequences.
3. **Pydantic validation**: `Supplier` model allows None for contact fields - don't make them required.
4. **YAML vs Python config**: Scrapers prefer `config/scraper_config.yaml` over `config.py` (legacy).
5. **Windows PowerShell**: Use `;` for command chaining, not `&&`. Paths use backslashes.
6. **Lovable deployment**: Frontend auto-deploys via Lovable - use Project > Settings > Domains for custom domain.

## When Adding New Scrapers

Use the scaffold script:

```bash
python scripts/add_new_scraper.py
```

Or manually:

1. Create `src/scrapers/{sitename}_scraper.py` extending `BaseScraper`
2. Add config to `config/scraper_config.yaml`
3. Register in `src/scrapers/scraper_factory.py`
4. Add CSS selectors for: `listing_container`, `company_name`, `product`, `city`, `state`, `email`, `phone`, `website`
5. Update `tests/test_scrapers.py`

## Key Dependencies

**Python:**

- `requests` - HTTP (ExportersIndia)
- `selenium` - Browser automation (IndiaMART)
- `beautifulsoup4` - HTML parsing
- `pydantic` - Data validation
- `PyYAML` - Config loading
- `openpyxl` - Excel export (optional)

**Node:**

- `vite` - Build tool
- `react-router-dom` - Routing
- `@tanstack/react-query` - Server state
- `@radix-ui/*` - Headless UI primitives
- `tailwindcss` - Styling
- `framer-motion` - Animations

## Reference Documents

- `QUICK_REFERENCE.md` - CLI cheat sheet for batch scraper and cleanup
- `PROJECT_AUTOMATION_SUMMARY.md` - Detailed feature docs for automation tools
- `docs/REFACTORING_QUICK_START.md` - Scraper architecture and usage patterns
- `docs/BASE_SCRAPER_USAGE.md` - BaseScraper API reference
- `supplier-finder-web/prod-hunt-ai/README.md` - Lovable project setup
