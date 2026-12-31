#!/usr/bin/env python3
"""Figures from the simulations. Run after char.py:  python3 plots.py"""
import os, json, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import char

R = char.OUT; F = os.path.join(char.HERE, 'figures'); os.makedirs(F, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .3, 'figure.dpi': 150})
load = lambda fn: np.array([list(map(float, l.split())) for l in open(os.path.join(R, fn)) if l.strip()])
S = json.load(open(os.path.join(R, 'summary.json')))
BLUE, ORANGE, GREEN = '#2557d6', '#e07b1a', '#1f9d63'

# 1. Bode plot at TT / SS / FF
fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.5, 5), sharex=True)
for c in ['tt', 'ss', 'ff']:
    char.run(char.head(c) + """
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 dc 0.9 ac 1
Lfb vout vinn 1G
Cfb vinn 0 1
.control
ac dec 50 1 1e10
let A=db(v(vout))
let ph=180/pi*cph(v(vout))
wrdata results/bode_%s.dat A ph
.endc
.end
""" % c, 'bode_' + c)
    d = load(f'bode_{c}.dat')
    a1.semilogx(d[:, 0], d[:, 1], label=c.upper()); a2.semilogx(d[:, 0], d[:, 3], label=c.upper())
a1.set_ylabel('Gain (dB)'); a2.set_ylabel('Phase (deg)'); a2.set_xlabel('Frequency (Hz)')
a1.axhline(0, color='k', lw=.6); a1.legend(); a1.set_title('Open-loop response, CL = 2 pF, 27 °C')
fig.tight_layout(); fig.savefig(os.path.join(F, 'bode.png'))

# 2. Transient: unity-gain follower, 0.8 -> 1.1 V step and back
char.tran_follower(); d = load('tran_follower.dat')
plt.figure(figsize=(6.5, 3.2))
plt.plot(d[:, 0] * 1e6, d[:, 1], '--', c='gray', label='Vin'); plt.plot(d[:, 0] * 1e6, d[:, 3], c=BLUE, label='Vout')
plt.xlabel('Time (µs)'); plt.ylabel('Voltage (V)'); plt.title('Unity-gain follower, 0.8 → 1.1 V step'); plt.legend()
plt.tight_layout(); plt.savefig(os.path.join(F, 'transient.png'))

# 3. Monte Carlo offset
mc = S.get('mc_offset_mV')
if mc:
    plt.figure(figsize=(5.5, 3.2)); plt.hist(mc['data'], bins=25, color=BLUE, edgecolor='white')
    plt.xlabel('Input offset (mV)'); plt.ylabel('Runs')
    plt.title(f"{mc['n']} Monte Carlo runs: μ = {mc['mean']:.2f} mV, σ = {mc['sigma']:.2f} mV")
    plt.tight_layout(); plt.savefig(os.path.join(F, 'mc_offset.png'))

# 4. Noise
char.noise(); d = load('noise.dat')
plt.figure(figsize=(5.5, 3.2)); plt.loglog(d[:, 0], d[:, 1] * 1e9, c=GREEN)
plt.xlabel('Frequency (Hz)'); plt.ylabel('nV/√Hz'); plt.title('Input-referred noise density')
plt.tight_layout(); plt.savefig(os.path.join(F, 'noise.png'))

# 5. Input common-mode range (TT, 27 °C, 1.8 V)
pts = S.get('icmr_tt_points')
if pts:
    v = np.array([p['vcm'] for p in pts]); it = np.array([p['itail_uA'] for p in pts])
    ugf = np.array([p['ugf_MHz'] for p in pts]); a0 = np.array([p['a0_dB'] for p in pts])
    fig, ax = plt.subplots(figsize=(6.5, 3.6)); ax2 = ax.twinx()
    ax.plot(v, ugf, c=BLUE, label='UGF (MHz)'); ax.plot(v, it, c=GREEN, label='Tail current (µA)')
    ax2.plot(v, a0, c=ORANGE, label='DC gain (dB)')
    lo, hi = S['icmr_tt']['valid']; ax.axvspan(lo, hi, color=BLUE, alpha=.08)
    ax.set_xlabel('Input common-mode voltage (V)'); ax.set_ylabel('UGF (MHz), tail current (µA)'); ax2.set_ylabel('DC gain (dB)', color=ORANGE)
    ax.set_title(f'Valid input range {lo:.3g} – {hi:.4g} V (TT, 27 °C, 1.8 V)')
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=8, loc='lower center')
    fig.tight_layout(); fig.savefig(os.path.join(F, 'icmr.png'))

# 6. PVT corners
pv = S.get('pvt', [])
if pv:
    plt.figure(figsize=(5.5, 3.6))
    for c, m in zip(char.CORNERS, 'os^vD'):
        plt.scatter([r['UGF_MHz'] for r in pv if r['corner'] == c], [r['PM_deg'] for r in pv if r['corner'] == c], marker=m, label=c.upper())
    plt.xlabel('Unity-gain frequency (MHz)'); plt.ylabel('Phase margin (deg)'); plt.title('45 PVT corners'); plt.legend(ncol=5, fontsize=8)
    plt.tight_layout(); plt.savefig(os.path.join(F, 'pvt.png'))

# 7. R/C spread corners
rc = S.get('rc_corners')
if rc:
    rows = rc['rows']; plt.figure(figsize=(5.5, 3.6))
    plt.scatter([r['UGF_MHz'] for r in rows], [r['PM_deg'] for r in rows], s=10, c=BLUE, alpha=.6)
    plt.axvline(15, c='k', lw=.8, ls='--'); plt.axhline(60, c='k', lw=.8, ls='--')
    plt.xlabel('Unity-gain frequency (MHz)'); plt.ylabel('Phase margin (deg)'); plt.title(f"{rc['runs']} runs: PVT × Rz/Cc spread")
    plt.tight_layout(); plt.savefig(os.path.join(F, 'rc_corners.png'))

# 8. PSRR
ps = S.get('psrr')
if ps:
    f = [float(k) for k in ps]; plt.figure(figsize=(5.5, 3.2))
    plt.semilogx(f, [ps[k]['PSRRp_dB'] for k in ps], 'o-', c=BLUE, label='PSRR+ (VDD)')
    plt.semilogx(f, [ps[k]['PSRRm_dB'] for k in ps], 's-', c=ORANGE, label='PSRR− (VSS)')
    plt.xlabel('Frequency (Hz)'); plt.ylabel('PSRR (dB)'); plt.legend(); plt.title('Power-supply rejection')
    plt.tight_layout(); plt.savefig(os.path.join(F, 'psrr.png'))
print('figures written to', F)
