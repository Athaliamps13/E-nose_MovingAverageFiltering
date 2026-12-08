from pathlib import Path
import pandas as pd

root = Path(
    "Datasets/Datasets/MOS-Based Gas and NIR Spectral Sensors Data for Quality Analysis of Fruits and Vegetables"
)

files = sorted(root.rglob("*.csv"))

print("TOTAL FILE:", len(files))

print("\n=== STRUKTUR SELURUH DATASET ===")
for file in files:
    try:
        df = pd.read_csv(file)
        relative = file.relative_to(root)
        print(
            f"{relative} | rows={len(df)} | cols={len(df.columns)} "
            f"| columns={list(df.columns)}"
        )
    except Exception as e:
        print(f"ERROR: {file.name} -> {e}")

print("\n=== CONTOH ISI 8 FILE ===")
examples = [
    "Dataset/Fruits/Apple/as7263-nir-apple.csv",
    "Dataset/Fruits/Apple/mq135-gas-apple.csv",
    "Dataset/Fruits/Apple/mq4-gas-apple.csv",
    "Dataset/Fruits/Apple/tgs2602-gas-apple.csv",
    "Dataset/Vegetables/Tomato/as7263-nir-tomato.csv",
    "Dataset/Vegetables/Tomato/mq135-gas-tomato.csv",
    "Dataset/Vegetables/Tomato/mq4-gas-tomato.csv",
    "Dataset/Vegetables/Tomato/tgs2602-gas-tomato.csv",
]

for relative in examples:
    file = root / relative
    print(f"\n--- {relative} ---")
    df = pd.read_csv(file)
    print(df.head(5).to_string(index=False))
    print("Data types:")
    print(df.dtypes.to_string())
