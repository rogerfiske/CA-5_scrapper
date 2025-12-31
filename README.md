# C5 Scrapper - Lottery Data Pipeline

A Python pipeline that scrapes lottery results from lotterypost.com, maintains historical data, generates binary matrix files, and aggregates multi-state consensus signals.

## Supported Lotteries (6 States)

| Lottery | State | Code | Source URL |
|---------|-------|------|------------|
| Fantasy 5 | California | CA5 | [lotterypost.com/results/ca/fantasy5/past](https://www.lotterypost.com/results/ca/fantasy5/past) |
| Fantasy 5 | Michigan | MI5 | [lotterypost.com/results/mi/fantasy5/past](https://www.lotterypost.com/results/mi/fantasy5/past) |
| Show Me Cash | Missouri | MO5 | [lotterypost.com/results/mo/showmecash/past](https://www.lotterypost.com/results/mo/showmecash/past) |
| Rolling Cash 5 | Ohio | OH5 | [lotterypost.com/results/oh/rollingcash5/past](https://www.lotterypost.com/results/oh/rollingcash5/past) |
| Bonus Match 5* | Maryland | MD5 | [lotterypost.com/results/md/bonusmatch5/past](https://www.lotterypost.com/results/md/bonusmatch5/past) |
| Take 5** | New York | NY5 | [lotterypost.com/results/ny/take5/past](https://www.lotterypost.com/results/ny/take5/past) |

\* Maryland Bonus Match 5 has a 6th bonus number which is excluded (only 5 main numbers stored).

\*\* New York Take 5 has midday and evening draws; only evening results are scraped.

## Data Flow

```
scraper.py ──────► *5_date.csv (scraped results)
                        │
                        ▼ (sync)
               *5_raw_data.txt (source of truth - historical data)
                        │
                        ▼ (fill_matrix.py)
               *5_matrix.csv (binary P_1..P_39 columns)
                        │
                        ▼ (aggregate_matrix.py)
               CA5_aggregated_matrix.csv (6-state consensus)
```

## File Types

### Date CSVs (`*5_date.csv`)
Scraped lottery results. Format: `MM/DD/YYYY,num1,num2,num3,num4,num5`

### Raw Data TXTs (`*5_raw_data.txt`)
**Source of truth** - Historical data going back to 1992 (CA) or state lottery start date.
Format: `date,L_1,L_2,L_3,L_4,L_5` with header row.

### Matrix CSVs (`*5_matrix.csv`)
Binary indicator matrix. Contains `date`, `L_1..L_5` location columns, and `P_1..P_39` binary columns where `P_n=1` if part `n` was drawn that day.

### Aggregated Matrix (`CA5_aggregated_matrix.csv`)
Multi-state consensus file. `P_n` values are counts (0-6) indicating how many states required part `n` on each day. Uses California as the base/master state.

## Requirements

- Python 3.10+
- Google Chrome browser
- ChromeDriver (automatically managed by Selenium)
- pandas

## Installation

```bash
pip install -r requirements.txt
```

Or install manually:

```bash
pip install beautifulsoup4 selenium pandas
```

## Usage

### Run Full Pipeline (Recommended)

```bash
python run_pipeline.py
```

This runs the complete workflow:
1. Scrapes new lottery results from web
2. Syncs new data to raw TXT files (source of truth)
3. Regenerates matrix CSVs from raw data
4. Creates aggregated multi-state matrix

### Run Pipeline Without Scraping

```bash
python run_pipeline.py --no-scrape
```

Processes existing data without fetching new results from web.

### Run Individual Scripts

```bash
# Scraper only (updates date CSVs)
python scraper.py

# Fill matrix only (raw TXTs → matrix CSVs)
python fill_matrix.py

# Aggregate only (matrix CSVs → aggregated matrix)
python aggregate_matrix.py
```

## Project Structure

```
c5_scrapper/
├── scraper.py              # Web scraper for lottery results
├── fill_matrix.py          # Generates P_* columns from raw data
├── aggregate_matrix.py     # Aggregates 6 state matrices
├── run_pipeline.py         # Pipeline orchestration script
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── docs/
│   └── CA5_aggregated_matrix_technical_spec.md
└── data/raw/
    ├── CA5_date.csv        # California scraped results
    ├── MI5_date.csv        # Michigan scraped results
    ├── MO5_date.csv        # Missouri scraped results
    ├── OH5_date.csv        # Ohio scraped results
    ├── MD5_date.csv        # Maryland scraped results
    ├── NY5_date.csv        # New York scraped results
    ├── CA5_raw_data.txt    # California historical (1992-present)
    ├── MI5_raw_data.txt    # Michigan historical
    ├── MO5_raw_data.txt    # Missouri historical
    ├── OH5_raw_data.txt    # Ohio historical
    ├── MD5_raw_data.txt    # Maryland historical
    ├── NY5_raw_data.txt    # New York historical (1992-present)
    ├── CA5_matrix.csv      # California binary matrix
    ├── MI5_matrix.csv      # Michigan binary matrix
    ├── MO5_matrix.csv      # Missouri binary matrix
    ├── OH5_matrix.csv      # Ohio binary matrix
    ├── MD5_matrix.csv      # Maryland binary matrix
    ├── NY5_matrix.csv      # New York binary matrix
    └── CA5_aggregated_matrix.csv  # 6-state aggregated matrix
```

## Data Statistics

| State | Raw Data Start | Matrix Rows |
|-------|---------------|-------------|
| CA5 | 2/4/1992 | 11,663+ |
| NY5 | 1/17/1992 | 10,497+ |
| MD5 | 2/4/2002 | 8,730+ |
| MI5 | 9/12/2004 | 7,771+ |
| OH5 | 10/4/2004 | 7,620+ |
| MO5 | 9/8/2008 | 6,323+ |

## Notes

- Raw TXT files are the source of truth for historical data
- The scraper uses Selenium with Chrome to bypass website restrictions
- Results are appended in chronological order (oldest to newest)
- Matrix files use California's date range as the canonical timeline
- Aggregated matrix P_* values range 0-6 (count of states requiring each part)
