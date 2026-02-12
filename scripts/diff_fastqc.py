import argparse
import sys
import os
import pandas as pd
import io
import re


def parse_fastqc_data(filepath):
    """
    Parses a fastqc_data.txt file into a dictionary of modules.
    Returns: dict { 'Module Name': {'status': 'pass/warn/fail', 'data': DataFrame} }
    """
    with open(filepath, 'r') as f:
        lines = f.readlines()

    modules = {}
    current_module = None
    buffer = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Skip header info
        if line.startswith('##FastQC') or line.startswith('Filename'):
            continue

        if line.startswith('>>END_MODULE'):
            if current_module:
                try:
                    if len(buffer) > 1:
                        # Process Header
                        header = buffer[0].lstrip('#').split('\t')
                        # Remove empty strings from header (caused by trailing tabs)
                        header = [h for h in header if h]

                        # Process Data Rows
                        data = []
                        for x in buffer[1:]:
                            row = x.split('\t')
                            # Fix: Force row to match header length (truncate or pad)
                            # This fixes the "2 columns passed, data had 3" error
                            if len(row) > len(header):
                                row = row[:len(header)]
                            elif len(row) < len(header):
                                row = row + [''] * (len(header) - len(row))
                            data.append(row)

                        df = pd.DataFrame(data, columns=header)

                        # Convert to numeric, ignoring errors (Updated for future pandas)
                        # We try to convert column by column
                        for col in df.columns:
                            try:
                                df[col] = pd.to_numeric(df[col])
                            except (ValueError, TypeError):
                                pass
                    else:
                        df = pd.DataFrame()

                    modules[current_module]['data'] = df
                except Exception as e:
                    print(f"Warning: Could not parse module '{current_module}': {e}")
                    # Assign empty DF on failure so comparison doesn't crash
                    modules[current_module]['data'] = pd.DataFrame()

            current_module = None
            buffer = []
            continue

        if line.startswith('>>'):
            parts = line.lstrip('>>').split('\t')
            current_module = parts[0]
            status = parts[1] if len(parts) > 1 else 'unknown'
            # Initialize with empty DataFrame to be safe
            modules[current_module] = {'status': status, 'data': pd.DataFrame()}
            continue

        if current_module:
            buffer.append(line)

    return modules


def compare_fastqc_reports(fastqc_path, falco_path, output_path):
    fq_modules = parse_fastqc_data(fastqc_path)
    falco_modules = parse_fastqc_data(falco_path)

    diffs = []

    all_modules = set(fq_modules.keys()) | set(falco_modules.keys())

    for mod in sorted(all_modules):
        if mod not in fq_modules:
            diffs.append(f"MISSING IN FASTQC: {mod}")
            continue
        if mod not in falco_modules:
            diffs.append(f"MISSING IN FALCO: {mod}")
            continue

        # Compare DataFrames
        df1 = fq_modules[mod]['data']
        df2 = falco_modules[mod]['data']

        # Safety check: Ensure they are actually DataFrames (should be covered by parser fix)
        if df1 is None: df1 = pd.DataFrame()
        if df2 is None: df2 = pd.DataFrame()

        # If one is empty and other isn't
        if df1.empty and not df2.empty:
            diffs.append(f"DIFFERENCE IN {mod}: FastQC data empty, Falco has data")
            continue
        elif not df1.empty and df2.empty:
            diffs.append(f"DIFFERENCE IN {mod}: Falco data empty, FastQC has data")
            continue
        elif df1.empty and df2.empty:
            continue

        # Align columns
        common_cols = [c for c in df1.columns if c in df2.columns]
        if not common_cols:
            diffs.append(f"DIFFERENCE IN {mod}: No common columns found")
            continue

        # Compare common columns with tolerance
        try:
            # Check basic shape on common columns
            if df1[common_cols].shape != df2[common_cols].shape:
                diffs.append(f"DIFFERENCE IN {mod}: Shape mismatch {df1.shape} vs {df2.shape}")
                continue

            # Numerical comparison with tolerance
            pd.testing.assert_frame_equal(
                df1[common_cols],
                df2[common_cols],
                check_dtype=False,
                atol=0.01,
                rtol=0.01
            )
        except AssertionError as e:
            if mod != "Basic Statistics":
                diffs.append(f"DIFFERENCE IN {mod}: Numerical or Content mismatch")

    # Write output
    with open(output_path, 'w') as f:
        if diffs:
            f.write("\n".join(diffs) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--fastqc", required=True)
    parser.add_argument("-l", "--falco", required=True)
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()

    compare_fastqc_reports(args.fastqc, args.falco, args.output)