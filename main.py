import os
import re
import sys
import csv
import argparse

try:
    import tomllib  # Python 3.11+
except ImportError:
    import tomli as tomllib  # fallback for older Python

def main():
    parser = argparse.ArgumentParser(description="Generate a sample sheet from FASTQ files.")
    parser.add_argument("-d", "--directory", default=".", help="Root directory to search (default: current directory).")
    parser.add_argument("-e", "--extension", default="fastq.gz", help="File extension (default: fastq.gz).")
    parser.add_argument("-l", "--layout", default="rnaseq", help="Layout name in the TOML config (default: rnaseq).")
    parser.add_argument("-c", "--config", default="samplesheet_layouts.toml", help="Path to TOML layouts file.")
    parser.add_argument("-o", "--output", default="samplesheet.csv", help="Output CSV file (default: samplesheet.csv).")
    args = parser.parse_args()

    ext = args.extension if args.extension.startswith(".") else "." + args.extension

    try:
        with open(args.config, "rb") as cfg:
            layouts = tomllib.load(cfg)
    except Exception as e:
        print(f"Error: Failed to read TOML config file: {e}", file=sys.stderr)
        sys.exit(1)

    if args.layout not in layouts:
        print(f"Error: Layout '{args.layout}' not found. Available: {', '.join(layouts.keys())}", file=sys.stderr)
        sys.exit(1)

    layout_conf = layouts[args.layout]
    columns = layout_conf.get("columns")
    defaults = layout_conf.get("defaults", {})

    if not columns or not isinstance(columns, list):
        print(f"Error: Layout '{args.layout}' must define a 'columns' list.", file=sys.stderr)
        sys.exit(1)

    fastq_files = []
    for dirpath, _, filenames in os.walk(args.directory):
        for fname in filenames:
            if fname.endswith(ext):
                fastq_files.append(os.path.join(dirpath, fname))
    fastq_files.sort()

    name_to_path = {os.path.basename(p): p for p in fastq_files}

    rows = []
    used_files = set()

    pattern_R1 = re.compile(r'_R1(_\d+)?' + re.escape(ext) + r'$', re.IGNORECASE)
    pattern_R2 = re.compile(r'_R2(_\d+)?' + re.escape(ext) + r'$', re.IGNORECASE)
    pattern__1 = re.compile(r'_1(_\d+)?'  + re.escape(ext) + r'$', re.IGNORECASE)
    pattern__2 = re.compile(r'_2(_\d+)?'  + re.escape(ext) + r'$', re.IGNORECASE)

    for filepath in fastq_files:
        fname = os.path.basename(filepath)
        if fname in used_files:
            continue

        fastq1_path = filepath
        fastq2_path = ""

        if pattern_R1.search(fname):
            counterpart_name = pattern_R1.sub(r'_R2\1' + ext, fname)
            if counterpart_name in name_to_path:
                fastq2_path = name_to_path[counterpart_name]
                used_files.add(counterpart_name)
        elif pattern__1.search(fname):
            counterpart_name = pattern__1.sub(r'_2\1' + ext, fname)
            if counterpart_name in name_to_path:
                fastq2_path = name_to_path[counterpart_name]
                used_files.add(counterpart_name)
        elif pattern_R2.search(fname) or pattern__2.search(fname):
            used_files.add(fname)
            continue

        used_files.add(fname)

        base = fname[:-len(ext)]
        if re.search(r'(_R1(_\d+)?)$', base, flags=re.IGNORECASE):
            sample_name = re.sub(r'(_R1(_\d+)?)$', '', base, flags=re.IGNORECASE)
        elif re.search(r'(_R2(_\d+)?)$', base, flags=re.IGNORECASE):
            sample_name = re.sub(r'(_R2(_\d+)?)$', '', base, flags=re.IGNORECASE)
        elif re.search(r'(_1(_\d+)?)$', base, flags=re.IGNORECASE):
            sample_name = re.sub(r'(_1(_\d+)?)$', '', base, flags=re.IGNORECASE)
        elif re.search(r'(_2(_\d+)?)$', base, flags=re.IGNORECASE):
            sample_name = re.sub(r'(_2(_\d+)?)$', '', base, flags=re.IGNORECASE)
        else:
            sample_name = base
        sample_name = sample_name.rstrip("_")

        row_data = {}
        for col in columns:
            if col == "sample":
                row_data[col] = sample_name
            elif col == "fastq_1":
                row_data[col] = fastq1_path
            elif col == "fastq_2":
                row_data[col] = fastq2_path
            else:
                row_data[col] = defaults.get(col, "")
        rows.append(row_data)

    try:
        with open(args.output, "w", newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
    except Exception as e:
        print(f"Error: Could not write to output file '{args.output}': {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Sample sheet successfully generated: {args.output}")

if __name__ == "__main__":
    main()