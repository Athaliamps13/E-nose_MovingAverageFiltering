
use std::fs;
use std::io::{Cursor, Write};
use std::path::Path;

use csv::{ReaderBuilder, WriterBuilder};
use walkdir::WalkDir;

const WINDOW: usize = 15;
const HALF: isize = 7;

const INPUT_DIR: &str = "../07_RESULTS/02_PYTHON_FILTERED";
const OUTPUT_DIR: &str = "../07_RESULTS/03_RUST_FILTERED";

fn main() {
    println!("====================================");
    println!("       ENOSE RUST MAF FILTER");
    println!("====================================");

    let input_root = Path::new(INPUT_DIR);
    let output_root = Path::new(OUTPUT_DIR);

    if !input_root.exists() {
        eprintln!("Folder input tidak ditemukan!");
        return;
    }

    let mut success = 0usize;
    let mut failed = 0usize;

    for entry in WalkDir::new(input_root)
        .into_iter()
        .filter_map(Result::ok)
    {
        let input_path = entry.path();

        if !input_path.is_file()
            || input_path.extension().and_then(|s| s.to_str()) != Some("csv")
        {
            continue;
        }

        let relative = match input_path.strip_prefix(input_root) {
            Ok(path) => path,
            Err(error) => {
                eprintln!("Path error: {error}");
                failed += 1;
                continue;
            }
        };

        let output_path = output_root.join(relative);

        match process_file(input_path, &output_path) {
            Ok(()) => {
                success += 1;

                if success % 100 == 0 {
                    println!("Berhasil memproses {success} file");
                }
            }
            Err(error) => {
                failed += 1;
                eprintln!("GAGAL {}: {}", relative.display(), error);
            }
        }
    }

    println!("\n====================================");
    println!("       HASIL FILTERING RUST");
    println!("====================================");
    println!("Window MAF : {WINDOW}");
    println!("Berhasil   : {success}");
    println!("Gagal      : {failed}");
    println!("Output     : {}", output_root.display());
    println!("====================================");
}

fn process_file(
    input: &Path,
    output: &Path,
) -> Result<(), Box<dyn std::error::Error>> {

    // Membaca seluruh isi file
    let content = fs::read_to_string(input)?;

    // Mengambil baris metadata yang diawali tanda #
    let metadata_lines: Vec<String> = content
        .lines()
        .filter(|line| {
            line.trim_start_matches('\u{feff}')
                .trim_start()
                .starts_with('#')
        })
        .map(|line| line.to_string())
        .collect();

    // Menghapus baris metadata sebelum parsing CSV
    let csv_content = content
        .lines()
        .filter(|line| {
            !line.trim_start_matches('\u{feff}')
                .trim_start()
                .starts_with('#')
        })
        .collect::<Vec<_>>()
        .join("\n");

    if csv_content.trim().is_empty() {
        return Err("File CSV kosong".into());
    }

    // Membaca CSV tanpa baris metadata
    let mut reader = ReaderBuilder::new()
        .has_headers(true)
        .flexible(false)
        .from_reader(Cursor::new(csv_content));

    let headers = reader.headers()?.clone();

    let mut rows: Vec<Vec<String>> = Vec::new();

    for record in reader.records() {
        let record = record?;

        rows.push(
            record.iter()
                .map(|value| value.to_string())
                .collect()
        );
    }

    if rows.is_empty() {
        return Err("Tidak ada data pada CSV".into());
    }

    // Menentukan kolom sensor
    // sample_index dan time_s tidak difilter
    let signal_columns: Vec<usize> = headers
        .iter()
        .enumerate()
        .filter(|(_, header)| {
            *header != "sample_index" && *header != "time_s"
        })
        .map(|(index, _)| index)
        .collect();

    if signal_columns.is_empty() {
        return Err("Kolom sensor tidak ditemukan".into());
    }

    // Memeriksa jumlah kolom setiap baris
    let mut signals: Vec<Vec<f64>> =
        vec![Vec::with_capacity(rows.len()); signal_columns.len()];

    for row in &rows {
        if row.len() != headers.len() {
            return Err("Jumlah kolom tidak sesuai header".into());
        }

        for (signal_index, &column_index) in
            signal_columns.iter().enumerate()
        {
            let value: f64 = row[column_index].parse()?;

            if !value.is_finite() {
                return Err("Nilai sensor tidak finite".into());
            }

            signals[signal_index].push(value);
        }
    }

    // MAF tahap kedua dengan window 15
    let filtered: Vec<Vec<f64>> = signals
        .iter()
        .map(|signal| moving_average(signal))
        .collect();

    // Memasukkan hasil filtering ke baris data
    for (row_index, row) in rows.iter_mut().enumerate() {
        for (signal_index, &column_index) in
            signal_columns.iter().enumerate()
        {
            row[column_index] =
                format!("{:.15}", filtered[signal_index][row_index]);
        }
    }

    // Membuat folder output jika belum tersedia
    if let Some(parent) = output.parent() {
        fs::create_dir_all(parent)?;
    }

    // Menulis metadata kembali ke file output
    let mut file = fs::File::create(output)?;

    for metadata in &metadata_lines {
        writeln!(file, "{metadata}")?;
    }

    // Menulis header dan data CSV
    let mut writer = WriterBuilder::new()
        .has_headers(false)
        .from_writer(file);

    writer.write_record(&headers)?;

    for row in &rows {
        writer.write_record(row)?;
    }

    writer.flush()?;

    Ok(())
}

// Moving Average Filter (MAF)
// Window = 15
// Half window = 7
// Edge handling = edge replication
fn moving_average(data: &[f64]) -> Vec<f64> {
    let length = data.len();

    if length == 0 {
        return Vec::new();
    }

    let mut result = Vec::with_capacity(length);

    for index in 0..length {
        let mut sum = 0.0;

        for offset in -HALF..=HALF {
            let position = (index as isize + offset)
                .clamp(0, length as isize - 1) as usize;

            sum += data[position];
        }

        result.push(sum / WINDOW as f64);
    }

    result
}
