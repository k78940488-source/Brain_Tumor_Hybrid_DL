
from pathlib import Path
import csv
from collections import Counter

# =====================================
# 1. PROJECT PATHS
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "reports"

MANIFEST_FILE = REPORT_DIR / "dataset_manifest.csv"
EXCLUDED_FILE = REPORT_DIR / "excluded_images.csv"
AUDIT_FILE = REPORT_DIR / "dataset_audit_report.txt"
VISUAL_FILE = REPORT_DIR / "visual_alignment_sample.png"

# =====================================
# 2. LOAD CSV FILES
# =====================================

with open(MANIFEST_FILE, "r", encoding="utf-8-sig") as file:
    manifest = list(csv.DictReader(file))

with open(EXCLUDED_FILE, "r", encoding="utf-8-sig") as file:
    excluded = list(csv.DictReader(file))

classification = [
    row for row in manifest
    if row["task"] == "classification"
]

segmentation = [
    row for row in manifest
    if row["task"] == "segmentation"
]

# =====================================
# 3. CLASSIFICATION COUNTS
# =====================================

class_counts = Counter(
    (row["split"], row["tumor_type"])
    for row in classification
)

# =====================================
# 4. SEGMENTATION COVERAGE
# =====================================

matched_pairs = [
    row for row in segmentation
    if row["mask_path"]
    and row["mask_match_status"]
    == "Filename and dimensions matched"
]

seg_train = sum(
    1 for row in matched_pairs
    if row["split"] == "train"
)

seg_test = sum(
    1 for row in matched_pairs
    if row["split"] == "test"
)

missing_masks = sum(
    1 for row in excluded
    if row["task"] == "segmentation"
    and row["exclusion_reason"] == "Matching mask not found"
)

orphan_masks = sum(
    1 for row in excluded
    if row["task"] == "segmentation"
    and row["exclusion_reason"] == "Mask without matching image"
)

dimension_errors = sum(
    1 for row in excluded
    if "dimension mismatch" in row["exclusion_reason"].lower()
)

# =====================================
# 5. PATIENT INFORMATION
# =====================================

patient_ids_available = sum(
    1 for row in manifest
    if row["patient_id"]
    and row["patient_id"] != "Not Available"
)

slice_counts_available = sum(
    1 for row in manifest
    if row["slice_count"]
    and row["slice_count"] != "Not Available"
)

# =====================================
# 6. VISUAL INSPECTION STATUS
# =====================================

visual_sample_available = VISUAL_FILE.exists()

# =====================================
# 7. BUILD FINAL REPORT
# =====================================

lines = []

lines.append("BRISC 2025 - FINAL WEEK 01 DATASET AUDIT")
lines.append("=" * 60)

lines.append("")
lines.append("1. DATASET INVENTORY")
lines.append("-" * 40)

lines.append(
    f"Classification Images: {len(classification)}"
)

lines.append(
    f"Segmentation Images: {len(segmentation)}"
)

lines.append(
    f"Segmentation Image-Mask Pairs: {len(matched_pairs)}"
)

lines.append(
    f"Total Manifest Records: {len(manifest)}"
)

lines.append("")
lines.append("2. CLASSIFICATION CATEGORY COUNTS")
lines.append("-" * 40)

for (split, tumor), count in sorted(class_counts.items()):
    lines.append(
        f"{split.upper()} - {tumor}: {count}"
    )

lines.append("")
lines.append("3. ANNOTATION COVERAGE")
lines.append("-" * 40)

lines.append(
    f"Matched Segmentation Pairs: {len(matched_pairs)}"
)

lines.append(
    f"Train Matched Pairs: {seg_train}"
)

lines.append(
    f"Test Matched Pairs: {seg_test}"
)

lines.append(
    f"Images without masks: {missing_masks}"
)

lines.append(
    f"Masks without images: {orphan_masks}"
)

lines.append(
    f"Dimension mismatch exclusions: {dimension_errors}"
)

lines.append(
    "Coverage is reported within the segmentation inventory."
)

lines.append(
    "It is not assumed that all classification images have masks."
)

lines.append("")
lines.append("4. PATIENT IDENTIFIER AND SLICE AUDIT")
lines.append("-" * 40)

lines.append(
    f"Records with Patient IDs: {patient_ids_available}"
)

lines.append(
    f"Records with Slice Counts: {slice_counts_available}"
)

lines.append(
    "Patient IDs: Not Available in source dataset."
)

lines.append(
    "Patient-wise slice counts: Not Available in source dataset."
)

lines.append("")
lines.append("5. IMAGE-MASK ALIGNMENT")
lines.append("-" * 40)

lines.append(
    "Filename matching and dimension matching were checked "
    "by the inventory script."
)

lines.append(
    f"Visually inspected sample image available: "
    f"{visual_sample_available}"
)

lines.append(
    "One sample was visually inspected. "
    "This does not verify all image-mask annotations."
)

lines.append(
    "Full medical annotation correctness is not established."
)

lines.append("")
lines.append("6. EXCLUSION SUMMARY")
lines.append("-" * 40)

lines.append(
    f"Total Excluded Records: {len(excluded)}"
)

for reason, count in Counter(
    row["exclusion_reason"] for row in excluded
).items():

    lines.append(f"{reason}: {count}")

lines.append("")
lines.append("7. FINAL USABLE COUNTS")
lines.append("-" * 40)

lines.append(
    f"Usable Classification Images: {len(classification)}"
)

lines.append(
    f"Usable Segmentation Pairs: {len(matched_pairs)}"
)

lines.append(
    f"Total Usable Manifest Records: {len(manifest)}"
)

lines.append("")
lines.append("8. WEEK 01 DELIVERABLES")
lines.append("-" * 40)

lines.append(f"Manifest: {MANIFEST_FILE}")
lines.append(f"Excluded Records: {EXCLUDED_FILE}")
lines.append(f"Final Audit: {AUDIT_FILE}")
lines.append(f"Visual Sample: {VISUAL_FILE}")

lines.append("")
lines.append("WEEK 01 AUDIT REPORT GENERATED SUCCESSFULLY.")

# =====================================
# 8. SAVE FINAL REPORT
# =====================================

with open(AUDIT_FILE, "w", encoding="utf-8") as file:
    file.write("\n".join(lines))

print("\n".join(lines))

print("\nFINAL WEEK 01 AUDIT SAVED SUCCESSFULLY!")
