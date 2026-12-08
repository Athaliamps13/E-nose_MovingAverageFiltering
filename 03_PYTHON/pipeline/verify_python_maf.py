
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "07_RESULTS" / "01_RAW"
FILTERED = ROOT / "07_RESULTS" / "02_PYTHON_FILTERED"
REPORT = ROOT / "07_RESULTS" / "04_METRICS" / "python_maf_verification.csv"

excluded = {"sample_index", "time_s"}

results = []

raw_files = sorted(RAW.rglob("*.csv"))

for raw_file in raw_files:
    relative = raw_file.relative_to(RAW)
    dataset_name = relative.parts[0].lower()

    if dataset_name == "staircase":
        results.append({
            "file": str(relative),
            "status": "SKIPPED",
            "reason": "Dataset Staircase belum difilter"
        })
        continue

    filtered_file = FILTERED / relative

    if not filtered_file.exists():
        results.append({
            "file": str(relative),
            "status": "MISSING",
            "reason": "Output tidak ditemukan"
        })
        continue

    try:
        with raw_file.open(encoding="utf-8-sig") as f:
            raw_metadata = f.readline().strip()

        with filtered_file.open(encoding="utf-8-sig") as f:
            filtered_metadata = f.readline().strip()

        raw_df = pd.read_csv(raw_file, comment="#")
        filtered_df = pd.read_csv(filtered_file, comment="#")

        if raw_df.shape != filtered_df.shape:
            raise ValueError("Ukuran data berubah")

        if list(raw_df.columns) != list(filtered_df.columns):
            raise ValueError("Nama kolom berubah")

        if raw_metadata != filtered_metadata:
            raise ValueError("Metadata berubah")

        for col in excluded:
            if col in raw_df.columns:
                if not raw_df[col].equals(filtered_df[col]):
                    raise ValueError(f"Kolom {col} berubah")

        channels = [
            col for col in raw_df.columns
            if col not in excluded
        ]

        values = filtered_df[channels].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError("Ada nilai NaN atau infinite")

        results.append({
            "file": str(relative),
            "samples": len(filtered_df),
            "channels": len(channels),
            "status": "PASS",
            "reason": ""
        })

    except Exception as error:
        results.append({
            "file": str(relative),
            "status": "ERROR",
            "reason": str(error)
        })

report = pd.DataFrame(results)
report.to_csv(REPORT, index=False)

print("=== VERIFIKASI PYTHON MAF ===")
print(report["status"].value_counts().to_string())
print("Total file diperiksa:", len(report))
print("Lokasi laporan:", REPORT)
