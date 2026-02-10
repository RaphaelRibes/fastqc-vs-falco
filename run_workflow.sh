#!/bin/bash
#SBATCH --job-name=fastqc_vs_falco
#SBATCH --output=slurm_logs/fastqc_vs_falco_%j.out
#SBATCH --error=slurm_logs/fastqc_vs_falco_%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=48:00:00
#SBATCH --partition=cpu-dedicated
#SBATCH --account=dedicated-cpu@cirad-normal

pixi run -e pipeline snakemake --profile .config/slurm_profile --printshellcmds --logger snkmt --use-singularity --apptainer-prefix img