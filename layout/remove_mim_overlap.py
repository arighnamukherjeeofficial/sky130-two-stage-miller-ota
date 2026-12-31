#!/usr/bin/env python3
"""Write ota_pex_nomimc.spice: ota_pex.spice without the parasitic capacitor that Magic extracts
directly across the MIM capacitor (the metal4-over-metal3 overlap of its two plates).

That overlap lies over the MIM plate, so its capacitance is already part of the cap_mim_m3_1
model; keeping it counts the same capacitance twice (about 60 fF on 1.4 pF)."""
import re, sys
src = sys.argv[1] if len(sys.argv) > 1 else 'ota_pex.spice'
dst = sys.argv[2] if len(sys.argv) > 2 else 'ota_pex_nomimc.spice'
out, sub, removed = [], [], []
for line in open(src):
    sub.append(line)
    if line.lower().startswith('.ends'):
        mim = [t for t in (l.split() for l in sub) if t and t[0][0] in 'Xx' and len(t) > 3
               and t[3] in ('sky130_fd_pr__cap_mim_m3_1', 'sky130_fd_pr__cap_mim_m3_2')]   # the PDK device itself
        plates = [{t[1], t[2]} for t in mim]
        for l in sub:
            t = l.split()
            if plates and t and t[0][0] in 'Cc' and len(t) >= 4 and {t[1], t[2]} in plates:
                removed.append(l.strip()); continue
            out.append(l)
        sub = []
out += sub
if not removed:     # the extraction or the netlist format changed: do not silently simulate the wrong netlist
    sys.exit(f'remove_mim_overlap.py: no capacitor across a cap_mim_m3 device found in {src}')
open(dst, 'w').writelines(out)
print(f'{dst}: removed', removed)
