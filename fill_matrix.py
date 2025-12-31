"""
Fill Matrix Script
Reads raw TXT files (source of truth) and generates matrix CSV files with P_1..P_39 binary columns.
"""

import pandas as pd

DATA_DIR = r'C:\Users\Minis\CascadeProjects\c5_scrapper\data\raw'

# Mapping of state prefixes: raw TXT input -> matrix CSV output
STATES = ['CA5', 'NY5', 'OH5', 'MD5', 'MI5', 'MO5']

location_cols = ['L_1', 'L_2', 'L_3', 'L_4', 'L_5']
part_cols = [f'P_{i}' for i in range(1, 40)]
all_cols = ['date'] + location_cols + part_cols


def process_state(state_prefix):
    """Process a single state: read raw TXT, generate matrix CSV."""
    raw_file = f'{DATA_DIR}\\{state_prefix}_raw_data.txt'
    matrix_file = f'{DATA_DIR}\\{state_prefix}_matrix.csv'

    print(f"\nProcessing: {state_prefix}")
    print(f"  Input:  {state_prefix}_raw_data.txt")
    print(f"  Output: {state_prefix}_matrix.csv")

    # Read raw TXT file (source of truth)
    df = pd.read_csv(raw_file)

    # Initialize all P columns to 0
    for p_col in part_cols:
        df[p_col] = 0

    # Ensure correct column order
    df = df[all_cols]

    # For each row, set P columns based on L values
    for idx, row in df.iterrows():
        # Set P columns to 1 based on L values
        for l_col in location_cols:
            part_num = row[l_col]
            if pd.notna(part_num):
                part_num = int(part_num)
                if 1 <= part_num <= 39:
                    df.at[idx, f'P_{part_num}'] = 1

    # Convert P columns to integers
    for p_col in part_cols:
        df[p_col] = df[p_col].astype(int)

    # Save the matrix CSV
    df.to_csv(matrix_file, index=False)

    print(f"  Processed {len(df)} rows")
    return len(df)


def main():
    print("=" * 60)
    print("Fill Matrix - Generate P_* columns from raw data")
    print("=" * 60)

    total_rows = 0
    for state in STATES:
        try:
            rows = process_state(state)
            total_rows += rows
        except FileNotFoundError as e:
            print(f"  ERROR: {e}")
        except Exception as e:
            print(f"  ERROR processing {state}: {e}")

    print("\n" + "=" * 60)
    print(f"All files completed! Total rows processed: {total_rows}")
    print("=" * 60)


if __name__ == "__main__":
    main()
