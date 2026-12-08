
from pathlib import Path
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_ROOT = PROJECT_ROOT / "07_RESULTS" / "01_RAW"
OUTPUT_ROOT = PROJECT_ROOT / "07_RESULTS" / "02_PYTHON_FILTERED"
REPORT_ROOT = PROJECT_ROOT / "07_RESULTS" / "04_METRICS"

WINDOW_SIZE = 15
HALF_WINDOW = WINDOW_SIZE // 2

# Dataset yang belum difilter karena bukan deret waktu biasa
SKIP_DATASETS = {"staircase"}


def moving_average_filter(data):
    """
    Centered MAF dengan edge replication.
    Jumlah sampel output sama dengan jumlah sampel input.
    """
    padded = np.pad(
        data,
        ((HALF_WINDOW, HALF_WINDOW), (0, 0)),
        mode="edge"
    )

    cumulative = np.vstack([
        np.zeros((1, data.shape[1])),
        np.cumsum(padded, axis=0)
    ])

    filtered = (
        cumulative[WINDOW_SIZE:] -
        cumulative[:-WINDOW_SIZE]
    ) / WINDOW_SIZE

    return filtered


def process_file(input_file):
    relative_path = input_file.relative_to(INPUT_ROOT)

    dataset_name = relative_path.parts[0].lower()

    # Baca metadata awal
    with input_file.open("r", encoding="utf-8-sig") as f:
        metadata_line = f.readline().strip()

    if not metadata_line.startswith("#"):
        raise ValueError("Metadata tidak ditemukan")

    # Baca data CSV tanpa baris metadata
    df = pd.read_csv(input_file, comment="#")

    if df.empty:
        raise ValueError("Data CSV kosong")

    # Kolom yang bukan kanal sensor
    excluded_columns = {
        "sample_index",
        "time_s"
    }

    signal_columns = [
        col for col in df.columns
        if col not in excluded_columns
    ]

    if not signal_columns:
        raise ValueError("Kanal sensor tidak ditemukan")

    # Pastikan seluruh kanal sensor numerik
    signals = df[signal_columns].apply(
        pd.to_numeric,
        errors="raise"
    ).to_numpy(dtype=float)

    if not np.isfinite(signals).all():
        raise ValueError("Ditemukan nilai NaN atau infinite")

    if len(signals) < WINDOW_SIZE:
        raise ValueError("Jumlah sampel kurang dari ukuran window")

    # Proses MAF
    filtered_signals = moving_average_filter(signals)

    # Salin data agar indeks waktu dan metadata tidak berubah
    output_df = df.copy()

    output_df[signal_columns] = filtered_signals

    # Simpan sesuai struktur folder sumber
    output_file = OUTPUT_ROOT / relative_path
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as f:
        f.write(metadata_line + "\n")
        output_df.to_csv(f, index=False)

    return {
        "dataset": dataset_name,
        "file": str(relative_path),
        "samples": len(df),
        "channels": len(signal_columns),
        "window_size": WINDOW_SIZE,
        "status": "PASS"
    }


def main():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    results = []
    errors = []
    skipped = []

    files = sorted(INPUT_ROOT.rglob("*.csv"))

    print("=== PYTHON MOVING AVERAGE FILTER ===")
    print("Window size:", WINDOW_SIZE)
    print("Total file ditemukan:", len(files))

    for input_file in files:
        relative_path = input_file.relative_to(INPUT_ROOT)
        dataset_name = relative_path.parts[0].lower()

        if dataset_name in SKIP_DATASETS:
            skipped.append({
                "dataset": dataset_name,
                "file": str(relative_path),
                "status": "SKIPPED",
                "reason": "Bukan deret waktu biasa"
            })
            continue

        try:
            result = process_file(input_file)
            results.append(result)

            print(
                f"PASS | {result['dataset']} | "
                f"{result['samples']} samples | "
                f"{result['channels']} channels"
            )

        except Exception as error:
            errors.append({
                "dataset": dataset_name,
                "file": str(relative_path),
                "status": "ERROR",
                "reason": str(error)
            })

            print(f"ERROR | {relative_path} | {error}")

    # Gabungkan laporan
    report = pd.DataFrame(results)

    if skipped:
        skipped_df = pd.DataFrame(skipped)
        report = pd.concat(
            [report, skipped_df],
            ignore_index=True,
            sort=False
        )

    if errors:
        error_df = pd.DataFrame(errors)
        report = pd.concat(
            [report, error_df],
            ignore_index=True,
            sort=False
        )

    report_file = REPORT_ROOT / "python_maf_report.csv"
    report.to_csv(report_file, index=False)

    print("\n=== RINGKASAN PYTHON MAF ===")
    print("Berhasil:", len(results))
    print("Dilewati:", len(skipped))
    print("Gagal:", len(errors))
    print("Laporan:", report_file)

    if errors:
        raise SystemExit("Filtering selesai dengan error.")


if __name__ == "__main__":
    main()
