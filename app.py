
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# =====================================================
# 1. KONFIGURASI
# =====================================================

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "07_RESULTS"

RAW_ROOT = RESULTS / "01_RAW"
PYTHON_ROOT = RESULTS / "02_PYTHON_FILTERED"
RUST_ROOT = RESULTS / "03_RUST_FILTERED"

MAX_PLOT_POINTS = 12000

st.set_page_config(
    page_title="E-Nose Signal Processing Dashboard",
    page_icon="📊",
    layout="wide"
)


# =====================================================
# 2. STYLE DAN JUDUL
# =====================================================

st.title("E-NOSE SIGNAL PROCESSING DASHBOARD")

st.caption(
    "Electronic Nose Dataset | "
    "Python Moving Average Filter | "
    "Rust Moving Average Filter"
)

st.markdown("""
Dashboard ini digunakan untuk mengeksplorasi data mentah,
membandingkan hasil filtering Python dan Rust, serta mengevaluasi
perubahan karakteristik sinyal sensor.
""")

st.divider()


# =====================================================
# 3. MEMBACA DATASET
# =====================================================

def get_dataset_folders():
    if not RAW_ROOT.exists():
        return []

    return sorted([
        folder for folder in RAW_ROOT.iterdir()
        if folder.is_dir()
    ])


def get_csv_files(folder):
    if not folder.exists():
        return []

    return sorted([
        file for file in folder.glob("*.csv")
        if not file.name.startswith("._")
    ])


@st.cache_data(show_spinner=False)
def load_csv(path, modified_time):
    df = pd.read_csv(
        path,
        comment="#",
        encoding="utf-8-sig",
        low_memory=False
    )

    df.columns = [str(col).strip() for col in df.columns]

    return df


def load_dataset_file(path):
    return load_csv(str(path), path.stat().st_mtime)


# =====================================================
# 4. IDENTIFIKASI KOLOM SENSOR
# =====================================================

EXCLUDED_COLUMNS = {
    "time_s",
    "sample_index",
    "timestamp",
    "time",
    "index",
    "label",
    "class",
    "target",
    "gas",
    "gas_a",
    "gas_b"
}


def get_sensor_columns(df):
    sensors = []

    for col in df.columns:
        normalized = str(col).strip().lower()

        if normalized in EXCLUDED_COLUMNS:
            continue

        if normalized.startswith("unnamed"):
            continue

        values = pd.to_numeric(df[col], errors="coerce")

        if values.notna().any():
            sensors.append(col)

    return sensors


def get_x_values(df):
    if "time_s" in df.columns:
        x = pd.to_numeric(df["time_s"], errors="coerce")
        return x, "Time (seconds)"

    if "sample_index" in df.columns:
        x = pd.to_numeric(df["sample_index"], errors="coerce")
        return x, "Sample Index"

    return pd.Series(np.arange(len(df))), "Sample Index"


# =====================================================
# 5. MENYIAPKAN DATA PERBANDINGAN
# =====================================================

def prepare_comparison(raw, python, rust, sensor):

    frames = [raw]

    if python is not None:
        frames.append(python)

    if rust is not None:
        frames.append(rust)

    min_length = min(len(df) for df in frames)

    result = pd.DataFrame()

    x, x_label = get_x_values(raw)
    result["x"] = x.iloc[:min_length].reset_index(drop=True)

    result["raw"] = pd.to_numeric(
        raw[sensor].iloc[:min_length],
        errors="coerce"
    ).reset_index(drop=True)

    if python is not None and sensor in python.columns:
        result["python_maf"] = pd.to_numeric(
            python[sensor].iloc[:min_length],
            errors="coerce"
        ).reset_index(drop=True)

    if rust is not None and sensor in rust.columns:
        result["rust_maf"] = pd.to_numeric(
            rust[sensor].iloc[:min_length],
            errors="coerce"
        ).reset_index(drop=True)

    result = result.replace([np.inf, -np.inf], np.nan)
    result = result.dropna(subset=["x", "raw"])

    return result, x_label, min_length


# =====================================================
# 6. DOWNSAMPLING UNTUK VISUALISASI
# =====================================================

def reduce_plot_points(df):
    if len(df) <= MAX_PLOT_POINTS:
        return df

    step = int(np.ceil(len(df) / MAX_PLOT_POINTS))

    return df.iloc[::step].copy()


# =====================================================
# 7. METRIK EVALUASI
# =====================================================

def calculate_metrics(df):

    metrics = {}

    raw = df["raw"].dropna()

    metrics["Raw"] = {
        "Jumlah data": len(raw),
        "Mean": raw.mean(),
        "Standard Deviation": raw.std(),
    }

    for column, name in [
        ("python_maf", "Python MAF"),
        ("rust_maf", "Rust MAF")
    ]:

        if column not in df.columns:
            continue

        comparison = df[["raw", column]].dropna()

        if comparison.empty:
            continue

        raw_values = comparison["raw"].to_numpy()
        filtered_values = comparison[column].to_numpy()

        raw_std = np.std(raw_values, ddof=1)
        filtered_std = np.std(filtered_values, ddof=1)

        std_change = np.nan

        if raw_std != 0:
            std_change = (
                (raw_std - filtered_std) / raw_std
            ) * 100

        rmse = np.sqrt(
            np.mean((raw_values - filtered_values) ** 2)
        )

        metrics[name] = {
            "Jumlah data": len(comparison),
            "Mean": np.mean(filtered_values),
            "Standard Deviation": filtered_std,
            "Perubahan Std (%)": std_change,
            "RMSE terhadap Raw": rmse
        }

    if "python_maf" in df.columns and "rust_maf" in df.columns:

        comparison = df[
            ["python_maf", "rust_maf"]
        ].dropna()

        if not comparison.empty:

            difference = (
                comparison["python_maf"].to_numpy()
                - comparison["rust_maf"].to_numpy()
            )

            metrics["Python vs Rust"] = {
                "RMSE": np.sqrt(np.mean(difference ** 2)),
                "MAE": np.mean(np.abs(difference))
            }

    return metrics


# =====================================================
# 8. MEMILIH DATASET
# =====================================================

dataset_folders = get_dataset_folders()

if not dataset_folders:
    st.error(
        "Folder dataset tidak ditemukan. "
        "Pastikan folder 07_RESULTS/01_RAW tersedia."
    )
    st.stop()


st.sidebar.title("DATA EXPLORER")

dataset_names = [folder.name for folder in dataset_folders]

selected_dataset = st.sidebar.selectbox(
    "Pilih Dataset",
    dataset_names
)

raw_dir = RAW_ROOT / selected_dataset
python_dir = PYTHON_ROOT / selected_dataset
rust_dir = RUST_ROOT / selected_dataset

raw_files = get_csv_files(raw_dir)

if not raw_files:
    st.error("Tidak ada file CSV pada dataset ini.")
    st.stop()


# =====================================================
# 9. RINGKASAN STATUS DATASET
# =====================================================

python_files = get_csv_files(python_dir)
rust_files = get_csv_files(rust_dir)

raw_names = {file.name for file in raw_files}
python_names = {file.name for file in python_files}
rust_names = {file.name for file in rust_files}

python_count = len(raw_names & python_names)
rust_count = len(raw_names & rust_names)

st.sidebar.divider()

st.sidebar.subheader("Status Dataset")

st.sidebar.write(f"Raw: {len(raw_files)} file")
st.sidebar.write(f"Python MAF: {python_count} file")
st.sidebar.write(f"Rust MAF: {rust_count} file")

st.sidebar.caption(
    "File yang tidak memiliki hasil filtering "
    "tetap dapat dieksplorasi dari data RAW."
)


# =====================================================
# 10. MEMILIH FILE SAMPEL
# =====================================================

file_names = [file.name for file in raw_files]

selected_file = st.sidebar.selectbox(
    "Pilih File Sampel",
    file_names
)

raw_path = raw_dir / selected_file
python_path = python_dir / selected_file
rust_path = rust_dir / selected_file


# =====================================================
# 11. MEMBACA RAW DAN HASIL FILTERING
# =====================================================

try:
    raw_df = load_dataset_file(raw_path)

    python_df = (
        load_dataset_file(python_path)
        if python_path.exists()
        else None
    )

    rust_df = (
        load_dataset_file(rust_path)
        if rust_path.exists()
        else None
    )

except Exception as error:
    st.error(f"Gagal membaca file: {error}")
    st.stop()


raw_sensors = get_sensor_columns(raw_df)

if not raw_sensors:
    st.error("Kolom sensor numerik tidak ditemukan.")
    st.stop()


available_sensors = raw_sensors.copy()

if python_df is not None:
    available_sensors = [
        sensor for sensor in available_sensors
        if sensor in python_df.columns
    ]

if rust_df is not None:
    available_sensors = [
        sensor for sensor in available_sensors
        if sensor in rust_df.columns
    ]

# Jika hasil filtering tidak memiliki semua sensor,
# tetap tampilkan sensor dari RAW.
if not available_sensors:
    available_sensors = raw_sensors


selected_sensor = st.sidebar.selectbox(
    "Pilih Sensor",
    available_sensors
)


# =====================================================
# 12. MEMBUAT TAB DASHBOARD
# =====================================================

tab_overview, tab_visualization, tab_evaluation, tab_information = st.tabs([
    "Overview",
    "Signal Visualization",
    "Filtering Evaluation",
    "Dataset Information"
])


# =====================================================
# TAB 1: OVERVIEW
# =====================================================

with tab_overview:

    st.subheader("Dataset Processing Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Dataset", len(dataset_folders))
    col2.metric("Raw Files", len(raw_files))
    col3.metric("Python Processed", python_count)
    col4.metric("Rust Processed", rust_count)

    st.divider()

    overview_data = []

    for folder in dataset_folders:

        name = folder.name

        raw_count = len(get_csv_files(RAW_ROOT / name))
        py_count = len(get_csv_files(PYTHON_ROOT / name))
        rs_count = len(get_csv_files(RUST_ROOT / name))

        overview_data.append({
            "Dataset": name,
            "Raw Files": raw_count,
            "Python MAF": py_count,
            "Rust MAF": rs_count,
            "Belum Ada Rust": max(raw_count - rs_count, 0)
        })

    overview_df = pd.DataFrame(overview_data)

    st.dataframe(
        overview_df,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Processing Pipeline")

    st.markdown("""
    **Tahapan pengolahan sinyal:**

    1. Raw Dataset: data sensor asli.
    2. Python MAF: filtering pertama menggunakan Moving Average Filter.
    3. Rust MAF: filtering kedua menggunakan hasil Python MAF.
    4. Dashboard: eksplorasi dan evaluasi hasil pengolahan.
    """)

    st.info(
        "Dataset yang tidak memiliki hasil MAF, seperti dataset "
        "yang dilewati pada tahap filtering, tetap ditampilkan "
        "dalam ringkasan dan dapat dieksplorasi melalui data RAW."
    )


# =====================================================
# TAB 2: SIGNAL VISUALIZATION
# =====================================================

with tab_visualization:

    st.subheader("Interactive Sensor Signal")

    st.write(f"Dataset: **{selected_dataset}**")
    st.write(f"File: **{selected_file}**")
    st.write(f"Sensor: **{selected_sensor}**")

    try:
        comparison_df, x_label, original_length = prepare_comparison(
            raw_df,
            python_df,
            rust_df,
            selected_sensor
        )

        plot_df = reduce_plot_points(comparison_df)

        def make_signal_figure(data, column, title, color, show_legend=False):
            fig = go.Figure()

            if column in data.columns:
                fig.add_trace(go.Scatter(
                    x=data["x"],
                    y=data[column],
                    mode="lines",
                    name=title,
                    line=dict(width=1.7, color=color)
                ))

            fig.update_layout(
                title=title,
                xaxis_title=x_label,
                yaxis_title="Sensor Response",
                template="plotly_white",
                hovermode="x unified",
                height=350,
                showlegend=show_legend,
                margin=dict(l=35, r=25, t=55, b=40)
            )
            return fig

        # -------------------------------------------------
        # BARIS 1: COMPARISON (RAW + PYTHON + RUST)
        # -------------------------------------------------
        st.markdown("### 1. Comparison: Raw vs Python MAF vs Rust MAF")

        comparison_fig = go.Figure()

        comparison_fig.add_trace(go.Scatter(
            x=plot_df["x"],
            y=plot_df["raw"],
            mode="lines",
            name="Raw Signal",
            line=dict(width=1.4, color="#E69F00")
        ))

        if "python_maf" in plot_df.columns:
            comparison_fig.add_trace(go.Scatter(
                x=plot_df["x"],
                y=plot_df["python_maf"],
                mode="lines",
                name="Python MAF",
                line=dict(width=1.8, color="#0072B2")
            ))

        if "rust_maf" in plot_df.columns:
            comparison_fig.add_trace(go.Scatter(
                x=plot_df["x"],
                y=plot_df["rust_maf"],
                mode="lines",
                name="Rust MAF",
                line=dict(width=1.8, color="#009E73")
            ))

        comparison_fig.update_layout(
            title=f"Signal Comparison - {selected_sensor}",
            xaxis_title=x_label,
            yaxis_title="Sensor Response",
            template="plotly_white",
            hovermode="x unified",
            height=480,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )

        st.plotly_chart(
            comparison_fig,
            use_container_width=True
        )

        # -------------------------------------------------
        # BARIS 2: RAW SIGNAL
        # -------------------------------------------------
        st.markdown("### 2. Raw Signal")

        raw_fig = make_signal_figure(
            plot_df, "raw", "Raw Signal", "#E69F00"
        )
        st.plotly_chart(raw_fig, use_container_width=True)

        # -------------------------------------------------
        # BARIS 3: RUST MAF DAN PYTHON MAF
        # -------------------------------------------------
        st.markdown("### 3. Hasil Filtering")

        rust_col, python_col = st.columns(2)

        with rust_col:
            st.markdown("**Rust MAF (Filtering Tahap Kedua)**")
            if "rust_maf" in plot_df.columns:
                rust_fig = make_signal_figure(
                    plot_df, "rust_maf", "Rust MAF", "#009E73"
                )
                st.plotly_chart(rust_fig, use_container_width=True)
            else:
                st.info("Hasil Rust MAF tidak tersedia untuk file ini.")

        with python_col:
            st.markdown("**Python MAF (Filtering Tahap Pertama)**")
            if "python_maf" in plot_df.columns:
                python_fig = make_signal_figure(
                    plot_df, "python_maf", "Python MAF", "#0072B2"
                )
                st.plotly_chart(python_fig, use_container_width=True)
            else:
                st.info("Hasil Python MAF tidak tersedia untuk file ini.")

        st.caption(
            f"Jumlah data asli: {original_length:,} | "
            f"Titik yang ditampilkan: {len(plot_df):,}"
        )

        if python_df is None:
            st.warning(
                "Hasil Python MAF tidak tersedia untuk file ini. "
                "Visualisasi hanya menampilkan data RAW."
            )
        elif rust_df is None:
            st.warning(
                "Hasil Rust MAF tidak tersedia untuk file ini. "
                "Visualisasi menampilkan RAW dan Python MAF."
            )

    except Exception as error:
        st.error(f"Gagal membuat grafik: {error}")


# =====================================================
# TAB 3: FILTERING EVALUATION
# =====================================================

with tab_evaluation:

    st.subheader("Filtering Performance Evaluation")

    try:

        comparison_df, _, _ = prepare_comparison(
            raw_df,
            python_df,
            rust_df,
            selected_sensor
        )

        metrics = calculate_metrics(comparison_df)

        if len(metrics) == 1:

            st.warning(
                "Belum tersedia hasil filtering untuk evaluasi "
                "pada file dan sensor ini."
            )

        else:

            metric_rows = []

            for stage, values in metrics.items():

                for metric_name, value in values.items():

                    metric_rows.append({
                        "Tahap": stage,
                        "Parameter": metric_name,
                        "Nilai": value
                    })

            metric_df = pd.DataFrame(metric_rows)

            st.dataframe(
                metric_df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            st.markdown("""
            **Interpretasi metrik:**

            - Mean: nilai rata-rata respons sensor.
            - Standard Deviation: tingkat variasi data.
            - Perubahan Std (%): perubahan standar deviasi setelah filtering
              dibandingkan dengan Raw.
            - RMSE terhadap Raw: besarnya perbedaan sinyal hasil filtering
              terhadap sinyal mentah.
            - RMSE dan MAE Python vs Rust: perbedaan hasil kedua implementasi.
            
            Catatan: RMSE terhadap Raw bukan error terhadap nilai sensor
            ideal atau ground truth. Penurunan standar deviasi juga tidak
            otomatis membuktikan kualitas sinyal lebih baik.
            """)

    except Exception as error:
        st.error(f"Gagal menghitung evaluasi: {error}")


# =====================================================
# TAB 4: DATASET INFORMATION
# =====================================================

with tab_information:

    st.subheader("Dataset Information")

    col1, col2, col3 = st.columns(3)

    col1.metric("Jumlah Baris RAW", f"{len(raw_df):,}")
    col2.metric("Jumlah Kolom RAW", len(raw_df.columns))
    col3.metric("Jumlah Sensor", len(raw_sensors))

    st.divider()

    st.markdown("**Daftar kolom RAW**")

    st.write(list(raw_df.columns))

    st.markdown("**Preview data RAW**")

    st.dataframe(
        raw_df.head(20),
        use_container_width=True
    )

    st.divider()

    st.markdown("**Status file pengolahan**")

    status_data = {
        "Tahapan": [
            "Raw Dataset",
            "Python MAF",
            "Rust MAF"
        ],
        "Ketersediaan": [
            "Tersedia",
            "Tersedia" if python_df is not None else "Tidak tersedia",
            "Tersedia" if rust_df is not None else "Tidak tersedia"
        ],
        "Jumlah Baris": [
            len(raw_df),
            len(python_df) if python_df is not None else 0,
            len(rust_df) if rust_df is not None else 0
        ]
    }

    st.dataframe(
        pd.DataFrame(status_data),
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "E-Nose Signal Processing Project | "
    "Python MAF + Rust MAF + Interactive Dashboard"
)
