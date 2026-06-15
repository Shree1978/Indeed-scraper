#!/usr/bin/env python3
"""
Indeed Scraper Script
Scrapes job listings (titles and company names) from Indeed based on keyword and location.
Uses Playwright to mimic real user interactions and BeautifulSoup to parse the HTML.
"""

import argparse
import json
import re
import sys
import time
import urllib.parse
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

def get_job_listings_playwright(keyword, location, limit=10, headless=True):
    """
    Search Indeed using Playwright to bypass WAF, and extract job listings.
    """
    base_url = "https://www.indeed.com/jobs"
    params = {
        "q": keyword,
        "l": location
    }
    encoded_params = urllib.parse.urlencode(params)
    url = f"{base_url}?{encoded_params}"
    
    print(f"Requesting URL via Playwright: {url}", file=sys.stderr)
    
    jobs = []
    
    with sync_playwright() as p:
        # Launch Chromium with basic stealth flags
        browser = p.chromium.launch(
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox"
            ]
        )
        
        # Define context with standard viewport and user agent
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="en-US",
            timezone_id="America/New_York"
        )
        
        # Inject JavaScript to spoof automation flags
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        page = context.new_page()
        
        try:
            # Navigate to Indeed
            print("Navigating to Indeed...", file=sys.stderr)
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            
            # Wait for either the job cards or a cloudflare challenge
            # Give it a short delay to mimic a human load
            time.sleep(3)
            
            # Scroll down to trigger lazy-loading of any cards/elements
            print("Mimicking scrolling interaction...", file=sys.stderr)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            time.sleep(2)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2)
            
            # Fetch HTML content
            html_content = page.content()
            
            # Check for Cloudflare challenge indicator
            if "cf-challenge" in html_content or "challenges.cloudflare.com" in html_content:
                print("[Warning] Encountered Cloudflare challenge page. Try running in non-headless mode or solving the challenge.", file=sys.stderr)
                
        except Exception as e:
            print(f"Playwright navigation failed: {e}", file=sys.stderr)
            html_content = None
        finally:
            browser.close()
            
    if not html_content:
        return []
        
    soup = BeautifulSoup(html_content, "html.parser")
    
    # Method 1: Extract from embedded window.mosaic.providerData
    found_mosaic = False
    for script in soup.find_all("script"):
        script_text = script.string
        if script_text and "window.mosaic.providerData" in script_text:
            pattern = r'window\.mosaic\.providerData\[["\']mosaic-provider-jobcards["\']\]\s*=\s*(\{.*?});'
            match = re.search(pattern, script_text, re.DOTALL)
            
            if match:
                try:
                    json_str = match.group(1)
                    data = json.loads(json_str)
                    results = data.get("metaData", {}).get("mosaicProviderJobCardsModel", {}).get("results", [])
                    
                    for job in results[:limit]:
                        title = job.get("title") or job.get("displayTitle") or job.get("jobTitle")
                        company = job.get("company") or job.get("companyName")
                        loc = job.get("formattedLocation") or job.get("companyLocation") or job.get("location")
                        
                        if title or company:
                            jobs.append({
                                "title": title or "N/A",
                                "company": company or "N/A",
                                "location": loc or "N/A"
                            })
                    if jobs:
                        print("Successfully parsed job data from window.mosaic.providerData.", file=sys.stderr)
                        found_mosaic = True
                        break
                except (json.JSONDecodeError, KeyError) as err:
                    print(f"Failed to parse mosaic JSON: {err}", file=sys.stderr)
                    
    # Method 2: Fallback to BeautifulSoup DOM selectors
    if not found_mosaic:
        print("Mosaic script tag not found or failed to parse. Falling back to HTML DOM selectors...", file=sys.stderr)
        job_cards = soup.select(".job_seen_beacon, td.resultContent, .slider_container, .jobCardShelfContainer")
        
        for card in job_cards[:limit]:
            # Select title
            title_el = card.select_one("a.jcs-JobTitle, h2.jobTitle span[title], h2.jobTitle a")
            title = None
            if title_el:
                title = title_el.get_text(strip=True)
                if not title and "title" in title_el.attrs:
                    title = title_el["title"]
            
            # Select company
            company_el = card.select_one("span.companyName, [data-testid='company-name'], .company_location .companyName")
            company = company_el.get_text(strip=True) if company_el else None
            
            # Select location
            loc_el = card.select_one("div.companyLocation, [data-testid='text-location'], .company_location .companyLocation")
            loc = loc_el.get_text(strip=True) if loc_el else None
            
            if title or company:
                jobs.append({
                    "title": title or "N/A",
                    "company": company or "N/A",
                    "location": loc or "N/A"
                })
        
        if jobs:
            print(f"Successfully parsed {len(jobs)} job cards from HTML DOM.", file=sys.stderr)
        else:
            print("No job cards found. The page layout may have changed, or access was blocked by anti-bot checks.", file=sys.stderr)
            
    return jobs

def main():
    parser = argparse.ArgumentParser(description="Scrape Indeed for job listings using Playwright and BeautifulSoup.")
    parser.add_argument("keyword", help="Job keyword to search for (e.g., 'Python Developer')")
    parser.add_argument("location", help="Location to search in (e.g., 'New York')")
    parser.add_argument("-l", "--limit", type=int, default=10, help="Limit the number of results (default: 10)")
    parser.add_argument("-o", "--output", help="Output JSON file name (if not provided, outputs to stdout)")
    parser.add_argument("--headful", action="store_true", help="Run browser in headful mode (visible browser window)")
    
    args = parser.parse_args()
    
    jobs = get_job_listings_playwright(
        args.keyword, 
        args.location, 
        limit=args.limit, 
        headless=not args.headful
    )
    
    json_output = json.dumps(jobs, indent=4)
    
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(json_output)
            print(f"Results written to {args.output}", file=sys.stderr)
        except IOError as e:
            print(f"Error writing to file {args.output}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(json_output)

if __name__ == "__main__":
    main()
