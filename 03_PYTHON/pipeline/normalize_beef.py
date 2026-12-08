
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
OUTPUT_ROOT = PROJECT_ROOT / "07_RESULTS" / "01_RAW" / "beef"
TARGET_ROOT = PROJECT_ROOT / "07_RESULTS" / "04_METRICS" / "beef_targets"

SENSOR_COLUMNS = [
    "MQ135",
    "MQ136",
    "MQ137",
    "MQ138",
    "MQ2",
    "MQ3",
    "MQ4",
    "MQ5",
    "MQ6",
    "MQ8",
    "MQ9",
]

REQUIRED_COLUMNS = ["Minute", "TVC", "Label"] + SENSOR_COLUMNS

# Dataset Beef menggunakan sumbu waktu dalam menit.
FS = 1 / 60


# ============================================================
# FUNGSI BANTU
# ============================================================

def safe_filename(text):
    """Mengubah nama sheet menjadi nama file yang aman."""
    text = str(text).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def find_beef_workbook():
    """Mencari workbook Excel dataset Beef."""
    candidates = []

    for path in SOURCE_ROOT.rglob("*.xlsx"):
        if path.name.startswith("~$"):
            continue

        if "beef" in path.name.lower():
            candidates.append(path)

    if not candidates:
        raise FileNotFoundError(
            "Workbook Beef tidak ditemukan di: "
            f"{SOURCE_ROOT}"
        )

    if len(candidates) > 1:
        print("Ditemukan beberapa workbook yang namanya mengandung 'beef':")
        for item in candidates:
            print(" -", item)

        raise RuntimeError(
            "Ada lebih dari satu kandidat workbook. "
            "Periksa nama file dan tentukan workbook yang benar."
        )

    return candidates[0]


def check_numeric_columns(df, sheet_name):
    """Memastikan kolom waktu dan sensor dapat dibaca sebagai angka."""
    columns = ["Minute"] + SENSOR_COLUMNS

    for column in columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

        if df[column].isna().any():
            count = int(df[column].isna().sum())
            raise ValueError(
                f"Sheet '{sheet_name}': kolom {column} "
                f"memiliki {count} nilai kosong/non-numerik."
            )

        if not np.isfinite(df[column].to_numpy(dtype=float)).all():
            raise ValueError(
                f"Sheet '{sheet_name}': kolom {column} "
                "mengandung nilai tidak finite."
            )


def write_unified_csv(df, sheet_name):
    """Menyimpan satu sheet menjadi satu unified CSV."""
    slug = safe_filename(sheet_name)
    output_file = OUTPUT_ROOT / f"beef_{slug}.csv"

    # Konversi menit ke detik.
    time_s = df["Minute"].to_numpy(dtype=float) * 60

    # Waktu harus meningkat secara ketat.
    if len(time_s) < 2:
        raise ValueError(
            f"Sheet '{sheet_name}' hanya memiliki kurang dari 2 sampel."
        )

    if np.any(np.diff(time_s) <= 0):
        raise ValueError(
            f"Sheet '{sheet_name}': waktu tidak meningkat secara ketat."
        )

    # Hanya kanal sensor yang masuk ke unified CSV.
    output_df = pd.DataFrame({
        "time_s": time_s
    })

    for column in SENSOR_COLUMNS:
        output_df[column] = df[column].to_numpy(dtype=float)

    # Metadata mengikuti format unified CSV modul.
    metadata = (
        f"# dataset=beef; "
        f"name={slug}; "
        f"label={slug}; "
        f"fs={FS:.12f}"
    )

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", encoding="utf-8", newline="") as file:
        file.write(metadata + "\n")
        output_df.to_csv(file, index=False)

    # Simpan target/label terpisah agar tidak ikut difilter MAF.
    target_df = pd.DataFrame({
        "sample_index": np.arange(len(df)),
        "time_s": time_s,
        "TVC": df["TVC"],
        "Label": df["Label"],
    })

    TARGET_ROOT.mkdir(parents=True, exist_ok=True)

    target_file = TARGET_ROOT / f"beef_{slug}_targets.csv"
    target_df.to_csv(target_file, index=False)

    return output_file, target_file


# ============================================================
# PROSES UTAMA
# ============================================================

def main():
    print("=" * 60)
    print("NORMALISASI DATASET BEEF")
    print("=" * 60)

    print("\nLokasi dataset:")
    print(SOURCE_ROOT)

    if not SOURCE_ROOT.exists():
        raise FileNotFoundError(
            "Folder dataset asli tidak ditemukan. "
            "Periksa lokasi Datasets/Datasets."
        )

    workbook = find_beef_workbook()

    print("\nWorkbook ditemukan:")
    print(workbook)

    excel = pd.ExcelFile(workbook)

    print("\nJumlah sheet:", len(excel.sheet_names))

    success = 0

    for sheet_name in excel.sheet_names:
        print("\nMemproses sheet:", sheet_name)

        df = pd.read_excel(
            workbook,
            sheet_name=sheet_name
        )

        # Rapikan nama kolom.
        df.columns = [str(column).strip() for column in df.columns]

        missing = [
            column for column in REQUIRED_COLUMNS
            if column not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Sheet '{sheet_name}' kehilangan kolom: {missing}"
            )

        check_numeric_columns(df, sheet_name)

        csv_file, target_file = write_unified_csv(
            df,
            sheet_name
        )

        print("  Jumlah sampel :", len(df))
        print("  Kanal sensor  :", len(SENSOR_COLUMNS))
        print("  Unified CSV   :", csv_file.name)
        print("  Target CSV    :", target_file.name)

        success += 1

    print("\n" + "=" * 60)
    print("NORMALISASI BEEF SELESAI")
    print("=" * 60)
    print("Workbook :", workbook.name)
    print("Sheet    :", len(excel.sheet_names))
    print("Berhasil :", success)
    print("Output   :", OUTPUT_ROOT)
    print("Target   :", TARGET_ROOT)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\n[ERROR]", error)
        sys.exit(1)
