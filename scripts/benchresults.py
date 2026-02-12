import os
import glob
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
LOG_DIR = os.path.join(BASE_DIR, 'slurm_logs')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs')
PLOTS_DIR = os.path.join(BASE_DIR, 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)


def load_efficiency_report(base_dir):
    """
    Cherche et charge le rapport d'efficacité Slurm (CSV) généré par Snakemake.
    Renvoie un DataFrame indexé par 'MainJobID' pour une recherche rapide.
    """
    report_files = glob.glob(os.path.join(base_dir, 'efficiency_report_*.csv'))

    if not report_files:
        print("ERREUR: Aucun fichier 'efficiency_report_*.csv' trouvé à la racine.")
        return None

    if len(report_files) > 1:
        print("AVERTISSEMENT: Plusieurs fichiers 'efficiency_report_*.csv' trouvés. Le premier sera utilisé :")
        for f in report_files:
            print(f" - {f}")

    report_file = report_files[0]
    print(f"Chargement du rapport Slurm : {report_file}")

    df = pd.read_csv(report_file)

    if 'MainJobID' in df.columns: df['Lookup_ID'] = df['MainJobID'].astype(str)
    else:                         df['Lookup_ID'] = df['JobID'].astype(str).apply(lambda x: x.split('.')[0])

    return df.set_index('Lookup_ID')


def load_file_sizes():
    """Charge les tailles des fichiers depuis les TSV deciles."""
    sizes = {}
    tsv_files = glob.glob(os.path.join(OUTPUT_DIR, 'deciles_files_*.tsv'))

    for tsv_file in tsv_files:
        basename = os.path.basename(tsv_file)
        folder_name = basename.replace('deciles_files_', '').replace('.tsv', '')

        try:
            df = pd.read_csv(tsv_file, sep='\t')
            for _, row in df.iterrows():
                filename = os.path.basename(row['path'])
                sample_name = filename.replace('.fastq.gz', '')
                sizes[(folder_name, sample_name)] = row['size']
        except Exception as e:
            print(f"Attention: Impossible de lire {tsv_file} ({e})")

    return sizes


def main():
    file_sizes = load_file_sizes()
    slurm_data = load_efficiency_report(BASE_DIR)
    if slurm_data is None: return

    log_files = glob.glob(os.path.join(LOG_DIR, 'rule_run_*', '*', '*.log'))
    data_records = []
    processed_jobs = set()
    csv_path = os.path.join(OUTPUT_DIR, 'resources_usage.csv')

    print(f"Analyse de {len(log_files)} fichiers de log pour le mapping...")
    for log_file in log_files:
        parts = log_file.split(os.sep)
        rule_dir = parts[-3]
        sample_pop_dir = parts[-2]
        job_id = parts[-1].replace('.log', '')

        if job_id in processed_jobs: continue
        processed_jobs.add(job_id)

        tool_name = "Falco" if "falco" in rule_dir else "FastQC"
        found_pop = None
        found_sample = None

        for (pop_key, sample_key) in file_sizes.keys():
            if sample_pop_dir == f"{pop_key}_{sample_key}":
                found_pop = pop_key
                found_sample = sample_key
                break

        if not found_pop:
            if "_" in sample_pop_dir:
                found_pop = sample_pop_dir.split('_')[0]
                found_sample = sample_pop_dir[len(found_pop) + 1:]
            else:
                continue

        file_size = file_sizes.get((found_pop, found_sample), 0)

        if job_id in slurm_data.index:
            job_row = slurm_data.loc[job_id]
            if isinstance(job_row, pd.DataFrame): job_row = job_row.iloc[0]
            ram_gb = job_row.get('MaxRSS_MB', 0) / 1024.0
            cpu_eff = job_row.get('CPU Efficiency (%)', 0)
            wall_s = job_row.get('Elapsed_sec', 0)

            data_records.append({
                'Population': found_pop,
                'Tool': tool_name,
                'Sample': found_sample,
                'Job_ID': job_id,
                'File_Size_GB': file_size / (1024 ** 3),  # Octets -> Go
                'RAM_Used_GB': ram_gb,
                'CPU_Efficiency_Percent': cpu_eff,
                'Wall_Time_s': wall_s
            })

    if not data_records:
        print("Aucune donnée correspondante trouvée entre les logs et le rapport Slurm.")
        return

    df = pd.DataFrame(data_records)
    df.to_csv(csv_path, index=False)
    print(f"Données consolidées sauvegardées : {csv_path}")

    sns.set_theme(style="whitegrid")
    tool_palette = {"FastQC": "tab:blue", "Falco": "tab:orange"}
    metrics = [('RAM_Used_GB', 'RAM (Go)'), ('CPU_Efficiency_Percent', 'CPU Efficiency (%)'), ('Wall_Time_s', 'Temps Réel (s)')]
    unique_pops = df['Population'].unique()
    print(f"Génération des graphiques par population pour : {', '.join(unique_pops)}")

    # 1. Generate individual plots per population
    for pop in unique_pops:
        pop_df = df[df['Population'] == pop]
        if pop_df.empty: continue

        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        fig.suptitle(f'Ressources - {pop}', fontsize=16)

        handles, labels = None, None
        for i, (col, ylabel) in enumerate(metrics):
            ax = axes[i]
            sns.scatterplot(data=pop_df, x='File_Size_GB', y=col, hue='Tool', style='Tool',
                            s=100, palette=tool_palette, ax=ax)

            if len(pop_df) > 1 and pop_df[col].nunique() > 1:
                try:
                    sns.regplot(data=pop_df, x='File_Size_GB', y=col, scatter=False,
                                ax=ax, color='gray', ci=None, line_kws={'alpha': 0.5})
                except Exception: pass

            ax.set_xlabel('Taille Fichier (Go)')
            ax.set_ylabel(ylabel)

            if i == 0: handles, labels = ax.get_legend_handles_labels()
            if ax.get_legend(): ax.get_legend().remove()

        if handles and labels:
            fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(0.5, 0.02),
                       ncol=2, frameon=True, fontsize='large', title="Outil")

        plt.tight_layout(rect=[0, 0.15, 1, 1])
        plot_path = os.path.join(PLOTS_DIR, f'resource_usage_pop_{pop}.png')
        plt.savefig(plot_path)
        print(f"Graphique population généré : {plot_path}")
        plt.close()

    print("Génération du graphique global de comparaison...")

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    fig.suptitle('Benchmark Comparison: FastQC vs Falco (All Populations)', fontsize=16, fontweight='bold')

    # Plot 1: RAM Usage vs File Size
    sns.scatterplot(
        data=df, x='File_Size_GB', y='RAM_Used_GB',
        hue='Tool', style='Population', s=80, ax=axes[0]
    )
    axes[0].set_title('RAM Usage vs File Size')
    axes[0].set_ylabel('RAM Used (GB)')
    axes[0].set_xlabel('Input File Size (GB)')

    # Plot 2: CPU Efficiency vs File Size
    sns.scatterplot(
        data=df, x='File_Size_GB', y='CPU_Efficiency_Percent',
        hue='Tool', style='Population', s=80, ax=axes[1]
    )
    axes[1].set_title('CPU Efficiency vs File Size')
    axes[1].set_ylabel('CPU Efficiency (%)')
    axes[1].set_xlabel('Input File Size (GB)')

    # Plot 3: Wall Time vs File Size
    sns.scatterplot(
        data=df, x='File_Size_GB', y='Wall_Time_s',
        hue='Tool', style='Population', s=80, ax=axes[2]
    )
    axes[2].set_title('Wall Time vs File Size')
    axes[2].set_ylabel('Wall Time (s)')
    axes[2].set_xlabel('Input File Size (GB)')

    plt.tight_layout()
    global_plot_path = os.path.join(PLOTS_DIR, 'global_resource_usage.png')
    plt.savefig(global_plot_path)
    print(f"Graphique global généré : {global_plot_path}")
    plt.close()

    # Calculate and Print Efficiency Stats
    summary = df.groupby('Tool')[['RAM_Used_GB', 'CPU_Efficiency_Percent', 'Wall_Time_s']].mean().reset_index()
    print("\n--- Average Performance Metrics by Tool ---")
    print(summary.to_string(index=False))

    df['Sec_per_GB'] = df['Wall_Time_s'] / df['File_Size_GB']
    efficiency = df.groupby('Tool')['Sec_per_GB'].mean().reset_index()
    print("\n--- Processing Speed (Seconds per 1 GB Input) ---")
    print(efficiency.to_string(index=False))

    df.to_csv(os.path.join(OUTPUT_DIR, 'detailed_resource_usage.csv'), index=False)
    print(f"Données détaillées sauvegardées : {os.path.join(OUTPUT_DIR, 'detailed_resource_usage.csv')}")


if __name__ == "__main__":
    main()