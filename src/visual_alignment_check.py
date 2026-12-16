
from pathlib import Path
import random
import matplotlib.pyplot as plt
from PIL import Image

# Project path
BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "dataset" / "raw"
REPORT_DIR = BASE_DIR / "reports"

# Find BRISC dataset
dataset_root = next(
    folder.parent
    for folder in RAW_DIR.rglob("classification_task")
    if (folder.parent / "segmentation_task").exists()
)

SEG_DIR = dataset_root / "segmentation_task"

# Select one image-mask pair
split = "train"

images_dir = SEG_DIR / split / "images"
masks_dir = SEG_DIR / split / "masks"

image_files = sorted([
    p for p in images_dir.iterdir()
    if p.is_file()
    and p.suffix.lower() in [".jpg", ".jpeg", ".png"]
])

mask_lookup = {
    p.stem.lower(): p
    for p in masks_dir.iterdir()
    if p.is_file()
}

matched_pairs = [
    (img, mask_lookup[img.stem.lower()])
    for img in image_files
    if img.stem.lower() in mask_lookup
]

if not matched_pairs:
    raise ValueError("No matching image-mask pairs found.")

# Select reproducible sample
random.seed(42)
selected_image, selected_mask = random.choice(matched_pairs)

# Open files
with Image.open(selected_image) as img:
    image = img.convert("RGB")

with Image.open(selected_mask) as msk:
    mask = msk.convert("L")

# Check dimensions
print("VISUAL ALIGNMENT INSPECTION")
print("=" * 45)

print("Image:", selected_image.name)
print("Mask:", selected_mask.name)
print("Image Size:", image.size)
print("Mask Size:", mask.size)

if image.size == mask.size:
    print("Dimension Check: PASSED")
else:
    print("Dimension Check: FAILED")

# Mask pixel information
mask_pixels = list(mask.get_flattened_data())
unique_values = sorted(set(mask_pixels))

tumor_pixels = sum(
    1 for pixel in mask_pixels if pixel > 0
)

total_pixels = image.width * image.height

print("Mask Unique Pixel Values:", unique_values[:30])
print("Mask Non-zero Pixels:", tumor_pixels)
print(
    "Mask Coverage:",
    round((tumor_pixels / total_pixels) * 100, 2),
    "%"
)

# Visualize image and mask
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

axes[0].imshow(image)
axes[0].set_title("Original MRI Image")

axes[1].imshow(mask, cmap="gray")
axes[1].set_title("Segmentation Mask")

axes[2].imshow(image)
axes[2].imshow(mask, cmap="Reds", alpha=0.4)
axes[2].set_title("MRI + Mask Overlay")

for ax in axes:
    ax.axis("off")

plt.tight_layout()

REPORT_DIR.mkdir(parents=True, exist_ok=True)

output_path = REPORT_DIR / "visual_alignment_sample.png"

plt.savefig(output_path, dpi=150)
plt.show()

print("\nVisual sample saved at:")
print(output_path)
