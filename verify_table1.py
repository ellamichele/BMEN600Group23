"""Reconstruct the paper's Table 1 from GTEx V11 sample IDs and public metadata.

Uses Python's standard library. Reads expression-file headers only; no models are
fitted. Reported counts are comparison targets, never inputs to reconstruction.
"""

import argparse
import csv
import gzip
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ARCHIVE_URL = (
    "https://github.com/ellamichele/BMEN600Group23/releases/download/"
    "v1.0-data/gene_reads_GTEx.zip"
)
ARCHIVE_SHA256 = "b5e3418a3b880796845a6bd5f7fd01f4856dfc97655bfb4fea6502c8721533b4"
METADATA_BASE = "https://storage.googleapis.com/adult-gtex/annotations/v11/metadata-files/"
SUBJECT_FILE = "GTEx_Analysis_v11_Annotations_SubjectPhenotypesDS.txt"
SAMPLE_FILE = "GTEx_Analysis_v11_Annotations_SampleAttributesDS.txt"
SUBJECT_SHA256 = "2313caeaaf3718ac8aead8c6b9eab92b3f613509cfe1a6f7b6286310a7200e73"
SAMPLE_SHA256 = "98c246b3855edf62cb050982a7ca50f3069d010624baea47ef84a9465900ca4b"
DICTIONARY_URL = METADATA_BASE + "GTEx_Analysis_v11_Annotations_SubjectPhenotypesDD.xlsx"
PREFIX = "gene_reads_adult_gtex_v11_brain_"

# Region identifiers match the main analysis. SMTSD labels come from GTEx.
REGIONS = {
    "amygdala": "Brain - Amygdala",
    "anterior_cingulate_cortex_ba24": "Brain - Anterior cingulate cortex (BA24)",
    "caudate_basal_ganglia": "Brain - Caudate (basal ganglia)",
    "cerebellar_hemisphere": "Brain - Cerebellar Hemisphere",
    "cerebellum": "Brain - Cerebellum",
    "cortex": "Brain - Cortex",
    "frontal_cortex_ba9": "Brain - Frontal Cortex (BA9)",
    "hippocampus": "Brain - Hippocampus",
    "hypothalamus": "Brain - Hypothalamus",
    "nucleus_accumbens_basal_ganglia": "Brain - Nucleus accumbens (basal ganglia)",
    "putamen_basal_ganglia": "Brain - Putamen (basal ganglia)",
    "substantia_nigra": "Brain - Substantia nigra",
}

# Female, male and total counts in the submitted draft, used only after matching.
REPORTED_COUNTS = {
    "amygdala": (52, 129, 181),
    "anterior_cingulate_cortex_ba24": (56, 177, 233),
    "caudate_basal_ganglia": (76, 224, 300),
    "cerebellar_hemisphere": (75, 202, 277),
    "cerebellum": (72, 194, 266),
    "cortex": (75, 195, 270),
    "frontal_cortex_ba9": (68, 201, 269),
    "hippocampus": (65, 190, 255),
    "hypothalamus": (64, 193, 257),
    "nucleus_accumbens_basal_ganglia": (73, 212, 285),
    "putamen_basal_ganglia": (61, 193, 254),
    "substantia_nigra": (50, 133, 183),
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verified_input(url, path, expected_hash):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(path.suffix + ".partial")
        print(f"Downloading {path.name}", flush=True)
        request = urllib.request.Request(url, headers={"User-Agent": "BMEN600-Table1-verification"})
        with urllib.request.urlopen(request, timeout=180) as response, partial.open("wb") as target:
            shutil.copyfileobj(response, target)
        if sha256(partial) != expected_hash:
            raise ValueError(f"SHA-256 mismatch for {path.name}; input not accepted")
        partial.replace(path)
    if sha256(path) != expected_hash:
        raise ValueError(f"SHA-256 mismatch for {path.name}; input not accepted")
    return path


def expression_samples(archive_path):
    records = []
    with zipfile.ZipFile(archive_path) as archive:
        members = [m for m in archive.infolist() if not m.is_dir() and m.filename.endswith(".gct.gz")]
        expected = {PREFIX + r + ".gct.gz" for r in REGIONS}
        expected.add(PREFIX + "spinal_cord_cervical_c-1.gct.gz")
        if len(members) != 13 or {Path(m.filename).name for m in members} != expected:
            raise ValueError("Expected the 13 original tissue files, including cervical spinal cord")
        by_name = {Path(m.filename).name: m for m in members}
        for region in REGIONS:
            with archive.open(by_name[PREFIX + region + ".gct.gz"]) as zipped:
                with gzip.open(zipped, "rt", encoding="utf-8") as stream:
                    version = stream.readline().strip()
                    dimensions = stream.readline().split()
                    header = stream.readline().rstrip("\r\n").split("\t")
            if version != "#1.2" or len(dimensions) != 2 or header[:2] != ["Name", "Description"]:
                raise ValueError(f"Unexpected GCT header for {region}")
            samples = header[2:]
            if len(samples) != int(dimensions[1]) or len(samples) != len(set(samples)):
                raise ValueError(f"Sample count mismatch or duplicate sample IDs in {region}")
            for sample in samples:
                parts = sample.split("-")
                if len(parts) < 3 or parts[0] != "GTEX" or not parts[1]:
                    raise ValueError(f"Unexpected sample identifier in {region}")
                records.append((region, sample, "-".join(parts[:2])))
    return records


def reconstruct(records, subject_path, sample_path):
    donor_regions = Counter((region, donor) for region, _, donor in records)
    duplicate_donor_regions = sum(n - 1 for n in donor_regions.values())
    subjects = {}
    with subject_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if not {"SUBJID", "SEX"}.issubset(reader.fieldnames or []):
            raise ValueError("Subject metadata must contain SUBJID and SEX")
        for row in reader:
            donor = row["SUBJID"]
            if not donor or donor in subjects:
                raise ValueError("Missing or duplicate SUBJID in subject metadata")
            subjects[donor] = row["SEX"].strip()

    included_samples = {sample for _, sample, _ in records}
    sample_tissues = {}
    with sample_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if not {"SAMPID", "SMTSD"}.issubset(reader.fieldnames or []):
            raise ValueError("Sample metadata must contain SAMPID and SMTSD")
        for row in reader:
            sample = row["SAMPID"]
            if sample in included_samples:
                if sample in sample_tissues:
                    raise ValueError("Duplicate included SAMPID in sample metadata")
                sample_tissues[sample] = row["SMTSD"]

    missing_codes = {"", "NA", "N/A"}
    checks = {
        "duplicate_donor_region_records": duplicate_donor_regions,
        "unmatched_expression_donor_records": sum(d not in subjects for _, _, d in records),
        "missing_sex_values": sum(subjects[d] in missing_codes for _, _, d in records if d in subjects),
        "invalid_sex_values": sum(subjects[d] not in missing_codes | {"1", "2"} for _, _, d in records if d in subjects),
        "unmatched_expression_sample_records": sum(s not in sample_tissues for _, s, _ in records),
        "mismatched_tissue_labels": sum(sample_tissues[s] != REGIONS[r] for r, s, _ in records if s in sample_tissues),
    }
    # No unmatched, invalid or duplicate records are silently omitted.
    if any(checks.values()):
        raise ValueError("Metadata validation failed: " + json.dumps(checks, sort_keys=True))

    rows = []
    for region in REGIONS:
        donors = {d for r, _, d in records if r == region}
        sex_counts = Counter(subjects[d] for d in donors)
        rows.append({"region": region, "female": sex_counts["2"], "male": sex_counts["1"], "total": len(donors)})
    unique_donors = {d for _, _, d in records}
    summary = {
        "included_brain_regions": len(REGIONS),
        "expression_tissue_records": len(records),
        "unique_expression_donors": len(unique_donors),
        "unique_female_donors": sum(subjects[d] == "2" for d in unique_donors),
        "unique_male_donors": sum(subjects[d] == "1" for d in unique_donors),
        "subject_metadata_rows": len(subjects),
        **checks,
    }
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Reuse the exact gene_reads_GTEx.zip used by the main notebook")
    parser.add_argument("--cache-dir", type=Path, default=Path(tempfile.gettempdir()) / "bmen600_gtex_v11")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent / "verification")
    args = parser.parse_args()
    archive = verified_input(ARCHIVE_URL, args.archive or args.cache_dir / "gene_reads_GTEx.zip", ARCHIVE_SHA256)
    subject = verified_input(METADATA_BASE + SUBJECT_FILE, args.cache_dir / SUBJECT_FILE, SUBJECT_SHA256)
    sample = verified_input(METADATA_BASE + SAMPLE_FILE, args.cache_dir / SAMPLE_FILE, SAMPLE_SHA256)
    rows, summary = reconstruct(expression_samples(archive), subject, sample)
    matches = all((r["female"], r["male"], r["total"]) == REPORTED_COUNTS[r["region"]] for r in rows)
    report = {
        "verified_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {
            "expression_archive": {"url": ARCHIVE_URL, "sha256": sha256(archive)},
            "subject_metadata": {"url": METADATA_BASE + SUBJECT_FILE, "sha256": sha256(subject)},
            "sample_metadata": {"url": METADATA_BASE + SAMPLE_FILE, "sha256": sha256(sample)},
            "sex_data_dictionary_reference": DICTIONARY_URL,
        },
        "sex_coding": {"1": "male", "2": "female"},
        "summary": summary,
        "all_12_regions_match_reported_table_1": matches,
        "notes": "Donors repeat across regions. Regional counts must not be summed to obtain unique people. No prediction model was fitted or changed.",
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "table_1_verified.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["region", "female", "male", "total"])
        writer.writeheader()
        writer.writerows(rows)
    (args.output_dir / "table_1_verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("region,female,male,total")
    for row in rows:
        print(",".join(str(row[c]) for c in ["region", "female", "male", "total"]))
    print(json.dumps({**summary, "all_12_regions_match_reported_table_1": matches}, indent=2))
    print("Outputs:", args.output_dir.resolve())
    if not matches:
        raise SystemExit("Reconstructed counts differ from the reported Table 1. Review the exported results.")


if __name__ == "__main__":
    main()
