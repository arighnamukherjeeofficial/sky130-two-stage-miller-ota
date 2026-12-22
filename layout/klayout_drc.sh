#!/bin/bash
# klayout_drc.sh -- independent DRC of the exported GDS with KLayout and the SKY130 deck
# (the Magic DRC checks Magic's own database; this one checks the file that would go to the fab)
GDS=${1:-../gds/ota.gds}
DECK=$(ls $PDK_ROOT/sky130A/libs.tech/klayout/drc/sky130A_mr.drc 2>/dev/null || ls $PDK_ROOT/sky130A/libs.tech/klayout/drc/*.drc 2>/dev/null | head -1)
if [ -z "$DECK" ]; then echo "KLayout DRC deck not found under \$PDK_ROOT/sky130A/libs.tech/klayout/drc"; exit 1; fi
REPORT=$(pwd)/klayout_drc.lyrdb   # absolute path: the deck resolves a relative one next to the GDS
echo "KLayout DRC: $DECK on $GDS"
klayout -b -r "$DECK" -rd input="$GDS" -rd topcell=ota -rd report="$REPORT" \
        -rd feol=true -rd beol=true -rd offgrid=true -rd seal=false -rd floating_met=false -rd thr=2 > klayout_drc.log 2>&1
if [ -f "$REPORT" ]; then N=$(grep -c "<item>" "$REPORT"); else N="? (no report, see layout/klayout_drc.log)"; fi
echo "KLayout DRC violations: $N   (details in layout/klayout_drc.lyrdb, open it in KLayout with Tools > Marker Browser)"
echo "KLayout DRC violations: $N" > klayout_drc_summary.txt
