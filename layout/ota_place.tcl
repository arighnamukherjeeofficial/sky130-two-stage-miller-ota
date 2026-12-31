# =====================================================================
#  ota_place.tcl  --  Step 1 of the layout: generate and place all devices
#  Two-stage Miller OTA, SKY130A, for IIC-OSIC-TOOLS (Magic 8.3.4xx+)
#
#  Run inside the container, from this folder:
#      magic -rcfile $PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc ota_place.tcl
#  (or start "magic" and type:  source ota_place.tcl)
#
#  Result: cell "ota" with all 10 devices placed in a floorplan,
#  each transistor with its own guard ring. Routing is done next
#  (ota_route.tcl), then DRC / LVS / PEX with run_all.sh.
#
#  Generator parameter "w" = width PER FINGER, "nf" = number of fingers,
#  so total W = w * nf  (matches W/nf in the schematic).
# =====================================================================

drc off
# start from a clean slate (remove any earlier placement)
foreach f [glob -nocomplain ota.mag sky130_fd_pr__*.mag] { file delete -force $f }
load ota -silent
snap internal

# helper: place a generated device with its lower-left corner at (x,y) in microns
proc place_dev {gen inst x y params} {
    box position ${x}um ${y}um
    box size 0 0
    set p [dict merge [sky130::${gen}_defaults] $params]
    magic::gencell sky130::$gen $inst {*}$p
    puts "placed $inst ($gen) at $x,$y um"
}

# Common transistor options:
#   guard 1      -> guard ring (substrate tap for NMOS, n-well tap for PMOS)
#   topc 1 botc 0 -> gate contacts only on top side (cleaner routing)
#   full_metal 1 -> metal1 over all source/drain contacts
#   conn_gates 1 -> all gate fingers joined automatically (one gate bar on top)
#   viag* 80     -> metal1 + vias on the guard ring sides (80 % so the corners stay DRC clean)
set fopt {guard 1 topc 1 botc 0 full_metal 1 conn_gates 1 viasrc 100 viadrn 100 viagate 100 viagb 80 viagt 80 viagl 80 viagr 80}

# ---------------- NMOS bottom row (bias + tail + 2nd-stage sink) --------------
#                 gen                        inst  x    y    params
place_dev sky130_fd_pr__nfet_01v8  M8  0    0   [dict merge $fopt {w 2  l 1 nf 2}]
place_dev sky130_fd_pr__nfet_01v8  M5  16   0   [dict merge $fopt {w 2  l 1 nf 4}]
place_dev sky130_fd_pr__nfet_01v8  M7  50   0   [dict merge $fopt {w 2  l 1 nf 20}]

# ---------------- NMOS input pair (mirror-symmetric about x = 12 + half device width) ------------
place_dev sky130_fd_pr__nfet_01v8  M1  0    20  [dict merge $fopt {w 10 l 1 nf 4}]
place_dev sky130_fd_pr__nfet_01v8  M2  24   20  [dict merge $fopt {w 10 l 1 nf 4}]

# ---------------- PMOS top row (mirror load + 2nd-stage driver) ---------------
place_dev sky130_fd_pr__pfet_01v8  M3  0    45  [dict merge $fopt {w 10 l 1 nf 2}]
place_dev sky130_fd_pr__pfet_01v8  M4  24   45  [dict merge $fopt {w 10 l 1 nf 2}]
place_dev sky130_fd_pr__pfet_01v8  M6  50   45  [dict merge $fopt {w 10 l 1 nf 20}]

# ---------------- Compensation network on the right ---------------------------
# Rz: high-resistance poly, 0.35 um wide, 2.35 um long (~3.2 kOhm in the SPICE model)
place_dev sky130_fd_pr__res_high_po_0p35 R1 100 50 {l 2.35 nx 1 guard 1 viagb 80 viagt 80 viagl 80 viagr 80}
# Cc: MIM capacitor metal3/capm, 26.27 x 26.27 um  (~1.40 pF)
place_dev sky130_fd_pr__cap_mim_m3_1     C1 100 0  {w 26.27 l 26.27}

select clear
box 0 0 0 0
# write the top cell AND all generated device cells to disk
writeall force
puts "\n==== Placement done. Cell 'ota' and all device cells saved. ===="
puts "Next: source ota_route.tcl"
drc on
