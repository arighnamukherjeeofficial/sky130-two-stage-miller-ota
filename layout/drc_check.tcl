# drc_check.tcl -- full DRC on "ota" (including inside all device cells), writes drc_report.txt
#   magic -dnull -noconsole -rcfile $PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc drc_check.tcl
drc off
load ota
select top cell
flatten ota_drcflat
load ota_drcflat
# RPM mask hint around R1 (1.3 um wide, rule rpm.1), set in microns
catch {units internal}
box 100.1um 50.365um 101.4um 57.275um
property MASKHINTS_RPM [box values]
puts "RPM hint on flattened cell: [property MASKHINTS_RPM]"
select top cell
box values {*}[select bbox]
drc euclidean on
drc style drc(full)
drc on
drc check
drc catchup
set count [drc list count total]
set f [open drc_report.txt w]
puts $f "DRC errors in ota (flattened): $count"
foreach {why boxes} [drc listall why] {
    puts $f "\n$why  ([llength $boxes] places)"
    foreach b [lrange $boxes 0 7] {
        set um {}
        foreach v $b { lappend um [format %.3f [expr {$v * 0.005}]] }
        puts $f "    at $um um"
    }
}
close $f
puts "DRC errors: $count   (details in drc_report.txt)"
quit -noprompt
