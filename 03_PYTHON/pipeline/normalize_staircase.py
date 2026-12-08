
from pathlib import Path
import numpy as np
import pandas as pd

# 1. Menentukan folder utama proyek
ROOT = Path(__file__).resolve().parents[2]

# 2. Lokasi dataset asli
SOURCE = ROOT / "Datasets" / "Datasets" / "Staircase thermal modulation artificial OB dataset"

DATA_FILE = SOURCE / "data.xlsx"
LABEL_FILE = SOURCE / "label.xlsx"

# 3. Lokasi penyimpanan hasil
OUTPUT_DATA = ROOT / "07_RESULTS" / "01_RAW" / "staircase"
OUTPUT_LABEL = ROOT / "07_RESULTS" / "04_METRICS" / "staircase_targets"

OUTPUT_DATA.mkdir(parents=True, exist_ok=True)
OUTPUT_LABEL.mkdir(parents=True, exist_ok=True)

print("MEMULAI NORMALISASI DATASET STAIRCASE...")
print("Lokasi sumber:", SOURCE)

# 4. Memastikan file sumber tersedia
if not DATA_FILE.exists():
    raise FileNotFoundError(f"File tidak ditemukan: {DATA_FILE}")

if not LABEL_FILE.exists():
    raise FileNotFoundError(f"File tidak ditemukan: {LABEL_FILE}")

# 5. Membaca data Excel
data = pd.read_excel(DATA_FILE, header=None)
labels = pd.read_excel(LABEL_FILE, header=None)

print("Dimensi data:", data.shape)
print("Dimensi label:", labels.shape)

# 6. Validasi dimensi
if data.shape != (99, 450):
    raise ValueError(f"Dimensi data tidak sesuai: {data.shape}")

if labels.shape != (99, 1):
    raise ValueError(f"Dimensi label tidak sesuai: {labels.shape}")

# 7. Validasi nilai numerik
data = data.apply(pd.to_numeric, errors="coerce")

if data.isna().any().any():
    raise ValueError("Data memiliki nilai kosong atau non-numerik.")

if not np.isfinite(data.to_numpy(dtype=float)).all():
    raise ValueError("Data mengandung nilai tidak finite.")

# 8. Membuat nama kolom berdasarkan 30 sensor
# Setiap sensor memiliki 15 variasi tegangan
voltages = [round(2.6 + 0.2 * i, 1) for i in range(15)]

columns = [
    f"sensor_{sensor:02d}_v{str(voltage).replace('.', 'p')}"
    for sensor in range(1, 31)
    for voltage in voltages
]

data.columns = columns

# 9. Menambahkan indeks sampel
data.insert(0, "sample_index", range(99))

# 10. Menyimpan data sensor
output_file = OUTPUT_DATA / "staircase_all_samples.csv"

with output_file.open("w", encoding="utf-8", newline="") as f:
    f.write(
        "# dataset=staircase; "
        "name=staircase_all_samples; "
        "label=multi_class; "
        "fs=NA\n"
    )
    data.to_csv(f, index=False)

# 11. Menyimpan label secara terpisah
target = pd.DataFrame({
    "sample_index": range(99),
    "Label": labels.iloc[:, 0]
})

target.to_csv(
    OUTPUT_LABEL / "staircase_labels.csv",
    index=False
)

# 12. Menampilkan hasil
print("\nNORMALISASI BERHASIL!")
print("Jumlah sampel       :", len(data))
print("Jumlah sensor       :", 30)
print("Fitur per sensor    :", 15)
print("Total fitur sensor  :", 450)
print("Jumlah label        :", len(target))
print("File data           :", output_file)
print("File label          :", OUTPUT_LABEL / "staircase_labels.csv")
