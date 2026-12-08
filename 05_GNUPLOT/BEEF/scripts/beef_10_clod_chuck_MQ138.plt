
set terminal pngcairo size 1400,800 enhanced font "Arial,12"

set output "plots/beef_10_clod_chuck_MQ138.png"

set title "BEEF - beef_10_clod_chuck - MQ138" font ",16"
set xlabel "Time (seconds)"
set ylabel "Sensor Response"

set grid
set border linewidth 1.2
set tics font ",10"
set key outside right center

set datafile separator comma

plot "data/beef_10_clod_chuck_MQ138.csv" using 1:2 \
    with lines linewidth 1.5 title "Raw Signal", \
     "" using 1:3 \
    with lines linewidth 2 title "Python MAF", \
     "" using 1:4 \
    with lines linewidth 2 title "Rust MAF"

unset output
