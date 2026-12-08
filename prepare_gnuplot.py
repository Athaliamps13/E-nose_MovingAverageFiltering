
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "07_RESULTS"
OUTPUT = BASE / "05_GNUPLOT"

DATASET = "BEEF"
FILENAME = "beef_10_clod_chuck.csv"
SENSOR = "MQ135"

FILES = {
    "raw": RESULTS / "01_RAW" / DATASET / FILENAME,
    "python": RESULTS / "02_PYTHON_FILTERED" / DATASET / FILENAME,
    "rust": RESULTS / "03_RUST_FILTERED" / DATASET / FILENAME,
}

def read_data(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        lines = [
            line for line in file
            if not line.lstrip().startswith("#")
        ]

    reader = csv.DictReader(lines)
    return list(reader)

datasets = {
    name: read_data(path)
    for name, path in FILES.items()
}

# Memeriksa jumlah baris
lengths = {name: len(rows) for name, rows in datasets.items()}

if len(set(lengths.values())) != 1:
    raise ValueError(f"Jumlah baris tidak sama: {lengths}")

# Memeriksa kesesuaian waktu
for i in range(lengths["raw"]):
    times = [
        float(datasets[name][i]["time_s"])
        for name in ("raw", "python", "rust")
    ]

    if not (times[0] == times[1] == times[2]):
        raise ValueError(f"Waktu berbeda pada baris {i + 1}")

# Membuat CSV gabungan
output_file = OUTPUT / f"{DATASET}_{SENSOR}_comparison.csv"

with open(output_file, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)

    writer.writerow([
        "time_s",
        "raw",
        "python_maf",
        "rust_maf"
    ])

    for i in range(lengths["raw"]):
        writer.writerow([
            datasets["raw"][i]["time_s"],
            datasets["raw"][i][SENSOR],
            datasets["python"][i][SENSOR],
            datasets["rust"][i][SENSOR],
        ])

print("====================================")
print("       DATA GNUPlot SIAP")
print("====================================")
print(f"Dataset     : {DATASET}")
print(f"Sensor      : {SENSOR}")
print(f"Jumlah data : {lengths['raw']}")
print(f"Output      : {output_file}")
print("====================================")
