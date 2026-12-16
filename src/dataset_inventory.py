
from pathlib import Path
from collections import Counter
import csv
from PIL import Image

# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "dataset" / "raw"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

MANIFEST_FILE = REPORT_DIR / "dataset_manifest.csv"
EXCLUDED_FILE = REPORT_DIR / "excluded_images.csv"
AUDIT_FILE = REPORT_DIR / "dataset_audit_report.txt"

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"
}

# ==========================================
# 2. FIND DATASET ROOT
# ==========================================

def find_dataset_root():

    for folder in RAW_DIR.rglob("classification_task"):

        dataset_root = folder.parent

        segmentation_folder = dataset_root / "segmentation_task"

        if segmentation_folder.exists():
            return dataset_root

    raise FileNotFoundError(
        "classification_task and segmentation_task "
        "folders were not found inside dataset/raw."
    )


DATASET_ROOT = find_dataset_root()

CLASSIFICATION_DIR = DATASET_ROOT / "classification_task"
SEGMENTATION_DIR = DATASET_ROOT / "segmentation_task"

print("Dataset Found:", DATASET_ROOT)


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def get_images(folder):

    if not folder.exists():
        return []

    return sorted([
        file for file in folder.rglob("*")
        if file.is_file()
        and file.suffix.lower() in IMAGE_EXTENSIONS
    ])


def get_image_info(file_path):

    with Image.open(file_path) as img:

        img.verify()

    with Image.open(file_path) as img:

        width, height = img.size
        image_format = img.format
        color_mode = img.mode

    return width, height, image_format, color_mode


manifest = []
excluded = []

classification_counts = Counter()
segmentation_counts = Counter()

# ==========================================
# 4. CLASSIFICATION INVENTORY
# ==========================================

print("\nStarting Classification Inventory...")

for split in ["train", "test"]:

    split_folder = CLASSIFICATION_DIR / split

    if not split_folder.exists():
        print("Missing folder:", split_folder)
        continue

    for class_folder in sorted(split_folder.iterdir()):

        if not class_folder.is_dir():
            continue

        tumor_type = class_folder.name

        images = get_images(class_folder)

        for image_path in images:

            try:

                width, height, fmt, mode = get_image_info(
                    image_path
                )

                manifest.append({

                    "task": "classification",
                    "file_path": str(image_path),
                    "patient_id": "Not Available",
                    "tumor_type": tumor_type,
                    "slice_count": "Not Available",
                    "mask_path": "",
                    "split": split,
                    "image_width": width,
                    "image_height": height,
                    "image_format": fmt,
                    "color_mode": mode,
                    "mask_match_status": "Not Applicable",
                    "status": "Usable",
                    "exclusion_reason": ""

                })

                classification_counts[(split, tumor_type)] += 1

            except Exception as error:

                excluded.append({

                    "task": "classification",
                    "file_path": str(image_path),
                    "mask_path": "",
                    "exclusion_reason": f"Unreadable image: {error}"

                })


# ==========================================
# 5. SEGMENTATION INVENTORY
# ==========================================

print("\nStarting Segmentation Inventory...")

for split in ["train", "test"]:

    split_folder = SEGMENTATION_DIR / split

    images_folder = split_folder / "images"
    masks_folder = split_folder / "masks"

    images = get_images(images_folder)
    masks = get_images(masks_folder)

    # Match filenames without extensions
    mask_lookup = {
        mask.stem.lower(): mask
        for mask in masks
    }

    image_names = {
        image.stem.lower()
        for image in images
    }

    for image_path in images:

        mask_path = mask_lookup.get(image_path.stem.lower())

        if mask_path is None:

            excluded.append({

                "task": "segmentation",
                "file_path": str(image_path),
                "mask_path": "",
                "exclusion_reason": "Matching mask not found"

            })

            continue

        try:

            img_width, img_height, img_fmt, img_mode = (
                get_image_info(image_path)
            )

            mask_width, mask_height, mask_fmt, mask_mode = (
                get_image_info(mask_path)
            )

            if (img_width, img_height) != (
                mask_width, mask_height
            ):

                excluded.append({

                    "task": "segmentation",
                    "file_path": str(image_path),
                    "mask_path": str(mask_path),
                    "exclusion_reason": "Image-mask dimension mismatch"

                })

                continue

            manifest.append({

                "task": "segmentation",
                "file_path": str(image_path),
                "patient_id": "Not Available",
                "tumor_type": "Not Available",
                "slice_count": "Not Available",
                "mask_path": str(mask_path),
                "split": split,
                "image_width": img_width,
                "image_height": img_height,
                "image_format": img_fmt,
                "color_mode": img_mode,
                "mask_match_status": "Filename and dimensions matched",
                "status": "Usable",
                "exclusion_reason": ""

            })

            segmentation_counts[split] += 1

        except Exception as error:

            excluded.append({

                "task": "segmentation",
                "file_path": str(image_path),
                "mask_path": str(mask_path),
                "exclusion_reason": f"Unreadable image or mask: {error}"

            })

    # Find masks without matching images
    for mask_path in masks:

        if mask_path.stem.lower() not in image_names:

            excluded.append({

                "task": "segmentation",
                "file_path": "",
                "mask_path": str(mask_path),
                "exclusion_reason": "Mask without matching image"

            })


# ==========================================
# 6. SAVE MANIFEST CSV
# ==========================================

manifest_fields = [
    "task",
    "file_path",
    "patient_id",
    "tumor_type",
    "slice_count",
    "mask_path",
    "split",
    "image_width",
    "image_height",
    "image_format",
    "color_mode",
    "mask_match_status",
    "status",
    "exclusion_reason"
]

with open(
    MANIFEST_FILE,
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=manifest_fields
    )

    writer.writeheader()
    writer.writerows(manifest)


# ==========================================
# 7. SAVE EXCLUDED IMAGES CSV
# ==========================================

excluded_fields = [
    "task",
    "file_path",
    "mask_path",
    "exclusion_reason"
]

with open(
    EXCLUDED_FILE,
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=excluded_fields
    )

    writer.writeheader()
    writer.writerows(excluded)


# ==========================================
# 8. CREATE AUDIT REPORT
# ==========================================

classification_total = sum(classification_counts.values())
segmentation_total = sum(segmentation_counts.values())

usable_total = len(manifest)
excluded_total = len(excluded)

patient_id_available = sum(
    1 for row in manifest
    if row["patient_id"] != "Not Available"
)

report = []

report.append("BRISC 2025 DATASET AUDIT REPORT")
report.append("=" * 55)

report.append(f"Dataset Path: {DATASET_ROOT}")
report.append("")

report.append("CLASSIFICATION INVENTORY")
report.append("-" * 35)

for (split, tumor_type), count in sorted(
    classification_counts.items()
):

    report.append(
        f"{split.upper()} - {tumor_type}: {count}"
    )

report.append(f"Classification Usable Images: {classification_total}")
report.append("")

report.append("SEGMENTATION INVENTORY")
report.append("-" * 35)

for split, count in sorted(segmentation_counts.items()):

    report.append(f"{split.upper()}: {count}")

report.append(f"Segmentation Usable Pairs: {segmentation_total}")
report.append("")

report.append("PATIENT INFORMATION")
report.append("-" * 35)

report.append(
    f"Patient IDs Available: {patient_id_available}"
)

report.append(
    "Patient IDs: Not Available in source dataset"
)

report.append(
    "Patient-wise Slice Count: Not Available in source dataset"
)

report.append("")

report.append("FINAL AUDIT SUMMARY")
report.append("-" * 35)

report.append(f"Total Usable Records: {usable_total}")
report.append(f"Total Excluded Records: {excluded_total}")

report.append("")
report.append("REPORT FILES")
report.append(str(MANIFEST_FILE))
report.append(str(EXCLUDED_FILE))

with open(
    AUDIT_FILE,
    "w",
    encoding="utf-8"
) as file:

    file.write("\n".join(report))


# ==========================================
# 9. FINAL OUTPUT
# ==========================================

print("\n" + "=" * 55)
print("DATASET INVENTORY COMPLETED!")
print("=" * 55)

print("Classification Usable:", classification_total)
print("Segmentation Usable Pairs:", segmentation_total)
print("Total Manifest Records:", usable_total)
print("Excluded Records:", excluded_total)

print("\nReports Generated:")

print(MANIFEST_FILE)
print(EXCLUDED_FILE)
print(AUDIT_FILE)

print("\nPlease verify all reports before proceeding.")
