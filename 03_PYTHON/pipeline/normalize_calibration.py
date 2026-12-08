
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import pandas as pd
import numpy as np

# ==================================================
# PATH
# ==================================================

ROOT = Path(__file__).resolve().parents[2]

ZIP_PATH = (
    ROOT
    / "Datasets"
    / "Datasets"
    / "Calibration chemicals selection for electronic noses based on Silhouette coefficient"
    / "data.zip"
)

RAW_OUTPUT = ROOT / "07_RESULTS" / "01_RAW" / "calibration"
META_OUTPUT = ROOT / "07_RESULTS" / "04_METRICS" / "calibration_metadata"
REPORT_OUTPUT = ROOT / "07_RESULTS" / "04_METRICS" / "calibration_reports"

for folder in [RAW_OUTPUT, META_OUTPUT, REPORT_OUTPUT]:
    folder.mkdir(parents=True, exist_ok=True)


# ==================================================
# READ TXT
# ==================================================

def read_source_file(file_bytes):
    """Membaca TXT dengan beberapa kemungkinan encoding."""

    for encoding in ["utf-8", "gb18030", "gbk"]:
        try:
            return pd.read_csv(
                BytesIO(file_bytes),
                sep=r"\s+",
                header=None,
                encoding=encoding,
                engine="python"
            )
        except UnicodeDecodeError:
            continue

    raise ValueError("Encoding file tidak dapat dikenali")


# ==================================================
# NORMALIZATION
# ==================================================

def normalize_file(zip_file, member_name):

    source_group = Path(member_name).parts[-2]
    original_name = Path(member_name).stem

    # Prefix folder agar nama output tidak bertabrakan
    output_name = f"{source_group}__{original_name}"

    df = read_source_file(zip_file.read(member_name))

    if df.shape[1] != 56:
        raise ValueError(
            f"Jumlah kolom tidak sesuai: {df.shape[1]}"
        )

    # --------------------------------------------------
    # Ambil data sensor: kolom sumber 6 sampai 51
    # --------------------------------------------------

    sensor_data = df.iloc[:, 5:51].copy()
    sensor_data.columns = [
        f"channel_{i:02d}" for i in range(1, 47)
    ]

    sensor_data = sensor_data.apply(
        pd.to_numeric, errors="coerce"
    )

    if sensor_data.isna().any().any():
        raise ValueError("Ditemukan nilai sensor non-numerik")

    if not np.isfinite(sensor_data.to_numpy()).all():
        raise ValueError("Ditemukan nilai sensor tidak finite")

    # --------------------------------------------------
    # Ambil timestamp asli
    # --------------------------------------------------

    timestamp_text = (
        df.iloc[:, 2].astype(str).str.strip()
        + " "
        + df.iloc[:, 3].astype(str).str.strip()
    )

    timestamps = pd.to_datetime(
        timestamp_text,
        errors="coerce"
    )

    if timestamps.isna().any():
        raise ValueError("Ada timestamp yang gagal dibaca")

    time_s = (
        timestamps - timestamps.iloc[0]
    ).dt.total_seconds()

    # --------------------------------------------------
    # Validasi ID pencatatan
    # --------------------------------------------------

    record_id = pd.to_numeric(
        df.iloc[:, 0], errors="coerce"
    )

    if record_id.isna().any():
        raise ValueError("ID pencatatan tidak valid")

    id_diff = record_id.diff().dropna()

    id_contiguous = bool((id_diff == 1).all())

    # --------------------------------------------------
    # CSV utama: sample_index + time_s + 46 channel
    # --------------------------------------------------

    output_df = pd.DataFrame({
        "sample_index": np.arange(len(df)),
        "time_s": time_s
    })

    output_df = pd.concat(
        [output_df, sensor_data],
        axis=1
    )

    output_path = RAW_OUTPUT / f"{output_name}.csv"

    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(
            f"# dataset=calibration; "
            f"name={output_name}; "
            f"label=unlabeled; "
            f"fs=1.0\n"
        )

        output_df.to_csv(f, index=False)

    # --------------------------------------------------
    # Metadata pendamping
    # --------------------------------------------------

    metadata = pd.DataFrame({
        "sample_index": np.arange(len(df)),
        "record_id": record_id,
        "timestamp_original": timestamp_text,
        "source_group": source_group,
        "source_col_02": df.iloc[:, 1],
        "source_col_05": df.iloc[:, 4],
        "source_col_52": df.iloc[:, 51],
        "source_col_53": df.iloc[:, 52],
        "source_col_54": df.iloc[:, 53],
        "source_col_55": df.iloc[:, 54],
        "source_col_56": df.iloc[:, 55]
    })

    metadata.to_csv(
        META_OUTPUT / f"{output_name}_metadata.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------
    # Laporan anomali waktu
    # --------------------------------------------------

    time_diff = timestamps.diff().dt.total_seconds().dropna()

    duplicate_count = int((time_diff == 0).sum())
    gap_count = int((time_diff > 1).sum())
    backward_count = int((time_diff < 0).sum())

    return {
        "file": output_name,
        "source_group": source_group,
        "samples": len(df),
        "channels": sensor_data.shape[1],
        "id_contiguous": id_contiguous,
        "duplicate_timestamps": duplicate_count,
        "time_gaps": gap_count,
        "backward_timestamps": backward_count,
        "status": "PASS" if id_contiguous else "WARNING"
    }


# ==================================================
# MAIN
# ==================================================

def main():

    if not ZIP_PATH.exists():
        raise FileNotFoundError(
            f"File ZIP tidak ditemukan: {ZIP_PATH}"
        )

    results = []

    with ZipFile(ZIP_PATH, "r") as zip_file:

        txt_files = [
            name for name in zip_file.namelist()
            if name.startswith("data/dataset/")
            and name.lower().endswith(".txt")
            and not name.endswith("/")
        ]

        print(f"Total file TXT ditemukan: {len(txt_files)}")

        for index, member_name in enumerate(txt_files, start=1):

            try:
                result = normalize_file(zip_file, member_name)
                results.append(result)

                print(
                    f"[{index}/{len(txt_files)}] "
                    f"BERHASIL: {result['file']}"
                )

            except Exception as error:
                results.append({
                    "file": member_name,
                    "source_group": "",
                    "samples": 0,
                    "channels": 0,
                    "id_contiguous": False,
                    "duplicate_timestamps": 0,
                    "time_gaps": 0,
                    "backward_timestamps": 0,
                    "status": "ERROR",
                    "error": str(error)
                })

                print(
                    f"[{index}/{len(txt_files)}] "
                    f"GAGAL: {member_name} | {error}"
                )

    # Simpan laporan
    report = pd.DataFrame(results)

    report.to_csv(
        REPORT_OUTPUT / "calibration_normalization_report.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n========== HASIL NORMALISASI ==========")
    print(f"Total file       : {len(results)}")
    print(f"Berhasil         : {(report['status'] == 'PASS').sum()}")
    print(f"Warning          : {(report['status'] == 'WARNING').sum()}")
    print(f"Gagal            : {(report['status'] == 'ERROR').sum()}")
    print(f"Total sampel     : {report['samples'].sum()}")
    print("\nLaporan tersimpan di:")
    print(REPORT_OUTPUT / "calibration_normalization_report.csv")


if __name__ == "__main__":
    main()
