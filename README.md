# FastQC vs Falco - Benchmark Comparatif

[![Pixi Badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/prefix-dev/pixi/main/assets/badge/v0.json)](https://pixi.sh)
[![Snakemake](https://img.shields.io/badge/Workflow-Snakemake-blue)](https://snakemake.readthedocs.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Description

Ce projet implémente un pipeline de benchmarking comparant les performances de deux outils de contrôle qualité pour séquences FASTQ :

- **[FastQC](https://www.bioinformatics.babraham.ac.uk/projects/fastqc/)** : L'outil standard de l'industrie, écrit en Java
- **[Falco](https://github.com/smithlabcode/falco)** : Une réimplémentation en C++ promettant des performances x3 plus rapides

### Objectifs

1. Mesurer la consommation **RAM** et **CPU** de chaque outil
2. Comparer les **temps d'exécution** (wall time / CPU time)
3. [TODO] Vérifier l'**équivalence des résultats** entre les deux outils
4. Analyser l'impact de la **taille des fichiers** sur les performances

## Architecture

```
fastqc_vs_falco/
├── .config/
│   ├── master-config.yaml      # Configuration principale
│   └── slurm_profile/          # Profil Snakemake pour SLURM
├── scripts/
│   ├── getdeciles.py           # Sélection de fichiers représentatifs par décile
│   ├── dispat.sh               # Dispatch des jobs SLURM (mode manuel)
│   ├── benchresults.py         # Analyse des performances et génération des graphiques
│   └── plotit.py               # Visualisation des distributions de tailles
├── plots/                      # Graphiques générés
├── outputs/                    # Résultats des analyses QC
├── slurm_logs/                 # Logs des jobs SLURM
├── Snakefile                   # Pipeline principal Snakemake
├── pixi.toml                   # Configuration Pixi (dépendances et tasks)
└── run_workflow.sh             # Script de lancement SBATCH
```

## Installation

### Prérequis

- **Pixi** : Gestionnaire de packages et d'environnements

```bash
curl -fsSL https://pixi.sh/install.sh | sh
```

### Configuration

1. Cloner le dépôt :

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

### Lancement complet (cluster SLURM)

```bash
# Lancer le pipeline via SLURM (mode par défaut)
pixi run start

# OU lancer directement en local
pixi run start bash
```

### Génération des graphiques

Une fois le pipeline terminé :

```bash
pixi run bench
```

### Commandes utiles

| Commande | Description |
|----------|-------------|
| `pixi run start` | Lance le pipeline complet via SLURM |
| `pixi run bench` | Génère les graphiques de performance |
| `pixi run cleanup` | Nettoie les logs et fichiers temporaires |
| `pixi run dryrun` | Exécution à blanc du pipeline |
| `pixi run unlock` | Déverrouille le workflow si bloqué |

## Méthodologie

### Échantillonnage par déciles

Pour assurer une représentativité statistique, le script `getdeciles.py` :

1. Calcule la taille de tous les fichiers FASTQ dans chaque dossier
2. Divise la distribution en **10 déciles** égaux
3. Sélectionne le fichier **médian de chaque décile**

→ **10 fichiers représentatifs** par population, couvrant toute la gamme de tailles.

### Métriques collectées

Pour chaque exécution, via les rapports SLURM :

- **MaxRSS** : Mémoire RAM maximale utilisée
- **TotalCPU** : Temps CPU consommé
- **Elapsed** : Temps d'exécution réel (wall time)

### Environnements Pixi

| Environnement | Description |
|---------------|-------------|
| `default` | Outils FastQC et Falco |
| `python` | Scripts d'analyse et visualisation |
| `pipeline` | Snakemake avec plugin SLURM |

## Résultats

### Graphiques générés

- `plots/resource_usage_pop_*.png` : Comparaison par population
- `plots/global_resource_usage.png` : Vue d'ensemble consolidée
- `plots/size_distribution_*.png` : Distribution des tailles de fichiers

### Exemple de sortie

![Comparaison globale](plots/global_resource_usage.png)

## Dépendances

### Outils bioinformatiques

- `fastqc >= 0.12.1`
- `falco >= 1.2.5`
- `openjdk = 11.*` (requis par FastQC)

### Pipeline

- `snakemake >= 9.16.2`
- `snakemake-logger-plugin-snkmt >= 0.1.6`
- `snakemake-executor-plugin-slurm >= 2.2.0`

### Analyse

- `python`, `pandas`, `matplotlib`, `seaborn`

## Structure du Pipeline Snakemake

```mermaid
graph TD
    A[generate_deciles] --> B[run_fastqc]
    A --> C[run_falco]
    B --> D[all_qc_for_folder]
    C --> D
    D --> E[benchresults.py]
```

1. **generate_deciles** : Checkpoint pour identifier les fichiers représentatifs
2. **run_fastqc / run_falco** : Exécution parallèle sur chaque fichier
3. **all_qc_for_folder** : Agrégation des résultats par population
4. **benchresults.py** : Analyse post-traitement (hors pipeline)

## Licence

Ce projet est distribué sous licence MIT.

## Auteur

[Raphaël Ribes](https://www.raphaelrib.es)
