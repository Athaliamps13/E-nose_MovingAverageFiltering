
from pathlib import Path
import h5py
import pandas as pd
import numpy as np

# ==================================================
# 1. KONFIGURASI
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FOLDER = (
    PROJECT_ROOT
    / "Datasets"
    / "Datasets"
    / "Mixed explosives dataset"
    / "mixed_explosives_dataset"
)

H5_FILE = SOURCE_FOLDER / "sensors_data_augmented.h5"
LABEL_FILE = SOURCE_FOLDER / "binary_labels_augmented.txt"

OUTPUT_FOLDER = (
    PROJECT_ROOT / "07_RESULTS" / "01_RAW" / "explosives"
)

TARGET_FOLDER = (
    PROJECT_ROOT / "07_RESULTS" / "04_METRICS"
    / "explosives_targets"
)

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
TARGET_FOLDER.mkdir(parents=True, exist_ok=True)

# Informasi sampling berdasarkan modul
FS = 1.0  # Hz

# ==================================================
# 2. BACA LABEL
# ==================================================

if not LABEL_FILE.exists():
    raise FileNotFoundError(LABEL_FILE)

labels = [
    line.strip()
    for line in LABEL_FILE.read_text(
        encoding="utf-8-sig"
    ).splitlines()
    if line.strip()
]

allowed_labels = {
    "Explosives",
    "No_explosives"
}

if not set(labels).issubset(allowed_labels):
    raise ValueError("Ditemukan label yang tidak dikenal.")

# ==================================================
# 3. BACA DATA HDF5
# ==================================================

if not H5_FILE.exists():
    raise FileNotFoundError(H5_FILE)

with h5py.File(H5_FILE, "r") as h5:
    if "dataset_1" not in h5:
        raise KeyError("dataset_1 tidak ditemukan.")

    data = h5["dataset_1"][:]

# ==================================================
# 4. VALIDASI DIMENSI
# ==================================================

if data.ndim != 3:
    raise ValueError(
        f"Dimensi data tidak sesuai: {data.shape}"
    )

n_samples, n_sensors, n_points = data.shape

print("========== INFORMASI DATA ==========")
print("Jumlah sampel :", n_samples)
print("Jumlah sensor :", n_sensors)
print("Jumlah titik  :", n_points)
print("Jumlah label  :", len(labels))

if n_samples != len(labels):
    raise ValueError(
        "Jumlah sampel HDF5 tidak sama dengan jumlah label."
    )

if not np.isfinite(data).all():
    raise ValueError(
        "Data sensor mengandung NaN atau infinity."
    )

# ==================================================
# 5. NAMA KANAL SENSOR
# ==================================================

sensor_columns = [
    f"sensor_{i+1}" for i in range(n_sensors)
]

# Waktu berdasarkan frekuensi sampling
time_s = np.arange(n_points) / FS

# ==================================================
# 6. NORMALISASI SETIAP SAMPEL
# ==================================================

target_records = []

for i in range(n_samples):

    sample_id = f"sample_{i:03d}"
    label = labels[i]

    # HDF5: (sampel, sensor, titik)
    # CSV : (titik, sensor)
    sample_data = data[i].T

    df = pd.DataFrame(
        sample_data,
        columns=sensor_columns
    )

    df.insert(0, "time_s", time_s)

    output_file = OUTPUT_FOLDER / f"{sample_id}.csv"

    with open(output_file, "w", encoding="utf-8") as f:

        f.write(
            f"# dataset=explosives; "
            f"name={sample_id}; "
            f"label={label}; "
            f"fs={FS}\n"
        )

        df.to_csv(f, index=False)

    target_records.append({
        "sample_id": sample_id,
        "label": label
    })

# ==================================================
# 7. SIMPAN LABEL TERPISAH
# ==================================================

target_df = pd.DataFrame(target_records)

target_file = (
    TARGET_FOLDER / "explosives_labels.csv"
)

target_df.to_csv(
    target_file,
    index=False
)

# ==================================================
# 8. RINGKASAN
# ==================================================

print("\n========== NORMALISASI SELESAI ==========")
print("Jumlah file sensor :", n_samples)
print("Jumlah kanal       :", n_sensors)
print("Titik per sampel   :", n_points)
print("Frekuensi sampling :", FS, "Hz")
print("\nDistribusi label:")
print(target_df["label"].value_counts())
print("\nFolder output:", OUTPUT_FOLDER)
print("File label   :", target_file)
