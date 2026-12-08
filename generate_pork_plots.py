
import csv
import re
import shutil
import subprocess
from pathlib import Path

# ==========================================
# KONFIGURASI
# ==========================================

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "07_RESULTS"

OUTPUT = BASE / "05_GNUPLOT" / "PORK"

RAW_DIR = RESULTS / "01_RAW" / "PORK"
PYTHON_DIR = RESULTS / "02_PYTHON_FILTERED" / "PORK"
RUST_DIR = RESULTS / "03_RUST_FILTERED" / "PORK"

DATA_DIR = OUTPUT / "data"
PLOT_DIR = OUTPUT / "plots"
SCRIPT_DIR = OUTPUT / "scripts"

# Membuat folder otomatis
for folder in (DATA_DIR, PLOT_DIR, SCRIPT_DIR):
    folder.mkdir(parents=True, exist_ok=True)


# ==========================================
# MEMBACA FILE CSV
# ==========================================

def read_csv_file(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        lines = [
            line for line in file
            if not line.lstrip().startswith("#")
        ]

    reader = csv.DictReader(lines)
    rows = list(reader)

    if not rows:
        raise ValueError(f"Tidak ada data: {path}")

    return reader.fieldnames, rows


# ==========================================
# VALIDASI DAN PERSIAPAN DATA
# ==========================================

def prepare_data(raw_path, python_path, rust_path, sensor, output_path):

    raw_headers, raw_rows = read_csv_file(raw_path)
    py_headers, py_rows = read_csv_file(python_path)
    rust_headers, rust_rows = read_csv_file(rust_path)

    # Validasi header
    if raw_headers != py_headers or raw_headers != rust_headers:
        raise ValueError("Header ketiga file berbeda")

    # Validasi jumlah baris
    if not (len(raw_rows) == len(py_rows) == len(rust_rows)):
        raise ValueError("Jumlah baris ketiga file berbeda")

    # Validasi sensor
    if sensor not in raw_headers:
        raise ValueError(f"Sensor {sensor} tidak ditemukan")

    # Menentukan kolom indeks waktu
    time_column = (
        "time_s" if "time_s" in raw_headers
        else "sample_index" if "sample_index" in raw_headers
        else None
    )

    if time_column is None:
        raise ValueError("Kolom time_s atau sample_index tidak ditemukan")

    # Menggabungkan data raw, Python MAF, dan Rust MAF
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            time_column,
            "raw",
            "python_maf",
            "rust_maf"
        ])

        for i in range(len(raw_rows)):
            raw = raw_rows[i]
            python = py_rows[i]
            rust = rust_rows[i]

            time_raw = raw[time_column]
            time_py = python[time_column]
            time_rust = rust[time_column]

            if time_raw != time_py or time_raw != time_rust:
                raise ValueError(
                    f"Indeks waktu berbeda pada baris {i + 1}"
                )

            writer.writerow([
                time_raw,
                raw[sensor],
                python[sensor],
                rust[sensor]
            ])


# ==========================================
# MEMBUAT SCRIPT GNUPLOT
# ==========================================

def create_plot_script(data_name, image_name, title, script_path):

    content = f'''
set terminal pngcairo size 1400,800 enhanced font "Arial,12"

set output "{image_name}"

set title "{title}" font ",16"
set xlabel "Time (seconds)"
set ylabel "Sensor Response"

set grid
set border linewidth 1.2
set tics font ",10"
set key outside right center

set datafile separator comma

plot "{data_name}" using 1:2 \\
    with lines linewidth 1.5 title "Raw Signal", \\
     "" using 1:3 \\
    with lines linewidth 2 title "Python MAF", \\
     "" using 1:4 \\
    with lines linewidth 2 title "Rust MAF"

unset output
'''

    script_path.write_text(content, encoding="utf-8")


# ==========================================
# PROSES SELURUH FILE PORK
# ==========================================

def main():

    gnuplot = shutil.which("gnuplot")

    if gnuplot is None:
        raise RuntimeError("GNUPlot tidak ditemukan di PATH")

    raw_files = sorted(RAW_DIR.glob("*.csv"))

    success = 0
    failed = 0

    print("====================================")
    print("   AUTOMATIC PORK VISUALIZATION")
    print("====================================")

    print(f"Jumlah file sampel: {len(raw_files)}")

    if not raw_files:
        raise RuntimeError(f"Tidak ada file CSV di {RAW_DIR}")

    for raw_path in raw_files:

        filename = raw_path.name

        python_path = PYTHON_DIR / filename
        rust_path = RUST_DIR / filename

        if not python_path.exists() or not rust_path.exists():
            print(f"MISSING: {filename}")
            failed += 1
            continue

        try:
            headers, _ = read_csv_file(raw_path)

            # Mengambil seluruh kolom sensor
            sensors = [
                header for header in headers
                if header not in ("time_s", "sample_index")
            ]

            if not sensors:
                raise ValueError("Tidak ada kolom sensor")

            sample_name = raw_path.stem

            for sensor in sensors:

                safe_sensor = re.sub(
                    r"[^A-Za-z0-9_-]",
                    "_",
                    sensor
                )

                data_name = f"{sample_name}_{safe_sensor}.csv"
                image_name = f"{sample_name}_{safe_sensor}.png"
                script_name = f"{sample_name}_{safe_sensor}.plt"

                data_path = DATA_DIR / data_name
                image_path = PLOT_DIR / image_name
                script_path = SCRIPT_DIR / script_name

                # Menyiapkan data per sensor
                prepare_data(
                    raw_path,
                    python_path,
                    rust_path,
                    sensor,
                    data_path
                )

                # Membuat script GNUPlot
                create_plot_script(
                    f"data/{data_name}",
                    f"plots/{image_name}",
                    f"PORK - {sample_name} - {sensor}",
                    script_path
                )

                # Menjalankan GNUPlot
                result = subprocess.run(
                    [gnuplot, str(script_path)],
                    cwd=OUTPUT,
                    capture_output=True,
                    text=True
                )

                if result.returncode != 0:
                    raise RuntimeError(result.stderr)

                if not image_path.exists():
                    raise RuntimeError("File PNG tidak terbentuk")

                success += 1

            print(f"PASS: {filename} ({len(sensors)} sensor)")

        except Exception as error:
            failed += 1
            print(f"FAIL: {filename} -> {error}")

    # ======================================
    # LAPORAN HASIL
    # ======================================

    print("\n====================================")
    print("       HASIL VISUALISASI")
    print("====================================")

    print(f"File sampel : {len(raw_files)}")
    print(f"Grafik jadi : {success}")
    print(f"File gagal  : {failed}")
    print(f"Output      : {OUTPUT}")

    print("====================================")


if __name__ == "__main__":
    main()
