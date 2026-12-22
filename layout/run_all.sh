#!/bin/bash
# run_all.sh -- schematic netlist, DRC, LVS, parasitic extraction, GDS export, KLayout DRC and
# post-layout simulation. Run inside IIC-OSIC-TOOLS from the layout/ folder:  bash run_all.sh
# Every report is copied into ../results/. The script stops at the first failed check.
set -e -o pipefail
RC=$PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc
SETUP=$PDK_ROOT/sky130A/libs.tech/netgen/sky130A_setup.tcl
RES=../results; mkdir -p $RES
fail() { echo "STOP: $1"; exit 1; }

echo "== 1. Schematic netlist (Xschem)"
( cd ../xschem && mkdir -p out && xschem --rcfile xschemrc -q -n -s -x \
     --tcl "set top_subckt 1; set lvs_netlist 1" -o out ota.sch )

echo "== 2. DRC (Magic, full rule deck, flattened)"
magic -dnull -noconsole -rcfile $RC fix_rpm.tcl
magic -dnull -noconsole -rcfile $RC drc_check.tcl
cp drc_report.txt $RES/drc_report.txt
grep -q "DRC errors in ota (flattened): 0$" drc_report.txt || fail "Magic DRC reports errors (layout/drc_report.txt)"

echo "== 3. Extract + LVS (Netgen)"
magic -dnull -noconsole -rcfile $RC extract_lvs.tcl
netgen -batch lvs "ota_extracted.spice ota" "../xschem/out/ota.spice ota" $SETUP lvs_report.out | tail -5
cp lvs_report.out $RES/lvs_report.out
grep -i "netlists match\|do not match" lvs_report.out | tail -2 | tee $RES/lvs_summary.txt
grep -q "Netlists match uniquely" lvs_report.out && ! grep -qi "do not match" lvs_report.out \
    || fail "LVS mismatch (layout/lvs_report.out)"

echo "== 4. Parasitic extraction (capacitance only)"
magic -dnull -noconsole -rcfile $RC pex.tcl
python3 remove_mim_overlap.py ota_pex.spice ota_pex_nomimc.spice

echo "== 5. GDS export + KLayout DRC on the GDS"
magic -dnull -noconsole -rcfile $RC export_gds.tcl
cp ota.gds ../gds/ota.gds
bash klayout_drc.sh ../gds/ota.gds
cp klayout_drc_summary.txt $RES/
grep -q "violations: 0$" klayout_drc_summary.txt || fail "KLayout DRC reports violations (layout/klayout_drc.lyrdb)"

echo "== 6. Post-layout simulation"
# (a) netlist exactly as extracted; (b) without the plate-overlap capacitor that the MIM model
# already contains (see remove_mim_overlap.py), with the R/C spread corners as well
( cd ../sim && OTA_OUT=results_postlayout OTA_DUT=$PWD/../layout/ota_pex.spice python3 -u char.py --nomc --post ) \
    | tee $RES/postlayout_characterization.log
( cd ../sim && OTA_OUT=results_postlayout_nomimc OTA_DUT=$PWD/../layout/ota_pex_nomimc.spice python3 -u char.py --nomc --post --rc ) \
    | tee $RES/postlayout_nomimc_characterization.log
echo "Done. Reports in results/."
