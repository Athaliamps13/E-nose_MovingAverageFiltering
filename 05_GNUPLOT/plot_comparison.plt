
# ==========================================
# ENOSE SIGNAL COMPARISON
# Raw vs Python MAF vs Rust MAF
# ==========================================

# Terminal output berupa gambar PNG
set terminal pngcairo size 1400,800 enhanced font "Arial,12"

# Mengatur direktori kerja GNUPlot
cd "C:/Users/Athalia/SPS_ENOSE_PROJECT/05_GNUPLOT"

# Nama file gambar hasil visualisasi
set output "BEEF_MQ135_comparison.png"

# Pengaturan judul dan sumbu
set title "E-Nose Signal Comparison - MQ135\nRaw Signal vs Python MAF vs Rust MAF" font ",16"

set xlabel "Time (seconds)" font ",12"
set ylabel "Sensor Response" font ",12"

# Pengaturan tampilan grafik
set grid
set border linewidth 1.2
set tics font ",10"

# Legenda
set key outside right center
set key font ",11"

# Format data CSV
set datafile separator comma

# Rentang sumbu otomatis
set autoscale

# Plot tiga kondisi sinyal
plot \
    "BEEF_MQ135_comparison.csv" using 1:2 \
        with lines linewidth 1.5 \
        title "Raw Signal", \
    "BEEF_MQ135_comparison.csv" using 1:3 \
        with lines linewidth 2 \
        title "Python MAF (First Filtering)", \
    "BEEF_MQ135_comparison.csv" using 1:4 \
        with lines linewidth 2 \
        title "Rust MAF (Second Filtering)"

# Menutup output
unset output

print "======================================"
print "GNUPlot visualization completed"
print "Output: BEEF_MQ135_comparison.png"
print "======================================"
