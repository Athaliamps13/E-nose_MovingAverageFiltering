
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd


# ============================================================
# KONFIGURASI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "Datasets" / "Datasets"

OUTPUT_ROOT = PROJECT_ROOT / "07_RESULTS" / "01_RAW" / "pork"
AUX_ROOT = PROJECT_ROOT / "07_RESULTS" / "04_METRICS" / "pork_environment"

FS = 0.5
TS = 1 / FS

MQ_COLUMNS = [
    "MQ2", "MQ4", "MQ6", "MQ9",
    "MQ135", "MQ136", "MQ137", "MQ138"
]

ENV_COLUMNS = ["Temperature", "Humidity"]

ALL_COLUMNS = MQ_COLUMNS + ENV_COLUMNS


# ============================================================
# FUNGSI BANTU
# ============================================================

def find_pork_folder():
    candidates = [
        p for p in SOURCE_ROOT.iterdir()
        if p.is_dir()
        and "pork adulteration" in p.name.lower()
    ]

    if len(candidates) != 1:
        raise RuntimeError(
            "Folder Pork tidak ditemukan atau ditemukan lebih dari satu.\n"
            f"Kandidat: {candidates}"
        )

    return candidates[0]


def find_csv_files(folder):
    files = []

    for path in folder.rglob("*.csv"):
        # Lewati file metadata macOS.
        if path.name.startswith("._"):
            continue

        # Lewati file hasil normalisasi jika berada di dalam source.
        if "07_RESULTS" in path.parts:
            continue

        # Hanya file dengan pola Sxxx_angka.csv.
        if re.fullmatch(r"S\d{3}_\d+\.csv", path.name, re.IGNORECASE):
            files.append(path)

    return sorted(files)


def read_pork_file(path):
    df = pd.read_csv(
        path,
        header=None,
        encoding="utf-8-sig"
    )

    if df.shape[1] != 10:
        raise ValueError(
            f"{path.name}: ditemukan {df.shape[1]} kolom, "
            "seharusnya 10 kolom."
        )

    df.columns = ALL_COLUMNS

    for column in ALL_COLUMNS:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    values = df[ALL_COLUMNS].to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError(
            f"{path.name}: terdapat nilai kosong atau non-finite."
        )

    if len(df) < 2:
        raise ValueError(
            f"{path.name}: jumlah sampel kurang dari 2."
        )

    return df


def normalize_file(path):
    df = read_pork_file(path)

    # Kode label berasal dari nama asli, misalnya S000_10.csv.
    label = path.stem.split("_")[0].upper()
    recording_name = path.stem

    # Setiap sampel berjarak 2 detik.
    time_s = np.arange(len(df), dtype=float) * TS

    # Unified CSV: waktu + 8 kanal MQ.
    unified = pd.DataFrame({"time_s": time_s})

    for column in MQ_COLUMNS:
        unified[column] = df[column].to_numpy(dtype=float)

    metadata = (
        f"# dataset=pork; "
        f"name={recording_name}; "
        f"label={label}; "
        f"fs={FS}"
    )

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_ROOT / f"{recording_name}.csv"

    with output_file.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        file.write(metadata + "\n")
        unified.to_csv(file, index=False)

    # Suhu dan kelembapan disimpan terpisah.
    environment = pd.DataFrame({
        "sample_index": np.arange(len(df)),
        "time_s": time_s,
        "Temperature": df["Temperature"],
        "Humidity": df["Humidity"]
    })

    AUX_ROOT.mkdir(parents=True, exist_ok=True)

    environment_file = AUX_ROOT / f"{recording_name}_environment.csv"
    environment.to_csv(environment_file, index=False)

    return len(df), output_file


# ============================================================
# PROGRAM UTAMA
# ============================================================

def main():
    print("=" * 60)
    print("NORMALISASI DATASET PORK")
    print("=" * 60)

    folder = find_pork_folder()
    files = find_csv_files(folder)

    print("Folder sumber :", folder)
    print("Jumlah file   :", len(files))

    if not files:
        raise RuntimeError("Tidak ditemukan file CSV Pork.")

    success = 0
    failed = 0
    sample_counts = {}

    for index, path in enumerate(files, start=1):
        try:
            count, output = normalize_file(path)

            sample_counts[count] = sample_counts.get(count, 0) + 1
            success += 1

            if index <= 5 or index == len(files):
                print(
                    f"[PASS] {path.name} | "
                    f"{count} sampel | {output.name}"
                )

        except Exception as error:
            failed += 1
            print(f"[ERROR] {path.name}: {error}")

    print("\n" + "=" * 60)
    print("RINGKASAN NORMALISASI PORK")
    print("=" * 60)

    print("Total file :", len(files))
    print("Berhasil   :", success)
    print("Gagal      :", failed)

    print("\nDistribusi jumlah sampel:")
    for count, total in sorted(sample_counts.items()):
        print(f"{count} sampel : {total} file")

    print("\nUnified CSV :", OUTPUT_ROOT)
    print("Lingkungan  :", AUX_ROOT)

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\n[ERROR]", error)
        sys.exit(1)
