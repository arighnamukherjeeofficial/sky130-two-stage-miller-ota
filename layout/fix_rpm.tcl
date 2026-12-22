# fix_rpm.tcl -- widen the RPM implant around R1 to 1.3 um (rule rpm.1 >= 1.27 um)
# with a Magic mask hint on the top cell. The box is given in microns and Magic
# converts it to its own internal units, so the hint always lands in the right place.
#   x 100.100 .. 101.400 um,  y 50.365 .. 57.275 um
load ota
catch {units internal}
box 100.1um 50.365um 101.4um 57.275um
property MASKHINTS_RPM [box values]
puts "RPM mask hint set to [property MASKHINTS_RPM] (box = [box values])"
save ota
quit -noprompt
