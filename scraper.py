"""
Lottery Results Scraper
Scrapes lottery data from lotterypost.com and updates CSV files.
Uses Selenium to handle websites that block direct requests.
"""

import os
import sys
import time
from datetime import datetime

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


# Configuration for each lottery
# Note: "exclude_bonus" flag indicates lotteries with a bonus number to exclude (only first 5 numbers are kept)
# Note: "evening_only" flag indicates lotteries with midday/evening draws where only evening results are scraped
LOTTERY_CONFIG = [
    {
        "name": "CA5",
        "csv_path": r"C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw\CA5_date.csv",
        "url": "https://www.lotterypost.com/results/ca/fantasy5/past",
    },
    {
        "name": "MI5",
        "csv_path": r"C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw\MI5_date.csv",
        "url": "https://www.lotterypost.com/results/mi/fantasy5/past",
    },
    {
        "name": "MO5",
        "csv_path": r"C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw\MO5_date.csv",
        "url": "https://www.lotterypost.com/results/mo/showmecash/past",
    },
    {
        "name": "OH5",
        "csv_path": r"C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw\OH5_date.csv",
        "url": "https://www.lotterypost.com/results/oh/rollingcash5/past",
    },
    {
        "name": "MD5",
        "csv_path": r"C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw\MD5_date.csv",
        "url": "https://www.lotterypost.com/results/md/bonusmatch5/past",
        "exclude_bonus": True,  # Maryland Bonus Match 5 has a 6th bonus number to exclude
    },
    {
        "name": "NY5",
        "csv_path": r"C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw\NY5_date.csv",
        "url": "https://www.lotterypost.com/results/ny/take5/past",
        "evening_only": True,  # NY Take 5 has midday/evening draws; only scrape evening results
    },
]


def get_last_date_from_csv(csv_path: str) -> datetime | None:
    """Read the CSV file and return the last date entry."""
    if not os.path.exists(csv_path):
        print(f"  ERROR: CSV file not found: {csv_path}")
        return None

    last_date = None
    last_line = None

    with open(csv_path, "r", newline="", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                last_line = stripped

    if last_line:
        try:
            date_str = last_line.split(",")[0]
            last_date = datetime.strptime(date_str, "%m/%d/%Y")
            print(f"  Last date in CSV: {date_str}")
        except (ValueError, IndexError) as e:
            print(f"  ERROR parsing last line '{last_line}': {e}")

    return last_date


def create_driver():
    """Create a Selenium WebDriver instance."""
    chrome_options = Options()
    # Run in visible mode so user can see the browser
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def fetch_lottery_results(driver, url: str, exclude_bonus: bool = False, evening_only: bool = False) -> list[dict]:
    """Fetch lottery results from the given URL using Selenium.

    Args:
        driver: Selenium WebDriver instance
        url: URL to fetch results from
        exclude_bonus: If True, only take first 5 numbers (excludes bonus number)
        evening_only: If True, only include evening draws (skip midday draws)
    """
    try:
        driver.get(url)
        # Wait for page to load - look for time elements
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "time"))
        )
        # Additional wait for dynamic content
        time.sleep(2)
    except Exception as e:
        print(f"  ERROR loading URL {url}: {e}")
        return []

    # Get page source and parse with BeautifulSoup
    soup = BeautifulSoup(driver.page_source, "html.parser")
    results = []

    # Find the main content area
    main_content = soup.find("main")
    if not main_content:
        print("  ERROR: Could not find main content area")
        return []

    # Find all time elements
    time_elements = main_content.find_all("time")

    for time_elem in time_elements:
        try:

            # Get the date from the time element
            date_str = time_elem.get("datetime") or time_elem.get_text(strip=True)

            # Try to parse various date formats
            draw_date = None
            for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%B %d, %Y", "%b %d, %Y"]:
                try:
                    draw_date = datetime.strptime(date_str.split("T")[0], fmt)
                    break
                except ValueError:
                    continue

            if not draw_date:
                # Try parsing text content
                text_date = time_elem.get_text(strip=True)
                for fmt in ["%B %d, %Y", "%b %d, %Y", "%m/%d/%Y"]:
                    try:
                        draw_date = datetime.strptime(text_date, fmt)
                        break
                    except ValueError:
                        continue

            if not draw_date:
                continue

            # Find the numbers - look for ul/li structure near this time element
            # Navigate up to find the parent container
            parent = time_elem.parent
            found_numbers = False
            first_valid_sets_count = None  # Track count at first level where we find sets

            for level in range(5):  # Go up several levels to find the result container
                if parent is None:
                    break

                # Look for ul with li elements containing numbers
                ul_elements = parent.find_all("ul")

                valid_number_sets = []
                for ul in ul_elements:
                    li_elements = ul.find_all("li")

                    # Extract all numbers from li elements
                    all_numbers = []
                    for li in li_elements:
                        num_text = li.get_text(strip=True)
                        num_text = "".join(c for c in num_text if c.isdigit())
                        if num_text:
                            all_numbers.append(int(num_text))

                    # Check for 10+ numbers (midday + evening in one ul)
                    if evening_only and len(all_numbers) >= 10:
                        # Take numbers 6-10 (evening, 0-indexed: [5:10])
                        valid_number_sets.append(all_numbers[5:10])
                    elif len(all_numbers) >= 5:
                        # Take first 5 numbers
                        valid_number_sets.append(all_numbers[:5])

                if valid_number_sets:
                    # Track count at first level where we find number sets
                    if first_valid_sets_count is None:
                        first_valid_sets_count = len(valid_number_sets)

                    if evening_only:
                        if len(valid_number_sets) >= 2:
                            numbers = valid_number_sets[1]  # Evening is second
                            if len(numbers) == 5:
                                results.append({"date": draw_date, "numbers": numbers})
                                found_numbers = True
                            break
                        elif first_valid_sets_count == 1 and level >= 2:
                            # Only found 1 set even after going up 2+ levels
                            # This means evening is not available yet - skip this date
                            break
                    else:
                        numbers = valid_number_sets[0]
                        if len(numbers) == 5:
                            results.append({"date": draw_date, "numbers": numbers})
                            found_numbers = True
                        break

                parent = parent.parent
                if len(results) > 0 and results[-1]["date"] == draw_date:
                    break

        except Exception as e:
            print(f"  Warning: Error parsing result entry: {e}")
            continue

    # Remove duplicates - keep first result for each date
    seen_dates = set()
    unique_results = []
    for r in results:
        date_key = r["date"].strftime("%m/%d/%Y")
        if date_key not in seen_dates:
            seen_dates.add(date_key)
            unique_results.append(r)

    # Sort by date ascending (oldest first)
    unique_results.sort(key=lambda x: x["date"])

    return unique_results


def append_results_to_csv(csv_path: str, results: list[dict]) -> int:
    """Append new results to the CSV file. Returns count of appended rows."""
    if not results:
        return 0

    # Read existing content and remove trailing empty lines/whitespace
    with open(csv_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Strip trailing whitespace and empty lines
    content = content.rstrip()

    # Build new content with results
    new_lines = []
    for result in results:
        date_str = result["date"].strftime("%m/%d/%Y")
        numbers_str = ",".join(str(n) for n in result["numbers"])
        new_lines.append(f"{date_str},{numbers_str}")

    # Write back the file with clean content
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        f.write(content)
        for line in new_lines:
            f.write(f"\n{line}")

    return len(results)


def process_lottery(driver, config: dict) -> bool:
    """Process a single lottery - fetch new results and update CSV."""
    print(f"\n{'='*60}")
    print(f"Processing {config['name']}")
    print(f"{'='*60}")
    print(f"  CSV: {config['csv_path']}")
    print(f"  URL: {config['url']}")

    # Get last date from CSV
    last_date = get_last_date_from_csv(config["csv_path"])
    if last_date is None:
        print("  ERROR: Could not determine last date from CSV")
        return False

    # Fetch results from web
    exclude_bonus = config.get("exclude_bonus", False)
    evening_only = config.get("evening_only", False)
    if exclude_bonus:
        print(f"  Fetching results from web (excluding bonus number)...")
    elif evening_only:
        print(f"  Fetching results from web (evening draws only)...")
    else:
        print(f"  Fetching results from web...")
    all_results = fetch_lottery_results(driver, config["url"], exclude_bonus, evening_only)

    if not all_results:
        print("  ERROR: Could not fetch any results from the web page")
        print("  Please ensure the page is accessible and contains lottery results")
        return False

    print(f"  Found {len(all_results)} total results on page")

    # Filter to only new results (after last_date)
    new_results = [r for r in all_results if r["date"] > last_date]

    if not new_results:
        print(f"  No new results found after {last_date.strftime('%m/%d/%Y')}")
        return True

    print(f"  Found {len(new_results)} new result(s) to add:")
    for r in new_results:
        print(f"    {r['date'].strftime('%m/%d/%Y')}: {r['numbers']}")

    # Append to CSV
    count = append_results_to_csv(config["csv_path"], new_results)
    print(f"  Successfully appended {count} new row(s) to CSV")

    return True


def main():
    """Main entry point."""
    print("Lottery Results Scraper")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Create the browser driver
    print("\nInitializing browser...")
    driver = None
    try:
        driver = create_driver()
        print("Browser initialized successfully")

        success_count = 0
        for config in LOTTERY_CONFIG:
            try:
                if process_lottery(driver, config):
                    success_count += 1
            except Exception as e:
                print(f"  ERROR processing {config['name']}: {e}")

        print(f"\n{'='*60}")
        print(f"Completed: {success_count}/{len(LOTTERY_CONFIG)} lotteries processed successfully")
        print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return 0 if success_count == len(LOTTERY_CONFIG) else 1

    except Exception as e:
        print(f"ERROR initializing browser: {e}")
        print("Please ensure Chrome and ChromeDriver are installed")
        return 1
    finally:
        if driver:
            driver.quit()
            print("\nBrowser closed")


if __name__ == "__main__":
    sys.exit(main())
