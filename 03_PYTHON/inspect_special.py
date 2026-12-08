
from pathlib import Path
import csv
import zipfile
import io
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path("Datasets/Datasets")


def find_folder(keyword):
    for folder in ROOT.iterdir():
        if folder.is_dir() and keyword.lower() in folder.name.lower():
            return folder
    return None


# ==================================================
# 1. CALIBRATION CHEMICALS
# ==================================================
print("\n=== 1. CALIBRATION CHEMICALS ===")

folder = find_folder("Calibration chemicals")

if folder:
    txt_files = [
        p for p in folder.rglob("*.txt")
        if p.name.lower() != "readme.txt"
    ]

    for path in txt_files[:3]:
        print(f"\nFile: {path.name}")

        with path.open(
            "r", encoding="utf-8-sig", errors="replace"
        ) as f:
            for i, line in enumerate(f):
                if i >= 3:
                    break
                values = line.split()
                print("Jumlah nilai:", len(values))
                print("Contoh:", values[:12])


# ==================================================
# 2. MIXED EXPLOSIVES - HDF5
# ==================================================
print("\n=== 2. MIXED EXPLOSIVES HDF5 ===")

folder = find_folder("Mixed explosives")

if folder:
    try:
        import h5py

        zip_files = list(folder.rglob("*.zip"))

        for zip_path in zip_files:
            print("\nZIP:", zip_path.name)

            with zipfile.ZipFile(zip_path) as z:
                h5_names = [
                    name for name in z.namelist()
                    if name.lower().endswith(".h5")
                ]

                for name in h5_names:
                    print("HDF5:", name)

                    raw = z.read(name)

                    with h5py.File(io.BytesIO(raw), "r") as h5:
                        def inspect_item(key, obj):
                            if isinstance(obj, h5py.Dataset):
                                print(
                                    "Dataset:", key,
                                    "| Shape:", obj.shape,
                                    "| Tipe:", obj.dtype
                                )
                                if obj.size > 0:
                                    print("Contoh:", obj[()])
                        h5.visititems(inspect_item)

    except ImportError:
        print("Library h5py belum terpasang.")


# ==================================================
# 3. PORK ADULTERATION - VALIDASI CSV
# ==================================================
print("\n=== 3. PORK ADULTERATION CSV ===")

folder = find_folder("pork adulteration")

if folder:
    csv_files = list(folder.rglob("*.csv"))
    row_counts = Counter()
    column_counts = Counter()
    invalid_files = []

    for path in csv_files:
        try:
            with path.open(
                "r", encoding="utf-8-sig",
                errors="replace", newline=""
            ) as f:
                reader = csv.reader(f)
                rows = list(reader)

            row_counts[len(rows)] += 1

            widths = set(len(row) for row in rows)
            column_counts[str(sorted(widths))] += 1

            if len(widths) != 1 or (widths and min(widths) != 10):
                invalid_files.append(
                    (path.name, sorted(widths))
                )

        except Exception as e:
            invalid_files.append((path.name, str(e)))

    print("Total file CSV:", len(csv_files))
    print("Distribusi jumlah baris:", row_counts)
    print("Distribusi jumlah kolom:", column_counts)
    print("File dengan struktur tidak konsisten:")

    for item in invalid_files[:30]:
        print(item)

print("\nPEMERIKSAAN LANJUTAN SELESAI")
