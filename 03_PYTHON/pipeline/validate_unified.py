
from pathlib import Path
import csv
import math
import re
import sys
from statistics import median

# ============================================================
# KONFIGURASI
# ============================================================

# Lokasi project otomatis berdasarkan lokasi file Python ini
PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_OUTPUT = PROJECT_ROOT / "07_RESULTS" / "01_RAW"
REPORT_DIR = PROJECT_ROOT / "07_RESULTS" / "04_METRICS"
REPORT_FILE = REPORT_DIR / "validation_report.csv"

DATASET_FOLDERS = [
    "beef",
    "pork",
    "nh3h2",
    "explosives",
    "polymer",
    "staircase",
    "calibration",
    "fruit",
]

# Toleransi perbedaan interval sampling terhadap 1/fs
FS_TOLERANCE = 0.05  # 5%

# ============================================================
# FUNGSI BANTU
# ============================================================

def parse_metadata(line):
    """
    Contoh:
    # dataset=pork; name=S000_10; label=S000; fs=0.5
    """
    metadata = {}

    line = line.lstrip("#").strip()

    for item in line.split(";"):
        if "=" not in item:
            continue

        key, value = item.split("=", 1)
        metadata[key.strip().lower()] = value.strip()

    return metadata


def is_valid_fs(value):
    """
    Mengizinkan fs berupa angka positif atau penanda
    seperti NA, unknown, dan irregular.
    """
    if value is None:
        return False

    if value.lower() in {"na", "n/a", "unknown", "irregular", "none"}:
        return True

    try:
        number = float(value)
        return math.isfinite(number) and number > 0
    except ValueError:
        return False


def is_numeric(value):
    """Memeriksa apakah nilai merupakan angka finite."""
    try:
        number = float(value)
        return math.isfinite(number)
    except (ValueError, TypeError):
        return False


def add_error(errors, message):
    errors.append(message)


def add_warning(warnings, message):
    warnings.append(message)


# ============================================================
# VALIDASI SATU FILE CSV
# ============================================================

def validate_file(file_path, expected_dataset):
    errors = []
    warnings = []

    metadata = {}
    header = []
    rows = []

    # --------------------------------------------------------
    # 1. Baca file dan metadata
    # --------------------------------------------------------

    try:
        with open(file_path, "r", encoding="utf-8-sig", newline="") as f:
            lines = f.readlines()
    except Exception as e:
        return {
            "file": str(file_path),
            "dataset": expected_dataset,
            "samples": 0,
            "channels": 0,
            "status": "ERROR",
            "errors": f"Gagal membaca file: {e}",
            "warnings": "",
        }

    metadata_line = None
    csv_lines = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            continue

        if stripped.startswith("#"):
            if metadata_line is None:
                metadata_line = stripped
            continue

        csv_lines.append(line)

    if metadata_line is None:
        add_error(errors, "Metadata tidak ditemukan")
    else:
        metadata = parse_metadata(metadata_line)

    # --------------------------------------------------------
    # 2. Periksa metadata wajib
    # --------------------------------------------------------

    required_metadata = ["dataset", "name", "label", "fs"]

    for key in required_metadata:
        if key not in metadata:
            add_error(errors, f"Metadata '{key}' tidak tersedia")

    if metadata.get("dataset", "").lower() != expected_dataset.lower():
        add_error(
            errors,
            f"Nama dataset metadata tidak sesuai folder: "
            f"{metadata.get('dataset', 'kosong')}"
        )

    if "fs" in metadata and not is_valid_fs(metadata["fs"]):
        add_error(errors, f"Nilai fs tidak valid: {metadata['fs']}")

    # --------------------------------------------------------
    # 3. Periksa header dan struktur CSV
    # --------------------------------------------------------

    if not csv_lines:
        add_error(errors, "Data CSV kosong")
    else:
        reader = csv.reader(csv_lines)

        try:
            header = next(reader)
            header = [col.strip() for col in header]

            for row in reader:
                if not row or all(not cell.strip() for cell in row):
                    continue
                rows.append([cell.strip() for cell in row])

        except Exception as e:
            add_error(errors, f"Format CSV tidak dapat dibaca: {e}")

    if not header:
        add_error(errors, "Header tidak ditemukan")

    if len(header) != len(set(header)):
        add_error(errors, "Terdapat nama kolom duplikat")

    if any(not col for col in header):
        add_error(errors, "Terdapat nama kolom kosong")

    # Kolom pertama harus berupa time_s atau sample_index
    if header and header[0] not in {"time_s", "sample_index"}:
        add_error(
            errors,
            "Kolom pertama harus 'time_s' atau 'sample_index'"
        )

    # --------------------------------------------------------
    # 4. Periksa jumlah kolom dan nilai sensor
    # --------------------------------------------------------

    for row_number, row in enumerate(rows, start=2):
        if len(row) != len(header):
            add_error(
                errors,
                f"Baris {row_number}: jumlah kolom "
                f"{len(row)} tidak sesuai header {len(header)}"
            )
            continue

        for col_number, value in enumerate(row):
            column_name = header[col_number]

            if value == "":
                add_error(
                    errors,
                    f"Baris {row_number}, kolom {column_name}: nilai kosong"
                )
            elif not is_numeric(value):
                add_error(
                    errors,
                    f"Baris {row_number}, kolom {column_name}: "
                    f"nilai bukan angka finite ({value})"
                )

    # --------------------------------------------------------
    # 5. Periksa jumlah sampel
    # --------------------------------------------------------

    if len(rows) == 0:
        add_error(errors, "Tidak ada sampel data")
    elif len(rows) == 1:
        add_warning(
            warnings,
            "Hanya ada satu baris sampel; validasi interval waktu terbatas"
        )

    # --------------------------------------------------------
    # 6. Periksa sumbu waktu
    # --------------------------------------------------------

    time_values = []
    time_column = header[0] if header else None

    if time_column in {"time_s", "sample_index"} and rows:
        for row in rows:
            if len(row) != len(header):
                continue

            try:
                time_values.append(float(row[0]))
            except (ValueError, IndexError):
                pass

    if len(time_values) == len(rows) and len(time_values) > 0:

        if time_column == "time_s":
            # Waktu harus meningkat
            differences = [
                time_values[i] - time_values[i - 1]
                for i in range(1, len(time_values))
            ]

            if any(dt <= 0 for dt in differences):
                add_error(
                    errors,
                    "time_s harus meningkat dan tidak boleh duplikat"
                )

            # ------------------------------------------------
            # 7. Cocokkan interval waktu dengan fs
            # ------------------------------------------------

            fs_text = metadata.get("fs", "").lower()

            if (
                differences
                and is_valid_fs(fs_text)
                and fs_text not in {
                    "na", "n/a", "unknown", "irregular", "none"
                }
            ):
                fs = float(fs_text)
                expected_dt = 1.0 / fs
                median_dt = median(differences)

                relative_error = abs(
                    median_dt - expected_dt
                ) / expected_dt

                if relative_error > FS_TOLERANCE:
                    add_error(
                        errors,
                        f"Interval waktu tidak sesuai fs. "
                        f"Median dt={median_dt:.6g} s, "
                        f"seharusnya sekitar {expected_dt:.6g} s"
                    )

                # Periksa apakah sampling tidak seragam
                if median_dt > 0:
                    deviations = [
                        abs(dt - median_dt) / median_dt
                        for dt in differences
                    ]

                    if max(deviations) > FS_TOLERANCE:
                        add_warning(
                            warnings,
                            "Interval waktu tidak seragam; "
                            "periksa segmentasi sebelum MAF"
                        )

        elif time_column == "sample_index":
            if any(
                time_values[i] <= time_values[i - 1]
                for i in range(1, len(time_values))
            ):
                add_error(
                    errors,
                    "sample_index harus meningkat dan tidak duplikat"
                )

            add_warning(
                warnings,
                "Data menggunakan sample_index, bukan waktu fisik"
            )

    # --------------------------------------------------------
    # 8. Tentukan status akhir
    # --------------------------------------------------------

    if errors:
        status = "ERROR"
    elif warnings:
        status = "WARNING"
    else:
        status = "PASS"

    return {
        "file": str(file_path.relative_to(PROJECT_ROOT)),
        "dataset": expected_dataset,
        "samples": len(rows),
        "channels": max(len(header) - 1, 0),
        "status": status,
        "errors": " | ".join(errors),
        "warnings": " | ".join(warnings),
    }


# ============================================================
# VALIDASI SELURUH DATASET
# ============================================================

def main():

    print("=" * 60)
    print("VALIDASI UNIFIED CSV - E-NOSE")
    print("=" * 60)

    if not RAW_OUTPUT.exists():
        print(f"[ERROR] Folder tidak ditemukan: {RAW_OUTPUT}")
        sys.exit(1)

    results = []

    for dataset in DATASET_FOLDERS:

        dataset_path = RAW_OUTPUT / dataset

        print(f"\nMemeriksa dataset: {dataset}")

        if not dataset_path.exists():
            print("  [ERROR] Folder dataset belum tersedia")

            results.append({
                "file": str(dataset_path.relative_to(PROJECT_ROOT)),
                "dataset": dataset,
                "samples": 0,
                "channels": 0,
                "status": "ERROR",
                "errors": "Folder dataset tidak ditemukan",
                "warnings": "",
            })
            continue

        csv_files = sorted(dataset_path.rglob("*.csv"))

        if not csv_files:
            print("  [ERROR] Tidak ada file CSV")

            results.append({
                "file": str(dataset_path.relative_to(PROJECT_ROOT)),
                "dataset": dataset,
                "samples": 0,
                "channels": 0,
                "status": "ERROR",
                "errors": "Tidak ada file CSV",
                "warnings": "",
            })
            continue

        for file_path in csv_files:
            result = validate_file(file_path, dataset)
            results.append(result)

            print(
                f"  [{result['status']}] "
                f"{file_path.name} | "
                f"{result['samples']} sampel | "
                f"{result['channels']} kanal"
            )

            if result["errors"]:
                print(f"    Error: {result['errors']}")

            if result["warnings"]:
                print(f"    Warning: {result['warnings']}")

    # --------------------------------------------------------
    # Simpan laporan CSV
    # --------------------------------------------------------

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "file",
        "dataset",
        "samples",
        "channels",
        "status",
        "errors",
        "warnings",
    ]

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # --------------------------------------------------------
    # Ringkasan
    # --------------------------------------------------------

    total = len(results)
    passed = sum(r["status"] == "PASS" for r in results)
    warnings = sum(r["status"] == "WARNING" for r in results)
    errors = sum(r["status"] == "ERROR" for r in results)

    print("\n" + "=" * 60)
    print("RINGKASAN VALIDASI")
    print("=" * 60)

    print(f"Total file : {total}")
    print(f"PASS       : {passed}")
    print(f"WARNING    : {warnings}")
    print(f"ERROR      : {errors}")

    print(f"\nLaporan disimpan di:\n{REPORT_FILE}")

    if errors:
        print("\n[HASIL] Masih ada file yang harus diperbaiki.")
        sys.exit(1)

    if warnings:
        print("\n[HASIL] Tidak ada error struktural, "
              "tetapi periksa semua warning.")
    else:
        print("\n[HASIL] Semua file lolos validasi struktural.")


if __name__ == "__main__":
    main()
