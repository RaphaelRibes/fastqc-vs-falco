import os

configfile: ".config/master-config.yaml"

DATA_DIR = config["data_dir"]
OUTPUT_DIR = config["output_dir"]
LOG_DIR = config["log_dir"]
FOLDERS = config["folders"] # ["fastq1", "fastq2", "fastq3"]

rule all:
    input:
        os.path.join(OUTPUT_DIR, 'resources_usage.csv'),
        expand(os.path.join(OUTPUT_DIR, 'resource_usage_{pop}.png'), pop=FOLDERS)

rule generate_deciles:
    input:
        folder = lambda wildcards: os.path.join(DATA_DIR, wildcards.folder)
    output:
        deciles_dir = directory(os.path.join(OUTPUT_DIR, "deciles/{folder}"))
    shell:
        """
        mkdir -p {output.deciles_dir}
        pixi run get_deciles {input.folder} --output {output.deciles_dir}
        """

rule simulate:
    input:
        # On attend que tous les dossiers de déciles soient créés
        all_deciles = expand(os.path.join(OUTPUT_DIR, "deciles/{folder}"), folder=FOLDERS)
    output:
        csv = os.path.join(OUTPUT_DIR, 'resources_usage.csv'),
        # On définit les PNGs dynamiquement selon les noms des dossiers
        pngs = expand(os.path.join(OUTPUT_DIR, 'resource_usage_{pop}.png'), pop=FOLDERS)
    shell:
        """
        echo "Header,CPU,MEM,TIME" > {output.csv}
        # Petite boucle pour créer les fichiers vides pour le test
        for f in {output.pngs}; do
            echo "Fake PNG data" > "$f"
        done
        """