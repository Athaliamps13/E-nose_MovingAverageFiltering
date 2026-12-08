
import csv
import math
from pathlib import Path
from io import StringIO

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "07_RESULTS" / "02_PYTHON_FILTERED"
RUST_DIR = BASE_DIR / "07_RESULTS" / "03_RUST_FILTERED"

WINDOW = 15
HALF = WINDOW // 2

def read_csv_file(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        lines = file.readlines()

    metadata = [
        line.strip()
        for line in lines
        if line.lstrip().startswith("#")
    ]

    csv_lines = [
        line for line in lines
        if not line.lstrip().startswith("#")
    ]

    reader = csv.reader(StringIO("".join(csv_lines)))
    rows = list(reader)

    if not rows:
        raise ValueError("CSV kosong")

    headers = rows[0]
    data = rows[1:]

    return metadata, headers, data


def moving_average(values):
    result = []

    for i in range(len(values)):
        total = 0.0

        for offset in range(-HALF, HALF + 1):
            position = max(
                0,
                min(len(values) - 1, i + offset)
            )
            total += values[position]

        result.append(total / WINDOW)

    return result


def validate_file(input_path, rust_path):
    metadata_in, headers_in, data_in = read_csv_file(input_path)
    metadata_out, headers_out, data_out = read_csv_file(rust_path)

    if metadata_in != metadata_out:
        raise ValueError("Metadata berubah")

    if headers_in != headers_out:
        raise ValueError("Header berubah")

    if len(data_in) != len(data_out):
        raise ValueError("Jumlah baris berbeda")

    if not data_in:
        raise ValueError("Tidak ada data")

    if any(len(row) != len(headers_in) for row in data_in):
        raise ValueError("Struktur kolom input tidak konsisten")

    if any(len(row) != len(headers_out) for row in data_out):
        raise ValueError("Struktur kolom output tidak konsisten")

    signal_columns = [
        i for i, name in enumerate(headers_in)
        if name not in ("sample_index", "time_s")
    ]

    for column in signal_columns:
        values = [float(row[column]) for row in data_in]
        expected = moving_average(values)

        for row_index, expected_value in enumerate(expected):
            actual_value = float(data_out[row_index][column])

            if not math.isclose(
                expected_value,
                actual_value,
                rel_tol=1e-10,
                abs_tol=1e-10
            ):
                raise ValueError(
                    f"Nilai berbeda pada baris {row_index + 1}, "
                    f"kolom {headers_in[column]}"
                )

    # Memastikan kolom non-sensor tidak berubah
    for column, name in enumerate(headers_in):
        if name in ("sample_index", "time_s"):
            for row_index in range(len(data_in)):
                if data_in[row_index][column] != data_out[row_index][column]:
                    raise ValueError(
                        f"Kolom {name} berubah pada baris {row_index + 1}"
                    )

    return len(data_in), len(signal_columns)


def main():
    input_files = sorted(INPUT_DIR.rglob("*.csv"))

    passed = 0
    failed = 0
    missing = 0
    total_rows = 0
    total_columns = 0

    print("====================================")
    print("       VALIDASI RUST FILTERING")
    print("====================================")

    for input_path in input_files:
        relative = input_path.relative_to(INPUT_DIR)
        rust_path = RUST_DIR / relative

        if not rust_path.exists():
            missing += 1
            print(f"MISSING: {relative}")
            continue

        try:
            rows, columns = validate_file(input_path, rust_path)

            passed += 1
            total_rows += rows
            total_columns += columns

        except Exception as error:
            failed += 1
            print(f"FAIL: {relative} -> {error}")

    print("\n====================================")
    print("       HASIL VALIDASI")
    print("====================================")
    print(f"Total input : {len(input_files)}")
    print(f"PASS        : {passed}")
    print(f"FAIL        : {failed}")
    print(f"MISSING     : {missing}")
    print(f"Total baris : {total_rows}")
    print(f"Kolom sensor/file: bervariasi")
    print("====================================")

    if passed == len(input_files) and failed == 0 and missing == 0:
        print("VALIDASI NUMERIK BERHASIL")
    else:
        print("VALIDASI BELUM SEPENUHNYA BERHASIL")


if __name__ == "__main__":
    main()
