
from pathlib import Path
import csv
import zipfile

ROOT = Path("Datasets/Datasets")

def inspect_text(path):
    print(f"\nFILE: {path.name}")
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if i >= 8:
                    break
                print(line.rstrip()[:250])
    except Exception as e:
        print("Gagal membaca:", e)

def inspect_csv(path):
    print(f"\nCSV: {path.name}")
    try:
        with path.open("r", encoding="utf-8-sig",
                       errors="replace", newline="") as f:
            rows = list(csv.reader(f))[:5]
        for row in rows:
            print(row[:15])
        print("Jumlah kolom sampel:", 
              [len(row) for row in rows])
    except Exception as e:
        print("Gagal membaca:", e)

def inspect_excel(path):
    print(f"\nEXCEL: {path.name}")
    try:
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        for ws in wb.worksheets:
            print(f"\nSheet: {ws.title}")
            print("Dimensi:", ws.max_row, "baris x",
                  ws.max_column, "kolom")
            for row in ws.iter_rows(min_row=1, max_row=5,
                                    values_only=True):
                print(row[:15])
        wb.close()
    except Exception as e:
        print("Gagal membaca Excel:", e)

for folder in sorted(ROOT.iterdir()):
    if not folder.is_dir():
        continue

    print("\n" + "=" * 65)
    print("DATASET:", folder.name)
    print("=" * 65)

    files = list(folder.rglob("*"))

    # Periksa file Excel
    for p in files:
        if p.is_file() and p.suffix.lower() in [".xlsx", ".xls"]:
            inspect_excel(p)

    # Periksa beberapa CSV
    csv_files = [p for p in files
                 if p.is_file() and p.suffix.lower() == ".csv"]
    for p in csv_files[:3]:
        inspect_csv(p)

    # Periksa TXT yang bukan README atau konfigurasi
    txt_files = [
        p for p in files
        if p.is_file()
        and p.suffix.lower() == ".txt"
        and p.name.lower() not in ["readme.txt"]
    ]
    for p in txt_files[:2]:
        inspect_text(p)

    # Periksa daftar isi ZIP tanpa mengekstrak
    for p in files:
        if p.is_file() and p.suffix.lower() == ".zip":
            print(f"\nZIP: {p.name}")
            try:
                with zipfile.ZipFile(p) as z:
                    print("\n".join(z.namelist()[:15]))
            except Exception as e:
                print("Gagal membaca ZIP:", e)

print("\nPEMERIKSAAN SELESAI")
