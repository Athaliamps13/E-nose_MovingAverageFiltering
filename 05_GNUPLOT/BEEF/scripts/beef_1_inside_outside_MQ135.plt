
set terminal pngcairo size 1400,800 enhanced font "Arial,12"

set output "plots/beef_1_inside_outside_MQ135.png"

set title "BEEF - beef_1_inside_outside - MQ135" font ",16"
set xlabel "Time (seconds)"
set ylabel "Sensor Response"

set grid
set border linewidth 1.2
set tics font ",10"
set key outside right center

set datafile separator comma

plot "data/beef_1_inside_outside_MQ135.csv" using 1:2 \
    with lines linewidth 1.5 title "Raw Signal", \
     "" using 1:3 \
    with lines linewidth 2 title "Python MAF", \
     "" using 1:4 \
    with lines linewidth 2 title "Rust MAF"

unset output
