v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {ota.sym} 300 0 0 0 {name=x1}
C {devices/lab_pin.sym} 220 -40 0 0 {name=l101 sig_type=std_logic lab=vinp}
C {devices/lab_pin.sym} 220 40 0 0 {name=l102 sig_type=std_logic lab=vinn}
C {devices/lab_pin.sym} 400 0 2 0 {name=l103 sig_type=std_logic lab=vout}
C {devices/lab_pin.sym} 300 -80 0 0 {name=l104 sig_type=std_logic lab=vdd}
C {devices/lab_pin.sym} 300 80 0 0 {name=l105 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 280 80 0 0 {name=l106 sig_type=std_logic lab=ib}
C {devices/code_shown.sym} -400 -250 0 0 {name=SIM only_toplevel=false value=".lib /foss/pdks/sky130A/libs.tech/ngspice/sky130.lib.spice tt
Vdd vdd 0 1.8
Vss vss 0 0
Ib vdd ib 10u
Vin vinp 0 dc 0.9 ac 1
Lfb vout vinn 1G
Cfb vinn 0 1
CL vout 0 2p
.control
save all
op
show m
ac dec 40 1 1e10
let A=db(v(vout))
let ph=180/pi*cph(v(vout))
meas ac a0 find A at=10
meas ac ugf when A=0
meas ac phu find ph when A=0
let pm = 180+phu
print pm
plot A
plot ph
.endc"}
