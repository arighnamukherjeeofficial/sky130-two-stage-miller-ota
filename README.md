# Two-Stage Miller OTA in SkyWater SKY130

**Schematic → simulation → layout → DRC → LVS → parasitic extraction → post-layout verification → GDS**, using only open-source tools and the open SkyWater 130 nm PDK.

![Process](https://img.shields.io/badge/process-SkyWater%20SKY130-2557d6) ![DRC](https://img.shields.io/badge/DRC%20(Magic%20%2B%20KLayout)-0%20errors-1f9d63) ![LVS](https://img.shields.io/badge/LVS-match-1f9d63) ![Corners](https://img.shields.io/badge/corner%20runs-900%2F900%20pass-1f9d63) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

**[Project page (3D layout and live simulation)](https://arighnamukherjeeofficial.github.io/sky130-two-stage-miller-ota/)** · **[Paper (PDF)](paper/paper.pdf)** · **[GDS](gds/ota.gds)** · **[Verification summary](results/verification.md)**

![Layout](docs/img/layout.png)

---

## Contents

1. [Overview](#overview)
2. [Key results](#key-results)
3. [Circuit](#circuit)
4. [Design and analysis](#design-and-analysis)
5. [Simulation results](#simulation-results)
6. [Input common-mode range](#input-common-mode-range)
7. [Compensation robustness: R/C spread](#compensation-robustness-rc-spread)
8. [PVT corners: full table](#pvt-corners-full-table)
9. [Layout](#layout)
10. [Verification](#verification)
11. [Schematic vs. post-layout](#schematic-vs-post-layout)
12. [Repository structure](#repository-structure)
13. [How to reproduce](#how-to-reproduce)
14. [Limitations and future work](#limitations-and-future-work)
15. [References](#references)
16. [Citation](#citation)

---

## Overview

This repository contains the complete design of a **two-stage Miller-compensated operational transconductance amplifier (OTA)** in the SkyWater SKY130 process. The amplifier runs from **1.8 V**, consumes **234 µW** and drives a **2 pF** load. After layout it has **83 dB** gain, **24.8 MHz** unity-gain frequency and **73°** phase margin.

The design was taken through the full analog flow and verified at every step:

| Step | Tool | Outcome |
|---|---|---|
| Schematic capture | Xschem | Wired schematic, symbol, testbench |
| Simulation | ngspice + SKY130 models (BSIM4 transistors, PDK resistor and MIM capacitor) | Nominal, 45 PVT corners, 270 PVT × R/C-corner runs, 200-run Monte Carlo, ICMR over 30 corners, PSRR±, noise, transient, pole–zero analysis |
| Layout | Magic (PDK device generators, scripted placement and routing) | 130.6 × 61.3 µm |
| DRC | Magic, full SKY130 rule deck (flattened) | **0 errors** |
| DRC on the GDS | KLayout, SKY130 rule deck (`sky130A_mr.drc`) | **0 violations** |
| LVS | Netgen | **Netlists match uniquely** |
| Parasitic extraction | Magic, capacitance only | `layout/ota_pex.spice` |
| Post-layout simulation | ngspice, 45 PVT corners + 270 R/C-corner runs + 225 runs at the input-range edges | Stable at every corner (worst phase margin 61.1°) |
| GDS export | Magic | `gds/ota.gds` |

All tools run inside the [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container. Every number below comes from the logs in [`results/`](results) and the JSON files in [`sim/results/`](sim/results/summary.json), [`sim/results_postlayout/`](sim/results_postlayout/summary.json) and [`sim/results_postlayout_nomimc/`](sim/results_postlayout_nomimc/summary.json).

## Key results

Typical conditions: TT process, 27 °C, VDD = 1.8 V, C<sub>L</sub> = 2 pF, I<sub>bias</sub> = 10 µA.

"Post-layout" is the extracted netlist with one correction: Magic reports a 60 fF capacitor across the MIM capacitor (the overlap of its two metal plates) that the PDK capacitor model already includes, so it is removed ([details](#schematic-vs-post-layout)). Results with the netlist exactly as extracted are in the [comparison table](#schematic-vs-post-layout).

| Parameter | Target | Schematic | Post-layout |
|---|---|---|---|
| DC gain | > 70 dB | **83.2 dB** | **83.2 dB** |
| Unity-gain frequency | > 15 MHz | **25.5 MHz** | **24.8 MHz** |
| Phase margin | > 60° | **75.8°** | **73.2°** |
| Gain margin | – | 12.9 dB | 13.2 dB |
| Slew rate, rise / fall (0.8 → 1.1 V step, unity gain) | – | 11.9 / 11.8 V/µs | 11.8 / 11.5 V/µs |
| 0.1 % settling, rise / fall | – | 57 / 56 ns | 52 / 54 ns |
| PSRR+ / PSRR− at 1 kHz | – | 81.4 / 79.0 dB | 81.4 / 79.0 dB |
| Input-referred noise at 1 kHz / 1 MHz | – | 216 / 21.9 nV/√Hz | 216 / 21.9 nV/√Hz |
| Output noise, unity-gain follower (1 Hz – 1 GHz) | – | 290 µV<sub>rms</sub> | 285 µV<sub>rms</sub> |
| Output swing (small-signal gain ≥ 10 % of peak) | – | 0.16 – 1.66 V | 0.16 – 1.66 V |
| Input common-mode range (TT, see [below](#input-common-mode-range)) | – | 0.75 – 1.175 V | – |
| Systematic input offset | – | −7.8 µV | −7.8 µV |
| Random input offset, 200 Monte Carlo runs | – | σ = 1.94 mV | – |
| Power | < 300 µW | **234 µW** | **234 µW** |
| Layout area | – | – | 130.6 × 61.3 µm (0.0080 mm²) |
| FoM<sub>S</sub> = GBW·C<sub>L</sub>/I<sub>total</sub> | – | 392 MHz·pF/mA | 380 MHz·pF/mA |

Worst cases over the corner sweeps:

| Sweep | DC gain | Unity-gain frequency | Phase margin | Power |
|---|---|---|---|---|
| 45 PVT corners, schematic | 72.8 – 86.0 dB | 18.7 – 34.4 MHz | 73.7 – 78.7° | 209 – 260 µW |
| 45 PVT corners, post-layout | 72.8 – 86.0 dB | 18.2 – 33.1 MHz | 71.1 – 76.1° | 209 – 260 µW |
| 270 runs: PVT × R<sub>z</sub>, C<sub>c</sub> corners, schematic | ≥ 72.8 dB | ≥ 16.1 MHz | ≥ 64.2° | – |
| 270 runs: PVT × R<sub>z</sub>, C<sub>c</sub> corners, post-layout | ≥ 72.8 dB | ≥ 15.8 MHz | ≥ 62.0° | – |
| 225 runs: the same at the input-range edges (0.80 V and 1.05 V), post-layout | ≥ 78.9 dB | **≥ 15.1 MHz** | **≥ 61.1°** | – |

PVT: 5 process corners (TT, SS, FF, SF, FS) × −40 / 27 / 125 °C × 1.62 / 1.8 / 1.98 V. The corner sweeps are run with the input at 0.9 V; the last row repeats the critical R/C corners at the edges of the all-corner input range. All targets are met in every run, but the margins are thin: 1.1° of phase margin and **0.1 MHz** of bandwidth at the worst corners.

## Circuit

![Schematic](docs/img/schematic.png)

- **First stage:** NMOS differential pair M1–M2 with a PMOS current-mirror load M3–M4, biased by tail source M5 (≈ 20 µA).
- **Second stage:** PMOS common-source amplifier M6 with an NMOS current-sink load M7 (≈ 100 µA).
- **Bias:** 10 µA reference current into the diode-connected M8; mirror ratios 2 (M5) and 10 (M7).
- **Compensation:** Miller capacitor C<sub>c</sub> = 1.40 pF (MIM) in series with a nulling resistor R<sub>z</sub> = 3.30 kΩ (high-resistance poly).

| Device | Type | W/L (µm) | Fingers | Role |
|---|---|---|---|---|
| M1, M2 | nfet_01v8 | 40 / 1 | 4 | Input differential pair |
| M3, M4 | pfet_01v8 | 20 / 1 | 2 | Current-mirror load |
| M5 | nfet_01v8 | 8 / 1 | 4 | Tail current source, 20 µA |
| M6 | pfet_01v8 | 200 / 1 | 20 | Common-source output stage |
| M7 | nfet_01v8 | 40 / 1 | 20 | Output current sink, 100 µA |
| M8 | nfet_01v8 | 4 / 1 | 2 | Bias diode, 10 µA |
| R1 (R<sub>z</sub>) | res_high_po_0p35 | 0.35 / 2.35 | – | Nulling resistor: 3.28 / 3.30 / 3.40 kΩ at −40 / 27 / 125 °C |
| C1 (C<sub>c</sub>) | cap_mim_m3_1 | 26.27 / 26.27 | – | Miller capacitor, 1.40 pF |

**Pins:** `vinp` (non-inverting input), `vinn` (inverting input), `vout`, `vdd` (1.8 V), `vss` (ground), `ibias` (10 µA sunk into the pin from VDD).

The simulation netlist [`sim/ota.spice`](sim/ota.spice) uses the same PDK resistor and capacitor as the schematic and layout, so their voltage and temperature dependence and their corner spread come from the PDK models.

All transistors use L = 1 µm for higher output resistance and better matching. The sizes satisfy the systematic-offset condition

(W/L)<sub>6</sub> / (W/L)<sub>4</sub> = 2 · (W/L)<sub>7</sub> / (W/L)<sub>5</sub> = 10

so the first-stage mirror is balanced at zero input. The simulated systematic offset is −7.8 µV input-referred. (The unity-gain follower itself shows a −55 µV output error, almost all of it the finite-gain error V<sub>out</sub>/A<sub>0</sub> ≈ 62 µV, not offset.)

## Design and analysis

Sizes were estimated by hand from the gain, bandwidth and slew-rate targets and refined in simulation; g<sub>m</sub>/I<sub>D</sub> was used to check the operating points. The operating point (TT, 27 °C, 1.8 V):

| Device | I<sub>D</sub> (µA) | g<sub>m</sub> (µS) | g<sub>ds</sub> (µS) | V<sub>GS</sub> − V<sub>th</sub> (mV) | g<sub>m</sub>/I<sub>D</sub> (V⁻¹) |
|---|---|---|---|---|---|
| M1, M2 | 9.33 | 207 | 1.38 | −7 | 22.2 |
| M3, M4 | 9.33 | 125 | 0.26 | 74 | 13.4 |
| M5 | 18.7 | 236 | 5.87 | 117 | 12.6 |
| M6 | 101.6 | 1332 | 3.31 | 81 | 13.1 |
| M7 | 101.6 | 1287 | 8.36 | 117 | 12.7 |

**DC gain and bandwidth.** A<sub>0</sub> = g<sub>m1</sub>/(g<sub>ds2</sub>+g<sub>ds4</sub>) · g<sub>m6</sub>/(g<sub>ds6</sub>+g<sub>ds7</sub>) = 126 × 114 → 83.2 dB, as simulated. The gain-bandwidth estimate g<sub>m1</sub>/2πC<sub>c</sub> = 23.5 MHz is below the simulated 25.5 MHz because the compensation zero lies close to the crossover and lifts the gain there. The slew rate is bounded by I<sub>tail</sub>/C<sub>c</sub> = 13.4 V/µs; the measured 11.9 / 11.8 V/µs is lower because a 0.3 V step is only partly slew-limited: towards the end of each edge the amplifier settles linearly.

**Poles and zeros.** The textbook non-dominant pole g<sub>m6</sub>/2πC<sub>L</sub>′ (about 100 MHz) assumes that the capacitance C<sub>1</sub> at the first-stage output is small. Here C<sub>1</sub> ≈ 0.98 pF (mostly the gate of the wide M6) and C<sub>L</sub>′ ≈ 2.1 pF, and the full expression p<sub>2</sub> = g<sub>m6</sub>C<sub>c</sub>/2π[C<sub>1</sub>C<sub>L</sub>′ + C<sub>c</sub>(C<sub>1</sub>+C<sub>L</sub>′)] gives only about 47 MHz, roughly twice the GBW. R<sub>z</sub> is chosen above 1/g<sub>m6</sub> = 751 Ω so that the compensation zero, f<sub>z</sub> = 1/2πC<sub>c</sub>(R<sub>z</sub> − 1/g<sub>m6</sub>) ≈ 44 MHz, lies in the left half plane near p<sub>2</sub> and offsets its phase lag.

The two do not form a clean cancelling pair. ngspice's pole–zero analysis of the schematic at TT, 27 °C, 1.8 V (`analysis` in [`sim/results/summary.json`](sim/results/summary.json)) gives:

| | Location |
|---|---|
| Dominant pole | 1.6 kHz |
| Compensation zero (LHP) | 43.5 MHz |
| Second-pole pair (complex) | 51.8 ± j48.9 MHz (\|p\| = 71 MHz) |
| Pole–zero doublet | pole 67.6 MHz, zero 70.5 MHz |
| Current-mirror pole p<sub>3</sub> | 113 MHz |
| Higher poles and zeros | pole 322 MHz; zeros 264 ± j43 MHz, 340 MHz (RHP), 658 MHz (RHP) |

**Where the phase margin goes.** A simple estimate PM ≈ 90° − arctan(GBW/p<sub>3</sub>) would charge about 13° to the mirror pole and happens to land near the simulated value. It overstates the mirror's cost: a current mirror also introduces a left-half-plane zero at about 2p<sub>3</sub>, which returns part of the phase. Measured directly, the capacitance at the mirror node is C<sub>n1</sub> = 181 fF (g = 127 µS, p<sub>3</sub> = 112 MHz); cancelling it with a negative capacitor in simulation raises the phase margin from 75.8° to 81.6°, so the mirror costs about **6°**. The remaining **8°** comes from the imperfect compensation of the complex second-pole pair by the zero, and from the higher-frequency poles and right-half-plane zeros.

## Simulation results

All simulations use ngspice with the SKY130 models (`sim/char.py`). The open-loop response uses a 1 GH DC feedback inductor, which fixes the operating point while leaving the loop open for AC signals.

| Open-loop gain and phase | Unity-gain step response |
|---|---|
| ![Bode](docs/img/bode.png) | ![Transient](docs/img/tran.png) |

| Power-supply rejection | Input-referred noise |
|---|---|
| ![PSRR](docs/img/psrr.png) | ![Noise](docs/img/noise.png) |

| Monte Carlo offset (200 runs) | 45 PVT corners, schematic and post-layout |
|---|---|
| ![Monte Carlo](docs/img/mc.png) | ![PVT corners](docs/img/pvt_both.png) |

- **Stability:** 75.8° phase margin and 12.9 dB gain margin; the step response shows no overshoot.
- **Step response:** the step (0.8 → 1.1 V) stays inside the valid input range at both edges. The rise and fall times agree within 2 %.
- **Mismatch:** 200 runs with the SKY130 mismatch models give σ = 1.94 mV (3σ ≈ ±5.8 mV). The sample mean, 0.06 mV, is well inside its standard error of 0.14 mV, i.e. consistent with zero systematic offset.
- **PSRR:**

  | Frequency | 10 Hz | 1 kHz | 100 kHz | 1 MHz | 10 MHz |
  |---|---|---|---|---|---|
  | PSRR+ (VDD) | 82.7 dB | 81.4 dB | 47.3 dB | 27.3 dB | 7.5 dB |
  | PSRR− (VSS) | 79.0 dB | 79.0 dB | 78.6 dB | 69.4 dB | 45.4 dB |

  PSRR+ falls at about 20 dB/decade above 10 kHz, the usual behaviour of a Miller-compensated OTA with a PMOS second stage: as C<sub>c</sub> starts to short the gate and drain of M6, supply ripple on its source reaches the output. PSRR− stays high to beyond 1 MHz.
- **Noise:** flicker noise dominates below about 150 kHz (216 nV/√Hz at 1 kHz); thermal floor about 22 nV/√Hz. The useful integrated figure is the output noise of the unity-gain follower, 290 µV<sub>rms</sub> from 1 Hz to 1 GHz, which is limited by the amplifier's own bandwidth. (The input-referred density integrated to 100 MHz, 497 µV, runs far past the bandwidth and overstates the noise.)

## Input common-mode range

![ICMR](docs/img/icmr.png)

The input is swept in a unity-gain follower. A common-mode voltage counts as valid only if **all three** of these hold:

1. every transistor stays in saturation (|V<sub>DS</sub>| − |V<sub>DS,sat</sub>| > 0),
2. the DC gain is within 6 dB of its value at 0.9 V,
3. the unity-gain frequency is within 10 % of its value at 0.9 V.

| TT, 27 °C, 1.8 V (25 mV steps) | Range |
|---|---|
| All devices in saturation | 0.75 – 1.325 V |
| Unity-gain frequency within 10 % | 0.75 – 1.30 V |
| DC gain within 6 dB | 0.375 – 1.175 V |
| **All three (valid range)** | **0.75 – 1.175 V** |

The lower limit is set by the tail transistor M5 leaving saturation; below it the tail current, and with it g<sub>m1</sub> and the bandwidth, collapse. The upper limit is set by the input pair approaching the triode region, which lowers the first-stage gain.

Over corners (50 mV steps; a corner with no valid range would be reported as a failure):

| Process | −40 °C, 1.62 V | −40 °C, 1.8 V | 27 °C, 1.62 V | 27 °C, 1.8 V | 125 °C, 1.62 V | 125 °C, 1.8 V |
|---|---|---|---|---|---|---|
| TT | 0.80–0.95 | 0.80–1.10 | 0.75–1.00 | 0.75–1.15 | 0.75–1.05 | 0.75–1.25 |
| SS | 0.80–0.95 | 0.80–1.10 | 0.80–1.00 | 0.80–1.15 | 0.75–1.05 | 0.75–1.20 |
| FF | 0.80–0.95 | 0.80–1.15 | 0.75–1.00 | 0.75–1.20 | 0.70–1.05 | 0.70–1.25 |
| SF | 0.75–0.90 | 0.75–1.05 | 0.75–0.95 | 0.75–1.10 | 0.70–1.00 | 0.70–1.15 |
| FS | 0.80–1.00 | 0.80–1.20 | 0.80–1.05 | 0.80–1.25 | 0.80–1.10 | 0.80–1.30 |

Range valid at **every** corner: **0.80 – 1.05 V at VDD = 1.8 V** and **0.80 – 0.90 V at VDD = 1.62 V**. The NMOS input pair needs V<sub>CM</sub> ≥ V<sub>GS1</sub> + V<sub>DS,sat5</sub>, which leaves little headroom at the lowest supply. This is the main limitation of the design (see [Limitations](#limitations-and-future-work)).

## Compensation robustness: R/C spread

The PVT corners above use typical passives. The nulling resistor and the MIM capacitor have their own process spread, which moves the compensation zero and the GBW independently of the transistors. Both are PDK devices in the simulation netlist, so their corners come from the parameters of the SKY130 resistor/capacitor corner models (`sky130_fd_pr__res_high_po__var_mult` = ±5; `camimc`, `cpmimc` and `tol_m3` from the low/high corner files). At 27 °C:

- R<sub>z</sub> = 2.70 / 3.30 / 3.91 kΩ (−18 % / +18 %); it also drifts from 3.28 to 3.40 kΩ between −40 and 125 °C, which the temperature corners include.
- C<sub>c</sub> = 1.23 / 1.40 / 1.58 pF (−12 % / +13 %).

All 3 × 3 R/C combinations were simulated at every process corner and temperature at both supply extremes (5 × 3 × 2 × 9 = **270 runs**), on the schematic and on the post-layout netlist:

![R/C spread](docs/img/rc_corners.png)

| R<sub>z</sub> corner | C<sub>c</sub> corner | R<sub>z</sub> (kΩ) | C<sub>c</sub> (pF) | Schematic: min UGF (MHz) | Schematic: min PM (°) | Post-layout: min UGF (MHz) | Post-layout: min PM (°) |
|---|---|---|---|---|---|---|---|
| low | low | 2.70 | 1.23 | 19.8 | 64.3 | 19.3 | 62.0 |
| low | typ | 2.70 | 1.40 | 17.9 | 70.1 | 17.5 | 67.8 |
| low | high | 2.70 | 1.58 | 16.1 | 74.9 | 15.8 | 72.8 |
| typ | low | 3.30 | 1.23 | 20.7 | 67.1 | 20.1 | 64.6 |
| typ | typ | 3.30 | 1.40 | 18.7 | 73.7 | 18.2 | 71.1 |
| typ | high | 3.30 | 1.57 | 16.9 | 78.6 | 16.5 | 76.3 |
| high | low | 3.91 | 1.22 | 21.9 | 64.2 | 21.1 | 62.6 |
| high | typ | 3.91 | 1.40 | 19.7 | 71.3 | 19.2 | 69.8 |
| high | high | 3.91 | 1.57 | 17.9 | 77.5 | 17.5 | 76.0 |

- **Post-layout worst phase margin: 62.0°** at R<sub>z</sub> low, C<sub>c</sub> low, SF, 27 °C, 1.62 V. (Schematic: 64.2° at R<sub>z</sub> high, C<sub>c</sub> low, SF, −40 °C, 1.98 V.)
- **Post-layout worst UGF: 15.8 MHz** at R<sub>z</sub> low, C<sub>c</sub> high, FS, 125 °C, 1.62 V. (Schematic: 16.1 MHz, same corner.)

**At the edges of the input range.** These sweeps use a 0.9 V input. The range valid at every corner starts at 0.80 V, where the tail transistor has less headroom and the bandwidth is lower, and reaches 1.05 V at 1.8 V. `char.py --post --rc` therefore repeats the three R/C combinations that set the worst cases (C<sub>c</sub> low with R<sub>z</sub> low or high, and R<sub>z</sub> low with C<sub>c</sub> high) at 0.80 V (VDD 1.62 / 1.8 / 1.98 V) and 1.05 V (VDD 1.8 / 1.98 V), 225 post-layout runs ([log](results/postlayout_nomimc_input_edges.log)):

| Input | Worst UGF | Corner | Worst PM | Corner |
|---|---|---|---|---|
| 0.9 V (above) | 15.8 MHz | R<sub>z</sub> low, C<sub>c</sub> high, FS, 125 °C, 1.62 V | 62.0° | R<sub>z</sub> low, C<sub>c</sub> low, SF, 27 °C, 1.62 V |
| 0.80 V | **15.1 MHz** | R<sub>z</sub> low, C<sub>c</sub> high, FS, 125 °C, 1.62 V | 62.7° | R<sub>z</sub> low, C<sub>c</sub> low, SF, 27 °C, 1.62 V |
| 1.05 V | 16.4 MHz | R<sub>z</sub> low, C<sub>c</sub> high, SS, 125 °C, 1.8 V | **61.1°** | R<sub>z</sub> high, C<sub>c</sub> low, SF, −40 °C, 1.8 V |

Every run still passes, but over the full input range the real margins are **0.1 MHz** of bandwidth and **1.1°** of phase margin.

Both targets (PM > 60°, UGF > 15 MHz) are met in every run, with 2.0° and 0.8 MHz to spare at the worst corners for a 0.9 V input. A low C<sub>c</sub> costs phase margin whichever way R<sub>z</sub> moves: a low R<sub>z</sub> moves the zero above the second-pole pair, while a high R<sub>z</sub> pulls the crossover up towards the higher poles (the UGF reaches 43 MHz at that schematic corner). C<sub>c</sub> = 1.4 pF balances this against the bandwidth lost at the high-C<sub>c</sub>, low-R<sub>z</sub> corner.

## PVT corners: full table

Process corners TT, SS, FF, SF, FS; temperatures −40 / 27 / 125 °C; supplies 1.62 / 1.8 / 1.98 V; typical passives. Raw logs: [`results/schematic_characterization.log`](results/schematic_characterization.log), [`results/postlayout_nomimc_characterization.log`](results/postlayout_nomimc_characterization.log), [`results/postlayout_characterization.log`](results/postlayout_characterization.log). DC gain and power are the same before and after layout.

| Corner | T (°C) | VDD (V) | Gain (dB) | UGF (MHz) | PM (°) | Power (µW) | Post-layout UGF (MHz) | Post-layout PM (°) | As extracted UGF (MHz) | As extracted PM (°) |
|---|---|---|---|---|---|---|---|---|---|---|
| TT | -40 | 1.62 | 79.4 | 32.3 | 76.9 | 210 | 31.1 | 74.3 | 30.2 | 76.5 |
| TT | -40 | 1.8 | 84.0 | 32.7 | 77.1 | 234 | 31.5 | 74.6 | 30.6 | 76.8 |
| TT | -40 | 1.98 | 85.5 | 32.7 | 77.2 | 257 | 31.5 | 74.7 | 30.6 | 76.9 |
| TT | 27 | 1.62 | 79.8 | 25.3 | 75.6 | 211 | 24.6 | 73.0 | 23.8 | 75.1 |
| TT | 27 | 1.8 | 83.2 | 25.5 | 75.8 | 234 | 24.8 | 73.2 | 24.0 | 75.2 |
| TT | 27 | 1.98 | 84.5 | 25.6 | 75.9 | 258 | 24.8 | 73.3 | 24.0 | 75.3 |
| TT | 125 | 1.62 | 79.1 | 19.3 | 74.6 | 212 | 18.8 | 72.2 | 18.2 | 74.0 |
| TT | 125 | 1.8 | 81.6 | 19.4 | 74.7 | 235 | 18.9 | 72.3 | 18.3 | 74.1 |
| TT | 125 | 1.98 | 82.8 | 19.4 | 74.8 | 259 | 18.9 | 72.4 | 18.3 | 74.2 |
| SS | -40 | 1.62 | 78.3 | 30.5 | 76.0 | 209 | 29.4 | 73.3 | 28.5 | 75.5 |
| SS | -40 | 1.8 | 83.7 | 30.9 | 76.3 | 233 | 29.8 | 73.6 | 29.0 | 75.9 |
| SS | -40 | 1.98 | 85.3 | 31.0 | 76.4 | 256 | 29.9 | 73.8 | 29.0 | 76.0 |
| SS | 27 | 1.62 | 79.2 | 24.3 | 74.8 | 210 | 23.5 | 72.2 | 22.8 | 74.2 |
| SS | 27 | 1.8 | 83.0 | 24.5 | 75.0 | 234 | 23.7 | 72.4 | 23.0 | 74.4 |
| SS | 27 | 1.98 | 84.4 | 24.5 | 75.1 | 257 | 23.8 | 72.5 | 23.0 | 74.5 |
| SS | 125 | 1.62 | 78.8 | 18.7 | 74.4 | 211 | 18.2 | 71.9 | 17.6 | 73.7 |
| SS | 125 | 1.8 | 81.5 | 18.7 | 74.5 | 235 | 18.3 | 72.0 | 17.7 | 73.8 |
| SS | 125 | 1.98 | 82.9 | 18.8 | 74.5 | 258 | 18.3 | 72.1 | 17.7 | 73.9 |
| FF | -40 | 1.62 | 80.1 | 34.0 | 77.2 | 211 | 32.7 | 74.7 | 31.8 | 77.0 |
| FF | -40 | 1.8 | 84.1 | 34.3 | 77.4 | 234 | 33.0 | 74.9 | 32.1 | 77.2 |
| FF | -40 | 1.98 | 85.6 | 34.4 | 77.5 | 258 | 33.1 | 75.1 | 32.1 | 77.4 |
| FF | 27 | 1.62 | 80.2 | 26.4 | 76.2 | 212 | 25.6 | 73.6 | 24.8 | 75.7 |
| FF | 27 | 1.8 | 83.3 | 26.5 | 76.3 | 235 | 25.7 | 73.8 | 24.9 | 75.8 |
| FF | 27 | 1.98 | 84.6 | 26.5 | 76.4 | 259 | 25.8 | 73.9 | 25.0 | 75.9 |
| FF | 125 | 1.62 | 79.3 | 19.9 | 74.8 | 213 | 19.4 | 72.4 | 18.7 | 74.2 |
| FF | 125 | 1.8 | 81.6 | 19.9 | 74.9 | 236 | 19.5 | 72.5 | 18.8 | 74.3 |
| FF | 125 | 1.98 | 82.7 | 20.0 | 74.9 | 260 | 19.5 | 72.5 | 18.8 | 74.4 |
| SF | -40 | 1.62 | 72.8 | 32.0 | 74.3 | 211 | 30.9 | 71.9 | 30.0 | 74.2 |
| SF | -40 | 1.8 | 82.9 | 33.3 | 75.0 | 235 | 32.1 | 72.5 | 31.2 | 74.8 |
| SF | -40 | 1.98 | 84.9 | 33.5 | 75.1 | 258 | 32.2 | 72.6 | 31.3 | 74.9 |
| SF | 27 | 1.62 | 76.0 | 25.7 | 73.7 | 212 | 24.9 | 71.1 | 24.2 | 73.2 |
| SF | 27 | 1.8 | 82.3 | 26.1 | 74.0 | 236 | 25.3 | 71.4 | 24.6 | 73.5 |
| SF | 27 | 1.98 | 84.0 | 26.2 | 74.1 | 259 | 25.4 | 71.5 | 24.6 | 73.6 |
| SF | 125 | 1.62 | 77.2 | 19.7 | 73.7 | 213 | 19.3 | 71.3 | 18.6 | 73.1 |
| SF | 125 | 1.8 | 81.0 | 19.9 | 73.8 | 237 | 19.4 | 71.4 | 18.8 | 73.3 |
| SF | 125 | 1.98 | 82.6 | 19.9 | 73.9 | 260 | 19.5 | 71.5 | 18.8 | 73.3 |
| FS | -40 | 1.62 | 82.0 | 31.3 | 78.4 | 209 | 30.2 | 75.8 | 29.3 | 78.0 |
| FS | -40 | 1.8 | 84.8 | 31.5 | 78.6 | 232 | 30.4 | 75.9 | 29.5 | 78.1 |
| FS | -40 | 1.98 | 86.0 | 31.5 | 78.7 | 256 | 30.4 | 76.1 | 29.5 | 78.3 |
| FS | 27 | 1.62 | 81.6 | 24.6 | 76.9 | 210 | 23.9 | 74.3 | 23.1 | 76.3 |
| FS | 27 | 1.8 | 83.8 | 24.7 | 77.0 | 233 | 24.0 | 74.4 | 23.2 | 76.4 |
| FS | 27 | 1.98 | 85.0 | 24.7 | 77.1 | 257 | 24.0 | 74.5 | 23.2 | 76.5 |
| FS | 125 | 1.62 | 80.1 | 18.7 | 75.3 | 211 | 18.2 | 72.8 | 17.6 | 74.6 |
| FS | 125 | 1.8 | 81.9 | 18.7 | 75.4 | 234 | 18.3 | 72.9 | 17.7 | 74.7 |
| FS | 125 | 1.98 | 83.0 | 18.7 | 75.4 | 258 | 18.3 | 73.0 | 17.7 | 74.8 |

The lowest gain, 72.8 dB at SF, −40 °C, 1.62 V, comes from the **input pair**, not the tail source. With the input at 0.9 V and only 1.62 V of supply, M1 and M2 are left with V<sub>DS</sub> ≈ 117–124 mV against V<sub>DS,sat</sub> ≈ 49 mV, and g<sub>ds2</sub> rises from 1.38 µS (typical) to 6.29 µS, about 4.5×, which lowers the first-stage gain. The tail transistor M5 still has 250 mV against 103 mV needed. Lowering the input common-mode voltage to 0.8 V gives the input pair room again and recovers the gain to 79.7 dB. (For reference, at the typical corner M5 has V<sub>DS</sub> = 0.27 V and V<sub>DS,sat</sub> = 0.13 V.)

## Layout

![Layout](docs/img/layout.png)

- **Devices:** each transistor generated with the SKY130 device generator in Magic as a multi-finger device with joined gates and its own guard ring (substrate ties for NMOS, n-well ties for PMOS).
- **Floorplan:** PMOS devices in the top row, input pair in the middle, bias and output sink at the bottom, compensation network on the right. M1–M2 and M3–M4 are placed mirror-symmetrically about a common vertical axis.
- **Routing:** metal2 straps join the source and drain fingers; vertical metal3 tracks carry n1, n2, the tail node and the output; wide metal1 rails distribute VDD and ground. Placement and routing are scripted (`layout/ota_place.tcl`, `layout/ota_route.tcl`). `layout/route.py` generates the routing from the device geometry and checks it for connectivity and metal spacing before use.
- **Compensation network:** the MIM capacitor's bottom plate (metal3) connects to the low-impedance output, keeping its larger parasitic off the high-impedance first-stage output. The RPM implant around R<sub>z</sub> is widened to 1.3 µm (rule rpm.1) with a Magic mask hint (`layout/fix_rpm.tcl`).
- **Size:** 130.6 × 61.3 µm = 0.0080 mm².

## Verification

| Check | Tool | Result | Evidence |
|---|---|---|---|
| DRC, full rule deck, flattened | Magic `drc(full)` | **0 errors** | [`results/drc_report.txt`](results/drc_report.txt) |
| DRC on the exported GDS | KLayout, `sky130A_mr.drc` (FEOL, BEOL, off-grid) | **0 violations** | [`results/klayout_drc_summary.txt`](results/klayout_drc_summary.txt), [`layout/klayout_drc.lyrdb`](layout/klayout_drc.lyrdb) |
| LVS, layout vs. Xschem netlist | Netgen | **Circuits match uniquely** | [`results/lvs_report.out`](results/lvs_report.out) |
| Device extraction | Magic | 8 device cells, 6 pins | [`layout/ota_extracted.spice`](layout/ota_extracted.spice) |
| Parasitic extraction | Magic, **capacitance only** | 203 capacitors, no resistors | [`layout/ota_pex.spice`](layout/ota_pex.spice), corrected: [`layout/ota_pex_nomimc.spice`](layout/ota_pex_nomimc.spice) |
| Post-layout simulation | ngspice | 45 PVT corners + 270 R/C-corner runs + 225 runs at the input-range edges, all stable (worst PM 61.1°) | [`results/postlayout_nomimc_characterization.log`](results/postlayout_nomimc_characterization.log) |

`layout/run_all.sh` runs the whole sequence: schematic netlist → Magic DRC → extraction + LVS → parasitic extraction → GDS export → KLayout DRC → post-layout simulation (as extracted, and corrected with the R/C corners at 0.9 V and at the input-range edges). It stops at the first DRC error, LVS mismatch or KLayout violation.

## Schematic vs. post-layout

| Parameter | Schematic | Post-layout (corrected) | Change | As extracted |
|---|---|---|---|---|
| DC gain | 83.2 dB | 83.2 dB | 0 | 83.2 dB |
| Unity-gain frequency | 25.5 MHz | 24.8 MHz | −2.9 % | 24.0 MHz |
| Phase margin | 75.8° | 73.2° | −2.6° | 75.2° |
| Slew rate, rise / fall | 11.9 / 11.8 V/µs | 11.8 / 11.5 V/µs | −1 % / −2 % | 11.3 / 11.0 V/µs |
| 0.1 % settling, rise / fall | 57 / 56 ns | 52 / 54 ns | −5 / −2 ns | 59 / 58 ns |
| PSRR− at 1 MHz | 69.4 dB | 72.7 dB | +3.3 dB | 72.4 dB |
| Worst-case UGF / PM, 45 PVT corners | 18.7 MHz / 73.7° | 18.2 MHz / 71.1° | −0.5 MHz / −2.6° | 17.6 MHz / 73.1° |
| Worst-case UGF / PM, 270 R/C-corner runs | 16.1 MHz / 64.2° | 15.8 MHz / 62.0° | −0.3 MHz / −2.2° | – |
| Power | 234 µW | 234 µW | 0 | 234 µW |

**Why the extracted netlist is corrected.** Magic's extraction reports a 60.3 fF capacitor directly across the MIM capacitor (`C0 C2 C1` inside the capacitor cell). It is the metal4-over-metal3 overlap of the two plates: 98.1 % of that 683 µm² overlap lies over the MIM dielectric itself, and the `cap_mim_m3_1` model already includes that capacitance (area and perimeter terms). Keeping it counts the same capacitance twice and makes C<sub>c</sub> effectively 1.46 pF. That inflated C<sub>c</sub> explains most of the apparent post-layout bandwidth loss (25.5 → 24.0 MHz, −5.9 %) and, by lowering the crossover relative to the higher poles, hides about 2° of phase margin. [`layout/remove_mim_overlap.py`](layout/remove_mim_overlap.py) removes exactly this capacitor and nothing else.

**What layout really costs.** With the correction, the routing and junction capacitance on the internal nodes (n2 and the output) lowers the unity-gain frequency by 2.9 % and the phase margin by 2.6°. DC behaviour, noise and power are unchanged.

## Repository structure

```
sky130-two-stage-miller-ota/
├── xschem/     ota.sch (schematic), ota.sym, tb_ota.sch (testbench),
│               ota_netlist.spice (LVS reference), schematic.svg, xschemrc
├── sim/        ota.spice (simulation netlist, PDK devices), char.py (all measurements),
│               plots.py (figures), results*/ (JSON), figures/ (PNG), .spiceinit
├── results/    characterization logs, DRC / KLayout DRC / LVS reports, verification.md
├── layout/     ota_place.tcl, ota_route.tcl, route.py, fix_rpm.tcl, drc_check.tcl,
│               extract_lvs.tcl, pex.tcl, remove_mim_overlap.py, export_gds.tcl,
│               klayout_drc.sh, run_all.sh, *.mag (final layout),
│               ota_extracted.spice, ota_pex.spice, ota_pex_nomimc.spice, klayout_drc.lyrdb
├── gds/        ota.gds (final layout)
├── paper/      paper.tex, fig/, paper.pdf
└── docs/       project page: 3D layout viewer, live simulation, virtual tapeout
```

## How to reproduce

Requirements: Docker and the [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container (Linux, macOS, or Windows with WSL2).

```bash
# inside the container
sak-pdk sky130A
git clone https://github.com/arighnamukherjeeofficial/sky130-two-stage-miller-ota.git
cd sky130-two-stage-miller-ota
```

**1. Schematic**

```bash
cd xschem
xschem --rcfile xschemrc ota.sch       # schematic
xschem --rcfile xschemrc tb_ota.sch    # testbench: Netlist, then Simulate
cd ..
```

**2. Simulation**

```bash
cd sim
python3 -u char.py | tee ../results/schematic_characterization.log
#   all analyses: about 2 h with 8 parallel ngspice runs (OTA_JOBS=4 on a laptop, about 3 h)
#   --nomc skips Monte Carlo, --quick runs nominal/transient/PSRR only,
#   --resume continues from sim/results/summary.json after an interruption
python3 plots.py         # figures -> sim/figures/
cd ..
```

**3. Layout**

```bash
cd layout
magic -rcfile $PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc ota_place.tcl
#   in the Magic console:  source ota_route.tcl   then  quit
```

Run the placement in the normal Magic window (not `-dnull`), so the device generators produce geometry on the 5 nm grid. The committed `*.mag` files are the result of this step, so it can be skipped.

**4. Verification, GDS and post-layout simulation**

```bash
bash run_all.sh          # DRC -> LVS -> PEX -> GDS -> KLayout DRC -> post-layout simulation (about 1 h)
cat ../results/drc_report.txt ../results/lvs_summary.txt ../results/klayout_drc_summary.txt
klayout ../gds/ota.gds
```

## Limitations and future work

- **Thin margins at the worst corners.** After layout, over the full input range, the worst corners leave 1.1° of phase margin (61.1° against 60°) and only 0.1 MHz of bandwidth (15.1 MHz against 15 MHz). Bandwidth is the tighter limit, so a larger C<sub>c</sub> is not a fix: it adds phase margin but lowers the worst-case UGF further. The present C<sub>c</sub> and R<sub>z</sub> are already a reasonable balance. Real margin needs more transconductance: a faster second stage (higher g<sub>m6</sub>, which raises the non-dominant poles) together with a higher input-pair g<sub>m1</sub> (more tail current), at some cost in power.
- **Input common-mode range at low supply.** The range valid at every corner is only 0.80 – 0.90 V at VDD = 1.62 V (0.80 – 1.05 V at 1.8 V). The fix is a low-threshold input pair (nfet_01v8_lvt) or a PMOS input stage.
- **Ideal bias current.** The 10 µA reference is an ideal source; an on-chip bias generator (e.g. a β-multiplier) is needed for a stand-alone chip.
- **Matching in the layout.** M1–M2 and M3–M4 are mirror-symmetric but not interdigitated or common-centroid, have no dummy fingers, and the mirror pair is about 24 µm apart. σ = 1.94 mV comes from the device mismatch models only; gradient effects across the layout are not captured, so silicon offset may be larger. Next steps: common-centroid input pair and mirror with dummies, then post-layout Monte Carlo.
- **Extraction without wiring resistance.** Only capacitance is extracted. The routing is short and wide (metal1/2 0.125 Ω/□, metal3/4 0.047 Ω/□), so wiring resistance is expected to matter little next to R<sub>z</sub> = 3.3 kΩ, but it was not simulated.
- **CMRR.** A CMRR figure from a perfectly matched simulation is not meaningful (it is limited by mismatch in reality), so none is reported.
- **Not fabricated.** The layout fits a Tiny Tapeout 1 × 2 analog tile (≈ 160 × 225 µm), but power straps and template integration for an actual submission are not part of this design.

## References

1. P. E. Allen and D. R. Holberg, *CMOS Analog Circuit Design*, 3rd ed., Oxford Univ. Press, 2012.
2. B. Razavi, *Design of Analog CMOS Integrated Circuits*, 2nd ed., McGraw-Hill, 2017.
3. P. R. Gray, P. J. Hurst, S. H. Lewis and R. G. Meyer, *Analysis and Design of Analog Integrated Circuits*, 5th ed., Wiley, 2009.
4. P. G. A. Jespers and B. Murmann, *Systematic Design of Analog CMOS Circuits Using Pre-Computed Lookup Tables*, Cambridge Univ. Press, 2017.
5. G. Palmisano and G. Palumbo, "An optimized compensation strategy for two-stage CMOS op amps," *IEEE TCAS-I*, vol. 42, no. 3, pp. 178–182, 1995.
6. M. J. M. Pelgrom, A. C. J. Duinmaijer and A. P. G. Welbers, "Matching properties of MOS transistors," *IEEE JSSC*, vol. 24, no. 5, pp. 1433–1439, 1989.
7. [SkyWater SKY130 PDK](https://github.com/google/skywater-pdk) · [open_pdks](https://github.com/RTimothyEdwards/open_pdks) · [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS)
8. Tools: [Xschem](https://xschem.sourceforge.io) · [ngspice](https://ngspice.sourceforge.io) · [Magic](http://opencircuitdesign.com/magic) · [Netgen](http://opencircuitdesign.com/netgen) · [KLayout](https://www.klayout.de)

## Citation

```bibtex
@misc{mukherjee2026sky130ota,
  author       = {Arighna Mukherjee},
  title        = {Design, Layout and Post-Layout Verification of a Two-Stage
                  Miller-Compensated OTA in the Open-Source SkyWater 130 nm Process},
  year         = {2026},
  howpublished = {\url{https://github.com/arighnamukherjeeofficial/sky130-two-stage-miller-ota}}
}
```

## Author

**Arighna Mukherjee** · [GitHub](https://github.com/arighnamukherjeeofficial) · arighnamukherjeeofficial@gmail.com

## License

[MIT](LICENSE)
