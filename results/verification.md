# Verification summary (final layout)

Design: two-stage Miller OTA, SKY130, C<sub>c</sub> = 1.40 pF (cap_mim_m3_1, 26.27 × 26.27 µm), R<sub>z</sub> = 3.30 kΩ at 27 °C (res_high_po_0p35, L = 2.35 µm).
Layout: 130.6 × 61.3 µm (0.0080 mm²), GDS in [`gds/ota.gds`](../gds/ota.gds).

## Physical verification

| Check | Tool | Result | File |
|---|---|---|---|
| DRC, full rule deck, flattened | Magic `drc(full)` | **0 errors** | [`drc_report.txt`](drc_report.txt) |
| DRC on the exported GDS | KLayout, `sky130A_mr.drc` (FEOL, BEOL, off-grid) | **0 violations** | [`klayout_drc_summary.txt`](klayout_drc_summary.txt), [`klayout_drc.log`](klayout_drc.log), [`../layout/klayout_drc.lyrdb`](../layout/klayout_drc.lyrdb) |
| LVS | Netgen, layout vs. Xschem netlist | **Circuits match uniquely** | [`lvs_report.out`](lvs_report.out), [`lvs_summary.txt`](lvs_summary.txt) |
| Device extraction | Magic | 8 device cells, 6 pins | [`../layout/ota_extracted.spice`](../layout/ota_extracted.spice) |
| Parasitic extraction | Magic, **capacitance only** (no wiring resistance) | 203 capacitors, 0 resistors | [`../layout/ota_pex.spice`](../layout/ota_pex.spice) |
| Corrected post-layout netlist | [`remove_mim_overlap.py`](../layout/remove_mim_overlap.py) | removes the 60.3 fF plate-overlap capacitor across the MIM, already contained in the cap_mim_m3_1 model | [`../layout/ota_pex_nomimc.spice`](../layout/ota_pex_nomimc.spice) |

Reproduce with `cd layout && bash run_all.sh` inside IIC-OSIC-TOOLS (`sak-pdk sky130A`). The script stops at the first DRC error, LVS mismatch or KLayout violation.

## Electrical verification

Logs: [`schematic_characterization.log`](schematic_characterization.log), [`postlayout_nomimc_characterization.log`](postlayout_nomimc_characterization.log) (corrected), [`postlayout_characterization.log`](postlayout_characterization.log) (as extracted).
Data: [`../sim/results/summary.json`](../sim/results/summary.json), [`../sim/results_postlayout_nomimc/summary.json`](../sim/results_postlayout_nomimc/summary.json), [`../sim/results_postlayout/summary.json`](../sim/results_postlayout/summary.json).

### Typical (TT, 27 °C, 1.8 V, C<sub>L</sub> = 2 pF)

| Parameter | Schematic | Post-layout (corrected) | Post-layout (as extracted) |
|---|---|---|---|
| DC gain | 83.2 dB | 83.2 dB | 83.2 dB |
| Unity-gain frequency | 25.5 MHz | 24.8 MHz | 24.0 MHz |
| Phase margin | 75.8° | 73.2° | 75.2° |
| Gain margin | 12.9 dB | 13.2 dB | 13.3 dB |
| Slew rate, rise / fall (0.8 → 1.1 V) | 11.9 / 11.8 V/µs | 11.8 / 11.5 V/µs | 11.3 / 11.0 V/µs |
| 0.1 % settling, rise / fall | 57 / 56 ns | 52 / 54 ns | 59 / 58 ns |
| PSRR+ / PSRR− at 1 kHz | 81.4 / 79.0 dB | 81.4 / 79.0 dB | 81.3 / 79.0 dB |
| Input noise at 1 kHz / 1 MHz | 216 / 21.9 nV/√Hz | 216 / 21.9 nV/√Hz | 216 / 22.0 nV/√Hz |
| Follower output noise, 1 Hz – 1 GHz | 290 µV<sub>rms</sub> | 285 µV<sub>rms</sub> | 282 µV<sub>rms</sub> |
| Output swing | 0.16 – 1.66 V | 0.16 – 1.66 V | 0.16 – 1.66 V |
| Systematic input offset | −7.8 µV | −7.8 µV | −7.8 µV |
| Power | 234 µW | 234 µW | 234 µW |

### Corners

| Sweep | Runs | Result |
|---|---|---|
| PVT, schematic (5 process × 3 T × 3 VDD) | 45 | PM 73.7 – 78.7°, UGF 18.7 – 34.4 MHz, minimum gain 72.8 dB |
| PVT, post-layout corrected | 45 | PM 71.1 – 76.1°, UGF 18.2 – 33.1 MHz, minimum gain 72.8 dB |
| PVT, post-layout as extracted | 45 | PM 73.1 – 78.3°, UGF 17.6 – 32.1 MHz |
| PVT × R<sub>z</sub> (2.70 / 3.30 / 3.91 kΩ) × C<sub>c</sub> (1.23 / 1.40 / 1.58 pF), VDD 1.62 / 1.98 V, schematic | 270 | worst PM 64.2° (R<sub>z</sub> high, C<sub>c</sub> low, SF, −40 °C, 1.98 V); worst UGF 16.1 MHz (R<sub>z</sub> low, C<sub>c</sub> high, FS, 125 °C, 1.62 V) |
| Same, post-layout corrected | 270 | worst PM **62.0°** (R<sub>z</sub> low, C<sub>c</sub> low, SF, 27 °C, 1.62 V); worst UGF **15.8 MHz** (R<sub>z</sub> low, C<sub>c</sub> high, FS, 125 °C, 1.62 V) |
| Same, post-layout corrected, at the input-range edges: 0.80 V (VDD 1.62 / 1.8 / 1.98 V) and 1.05 V (VDD 1.8 / 1.98 V), the three critical R/C combinations | 225 | worst UGF **15.1 MHz** (0.80 V; R<sub>z</sub> low, C<sub>c</sub> high, FS, 125 °C, 1.62 V); worst PM **61.1°** (1.05 V; R<sub>z</sub> high, C<sub>c</sub> low, SF, −40 °C, 1.8 V) — [log](postlayout_nomimc_input_edges.log) |
| Monte Carlo (tt_mm, mismatch) | 200 | offset mean 0.06 mV (standard error 0.14 mV), σ = 1.94 mV |
| Input common-mode range, TT 27 °C 1.8 V | 53 | 0.75 – 1.175 V (saturation, gain within 6 dB and UGF within 10 %) |
| Input common-mode range, 15 process/temperature corners | 30 × 27 | 0.80 – 1.05 V at 1.8 V; 0.80 – 0.90 V at 1.62 V (no corner failed) |

Targets (gain > 70 dB, UGF > 15 MHz, PM > 60°, P < 300 µW) are met in all 900 corner runs. Over the full input range the worst post-layout margins are 1.1° of phase margin and 0.1 MHz of bandwidth.

### Analysis checks (TT, 27 °C, 1.8 V, schematic)

| Check | Result |
|---|---|
| Poles | 1.6 kHz; 51.8 ± j48.9 MHz (complex pair); 67.6 MHz; 113 MHz (mirror); 322 MHz |
| Zeros | 43.5 MHz (compensation, LHP); 70.5 MHz; 264 ± j43 MHz; 340 MHz and 658 MHz (RHP) |
| Mirror node | C<sub>n1</sub> = 181 fF, g = 127 µS, p<sub>3</sub> = 112 MHz; PM 75.8° → 81.6° with C<sub>n1</sub> cancelled |
| Lowest-gain corner (SF, −40 °C, 1.62 V) | M2: V<sub>DS</sub> 117 mV vs V<sub>DS,sat</sub> 49 mV, g<sub>ds</sub> 6.29 µS (1.38 µS typical); M5: 250 vs 103 mV. Gain 72.8 dB at V<sub>CM</sub> = 0.9 V, 79.7 dB at 0.8 V |
| R<sub>z</sub> vs temperature | 3.28 / 3.30 / 3.40 kΩ at −40 / 27 / 125 °C |

## Known limitations

- Thin margins at the worst post-layout corners: 61.1° phase margin and 15.1 MHz UGF (at the input-range edges) against targets of 60° and 15 MHz. Bandwidth is the tighter limit, so a larger C<sub>c</sub> would not help; more g<sub>m6</sub> and g<sub>m1</sub> would.
- Input common-mode range is narrow at VDD = 1.62 V (0.80 – 0.90 V over all corners); a low-threshold or PMOS input pair is future work.
- The 10 µA bias current is an ideal source; an on-chip bias generator is future work.
- Offset (σ = 1.94 mV) is from device mismatch models only; the input pair and mirror are mirror-symmetric but not common-centroid and have no dummies, so silicon offset may be larger.
- No CMRR is reported: with perfectly matched devices it is not meaningful.
- Parasitic extraction is capacitance only; wiring resistance was not extracted or simulated.
