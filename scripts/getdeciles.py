import os
import glob
import pandas as pd
import sys
import argparse

args = argparse.ArgumentParser(description="Génère un fichier TSV avec les chemins et tailles des fichiers représentant les déciles de taille.")
args.add_argument("-f", "--folder", dest="folder")
args = args.parse_args()
FILE_PATTERN = f"/scratch/projects/DATA/data/fastq{args.folder}/E*.gz"
OUTPUT_FILE = f"outputs/deciles_files_{args.folder}.tsv"


def generate_decile_medians(pattern, output_path):
    # 1. Récupération des fichiers et de leurs tailles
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

    # Création du DataFrame
    df = pd.DataFrame(data)

    # 2. Tri par taille
    df = df.sort_values(by='size').reset_index(drop=True)

    # 3. Calcul des déciles et extraction du fichier médian de chaque groupe
    # On utilise qcut pour diviser en 10 bins de taille égale
    df['decile_bin'] = pd.qcut(df.index, 10, labels=False) + 1

    result_rows = []

    # Pour chaque décile (1 à 10)
    for decile in range(1, 11):
        # On prend le sous-groupe correspondant à ce décile
        group = df[df['decile_bin'] == decile]

        if not group.empty:
            # On cherche l'index médian localement dans ce groupe
            median_idx = len(group) // 2

            # On récupère la ligne correspondante (iloc utilise la position absolue dans le groupe)
            representative_file = group.iloc[median_idx]

            result_rows.append({
                'path': representative_file['path'],
                'size': representative_file['size']
            })

    # 4. Création du DataFrame final et export
    result_df = pd.DataFrame(result_rows)

    # Export en TSV
    result_df.to_csv(output_path, sep='\t', index=False)

if __name__ == "__main__":
    generate_decile_medians(FILE_PATTERN, OUTPUT_FILE)