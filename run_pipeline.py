"""
Pipeline Orchestration Script
Runs the complete data pipeline:
1. (Optional) Run scraper to fetch new lottery results
2. Sync new data from date CSVs to raw TXT files (source of truth)
3. Run fill_matrix to generate matrix CSVs from raw TXTs
4. Run aggregate_matrix to create the aggregated matrix

Usage:
    python run_pipeline.py           # Full pipeline with scraping
    python run_pipeline.py --no-scrape  # Skip scraping, just process existing data
"""

import os
import sys
import subprocess
from datetime import datetime

PROJECT_DIR = r'C:\Users\Minis\CascadeProjects\c5_scrapper'
DATA_DIR = os.path.join(PROJECT_DIR, 'data', 'raw')

# State configurations: (prefix, date_csv, raw_txt)
STATES = [
    ('CA5', 'CA5_date.csv', 'CA5_raw_data.txt'),
    ('NY5', 'NY5_date.csv', 'NY5_raw_data.txt'),
    ('OH5', 'OH5_date.csv', 'OH5_raw_data.txt'),
    ('MD5', 'MD5_date.csv', 'MD5_raw_data.txt'),
    ('MI5', 'MI5_date.csv', 'MI5_raw_data.txt'),
    ('MO5', 'MO5_date.csv', 'MO5_raw_data.txt'),
]


def parse_date(date_str):
    """Parse date string to datetime."""
    parts = date_str.strip().split('/')
    if len(parts) == 3:
        m, d, y = parts
        return datetime(int(y), int(m), int(d))
    raise ValueError(f"Cannot parse date: {date_str}")


def get_last_date_from_file(filepath):
    """Get the last date from a data file."""
    if not os.path.exists(filepath):
        return None

    last_date = None
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.lower().startswith('date'):
                try:
                    date_str = line.split(',')[0]
                    last_date = parse_date(date_str)
                except (ValueError, IndexError):
                    continue
    return last_date


def sync_date_csv_to_raw_txt(state_prefix, date_csv, raw_txt):
    """Sync new entries from date CSV to raw TXT file."""
    date_csv_path = os.path.join(DATA_DIR, date_csv)
    raw_txt_path = os.path.join(DATA_DIR, raw_txt)

    print(f"\n  Syncing {state_prefix}...")

    if not os.path.exists(date_csv_path):
        print(f"    WARNING: {date_csv} not found, skipping")
        return 0

    if not os.path.exists(raw_txt_path):
        print(f"    WARNING: {raw_txt} not found, skipping")
        return 0

    # Get last date in raw TXT
    last_raw_date = get_last_date_from_file(raw_txt_path)
    if last_raw_date is None:
        print(f"    WARNING: Could not determine last date in {raw_txt}")
        return 0

    print(f"    Last date in raw TXT: {last_raw_date.strftime('%m/%d/%Y')}")

    # Read new entries from date CSV
    new_entries = []
    with open(date_csv_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split(',')
            if len(parts) < 6:
                continue

            try:
                date_str = parts[0]
                entry_date = parse_date(date_str)

                if entry_date > last_raw_date:
                    # Get location values and sort them
                    locations = [int(x) for x in parts[1:6]]
                    locations.sort()

                    # Format date without leading zeros
                    formatted_date = f"{entry_date.month}/{entry_date.day}/{entry_date.year}"
                    new_entries.append({
                        'date': entry_date,
                        'date_str': formatted_date,
                        'locations': locations
                    })
            except (ValueError, IndexError):
                continue

    if not new_entries:
        print(f"    No new entries to sync")
        return 0

    # Sort new entries by date
    new_entries.sort(key=lambda x: x['date'])

    # Append to raw TXT
    with open(raw_txt_path, 'a', encoding='utf-8') as f:
        for entry in new_entries:
            loc_str = ','.join(str(x) for x in entry['locations'])
            f.write(f"{entry['date_str']},{loc_str}\n")

    print(f"    Synced {len(new_entries)} new entries")
    for entry in new_entries:
        print(f"      {entry['date_str']}: {entry['locations']}")

    return len(new_entries)


def run_script(script_name):
    """Run a Python script and return success status."""
    script_path = os.path.join(PROJECT_DIR, script_name)
    print(f"\n{'='*60}")
    print(f"Running: {script_name}")
    print('='*60)

    result = subprocess.run(
        [sys.executable, script_path],
        cwd=PROJECT_DIR,
        capture_output=False
    )

    return result.returncode == 0


def main():
    print("=" * 60)
    print("C5 Scrapper Pipeline")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    skip_scrape = '--no-scrape' in sys.argv

    # Step 1: Run scraper (optional)
    if not skip_scrape:
        print("\n" + "=" * 60)
        print("STEP 1: Running Scraper")
        print("=" * 60)
        if not run_script('scraper.py'):
            print("WARNING: Scraper had issues, continuing with pipeline...")
    else:
        print("\n" + "=" * 60)
        print("STEP 1: Skipping Scraper (--no-scrape flag)")
        print("=" * 60)

    # Step 2: Sync date CSVs to raw TXTs
    print("\n" + "=" * 60)
    print("STEP 2: Syncing Date CSVs to Raw TXT Files")
    print("=" * 60)

    total_synced = 0
    for prefix, date_csv, raw_txt in STATES:
        synced = sync_date_csv_to_raw_txt(prefix, date_csv, raw_txt)
        total_synced += synced

    print(f"\n  Total new entries synced: {total_synced}")

    # Step 3: Run fill_matrix
    print("\n" + "=" * 60)
    print("STEP 3: Running Fill Matrix")
    print("=" * 60)
    if not run_script('fill_matrix.py'):
        print("ERROR: fill_matrix.py failed")
        return 1

    # Step 4: Run aggregate_matrix
    print("\n" + "=" * 60)
    print("STEP 4: Running Aggregate Matrix")
    print("=" * 60)
    if not run_script('aggregate_matrix.py'):
        print("ERROR: aggregate_matrix.py failed")
        return 1

    print("\n" + "=" * 60)
    print("Pipeline Complete!")
    print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
