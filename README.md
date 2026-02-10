# FastQC vs Falco - Benchmark Comparatif

[![Pixi Badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/prefix-dev/pixi/main/assets/badge/v0.json)](https://pixi.sh)
[![Snakemake](https://img.shields.io/badge/Workflow-Snakemake-blue)](https://snakemake.readthedocs.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Description

Pipeline de benchmarking comparant les performances et les résultats de deux outils de contrôle qualité pour séquences FASTQ :

- **[FastQC](https://www.bioinformatics.babraham.ac.uk/projects/fastqc/)** : L'outil standard de l'industrie, écrit en Java
- **[Falco](https://github.com/smithlabcode/falco)** : Une réimplémentation en C++ promettant des performances x3 plus rapides

### Objectifs

1. Mesurer la consommation **RAM** et **CPU** de chaque outil
2. Comparer les **temps d'exécution** (wall time / CPU time)
3. Vérifier l'**équivalence des résultats** entre les deux outils (diff module par module)
4. Analyser l'impact de la **taille des fichiers** sur les performances

## Architecture

```
fastqc_vs_falco/
├── .config/
│   ├── master-config.yaml      # Configuration principale
│   └── slurm_profile/          # Profil Snakemake pour SLURM
├── scripts/
│   ├── getdeciles.py             # Sélection de fichiers représentatifs par décile
│   ├── diff_fastqc.py            # Comparaison module par module FastQC vs Falco
│   ├── summarize_diffs.py        # Résumé des différences par population
│   ├── benchresults.py           # Analyse des performances et graphiques
│   ├── plotit.py                 # Visualisation des distributions de tailles
│   └── dispat.sh                 # Dispatch des jobs SLURM (mode manuel)
├── rapport/
│   ├── rapport_benchmark.typ     # Rapport de benchmark (Typst)
│   └── rapport_benchmark.pdf     # Rapport compilé
├── plots/                        # Graphiques générés
├── outputs/                      # Résultats QC, diffs et résumés
├── slurm_logs/                   # Logs des jobs SLURM
├── Snakefile                     # Pipeline principal Snakemake
├── pixi.toml                     # Configuration Pixi (dépendances & tasks)
└── run_workflow.sh               # Script de lancement SBATCH
```

## Installation

### Prérequis

- **[Pixi](https://pixi.sh)** : gestionnaire de packages et d'environnements

```bash
curl -fsSL https://pixi.sh/install.sh | sh
```

### Configuration

0. Cloner le dépôt :

```bash
git clone https://gitlab.etu.umontpellier.fr/rapha-l-ribes-m2-internship/fastqc-vs-falco.git
cd fastqc_vs_falco
```

1. Modifier `.config/master-config.yaml` selon vos données :

```yaml
data_dir:   "/scratch/projects/DATA/data"
output_dir: "outputs"
log_dir:    "slurm_logs"

folders:
  - "fastq1"
  - "fastq2"
  - "fastq3"
```

## Utilisation

### Lancement du pipeline (cluster SLURM)

```bash
# Soumettre via sbatch (par défaut)
pixi run start

# OU lancer directement en local
pixi run start bash
```

### Génération des graphiques

Une fois le pipeline terminé :
```bash
pixi run -e python bench
```

### Compilation du rapport (Typst)

```bash
pixi run -e rapport compile_rapport
```

### Commandes utiles

| Commande | Environnement | Description |
|----------|---------------|-------------|
| `pixi run start` | `default` | Lance le pipeline complet via SLURM |
| `pixi run  dryrun` | `pipeline` | Exécution à blanc du pipeline |
| `pixi run  unlock` | `pipeline` | Déverrouille le workflow si bloqué |
| `pixi run  bench` | `python` | Génère les graphiques de performance |
| `pixi run  plot_all` | `python` | Distribution des tailles de fichiers |
| `pixi run compile_rapport` | `rapport` | Compile le rapport Typst en PDF |
| `pixi run cleanup` | `default` | Nettoie les logs et `.snakemake/` |

## Pipeline Snakemake

```mermaid
graph TD
    A[generate_deciles] --> B[run_fastqc]
    A --> C[run_falco]
    B --> D[diff_fastqc_falco]
    C --> D
    D --> E[summarize_folder_diffs]
    E --> F[merge_summaries]
    B --> G[everything_ran_nothing_stayed]
    C --> G
    D --> G
```

| Règle | Description |
|-------|-------------|
| `generate_deciles` | Checkpoint — identifie les fichiers représentatifs par décile |
| `run_fastqc` | Exécute FastQC sur chaque échantillon sélectionné |
| `run_falco` | Exécute Falco sur chaque échantillon sélectionné |
| `diff_fastqc_falco` | Compare les sorties module par module (`diff_fastqc.py`) |
| `summarize_folder_diffs` | Résume les différences par population (`summarize_diffs.py`) |
| `merge_summaries` | Fusionne les résumés en un fichier `summary_of_differences.tsv` |
| `everything_ran_nothing_stayed` | Sentinel — marque la complétion d'un dossier |

## Méthodologie

### Échantillonnage par déciles

Pour assurer une représentativité statistique, le script `getdeciles.py` :

1. Calcule la taille de tous les fichiers FASTQ dans chaque dossier
2. Divise la distribution en **10 déciles** égaux
3. Sélectionne le fichier **médian de chaque décile**

$\Rightarrow$ **10 fichiers représentatifs** par population, couvrant toute la gamme de tailles.

### Comparaison des résultats

Le script `diff_fastqc.py` parse les fichiers `fastqc_data.txt` produits par les deux outils et compare chaque module (Per Base Quality, GC Content, etc.) avec une tolérance numérique (`atol=0.01`, `rtol=0.01`). Les différences sont ensuite résumées par population via `summarize_diffs.py`.

### Métriques de performance

Collectées via les rapports SLURM :

- **MaxRSS** — mémoire RAM maximale utilisée
- **TotalCPU** — temps CPU consommé
- **Elapsed** — temps d'exécution réel (wall time)

## Environnements Pixi

| Environnement | Contenu |
|---------------|---------|
| `default` | FastQC, Falco, OpenJDK 11 |
| `python` | Python, pandas, matplotlib, seaborn |
| `pipeline` | Snakemake, plugins SLURM & snkmt, + feature `python` |
| `rapport` | Typst |

## Résultats

### Graphiques générés

- `plots/resource_usage_pop_*.png` — comparaison des performances par population
- `plots/global_resource_usage.png` — vue d'ensemble consolidée
- `plots/size_distribution_*.png` — distribution des tailles de fichiers

### Sorties du pipeline

- `outputs/deciles_files_*.tsv` — fichiers sélectionnés par décile
- `outputs/fastqc-falco/` — résultats FastQC et Falco
- `outputs/diffs/` — diffs module par module pour chaque échantillon
- `outputs/summary_diffs_*.tsv` — résumé des différences par population
- `outputs/summary_of_differences.tsv` — résumé global

## Licence

Ce projet est distribué sous licence MIT.

## Auteur

[Raphaël Ribes](https://www.raphaelrib.es)
