# export_gds.tcl -- write the final layout as GDSII (ota.gds)
#   magic -dnull -noconsole -rcfile $PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc export_gds.tcl
load ota
# RPM mask hint around R1 (rule rpm.1), set in microns so it is always placed correctly
catch {units internal}
box 100.1um 50.365um 101.4um 57.275um
property MASKHINTS_RPM [box values]
select top cell
puts "Layout size: [box size]"
gds write ota.gds
puts "Wrote ota.gds"
quit -noprompt
