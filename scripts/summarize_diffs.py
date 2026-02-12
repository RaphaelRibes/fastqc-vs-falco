import pandas as pd
import argparse
import os


def summarize_diffs(input_files, output_file, folder_name):
    rows = []

    # Define the prefix we expect to strip from filenames
    # Example: if folder is 'fastq1', we look for 'diff_fastq1_'
    prefix_to_strip = f"diff_{folder_name}_"

    for diff_file in input_files:
        # 1. Parse the diff file content
        try:
            with open(diff_file, 'r') as f:
                # Read non-empty lines
                lines = [l.strip() for l in f if l.strip()]
        except FileNotFoundError:
            print(f"Warning: File {diff_file} not found.")
            continue

        # 2. Count differences
        diff_count = len(lines)

        # 3. Extract module names
        # Lines look like: "DIFFERENCE IN Per Base Sequence Quality: ..."
        modules = []
        for l in lines:
            # Split by ':' to get the module name part, remove "DIFFERENCE IN "
            mod_name = l.split(":")[0].replace("DIFFERENCE IN ", "").strip()
            modules.append(mod_name)

        # 4. Extract sample name from filename
        # Example: outputs/diff_fastq1_E145.txt -> diff_fastq1_E145.txt
        basename = os.path.basename(diff_file)

        # Remove extension
        clean_name = basename.replace(".txt", "")

        # Remove the prefix (diff_fastq1_) to get just the sample name (E145)
        sample = clean_name.replace(prefix_to_strip, "")

        rows.append({
            "Folder": folder_name,
            "Sample": sample,
            "Diff_Count": diff_count,
            "Failed_Modules": ", ".join(modules) if modules else "None"
        })

    # 5. Write to TSV
    if rows:
        pd.DataFrame(rows).to_csv(output_file, sep="\t", index=False)
    else:
        # Create empty file with headers if no rows
        pd.DataFrame(columns=["Folder", "Sample", "Diff_Count", "Failed_Modules"]).to_csv(output_file, sep="\t",
                                                                                          index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-o", "--output", required=True, help="Output summary TSV file")
    parser.add_argument("-f", "--folder", required=True, help="Name of the folder (e.g., fastq1)")
    parser.add_argument("inputs", nargs="+", help="List of diff files to summarize")

    args = parser.parse_args()

    summarize_diffs(args.inputs, args.output, args.folder)