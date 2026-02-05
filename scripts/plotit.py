import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import os

for i in range(1, 4):
    os.system(f"du -sh ~/scratch/DATA/data/fastq{i}/E*.fastq.gz | sort -h | cut -f1 > size_{i}.txt")

def parse_size(size_str):
    """Convertit les tailles (ex: 110M, 1.3G) en float (GB)."""
    size_str = size_str.strip().upper()
    if not size_str: return None
    unit = size_str[-1]
    try:
        if unit == 'G':   return float(size_str[:-1])
        elif unit == 'M': return float(size_str[:-1]) / 1024
        elif unit == 'K': return float(size_str[:-1]) / (1024 ** 2)
        else:             return float(size_str) / (1024 ** 3)
    except ValueError: return None

all_data = []
for i in range(1, 4):  # Passe sur les 3 dossiers
    file_path = f"size_{i}.txt"
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            for line in f:
                val = parse_size(line)
                if val is not None: all_data.append({'Folder': f'fastq{i}', 'Size_GB': val})

df = pd.DataFrame(all_data)

sns.set_theme(style="whitegrid")
plt.figure(figsize=(12, 6))

sns.violinplot(
    data=df,
    x='Folder',
    y='Size_GB',
    hue='Folder',
    legend=False,
    palette="Blues",
    inner="quart",
    linewidth=1.5
)
sns.stripplot(
    data=df,
    x='Folder',
    y='Size_GB',
    color="black",
    size=2,
    alpha=0.3
)

plt.title('Comparaison de la distribution des tailles (fastq1, 2 et 3)', fontsize=14)
plt.ylabel('Taille (GB)', fontsize=12)
plt.xlabel('Répertoire', fontsize=12)
plt.grid(axis='y', linestyle='--', alpha=0.7)

plt.tight_layout()
plt.savefig('plots/size_distribution_comparison.png', dpi=300)

for i in range(1, 4):
    os.remove(f"size_{i}.txt")
