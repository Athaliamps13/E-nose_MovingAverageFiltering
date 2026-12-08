
# ==========================================
# ENOSE - SIGNAL FILTERING COMPARISON
# RAW vs PYTHON MAF vs RUST MAF
# Dataset: PORK S075_2
# Sensor: MQ2
# ==========================================

reset

# CSV configuration
set datafile separator comma
set datafile commentschars "#"

# Output configuration
set terminal pngcairo size 1400,800 enhanced font "Arial,11"
set output "../07_RESULTS/05_PLOTS/COMPARISON/PORK_S075_2_MQ2.png"

# Graph title and labels
set title "E-Nose Signal Filtering Comparison - PORK S075_2 (MQ2)"
set xlabel "Time (s)"
set ylabel "MQ2 Sensor Response"

# Graph appearance
set grid
set border linewidth 1.2
set tics out
set key outside right center
set autoscale

# Plot comparison
plot \
    "../07_RESULTS/01_RAW/PORK/S075_2.csv" every ::1 using 1:2 \
        with lines linewidth 1 title "Raw", \
    "../07_RESULTS/02_PYTHON_FILTERED/PORK/S075_2.csv" every ::1 using 1:2 \
        with lines linewidth 2 title "Python MAF (1st pass)", \
    "../07_RESULTS/03_RUST_FILTERED/PORK/S075_2.csv" every ::1 using 1:2 \
        with lines linewidth 2 title "Rust MAF (2nd pass)"

set output

print "Grafik berhasil dibuat!"
