from pathlib import Path
import pandas as pd
import numpy as np

root = Path(
    "Datasets/Datasets/MOS-Based Gas and NIR Spectral Sensors Data for Quality Analysis of Fruits and Vegetables"
)

print("=== AUDIT DETAIL DATASET FRUIT ===")

for file in sorted(root.rglob("*.csv")):
    df = pd.read_csv(file)

    # Kolom label dapat bernama label atau level
    label_col = next(
        (c for c in ["label", "level"] if c in df.columns),
        None
    )

    # Pecah value menjadi identitas sampel dan nilai sensor
    parsed = df["value"].astype(str).str.split(":", n=1, expand=True)

    if parsed.shape[1] == 2:
        sample_id = parsed[0].str.strip()
        raw_values = parsed[1].str.split(",")
        channel_counts = raw_values.map(len)

        numeric_values = []
        invalid = 0

        for values in raw_values:
            try:
                numeric_values.append([float(x) for x in values])
            except (ValueError, TypeError):
                invalid += 1
    else:
        sample_id = pd.Series(dtype=str)
        channel_counts = pd.Series(dtype=int)
        invalid = len(df)

    timestamps = pd.to_datetime(
        df["created_at"], utc=True, errors="coerce"
    )
    time_valid = timestamps.notna().sum()
    intervals = timestamps.dropna().diff().dt.total_seconds()

    duplicate_times = int(intervals.eq(0).sum())
    backward_times = int(intervals.lt(0).sum())

    print(f"\nFILE: {file.relative_to(root)}")
    print(f"Rows: {len(df)}")
    print(f"Value channel counts: {sorted(channel_counts.unique().tolist()) if len(channel_counts) else 'N/A'}")
    print(f"Invalid value rows: {invalid}")
    print(f"Sample IDs: {sample_id.nunique() if len(sample_id) else 'N/A'}")
    print(f"Sample ID examples: {sample_id.drop_duplicates().head(5).tolist() if len(sample_id) else 'N/A'}")
    print(f"Label column: {label_col}")
    print(f"Label values: {df[label_col].value_counts(dropna=False).to_dict() if label_col else 'MISSING'}")
    print(f"Valid timestamps: {time_valid}/{len(df)}")
    print(f"Duplicate timestamp intervals: {duplicate_times}")
    print(f"Backward timestamp intervals: {backward_times}")
    print(f"Timestamp interval median (s): {intervals.median() if len(intervals) else 'N/A'}")
