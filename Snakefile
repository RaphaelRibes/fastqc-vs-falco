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


# Helpers
def get_samples(wildcards):
    checkpoint_output = checkpoints.generate_deciles.get(**wildcards).output[0]
    df = pd.read_csv(checkpoint_output, sep='\t')
    # Assumes file name is the sample name
    return [os.path.basename(f).replace(".fastq.gz","") for f in df['path']]

def get_data_folder(wildcards):
    return os.path.join(DATA_DIR, wildcards.folder)

def get_folder_diffs(wildcards):
    return expand(os.path.join(OUTPUT_DIR, "diffs", "diff_{folder}_{sample}.txt"),
        folder=wildcards.folder, sample=get_samples(wildcards))

def aggregate_qc(wildcards):
    samples = get_samples(wildcards)
    return expand([
        os.path.join(OUTPUT_DIR, "fastqc-falco", "fastqc_{f}_{s}"),
        os.path.join(OUTPUT_DIR, "fastqc-falco", "falco_{f}_{s}"),
        os.path.join(OUTPUT_DIR, "diffs", "diff_{f}_{s}.txt")
    ], f=wildcards.folder, s=samples)


rule all:
    input:
        expand(os.path.join(OUTPUT_DIR, "complete_for_{folder}.txt"), folder=FOLDERS),
        os.path.join(OUTPUT_DIR,"summary_of_differences.txt"),

checkpoint generate_deciles:
    input:
        folder = get_data_folder
    output:
        deciles_file = os.path.join(OUTPUT_DIR, "deciles_files_{folder}.tsv")
    shell:
        "pixi run get_deciles {input.folder} {output.deciles_file}"

rule run_fastqc:
    output:
        directory(os.path.join(OUTPUT_DIR, "fastqc-falco", "fastqc_{folder}_{sample}"))
    wildcard_constraints:
        folder = "|".join(FOLDERS)
    shell:
        "pixi run run_fastqc {wildcards.folder} {wildcards.sample}"

rule run_falco:
    output:
        directory(os.path.join(OUTPUT_DIR, "fastqc-falco", "falco_{folder}_{sample}"))
    wildcard_constraints:
        folder = "|".join(FOLDERS)
    shell:
        "pixi run run_falco {wildcards.folder} {wildcards.sample}"

rule diff_fastqc_falco:
    input:
        fastqc_dir = os.path.join(OUTPUT_DIR, "fastqc-falco", "fastqc_{folder}_{sample}"),
        falco_dir = os.path.join(OUTPUT_DIR, "fastqc-falco", "falco_{folder}_{sample}")
    output:
        os.path.join(OUTPUT_DIR, "diffs", "diff_{folder}_{sample}.txt")
    shell:
        "python scripts/diff_fastqc.py "
        "-f {input.fastqc_dir}/{wildcards.sample}_fastqc/fastqc_data.txt "
        "-l {input.falco_dir}/fastqc_data.txt "
        "-o {output}"

rule summarize_folder_diffs:
    input:
        get_folder_diffs
    output:
        os.path.join(OUTPUT_DIR, "summary_diffs_{folder}.tsv")
    shell:
        """python scripts/summarize_diffs.py -o {output} -f {wildcards.folder} {input}"""

rule merge_summaries:
    input:
        expand(os.path.join(OUTPUT_DIR,"summary_diffs_{folder}.tsv"),folder=FOLDERS)
    output:
        os.path.join(OUTPUT_DIR,"summary_of_differences.tsv")
    run:
        dfs = [pd.read_csv(f,sep="\t") for f in input]
        pd.concat(dfs).to_csv(output[0],sep="\t",index=False)

rule everything_ran_nothing_stayed:
    input:
        aggregate_qc
    output:
        touch(os.path.join(OUTPUT_DIR, "complete_for_{folder}.txt"))
