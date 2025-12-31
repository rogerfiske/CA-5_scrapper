# CA5_aggregated_matrix.csv — Technical Specification

**Version:** 1.0.0
**Last Updated:** 2025-12-31
**Author:** Priya (Research Product Owner)
**File Location:** `data/raw/CA5_aggregated_matrix.csv`

---

## 1. Overview

`CA5_aggregated_matrix.csv` is a **multi-state consensus signal file** that aggregates daily parts demand data from 6 U.S. states into a single matrix. The file preserves California's location assignments while summing part occurrences across all contributing states.

**Key Question This File Answers:** "How many states required part P_n on a given day?"

---

## 2. File Statistics

| Metric | Value |
|--------|-------|
| Total Rows | 6,318 |
| Total Columns | 45 |
| Date Range | 2008-09-08 to 2025-12-25 |
| Date Format | `M/D/YYYY` (Windows locale) |
| Encoding | UTF-8 |
| File Size | ~1.8 MB |

---

## 3. Column Schema

### 3.1 Temporal Column

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `date` | String (Date) | Daily timestamp in M/D/YYYY format | `9/8/2008` |

### 3.2 Location Columns (California Only)

| Column | Type | Range | Description |
|--------|------|-------|-------------|
| `L_1` | Integer | 1-39 | Part ID at California Location 1 |
| `L_2` | Integer | 1-39 | Part ID at California Location 2 |
| `L_3` | Integer | 1-39 | Part ID at California Location 3 |
| `L_4` | Integer | 1-39 | Part ID at California Location 4 |
| `L_5` | Integer | 1-39 | Part ID at California Location 5 |

**Invariant:** `L_1 < L_2 < L_3 < L_4 < L_5` (strictly ascending order)

### 3.3 Part Aggregation Columns

| Columns | Type | Range | Description |
|---------|------|-------|-------------|
| `P_1` to `P_39` | Integer | 0-6 | **Count** of states requiring that part on the given day |

---

## 4. Data Sources

### 4.1 Contributing State Matrix Files

The aggregated matrix is constructed from 6 state-level matrix files:

| File | State | Role | Rows |
|------|-------|------|------|
| `CA5_matrix.csv` | California | **Base/Master** (target state) | 6,318 |
| `NY5_matrix.csv` | New York | Supporting signal | 6,316 |
| `OH5_matrix.csv` | Ohio | Supporting signal | 6,318 |
| `MD5_matrix.csv` | Maryland | Supporting signal | 6,317 |
| `MI5_matrix.csv` | Michigan | Supporting signal | 6,313 |
| `MO5_matrix.csv` | Missouri | Supporting signal | 6,318 |

### 4.2 Excluded State

| File | State | Reason for Exclusion |
|------|-------|---------------------|
| `ME5_matrix.csv` | Maine | Shorter history (starts 2013-05-15, only 2,542 rows) |

---

## 5. Aggregation Logic

### 5.1 Source Matrix Format

Each state matrix file contains **binary indicators** for part presence:

```
date,L_1,L_2,L_3,L_4,L_5,P_1,P_2,...,P_39
9/8/2008,13,20,23,29,30,0,0,0,0,0,0,0,...,0
```

- `P_n = 1` if part `n` was required in that state on that day
- `P_n = 0` otherwise
- Each row sums to exactly 5 (5 parts per day per state)

### 5.2 Aggregation Algorithm

The aggregation script (`aggregate_matrix.py`) performs:

```
1. Initialize with CA5_matrix.csv as master
2. For each date in master:
   a. Preserve L_1 through L_5 from California
   b. Initialize P_1..P_39 counters from CA binary values
3. For each supporting state file:
   a. For matching dates only:
      - Add each P_n value (0 or 1) to running count
4. Output: P_n now contains COUNT of states requiring part n
```

### 5.3 Concrete Example

For date `9/8/2008`:

| State | P_3 | P_6 | P_13 |
|-------|-----|-----|------|
| CA | 0 | 0 | 1 |
| NY | 0 | 1 | 0 |
| OH | 0 | 1 | 0 |
| MD | 1 | 0 | 0 |
| MI | 0 | 0 | 0 |
| MO | 0 | 0 | 1 |
| **Aggregated** | **1** | **2** | **2** |

**Interpretation:** On 9/8/2008, 2 states required part P_6 and 2 states required part P_13.

---

## 6. Value Ranges and Invariants

### 6.1 P_n Value Interpretation

| Value | Meaning | Frequency |
|-------|---------|-----------|
| 0 | No state required this part | Most common |
| 1 | 1 state required this part | Common |
| 2 | 2 states required this part | Moderate |
| 3 | 3 states required this part | Less common |
| 4 | 4 states required this part | Rare |
| 5 | 5 states required this part | Very rare |
| 6 | All 6 states required this part | Extremely rare |

### 6.2 Row Sum Invariants

Expected: `sum(P_1..P_39) = 30` (6 states x 5 parts/state)

| Actual Sum | Cause | Occurrence |
|------------|-------|------------|
| 30 | Normal day (all 6 states reporting) | Most common |
| 25 | 1 state holiday gap | Occasional |
| 20 | 2 state holiday gaps | Rare |
| 35 | Duplicate date in source data | Very rare |

**Note:** California operates 365 days/year with no holiday gaps.

---

## 7. Data Provenance Chain

```
┌─────────────────────────────────────────────────────────────┐
│ Original Source: State lottery/parts databases (external)  │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Raw Data Files: *_raw_data.txt                              │
│ - Format: date, L_1, L_2, L_3, L_4, L_5                    │
│ - CA5_raw_data.txt goes back to 1992 (11,658 rows)         │
│ - No P_* columns (must be computed)                         │
└──────────────────────────┬──────────────────────────────────┘
                           │ Transformation: fill_matrix.py
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ State Matrix Files: *5_matrix.csv                           │
│ - Format: date, L_1..L_5, P_1..P_39                        │
│ - P_* columns are BINARY (0 or 1)                          │
│ - Canonical start: 2008-09-08                               │
│ - L_* values sorted ascending                               │
└──────────────────────────┬──────────────────────────────────┘
                           │ Transformation: aggregate_matrix.py
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Aggregated Matrix: CA5_aggregated_matrix.csv               │
│ - L_* columns: California only (preserved from master)     │
│ - P_* columns: COUNT across 6 states (0-6)                 │
│ - Date range: 2008-09-08 to present                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 8. Usage Notes

### 8.1 When to Use This File

- **Multi-state consensus signals:** Identify parts with cross-state demand patterns
- **Regime detection:** High P_n values indicate broad demand; low values indicate localized demand
- **Feature engineering:** P_n counts as features for California prediction models

### 8.2 When NOT to Use This File

- **California-specific predictions:** Use `CA5_matrix.csv` for pure CA signal
- **Other state predictions:** Use respective state matrix files
- **Historical analysis pre-2008:** Use raw data files

### 8.3 Known Limitations

1. **L_* columns are California-only** — Other states' location assignments are discarded
2. **Date alignment by inner join** — Only dates present in CA are included
3. **No row-level traceability** — Cannot determine which specific states contributed to a P_n count

---

## 9. Data Quality Fixes Applied

| Date | Fix | Affected Rows |
|------|-----|---------------|
| 2025-12-29 | Fixed 2 ascending violations in L_* columns | Rows 1021, 1974 |

These rows were inherited from `CA5_matrix.csv` and corrected in both files simultaneously.

---

## 10. Related Documentation

| Document | Description |
|----------|-------------|
| `aggregate_matrix.py` | Source code for aggregation logic |
| `fill_matrix.py` | Script that creates binary P_* columns from raw data |
| `scraper.py` | Web scraper for lottery results |

---

## 11. Validation Queries

### Verify Row Counts
```python
import pandas as pd
df = pd.read_csv('data/raw/CA5_aggregated_matrix.csv')
assert len(df) == 6318, f"Expected 6318 rows, got {len(df)}"
```

### Verify P_* Range
```python
p_cols = [f'P_{i}' for i in range(1, 40)]
assert df[p_cols].max().max() <= 6, "P values exceed 6 states"
assert df[p_cols].min().min() >= 0, "Negative P values found"
```

### Verify Row Sums
```python
row_sums = df[p_cols].sum(axis=1)
valid_sums = {20, 25, 30, 35}
invalid = row_sums[~row_sums.isin(valid_sums)]
assert len(invalid) == 0, f"Invalid row sums: {invalid.unique()}"
```

### Verify L_* Ascending Order
```python
l_cols = ['L_1', 'L_2', 'L_3', 'L_4', 'L_5']
for i in range(len(l_cols) - 1):
    violations = df[df[l_cols[i]] >= df[l_cols[i+1]]]
    assert len(violations) == 0, f"Ascending violation: {l_cols[i]} >= {l_cols[i+1]}"
```

---

**Document generated for C5 Scrapper Project**
