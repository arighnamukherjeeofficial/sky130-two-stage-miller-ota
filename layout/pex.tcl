# pex.tcl -- parasitic capacitance extraction (C only, no wiring resistance) -> ota_pex.spice
# The routing is short and wide (met1/met2 0.125 ohm/sq, met3/met4 0.047 ohm/sq), so wiring
# resistance is not extracted. Every coupling and ground capacitance is kept (cthresh 0).
load ota
select top cell
extract path extfiles
extract do local
extract all
ext2spice lvs
ext2spice cthresh 0
ext2spice -p extfiles -o ota_pex.spice
puts "Wrote ota_pex.spice"
quit -noprompt
