
from pathlib import Path
import pandas as pd
import numpy as np
import re

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_ROOT = (
    PROJECT_ROOT
    / "Datasets"
    / "Datasets"
    / "MOS-Based Gas and NIR Spectral Sensors Data for Quality Analysis of Fruits and Vegetables"
)

OUTPUT_ROOT = PROJECT_ROOT / "07_RESULTS" / "01_RAW" / "fruit"
METADATA_ROOT = PROJECT_ROOT / "07_RESULTS" / "04_METRICS" / "fruit_metadata"

OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
METADATA_ROOT.mkdir(parents=True, exist_ok=True)


def safe_name(value):
    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def normalize_file(file_path):
    df = pd.read_csv(file_path)

    required_columns = {"value", "created_at"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {file_path}"
        )

    # Ambil kolom label, termasuk variasi nama level
    label_column = next(
        (c for c in ["label", "level"] if c in df.columns),
        None
    )

    if label_column:
        labels = df[label_column].fillna("unknown").astype(str)
        labels = labels.replace("", "unknown")
    else:
        labels = pd.Series(
            ["unknown"] * len(df),
            index=df.index
        )

    # Pisahkan ID sampel dan nilai sensor
    split_value = df["value"].astype(str).str.split(
        ":", n=1, expand=True
    )

    if split_value.shape[1] != 2:
        raise ValueError(
            f"Format value tidak sesuai: {file_path}"
        )

    sample_ids = split_value[0].str.strip()
    raw_values = split_value[1].str.split(",")

    # Konversi seluruh nilai sensor ke numerik
    values = []

    for row in raw_values:
        converted = [float(x.strip()) for x in row]
        values.append(converted)

    channel_counts = {len(row) for row in values}

    if len(channel_counts) != 1:
        raise ValueError(
            f"Jumlah kanal tidak konsisten: {file_path}"
        )

    channel_count = channel_counts.pop()

    sensor_data = np.asarray(values, dtype=float)

    if not np.isfinite(sensor_data).all():
        raise ValueError(
            f"Ditemukan nilai non-finite: {file_path}"
        )

    # Konversi timestamp ke UTC
    timestamps = pd.to_datetime(
        df["created_at"],
        utc=True,
        errors="coerce"
    )

    if timestamps.isna().any():
        raise ValueError(
            f"Timestamp tidak valid: {file_path}"
        )

    # Waktu relatif terhadap pengukuran pertama
    time_s = (
        timestamps - timestamps.iloc[0]
    ).dt.total_seconds()

    # Nama dataset dan sensor
    relative_path = file_path.relative_to(SOURCE_ROOT)

    category = relative_path.parts[0].lower()
    commodity = safe_name(relative_path.parts[1])

    sensor_name = safe_name(
        file_path.stem.replace(f"-{commodity}", "")
    )

    dataset_name = f"{commodity}_{sensor_name}"

    # Nama kanal
    channel_columns = [
        f"channel_{i:02d}"
        for i in range(1, channel_count + 1)
    ]

    # Data sensor
    output_df = pd.DataFrame(
        sensor_data,
        columns=channel_columns
    )

    output_df.insert(
        0, "time_s", time_s.to_numpy()
    )

    output_df.insert(
        0, "sample_index", np.arange(len(df))
    )

    # File output sensor
    output_folder = OUTPUT_ROOT / commodity
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / f"{dataset_name}.csv"

    with output_file.open("w", encoding="utf-8", newline="") as f:
        f.write(
            f"# dataset=fruit; name={dataset_name}; "
            f"label=per_sample; fs=irregular\n"
        )

        output_df.to_csv(f, index=False)

    # Metadata pendamping
    metadata_df = pd.DataFrame({
        "sample_index": np.arange(len(df)),
        "sample_id": sample_ids,
        "label": labels,
        "source_category": category,
        "timestamp_utc": timestamps.astype(str)
    })

    metadata_file = (
        METADATA_ROOT / f"{dataset_name}_metadata.csv"
    )

    metadata_df.to_csv(metadata_file, index=False)

    return {
        "dataset": dataset_name,
        "samples": len(df),
        "channels": channel_count,
        "labels": labels.nunique(),
        "output": str(output_file)
    }


def main():
    files = sorted(SOURCE_ROOT.rglob("*.csv"))

    print("=== NORMALISASI DATASET FRUIT ===")
    print("Total file ditemukan:", len(files))

    results = []
    errors = []

    for file_path in files:
        try:
            result = normalize_file(file_path)
            results.append(result)

            print(
                f"PASS | {result['dataset']} | "
                f"{result['samples']} samples | "
                f"{result['channels']} channels"
            )

        except Exception as error:
            errors.append((str(file_path), str(error)))
            print(f"ERROR | {file_path.name} | {error}")

    report = pd.DataFrame(results)

    report_file = (
        METADATA_ROOT / "fruit_normalization_report.csv"
    )

    report.to_csv(report_file, index=False)

    print("\n=== HASIL NORMALISASI ===")
    print("Berhasil:", len(results))
    print("Gagal:", len(errors))
    print("Total kanal:", report["channels"].sum() if len(report) else 0)
    print("Total sampel:", report["samples"].sum() if len(report) else 0)
    print("Report:", report_file)

    if errors:
        print("\n=== DAFTAR ERROR ===")
        for filename, message in errors:
            print(filename, ":", message)


if __name__ == "__main__":
    main()
