#!/bin/bash

# Check if a folder argument is provided
if [ -z "$1" ]; then
    echo "Usage: $0 <folder_number>"
    exit 1
fi

FOLDER=$1
INPUT_FILE="outputs/deciles_files_${FOLDER}.tsv"
LOG_DIR="slurm_logs"
mkdir -p "$LOG_DIR"

# Check if input file exists
if [ ! -f "$INPUT_FILE" ]; then
    echo "Error: Input file $INPUT_FILE not found."
    echo "Please run 'pixi run get_deciles $FOLDER' first."
    exit 1
fi

# Read the TSV file, skipping the header (tail -n +2)
# IFS=$'\t' ensures we split by tab, allowing reading of path and size correctly
tail -n +2 "$INPUT_FILE" | while IFS=$'\t' read -r filepath size; do

    # Extract filename from the full path
    filename=$(basename "$filepath")

    # Remove the .fastq.gz extension to get the sample name
    sample="${filename%.fastq.gz}"

    # Submit the job to Slurm
    # We use a Here-Doc (<<EOT) to pass the script to sbatch
    sbatch <<EOT
#!/bin/bash
#SBATCH --job-name=qc_${sample}
#SBATCH --output=${LOG_DIR}/qc_${FOLDER}_${sample}_%j.out
#SBATCH --error=${LOG_DIR}/qc_${FOLDER}_${sample}_%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=10G
#SBATCH --time=01:00:00
#SBATCH --partition=cpu-dedicated
#SBATCH --account=dedicated-cpu@cirad

echo "Running FastQC on sample: $sample (Size: $size bytes)"
pixi run run_fastqc $FOLDER $sample

EOT

  sbatch <<EOT
#!/bin/bash
#SBATCH --job-name=fc_${sample}
#SBATCH --output=${LOG_DIR}/fc_${FOLDER}_${sample}_%j.out
#SBATCH --error=${LOG_DIR}/fc_${FOLDER}_${sample}_%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=10G
#SBATCH --time=01:00:00
#SBATCH --partition=cpu-dedicated
#SBATCH --account=dedicated-cpu@cirad

echo "Running FastQC on sample: $sample (Size: $size bytes)"
pixi run run_falco $FOLDER $sample

EOT

    echo "Submitted job for sample: $sample"

done