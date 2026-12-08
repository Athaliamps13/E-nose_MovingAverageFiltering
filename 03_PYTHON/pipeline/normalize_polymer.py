
from pathlib import Path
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
    / "Multi-Task Spiking Neural Network for Simultaneous Vapor Recognition and Concentration Estimation"
)

OUTPUT_FOLDER = (
    PROJECT_ROOT
    / "07_RESULTS"
    / "01_RAW"
    / "polymer"
)

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

SOURCE_FILE = next(
    SOURCE_FOLDER.glob("*.xlsx"),
    None
)

if SOURCE_FILE is None:
    raise FileNotFoundError(
        "File Excel Polymer tidak ditemukan."
    )

# Interval sampling dari publikasi: 30 detik
SAMPLING_INTERVAL = 30.0
FS = 1.0 / SAMPLING_INTERVAL

# ==================================================
# 2. BACA WORKBOOK
# ==================================================

print("[INFO] Membaca workbook Polymer...")

raw = pd.read_excel(
    SOURCE_FILE,
    sheet_name="Raw Data",
    header=None
)

if raw.shape != (3802, 56):
    raise ValueError(
        f"Ukuran workbook tidak sesuai: {raw.shape}"
    )

# ==================================================
# 3. BACA HEADER BERTINGKAT
# ==================================================

ida_headers = raw.iloc[0].ffill()
sensor_headers = raw.iloc[1]

columns = []

for i in range(raw.shape[1]):
    ida = str(ida_headers.iloc[i]).strip()
    sensor = str(sensor_headers.iloc[i]).strip()

    if not ida.startswith("IDA #"):
        raise ValueError(
            f"Header IDA tidak valid pada kolom {i+1}: {ida}"
        )

    if not sensor.startswith("Sensor "):
        raise ValueError(
            f"Header sensor tidak valid pada kolom {i+1}: {sensor}"
        )

    ida_number = ida.replace("#", "").replace("IDA ", "")
    sensor_number = sensor.replace("Sensor ", "")

    columns.append(
        f"IDA_{ida_number}_Sensor_{sensor_number}"
    )

if len(set(columns)) != 56:
    raise ValueError(
        "Nama kanal sensor tidak unik."
    )

# ==================================================
# 4. AMBIL DATA PENGUKURAN
# ==================================================

data = raw.iloc[2:].copy()
data.columns = columns

data = data.apply(
    pd.to_numeric,
    errors="coerce"
)

if data.isna().any().any():
    raise ValueError(
        "Data mengandung nilai kosong atau nonnumerik."
    )

if not np.isfinite(data.to_numpy(dtype=float)).all():
    raise ValueError(
        "Data mengandung NaN atau infinity."
    )

# ==================================================
# 5. BUAT SUMBU WAKTU
# ==================================================

time_s = (
    np.arange(len(data)) * SAMPLING_INTERVAL
)

data.insert(0, "time_s", time_s)

# ==================================================
# 6. SIMPAN UNIFIED CSV
# ==================================================

output_file = (
    OUTPUT_FOLDER / "polymer_all_ida.csv"
)

with open(output_file, "w", encoding="utf-8") as f:

    f.write(
        "# dataset=polymer; "
        "name=polymer_all_ida; "
        "label=unlabeled; "
        f"fs={FS:.12f}\n"
    )

    data.to_csv(
        f,
        index=False
    )

# ==================================================
# 7. RINGKASAN
# ==================================================

print("\n========== NORMALISASI POLYMER SELESAI ==========")
print("File sumber       :", SOURCE_FILE.name)
print("Jumlah pengukuran :", len(data))
print("Jumlah IDA        :", 8)
print("Sensor per IDA    :", 7)
print("Jumlah kanal      :", len(columns))
print("Interval sampling :", SAMPLING_INTERVAL, "detik")
print("Frekuensi sampling:", FS, "Hz")
print("File output       :", output_file)
print("[STATUS] Berhasil.")
