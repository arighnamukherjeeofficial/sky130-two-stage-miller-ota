v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {sky130_fd_pr/pfet_01v8.sym} 240 80 0 1 {name=M3 L=1 W=20 nf=2 mult=1 ad=2.9 as=5.8 pd=20.58 ps=41.16 nrd=0.0145 nrs=0.0145 sa=0 sb=0 sd=0 spiceprefix=X model=pfet_01v8}
C {sky130_fd_pr/pfet_01v8.sym} 460 80 0 0 {name=M4 L=1 W=20 nf=2 mult=1 ad=2.9 as=5.8 pd=20.58 ps=41.16 nrd=0.0145 nrs=0.0145 sa=0 sb=0 sd=0 spiceprefix=X model=pfet_01v8}
C {sky130_fd_pr/pfet_01v8.sym} 660 80 0 0 {name=M6 L=1 W=200 nf=20 mult=1 ad=29 as=31.9 pd=205.8 ps=226.4 nrd=0.00145 nrs=0.00145 sa=0 sb=0 sd=0 spiceprefix=X model=pfet_01v8}
C {sky130_fd_pr/nfet_01v8.sym} 200 230 0 0 {name=M1 L=1 W=40 nf=4 mult=1 ad=5.8 as=8.7 pd=41.16 ps=61.74 nrd=0.00725 nrs=0.00725 sa=0 sb=0 sd=0 spiceprefix=X model=nfet_01v8}
C {sky130_fd_pr/nfet_01v8.sym} 500 230 0 1 {name=M2 L=1 W=40 nf=4 mult=1 ad=5.8 as=8.7 pd=41.16 ps=61.74 nrd=0.00725 nrs=0.00725 sa=0 sb=0 sd=0 spiceprefix=X model=nfet_01v8}
C {sky130_fd_pr/nfet_01v8.sym} 300 350 0 0 {name=M5 L=1 W=8 nf=4 mult=1 ad=1.16 as=1.74 pd=9.16 ps=13.74 nrd=0.03625 nrs=0.03625 sa=0 sb=0 sd=0 spiceprefix=X model=nfet_01v8}
C {sky130_fd_pr/nfet_01v8.sym} 120 350 0 1 {name=M8 L=1 W=4 nf=2 mult=1 ad=0.58 as=1.16 pd=4.58 ps=9.16 nrd=0.0725 nrs=0.0725 sa=0 sb=0 sd=0 spiceprefix=X model=nfet_01v8}
C {sky130_fd_pr/nfet_01v8.sym} 660 350 0 0 {name=M7 L=1 W=40 nf=20 mult=1 ad=5.8 as=6.38 pd=45.8 ps=50.38 nrd=0.00725 nrs=0.00725 sa=0 sb=0 sd=0 spiceprefix=X model=nfet_01v8}
C {sky130_fd_pr/res_high_po_0p35.sym} 600 200 0 0 {name=R1 L=2.35 model=res_high_po_0p35 spiceprefix=X mult=1}
C {sky130_fd_pr/cap_mim_m3_1.sym} 600 290 0 0 {name=C1 model=cap_mim_m3_1 W=26.27 L=26.27 MF=1 spiceprefix=X}
C {devices/iopin.sym} 40 20 0 1 {name=p1 lab=vdd}
N 40 20 220 20 {lab=vdd}
N 220 20 480 20 {lab=vdd}
N 480 20 680 20 {lab=vdd}
N 220 20 220 50 {}
N 480 20 480 50 {}
N 680 20 680 50 {}
C {devices/iopin.sym} 40 440 0 1 {name=p2 lab=vss}
N 40 440 100 440 {lab=vss}
N 100 440 320 440 {lab=vss}
N 320 440 680 440 {lab=vss}
N 100 380 100 440 {}
N 320 380 320 440 {}
N 680 380 680 440 {}
N 260 80 300 80 {lab=n1}
N 300 80 440 80 {lab=n1}
N 300 80 300 140 {}
N 220 110 220 140 {}
N 220 140 220 200 {}
N 220 140 300 140 {}
N 480 110 480 140 {lab=n2}
N 480 140 480 200 {lab=n2}
N 220 260 220 290 {lab=tail}
N 220 290 320 290 {lab=tail}
N 320 290 370 290 {lab=tail}
N 370 290 480 290 {lab=tail}
N 480 260 480 290 {}
N 320 290 320 320 {}
C {devices/ipin.sym} 140 230 0 0 {name=p3 lab=vinn}
N 140 230 180 230 {}
C {devices/ipin.sym} 530 260 0 1 {name=p4 lab=vinp}
N 520 230 530 230 {}
N 530 230 530 260 {}
C {devices/iopin.sym} 40 300 0 1 {name=p5 lab=ibias}
N 40 300 100 300 {lab=ibias}
N 100 300 160 300 {lab=ibias}
N 100 300 100 320 {}
N 160 300 160 350 {}
N 140 350 160 350 {}
N 160 350 280 350 {}
N 160 350 160 410 {}
N 160 410 640 410 {}
N 640 410 640 350 {}
N 480 140 540 140 {}
N 540 140 600 140 {}
N 600 140 600 80 {}
N 600 80 640 80 {}
N 600 140 600 170 {}
N 600 230 600 245 {lab=nz}
N 600 245 600 260 {lab=nz}
N 600 320 680 320 {}
N 680 110 680 290 {lab=vout}
N 680 290 680 320 {lab=vout}
N 680 290 780 290 {}
C {devices/opin.sym} 780 290 0 0 {name=p6 lab=vout}
C {devices/lab_pin.sym} 220 80 2 0 {name=l7 sig_type=std_logic lab=vdd}
C {devices/lab_pin.sym} 480 80 2 0 {name=l8 sig_type=std_logic lab=vdd}
C {devices/lab_pin.sym} 680 80 2 0 {name=l9 sig_type=std_logic lab=vdd}
C {devices/lab_pin.sym} 220 230 2 0 {name=l10 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 480 230 2 0 {name=l11 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 320 350 2 0 {name=l12 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 100 350 0 0 {name=l13 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 680 350 2 0 {name=l14 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 580 200 0 0 {name=l15 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 300 140 2 0 {name=l16 sig_type=std_logic lab=n1}
C {devices/lab_pin.sym} 540 140 0 0 {name=l17 sig_type=std_logic lab=n2}
C {devices/lab_pin.sym} 370 290 0 0 {name=l18 sig_type=std_logic lab=tail}
C {devices/lab_pin.sym} 600 245 2 0 {name=l19 sig_type=std_logic lab=nz}
T {Two-stage Miller OTA  (SKY130, VDD = 1.8 V, Ibias = 10 uA in, CL = 2 pF)} 40 -60 0 0 0.4 0.4 {}
