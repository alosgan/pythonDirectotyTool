# FASTQ Samplesheet Builder

This script scans a folder for FASTQ files and creates a CSV samplesheet.  
It supports layouts defined in a TOML file (e.g., nf-core/rnaseq).

## Requirements
- Python 3.11+ (or Python 3.8–3.10 with `tomli`)
- A TOML config file with at least one layout (e.g. `rnaseq`)

## Quick Start

```bash
python3 main.py \
  -d /path/to/data \
  -c samplesheet_layouts.toml \
  -l rnaseq \
  -o samplesheet.csv