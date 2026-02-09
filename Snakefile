import os
# Étant donné que j'ai mis la feature `python` dans environment pipeline il a accès au lib de plotting, pandas, etc.
import pandas as pd


configfile: ".config/master-config.yaml"

DATA_DIR = config["data_dir"]
OUTPUT_DIR = config["output_dir"]
LOG_DIR = config["log_dir"]
PLOTS_DIR = os.path.join(os.path.dirname(OUTPUT_DIR), "plots")
FOLDERS = config["folders"] # ["fastq1", "fastq2", "fastq3"]

wildcard_constraints: folder = "|".join(FOLDERS)

rule all:
    input:
        expand(os.path.join(OUTPUT_DIR, "qc_complete_{folder}.txt"), folder=FOLDERS)

checkpoint generate_deciles:
    input:
        folder = lambda wildcards: os.path.join(DATA_DIR, wildcards.folder)
    output:
        deciles_file = os.path.join(OUTPUT_DIR, "deciles_files_{folder}.tsv")
    shell:
        "pixi run get_deciles {input.folder} {output.deciles_file}"

rule run_fastqc:
    output:
        directory(os.path.join(OUTPUT_DIR, "fastqc_{folder}_{sample}"))
    wildcard_constraints:
        folder = "|".join(FOLDERS)
    shell:
        "pixi run run_fastqc {wildcards.folder} {wildcards.sample}"

rule run_falco:
    output:
        directory(os.path.join(OUTPUT_DIR, "falco_{folder}_{sample}"))
    wildcard_constraints:
        folder = "|".join(FOLDERS)
    shell:
        "pixi run run_falco {wildcards.folder} {wildcards.sample}"


def aggregate_qc(wildcards):
    checkpoint_output = checkpoints.generate_deciles.get(**wildcards).output[0]
    df = pd.read_csv(checkpoint_output, sep='\t')
    samples = [os.path.basename(f).replace(".fastq.gz","") for f in df['path']]
    return expand([
        os.path.join(OUTPUT_DIR,"fastqc_{f}_{s}"),
        os.path.join(OUTPUT_DIR,"falco_{f}_{s}")
    ], f=wildcards.folder, s=samples)


rule all_qc_for_folder:
    input:
        aggregate_qc
    output:
        touch(os.path.join(OUTPUT_DIR, "qc_complete_{folder}.txt"))
