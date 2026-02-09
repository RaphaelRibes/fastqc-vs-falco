import os
import glob
import pandas as pd
import argparse

args = argparse.ArgumentParser(description="Génère un fichier TSV avec les chemins et tailles des fichiers représentant les déciles de taille.")
args.add_argument("-f", "--folder", dest="folder")
args.add_argument("-o", "--output", dest="output")
args = args.parse_args()
FILE_PATTERN = f"{args.folder}/*.fastq.gz"
OUTPUT_FILE = f"{args.output}"


def generate_decile_medians(pattern, output_path):
    files = glob.glob(pattern)

    if not files:
        print(f"Aucun fichier trouvé pour le pattern : {pattern}")
        return

    data = []
    for filepath in files:
        try:
            size = os.path.getsize(filepath)
            data.append({'path': filepath, 'size': size})
        except OSError as e: print(f"Erreur de lecture sur {filepath}: {e}")

    df = pd.DataFrame(data)
    df = df.sort_values(by='size').reset_index(drop=True)

    # qcut pour diviser en 10 bins de taille égale
    df['decile_bin'] = pd.qcut(df.index, 10, labels=False) + 1

    result_rows = []

    for decile in range(1, 11):
        group = df[df['decile_bin'] == decile]

        if not group.empty:
            median_idx = len(group) // 2
            representative_file = group.iloc[median_idx]
            result_rows.append({
                'path': representative_file['path'],
                'size': representative_file['size']
            })

    result_df = pd.DataFrame(result_rows)
    result_df.to_csv(output_path, sep='\t', index=False)

if __name__ == "__main__":
    generate_decile_medians(FILE_PATTERN, OUTPUT_FILE)