import os
import glob
import re
import subprocess
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
LOG_DIR = os.path.join(BASE_DIR, 'slurm_logs')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs')
PLOTS_DIR = os.path.join(BASE_DIR, 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)


# Hepers
def parse_time(time_str):
    """Convertit une durée SLURM (HH:MM:SS) en secondes."""
    if not time_str or 'of' in time_str: return 0
    parts = list(map(int, time_str.split(':')))
    seconds = 0
    if len(parts) == 3:   seconds = parts[0] * 3600 + parts[1] * 60 + parts[2]
    elif len(parts) == 2: seconds = parts[0] * 60 + parts[1]
    return seconds

def parse_memory(mem_str):
    """Convertit une string mémoire (ex: '1.50 GB') en Go (float)."""
    if not mem_str: return 0.0
    parts = mem_str.split()
    if len(parts) != 2: return 0.0
    value = float(parts[0])
    unit = parts[1]
    if unit == 'GB': return value
    elif unit == 'MB': return value / 1024
    elif unit == 'KB': return value / (1024 ** 2)
    return value

def get_seff_data(job_id):
    """Exécute seff et parse la sortie."""
    try:
        result = subprocess.run(['seff', str(job_id)], capture_output=True, text=True)
        output = result.stdout
    except FileNotFoundError:
        print(f"Erreur: job ID {job_id} n'existe pas.")
        return None

    data = {'cpu_time_sec': 0, 'wall_time_sec': 0, 'memory_gb': 0.0}
    for line in output.split('\n'):
        line = line.strip()
        if   line.startswith('CPU Utilized:'):        data['cpu_time_sec'] = parse_time(line.split(':', 1)[1].strip())
        elif line.startswith('Job Wall-clock time:'): data['wall_time_sec'] = parse_time(line.split(':', 1)[1].strip())
        elif line.startswith('Memory Utilized:'):     data['memory_gb'] = parse_memory(line.split(':', 1)[1].strip())
    return data

def load_file_sizes():
    sizes = {}
    for pop in [1, 2, 3]:
        tsv_file = os.path.join(OUTPUT_DIR, f'deciles_files_{pop}.tsv')
        if os.path.exists(tsv_file):
            df = pd.read_csv(tsv_file, sep='\t')
            for _, row in df.iterrows():
                filename = os.path.basename(row['path'])
                sample_name = filename.replace('.fastq.gz', '')
                sizes[(str(pop), sample_name)] = row['size']
    return sizes


def main():
    file_sizes = load_file_sizes()
    log_files = glob.glob(os.path.join(LOG_DIR, '*.out'))
    regex = re.compile(r"(?P<tool>qc|fc)_(?P<pop>\d+)_(?P<sample>.+)_(?P<jobid>\d+)\.out")

    data_records = []
    processed_jobs = set()
    csv_path = os.path.join(OUTPUT_DIR, 'resources_usage.csv')

    if not os.path.exists(csv_path):  # seff + regex c'est tarping lent j'ai pas envie le de relancer a chaque fois
        for log_file in log_files:
            filename = os.path.basename(log_file)
            match = regex.match(filename)
            if match:
                info = match.groupdict()
                job_id = info['jobid']
                if job_id in processed_jobs: continue
                processed_jobs.add(job_id)

                tool_name = "FastQC" if info['tool'] == 'qc' else "Falco"
                pop = info['pop']
                sample = info['sample']

                file_size = file_sizes.get((pop, sample))
                if file_size is None: continue

                usage = get_seff_data(job_id)
                if usage:
                    data_records.append({
                        'Population': pop,
                        'Tool': tool_name,
                        'Sample': sample,
                        'Job_ID': job_id,
                        'File_Size_GB': file_size / (1024 ** 3),
                        'RAM_Used_GB': usage['memory_gb'],
                        'CPU_Time_s': usage['cpu_time_sec'],
                        'Wall_Time_s': usage['wall_time_sec']
                    })
        df = pd.DataFrame(data_records)
        if df.empty:
            print("Aucune donnée.")
            return
        df.to_csv(csv_path, index=False)
        print(f"Données sauvegardées : {csv_path}")
    else:
        print(f"Le fichier {csv_path} existe déjà. Chargement des données depuis ce fichier.")
        df = pd.read_csv(csv_path)

    sns.set_theme(style="whitegrid")
    tool_palette = {"FastQC": "tab:blue", "Falco": "tab:orange"}
    tool_order = ["FastQC", "Falco"]
    metrics = [
        ('RAM_Used_GB', 'RAM (Go)'),
        ('CPU_Time_s', 'Temps CPU (s)'),
        ('Wall_Time_s', 'Temps Réel (s)')
    ]

    populations = df['Population'].unique()

    for pop in sorted(populations):
        pop_df = df[df['Population'] == pop]

        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        fig.suptitle(f'Ressources - Population {pop}', fontsize=16, y=0.98)

        handles, labels = None, None
        for i, (col, ylabel) in enumerate(metrics):
            # On active la légende=True temporairement pour récupérer les handles
            # mais on la désactive pour l'affichage final via le paramètre legend=False
            ax = axes[i]
            sns.scatterplot(
                data=pop_df,
                x='File_Size_GB',
                y=col,
                hue='Tool',
                style='Tool',
                s=100,
                hue_order=tool_order,
                style_order=tool_order,
                palette=tool_palette,
                ax=ax
            )

            # Merci gemini pour ça j'avais des graphs pas beau
            if len(pop_df) > 1:
                try:
                    sns.regplot(
                        data=pop_df, x='File_Size_GB', y=col, scatter=False,
                        ax=ax, color='gray', truncate=False, ci=None, line_kws={'alpha': 0.3}
                    )
                except:
                    pass

            ax.set_xlabel('Taille Fichier (Go)')
            ax.set_ylabel(ylabel)

            if i == 0: handles, labels = ax.get_legend_handles_labels()
            if ax.get_legend(): ax.get_legend().remove()

        # Ajouter une légende UNIQUE pour toute la figure
        if handles and labels:
            fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(0.5, 0.02),
                       ncol=2, frameon=True, fontsize='large', title="Outil")

        plt.tight_layout(rect=[0, 0.15, 1, 1])

        plot_path = os.path.join(PLOTS_DIR, f'resource_usage_pop_{pop}.png')
        plt.savefig(plot_path)
        print(f"Graphique généré : {plot_path}")
        plt.close()


if __name__ == "__main__":
    main()