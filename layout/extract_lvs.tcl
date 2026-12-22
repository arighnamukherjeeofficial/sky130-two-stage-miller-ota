# extract_lvs.tcl -- extract the layout netlist for LVS -> ota_extracted.spice
load ota
select top cell
extract path extfiles
extract all
ext2spice lvs
ext2spice -p extfiles -o ota_extracted.spice
puts "Wrote ota_extracted.spice"
quit -noprompt
