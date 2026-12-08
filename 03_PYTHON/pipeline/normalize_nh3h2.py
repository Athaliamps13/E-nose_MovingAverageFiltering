
from pathlib import Path
import pandas as pd
import numpy as np
import re

# ==================================================
# 1. KONFIGURASI FOLDER
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FOLDER = (
    PROJECT_ROOT
    / "Datasets"
    / "Datasets"
    / "NH3H2 Gas mixture dataset for Electronic Nose system"
)

OUTPUT_FOLDER = (
    PROJECT_ROOT
    / "07_RESULTS"
    / "01_RAW"
    / "nh3h2"
)

TARGET_FOLDER = (
    PROJECT_ROOT
    / "07_RESULTS"
    / "04_METRICS"
    / "nh3h2_targets"
)

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
TARGET_FOLDER.mkdir(parents=True, exist_ok=True)

# ==================================================
# 2. BACA DATASET
# ==================================================

source_files = list(
    SOURCE_FOLDER.glob("*.csv")
)

if not source_files:
    raise FileNotFoundError(
        f"Tidak ditemukan CSV di {SOURCE_FOLDER}"
    )

if len(source_files) != 1:
    raise ValueError(
        f"Ditemukan {len(source_files)} file CSV. "
        "Periksa sumber sebelum melanjutkan."
    )

source_file = source_files[0]

print(f"[INFO] Membaca: {source_file.name}")

df = pd.read_csv(source_file)

# ==================================================
# 3. VALIDASI KOLOM
# ==================================================

sensor_columns = [
    f"feature {i}" for i in range(1, 11)
]

target_columns = [
    "Gas A",
    "Gas B",
    "Label"
]

required_columns = sensor_columns + target_columns

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Kolom tidak ditemukan: {missing_columns}"
    )

if df.empty:
    raise ValueError("Dataset kosong.")

# ==================================================
# 4. KONVERSI DATA NUMERIK
# ==================================================

for col in required_columns:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )

if df[required_columns].isna().any().any():
    raise ValueError(
        "Ditemukan nilai kosong atau nonnumerik. "
        "Data asli tidak akan diubah."
    )

if not np.isfinite(
    df[required_columns].to_numpy(dtype=float)
).all():
    raise ValueError(
        "Ditemukan nilai NaN atau tak hingga."
    )

# ==================================================
# 5. NORMALISASI FORMAT DATA SENSOR
# ==================================================

sensor_data = df[sensor_columns].copy()

sensor_data.columns = [
    f"feature_{i}" for i in range(1, 11)
]

sensor_data.insert(
    0,
    "sample_index",
    np.arange(len(sensor_data))
)

# ==================================================
# 6. SIMPAN TARGET SECARA TERPISAH
# ==================================================

target_data = df[target_columns].copy()

target_data.columns = [
    "Gas_A",
    "Gas_B",
    "Label"
]

target_data.insert(
    0,
    "sample_index",
    np.arange(len(target_data))
)

# ==================================================
# 7. SIMPAN UNIFIED CSV
# ==================================================

output_name = "nh3h2_mixture"

output_file = (
    OUTPUT_FOLDER / f"{output_name}.csv"
)

target_file = (
    TARGET_FOLDER / f"{output_name}_targets.csv"
)

with open(output_file, "w", encoding="utf-8") as f:

    f.write(
        "# dataset=nh3h2; "
        "name=nh3h2_mixture; "
        "label=mixture; "
        "fs=NA\n"
    )

    sensor_data.to_csv(
        f,
        index=False
    )

target_data.to_csv(
    target_file,
    index=False
)

# ==================================================
# 8. RINGKASAN
# ==================================================

print("\n========== HASIL NORMALISASI NH3H2 ==========")
print(f"File sumber       : {source_file.name}")
print(f"Jumlah sampel     : {len(df)}")
print(f"Jumlah fitur      : {len(sensor_columns)}")
print(f"Kolom target      : {target_columns}")
print(f"File sensor       : {output_file}")
print(f"File target       : {target_file}")
print("[STATUS] Normalisasi selesai.")
