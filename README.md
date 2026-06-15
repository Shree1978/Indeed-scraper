# Indeed Job Scraper (Playwright & BeautifulSoup)

A robust Python script that uses Playwright to mimic browser interactions (to bypass Cloudflare anti-bot blocks) and parses job listings (titles and company names) from Indeed based on keyword and location, returning them as a JSON list.

This project is created at `C:\Users\guest1\.gemini\antigravity-ide\scratch\indeed_scraper`.
> [!TIP]
> **Recommended Workspace:** Please set the `C:\Users\guest1\.gemini\antigravity-ide\scratch\indeed_scraper` directory as your active workspace in the IDE.

---

## Technical Features

1. **Playwright Browser Loop**: Launches a headless Chromium browser instance with custom arguments (like disabling automation control flags) and mimics user-like behavior (page navigation, delayed scrolling, wait conditions) to bypass Cloudflare / anti-bot WAF checks.
2. **Dual Parsing Strategy**:
   - **JSON Extraction (Primary)**: Automatically searches for the embedded `window.mosaic.providerData` JSON state in Indeed's HTML pages. This is highly reliable and provides structured details without depending on fragile CSS selectors.
   - **DOM Parsing (Fallback)**: If Indeed changes their JS structure, the scraper falls back to manual BeautifulSoup CSS selectors (`.job_seen_beacon`, `h2.jobTitle`, etc.) to parse job titles and company names.

---

## Installation & Setup

1. **Activate Virtual Environment** (already configured in the project directory):
   ```powershell
   # On Windows (PowerShell)
   .\venv\Scripts\Activate.ps1
   ```
2. **Dependencies**:
   The script requires `requests`, `beautifulsoup4`, and `playwright` (installed in the `venv` directory).
   To manually install requirements, run:
   ```bash
   pip install requests beautifulsoup4 playwright
   # Install Playwright browser binaries
   playwright install chromium
   ```

---

## Usage

You can run the scraper directly from your command line:

```bash
# Print results directly to stdout as a JSON list
python indeed_scraper.py "Software Engineer" "New York" --limit 5

# Save results directly to a JSON file
python indeed_scraper.py "Data Analyst" "Chicago" --limit 10 --output jobs.json

# Run in headful mode (with a visible browser window)
python indeed_scraper.py "Python Developer" "Austin" --limit 5 --headful
```

### Options:
- `keyword`: The job title or skill you want to search for.
- `location`: The city, state, or ZIP code.
- `-l`, `--limit`: Limit the number of results returned (default: 10).
- `-o`, `--output`: Save output to a JSON file.
- `--headful`: Run Playwright in headful mode (visible browser window).
