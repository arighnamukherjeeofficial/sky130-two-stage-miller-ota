#!/usr/bin/env python3
"""Full characterisation of the two-stage OTA (SKY130).

    python3 char.py            # everything (Monte Carlo included)
    python3 char.py --nomc     # skip Monte Carlo
    python3 char.py --quick    # nominal + transient + PSRR only
    python3 char.py --resume   # keep the stages already saved in summary.json
    python3 char.py --post     # extracted netlist: skips the analyses that need the
                               # schematic node and device names (ICMR, pole/zero breakdown)
    python3 char.py --post --rc   # ... and adds the R/C spread corners (at 0.9 V and at the
                                  # edges of the input range)

Inside IIC-OSIC-TOOLS the PDK model library is found through $PDK_ROOT.
Environment overrides: OTA_LIB (model lib), OTA_DUT (netlist with .subckt ota),
OTA_OUT (results folder), MC_N (Monte Carlo runs), OTA_JOBS (parallel ngspice runs)."""
import subprocess, re, os, sys, json, itertools, statistics, math, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
_pdk = os.environ.get('PDK_ROOT')
LIB = os.environ.get('OTA_LIB') or os.path.join(_pdk or '/foss/pdks', 'sky130A', 'libs.tech/ngspice/sky130.lib.spice')
DUT = os.environ.get('OTA_DUT', os.path.join(HERE, 'ota.spice'))
OUT = os.path.join(HERE, os.environ.get('OTA_OUT', 'results')); os.makedirs(OUT, exist_ok=True)

# ngspice runs in parallel: one job per CPU core (override with OTA_JOBS)
JOBS = max(1, int(os.environ.get('OTA_JOBS', os.cpu_count() or 1)))
pmap = lambda fn, items: list(ThreadPoolExecutor(JOBS).map(fn, items)) if JOBS > 1 else list(map(fn, items))

CORNERS = ['tt', 'ss', 'ff', 'sf', 'fs']
TEMPS = [-40, 27, 125]
VDDS = [1.62, 1.8, 1.98]
# Corner spread of the compensation passives. Rz and Cc are PDK devices, so their spread is set
# with the parameters of the SKY130 r+c corner files (models/r+c/res_*__cap_*):
#   res_high_po: sky130_fd_pr__res_high_po__var_mult = -5 / 0 / +5
#   cap_mim_m3_1: camimc = 1.778 / 2.00 / 2.231 fF/um^2, cpmimc = 0.03 / 0.19 / 0.35 fF/um
#   tol_m3 as in the four combined corner files (0 when one of the two is typical)
R_CORNERS = {'low': 'sky130_fd_pr__res_high_po__var_mult=-5.0', 'typ': '', 'high': 'sky130_fd_pr__res_high_po__var_mult=5.0'}
C_CORNERS = {'low': 'camimc=1.778e-15 cpmimc=0.03e-15', 'typ': '', 'high': 'camimc=2.231e-15 cpmimc=0.35e-15'}
TOL_M3 = {('low', 'low'): '0.0455u', ('low', 'high'): '0.065u', ('high', 'low'): '-0.065u', ('high', 'high'): '-0.0455u'}


def rc_params(rc):
    """.param line that moves Rz / Cc to a PDK corner; rc = (R corner, C corner)"""
    if not rc or rc == ('typ', 'typ'): return ''
    r, c = rc
    p = ' '.join(x for x in (R_CORNERS[r], C_CORNERS[c]) if x)
    if (r, c) in TOL_M3: p += f' tol_m3={TOL_M3[(r, c)]}'
    return f'.param {p}\n'


# ngspice reads only the first .spiceinit it finds: $SPICE_USERINIT_DIR, then the current directory,
# then $HOME. Point it at sim/.spiceinit (ngbehavior=hsa, needed by the SKY130 models) explicitly.
NGENV = dict(os.environ, SPICE_USERINIT_DIR=HERE)


def run(net, name):
    """run one ngspice deck; each call gets its own file so runs can go in parallel"""
    net = re.sub(r'(?<=\s)results/', OUT + '/', net)          # wrdata targets only
    fd, f = tempfile.mkstemp(prefix=name + '_', suffix='.sp', dir=OUT)
    with os.fdopen(fd, 'w') as fh: fh.write(net)
    r = subprocess.run(['ngspice', '-b', f], capture_output=True, text=True, cwd=HERE, env=NGENV)
    txt = r.stdout + r.stderr
    vals = {}
    for k, v in re.findall(r'^(\w+)\s*=\s*([-+0-9.eE]+)', txt, re.M):
        try: vals[k.lower()] = float(v)
        except ValueError: pass
    if 'error' in txt.lower() and not vals:
        print(txt[-1500:]); os.replace(f, os.path.join(OUT, name + '_failed.sp'))
    else:
        os.remove(f)
    return vals


def head(corner='tt', temp=27, vdd=1.8, dut=None, rc=None):
    return f"""* auto
.lib {LIB} {corner}
{rc_params(rc)}.include {dut or DUT}
.temp {temp}
Vdd vdd 0 {vdd}
Vss vss 0 0
Ib vdd ib 10u
CL vout 0 2p
"""


def ac_open(corner='tt', temp=27, vdd=1.8, vcm=0.9, dut=None, name=None, rc=None):
    net = head(corner, temp, vdd, dut, rc) + f"""
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 dc {vcm} ac 1
Lfb vout vinn 1G
Cfb vinn 0 1
.control
op
let pwr = -i(Vdd)*{vdd}
print pwr
ac dec 40 1 1e10
let A=db(v(vout))
let ph=180/pi*cph(v(vout))
meas ac a0 find A at=10
meas ac ugf when A=0
meas ac phu find ph when A=0
let pm1 = 180+phu
print pm1
meas ac gm180 find A when ph=-180
.endc
.end
"""
    v = run(net, name or f'ac_{corner}_{temp}_{vdd}_{vcm}')
    return dict(A0_dB=v.get('a0'), UGF_MHz=v.get('ugf', 0) / 1e6, PM_deg=v.get('pm1'),
                GM_dB=(-v['gm180'] if 'gm180' in v else None), P_uW=v.get('pwr', 0) * 1e6)


def psrr(corner='tt', temp=27, vdd=1.8):
    """PSRR+ and PSRR- versus frequency: differential gain minus supply gain (open loop, dB)"""
    freqs = [10, 1e3, 1e5, 1e6, 1e7]
    def gain(vdd_line, vss_line, in_ac):
        net = head(corner, temp, vdd).replace(f'Vdd vdd 0 {vdd}', vdd_line).replace('Vss vss 0 0', vss_line) + f"""
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 dc 0.9 {in_ac}
Lfb vout vinn 1G
Cfb vinn 0 1
.control
ac dec 20 1 1e8
""" + ''.join(f"meas ac g{i} find vdb(vout) at={f:g}\n" for i, f in enumerate(freqs)) + """.endc
.end
"""
        v = run(net, 'psrr')
        return [v.get(f'g{i}') for i in range(len(freqs))]
    adm = gain(f'Vdd vdd 0 {vdd}', 'Vss vss 0 0', 'ac 1')
    apos = gain(f'Vdd vdd 0 dc {vdd} ac 1', 'Vss vss 0 0', '')
    aneg = gain(f'Vdd vdd 0 {vdd}', 'Vss vss 0 dc 0 ac 1', '')
    return {f'{f:g}': dict(PSRRp_dB=round(a - p, 1), PSRRm_dB=round(a - n, 1)) for f, a, p, n in zip(freqs, adm, apos, aneg)}


def systematic_offset():
    """input-referred systematic offset from the unity-gain follower: Vos = -(Vout - Vin) - Vout/A0"""
    net = head() + """
X1 vin vout vout vdd vss ib ota
Vin vin 0 0.9
.control
op
let dv = v(vout)-0.9
print dv
.endc
.end
"""
    dv = run(net, 'sysos')['dv']; a0 = 10 ** (ac_open(name='sysos_ac')['A0_dB'] / 20)
    return dict(follower_error_uV=dv * 1e6, input_referred_uV=(-dv - (0.9 + dv) / a0) * 1e6)


def noise(dut=None):
    """input-referred noise (open loop) and the output noise of the unity-gain follower"""
    net = head(dut=dut) + """
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 dc 0.9 ac 1
Lfb vout vinn 1G
Cfb vinn 0 1
.control
noise v(vout) Vin dec 20 1 1e8
setplot noise1
wrdata results/noise.dat inoise_spectrum
setplot noise2
print inoise_total
.endc
.end
"""
    v = run(net, 'noise')
    d = [list(map(float, l.split())) for l in open(os.path.join(OUT, 'noise.dat')) if l.strip()]
    at = lambda f: min(d, key=lambda r: abs(r[0] - f))[1]
    fol = head(dut=dut) + """
X1 vinp vout vout vdd vss ib ota
Vin vinp 0 dc 0.9 ac 1
.control
noise v(vout) Vin dec 20 1 1e9
setplot noise2
print onoise_total
.endc
.end
"""
    w = run(fol, 'noise_fol')
    return dict(en_1k_nV=at(1e3) * 1e9, en_1M_nV=at(1e6) * 1e9, vn_rms_in_1_100M_uV=v.get('inoise_total', 0) * 1e6,
                follower_out_rms_1_1G_uV=w.get('onoise_total', 0) * 1e6)


def tran_follower(corner='tt', temp=27, vdd=1.8, v0=0.8, v1=1.1, dut=None):
    """unity-gain follower; step v0 -> v1 at 1 us and back at 3 us, centred in the valid input range"""
    dv = v1 - v0
    net = head(corner, temp, vdd, dut) + f"""
X1 vin vout vout vdd vss ib ota
Vin vin 0 pulse({v0} {v1} 1u 1n 1n 2u 4u)
.control
tran 0.5n 5u
meas tran t10 when v(vout)={v0 + 0.1 * dv:.4f} rise=1
meas tran t90 when v(vout)={v0 + 0.9 * dv:.4f} rise=1
meas tran f90 when v(vout)={v0 + 0.9 * dv:.4f} fall=1
meas tran f10 when v(vout)={v0 + 0.1 * dv:.4f} fall=1
wrdata results/tran_follower.dat v(vin) v(vout)
.endc
.end
"""
    v = run(net, f'tran_{corner}_{temp}')
    d = [list(map(float, l.split())) for l in open(os.path.join(OUT, 'tran_follower.dat')) if l.strip()]
    band = 1e-3 * abs(dv)
    def settle(t0, t1, final):
        for t, _, _, vo in reversed([r for r in d if t0 <= r[0] <= t1]):
            if abs(vo - final) > band: return (t - t0) * 1e9
        return 0.0
    return dict(step_V=[v0, v1], SR_rise_V_us=0.8 * dv / (v['t90'] - v['t10']) / 1e6,
                SR_fall_V_us=0.8 * dv / (v['f10'] - v['f90']) / 1e6,
                settle_rise_ns=settle(1e-6, 2.99e-6, v1), settle_fall_ns=settle(3e-6, 4.99e-6, v0))


def swing():
    net = head() + """
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 0.9
Vn vinn 0 0.9
.control
dc Vin 0.88 0.92 0.02m
let g = deriv(v(vout))
meas dc gpk max g
let thr = gpk/10
meas dc vlo find v(vout) when g=thr rise=1
meas dc vhi find v(vout) when g=thr fall=1
.endc
.end
"""
    return run(net, 'swing')


DEVS = {'xm1': 'n', 'xm2': 'n', 'xm3': 'p', 'xm4': 'p', 'xm5': 'n', 'xm6': 'p', 'xm7': 'n'}


def icmr(corner='tt', temp=27, vdd=1.8, step=0.025):
    """Input common-mode range. A point is valid only if all three hold:
       every transistor keeps |VDS| - |VDSsat| > 0, the DC gain is within 6 dB and the
       unity-gain frequency within 10 % of their values at 0.9 V."""
    n = int(round((1.60 - 0.30) / step))
    def point(i):
        vcm = 0.30 + i * step
        lets = ''.join(f"let s_{d} = abs(@m.x1.{d}.msky130_fd_pr__{t}fet_01v8[vds]) - abs(@m.x1.{d}.msky130_fd_pr__{t}fet_01v8[vdsat])\nprint s_{d}\n" for d, t in DEVS.items())
        net = head(corner, temp, vdd) + f"""
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 dc {vcm:.3f} ac 1
Lfb vout vinn 1G
Cfb vinn 0 1
.control
op
let itail = @m.x1.xm5.msky130_fd_pr__nfet_01v8[id]
print itail
{lets}ac dec 20 1 1e10
meas ac a0 find vdb(vout) at=10
meas ac ugf when vdb(vout)=0
.endc
.end
"""
        v = run(net, 'icmr')
        sat = min(v.get(f's_{d}', -1) for d in DEVS)
        return (dict(vcm=round(vcm, 3), itail_uA=round(v.get('itail', 0) * 1e6, 3), min_sat_mV=round(sat * 1e3, 1), a0_dB=round(v.get('a0', 0), 2), ugf_MHz=round(v.get('ugf', 0) / 1e6, 3)))
    pts = pmap(point, range(n + 1))
    r0 = min(pts, key=lambda p: abs(p['vcm'] - 0.9)); ref, a_ref = r0['ugf_MHz'], r0['a0_dB']
    def span(ok):
        k = min(range(len(pts)), key=lambda j: abs(pts[j]['vcm'] - 0.9))
        if not ok(pts[k]): return None
        i = j = k
        while i > 0 and ok(pts[i - 1]): i -= 1
        while j < len(pts) - 1 and ok(pts[j + 1]): j += 1
        return [pts[i]['vcm'], pts[j]['vcm']]
    return dict(valid=span(lambda p: p['min_sat_mV'] > 0 and p['ugf_MHz'] >= 0.9 * ref and p['a0_dB'] >= a_ref - 6),
                sat=span(lambda p: p['min_sat_mV'] > 0), ugf=span(lambda p: p['ugf_MHz'] >= 0.9 * ref),
                gain=span(lambda p: p['a0_dB'] >= a_ref - 6), points=pts)


def passives(rc=None, temp=27):
    """value of Rz (L = 2.35 um) and Cc (26.27 x 26.27 um) from the PDK models"""
    net = f"""* passives
.lib {LIB} tt
{rc_params(rc)}.temp {temp}
XR a 0 0 sky130_fd_pr__res_high_po_0p35 L=2.35 mult=1 m=1
Va a 0 dc 0 ac 1
XC c 0 sky130_fd_pr__cap_mim_m3_1 W=26.27 L=26.27 MF=1 m=1
Vc c 0 dc 0 ac 1
.control
ac lin 1 1meg 1meg
let rz = 1/mag(i(Va))
let cc = abs(imag(i(Vc)))/(2*pi*1e6)
print rz cc
.endc
.end
"""
    v = run(net, 'passives')
    return dict(rz_k=round(v.get('rz', 0) / 1e3, 4), cc_p=round(v.get('cc', 0) * 1e12, 4))


def rc_corners(dut=None):
    """5 process x {-40,27,125} C x {1.62,1.98} V x 3 Rz corners x 3 Cc corners = 270 runs"""
    vals = {(r, c): passives((r, c)) for r in R_CORNERS for c in C_CORNERS}
    t = vals[('typ', 'typ')]
    for r in R_CORNERS:
        for c in C_CORNERS:
            v = vals[(r, c)]; print(f'  Rz {r:>4} = {v["rz_k"]:.3f} kOhm   Cc {c:>4} = {v["cc_p"]:.3f} pF')
    if not (vals[('high', 'typ')]['rz_k'] > 1.1 * t['rz_k'] and vals[('typ', 'high')]['cc_p'] > 1.05 * t['cc_p']):
        raise SystemExit('R/C corners: the PDK corner parameters had no effect on Rz / Cc; check the model library')
    jobs = [(r, c, k, tc, vdd) for r in R_CORNERS for c in C_CORNERS for k, tc, vdd in itertools.product(CORNERS, TEMPS, (1.62, 1.98))]
    def one(j):
        r, c, k, tc, vdd = j
        x = ac_open(k, tc, vdd, dut=dut, name='rc', rc=(r, c))
        return dict(rz=r, cc=c, rz_k=vals[(r, c)]['rz_k'], cc_p=vals[(r, c)]['cc_p'], corner=k, temp=tc, vdd=vdd,
                    UGF_MHz=x['UGF_MHz'], PM_deg=x['PM_deg'], A0_dB=x['A0_dB'])
    rows = pmap(one, jobs)
    good = [r for r in rows if r['PM_deg'] is not None and r['UGF_MHz']]
    if len(good) < len(rows):
        raise SystemExit(f'R/C corners: {len(rows) - len(good)} of {len(rows)} runs gave no result (see the ngspice error above)')
    w_pm = min(good, key=lambda r: r['PM_deg']); w_ugf = min(good, key=lambda r: r['UGF_MHz'])
    return dict(values_27C={f'{r}/{c}': v for (r, c), v in vals.items()}, worst_pm=w_pm, worst_ugf=w_ugf, runs=len(rows), rows=rows)


def rc_edges(dut=None):
    """R/C corners at the edges of the all-corner input range instead of 0.9 V:
    0.80 V at 1.62 / 1.8 / 1.98 V and 1.05 V at 1.8 / 1.98 V (1.05 V is outside the 1.62 V range).
    Only the three R/C combinations that set the worst cases at 0.9 V are run (low Cc for phase
    margin, low Rz with high Cc for bandwidth): 3 x 5 process x 3 T x 5 = 225 runs."""
    combos = (('low', 'low'), ('high', 'low'), ('low', 'high'))
    jobs = [(vcm, r, c, k, tc, vdd) for vcm, vdds in ((0.80, (1.62, 1.8, 1.98)), (1.05, (1.8, 1.98)))
            for r, c in combos for k, tc, vdd in itertools.product(CORNERS, TEMPS, vdds)]
    def one(j):
        vcm, r, c, k, tc, vdd = j
        x = ac_open(k, tc, vdd, vcm=vcm, dut=dut, name='rce', rc=(r, c))
        return dict(vcm=vcm, rz=r, cc=c, corner=k, temp=tc, vdd=vdd, UGF_MHz=x['UGF_MHz'], PM_deg=x['PM_deg'], A0_dB=x['A0_dB'])
    rows = pmap(one, jobs)
    bad = [r for r in rows if r['PM_deg'] is None or not r['UGF_MHz']]
    if bad: raise SystemExit(f'R/C edge corners: {len(bad)} runs gave no result')
    out = dict(runs=len(rows), rows=rows)
    for vcm in (0.80, 1.05):
        g = [r for r in rows if r['vcm'] == vcm]
        out[f'worst_pm_{vcm}V'] = min(g, key=lambda r: r['PM_deg']); out[f'worst_ugf_{vcm}V'] = min(g, key=lambda r: r['UGF_MHz'])
    return out


def follower_vout(corner='tt', temp=27, vdd=1.8, dut=None):
    net = head(corner, temp, vdd, dut) + """
X1 vinp vout vout vdd vss ib ota
Vin vinp 0 dc 0.9
.control
op
let dvn = (v(vout)-0.9)*1e9
print dvn
.endc
.end
"""
    return 0.9 + run(net, 'fol_op')['dvn'] * 1e-9


def poles_zeros(dut=None):
    """open-loop poles and zeros (TT, 27 C, 1.8 V); vinn is set to the follower output so vout sits at the operating point"""
    vn = follower_vout(dut=dut)
    net = head(dut=dut) + f"""
X1 vinp vinn vout vdd vss ib ota
Vin vb 0 dc 0.9
Rin vb vinp 1
Vn vinn 0 dc {vn:.10f}
.control
pz vinp 0 vout 0 vol pz
print all
.endc
.end
"""
    f = os.path.join(OUT, 'pz.sp'); open(f, 'w').write(net)
    r = subprocess.run(['ngspice', '-b', f], capture_output=True, text=True, cwd=HERE, env=NGENV)
    out = {'poles': [], 'zeros': []}
    for kind, re_, im in re.findall(r'^(pole|zero)\(\d+\)\s*=\s*([-+0-9.eE]+),\s*([-+0-9.eE]+)', r.stdout, re.M):
        f = complex(float(re_), float(im)) / (2 * math.pi)
        if 1e3 < abs(f) < 1e9 and f.imag >= 0:
            out[kind + 's'].append([round(f.real / 1e6, 3), round(f.imag / 1e6, 3)])   # MHz, upper half plane only
    for k in out: out[k].sort(key=lambda p: abs(complex(*p)))
    return out


def mirror_cap(dut=None):
    """capacitance at the mirror node n1 (AC current injected into n1), and the phase margin with it cancelled"""
    src = open(dut or DUT).read()
    inj = os.path.join(OUT, 'ota_inj.spice'); open(inj, 'w').write(src.replace('.ends ota', 'Iinj vss n1 dc 0 ac 1\n.ends ota'))
    net = head(dut=inj) + """
X1 vinp vinn vout vdd vss ib ota
Vin vinp 0 dc 0.9
Lfb vout vinn 1G
Cfb vinn 0 1
.control
ac lin 1 10meg 10meg
let cn1 = imag(1/v(x1.n1))/(2*pi*10e6)
let gn1 = real(1/v(x1.n1))
print cn1 gn1
.endc
.end
"""
    v = run(net, 'cn1'); c, g = v['cn1'], v['gn1']
    neg = os.path.join(OUT, 'ota_mirror_cancelled.spice'); open(neg, 'w').write(src.replace('.ends ota', f'Cneg n1 0 {-c:.4e}\n.ends ota'))
    r = ac_open(dut=neg, name='mirror_cancelled')
    return dict(C_n1_fF=round(c * 1e15, 1), g_n1_uS=round(g * 1e6, 1), p3_MHz=round(g / (2 * math.pi * c) / 1e6, 1),
                PM_mirror_cancelled_deg=r['PM_deg'], UGF_mirror_cancelled_MHz=r['UGF_MHz'])


def saturation_margins(corner='tt', temp=27, vdd=1.8, vcm=0.9):
    """|VDS| - |VDSsat| and gds of every transistor at one operating point (follower)"""
    lets = ''.join(f"let s_{d} = abs(@m.x1.{d}.msky130_fd_pr__{t}fet_01v8[vds])*1e3\nlet t_{d} = abs(@m.x1.{d}.msky130_fd_pr__{t}fet_01v8[vdsat])*1e3\n"
                   f"let g_{d} = @m.x1.{d}.msky130_fd_pr__{t}fet_01v8[gds]*1e6\nprint s_{d} t_{d} g_{d}\n" for d, t in DEVS.items())
    net = head(corner, temp, vdd) + f"""
X1 vinp vout vout vdd vss ib ota
Vin vinp 0 dc {vcm}
.control
op
{lets}.endc
.end
"""
    v = run(net, f'sat_{corner}_{temp}_{vdd}')
    return {d: dict(vds_mV=round(v[f's_{d}'], 1), vdsat_mV=round(v[f't_{d}'], 1), gds_uS=round(v[f'g_{d}'], 3)) for d in DEVS}


def montecarlo(n=200):
    def one(s):
        net = f"""* mc
.option seed={s}
.lib {LIB} tt_mm
.include {DUT}
Vdd vdd 0 1.8
Vss vss 0 0
Ib vdd ib 10u
X1 vin vout vout vdd vss ib ota
Vin vin 0 0.9
.control
op
let vos = v(vout)-0.9
print vos
.endc
.end
"""
        v = run(net, 'mc')
        return v['vos'] * 1e3 if 'vos' in v else None
    return [o for o in pmap(one, range(1, n + 1)) if o is not None]


def save(res):
    json.dump(res, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)


if __name__ == '__main__':
    # --resume keeps the stages already in summary.json (it is saved after every stage)
    sj = os.path.join(OUT, 'summary.json')
    res = json.load(open(sj)) if '--resume' in sys.argv and os.path.exists(sj) else {}
    todo = lambda k: k not in res
    print(f'ngspice jobs in parallel: {JOBS}')
    if ac_open()['PM_deg'] is None:      # one quick run first, so a broken setup stops here
        raise SystemExit('ngspice could not simulate the OTA (see the error above); check the PDK path and sim/.spiceinit')
    if todo('nominal'): res['nominal'] = ac_open(); save(res)
    print('== Nominal ==', res['nominal'])
    if todo('tran'): res['tran'] = tran_follower(); save(res)
    print('tran (0.8 -> 1.1 V step)', res['tran'])
    if todo('psrr'): res['psrr'] = psrr(); save(res)
    print('PSRR vs frequency', res['psrr'])
    if todo('systematic_offset'): res['systematic_offset'] = systematic_offset(); save(res)
    print('systematic offset', res['systematic_offset'])
    if '--quick' not in sys.argv:
        print('== PVT corners (typical passives) ==')
        if todo('pvt'):
            def one(k):
                c, t, vdd = k; r = ac_open(c, t, vdd); r.update(corner=c, temp=t, vdd=vdd); return r
            res['pvt'] = pmap(one, list(itertools.product(CORNERS, TEMPS, VDDS))); save(res)
        for r in res['pvt']:
            print(f"{r['corner']} {r['temp']:>4} {r['vdd']}: A0={r['A0_dB']:.1f} dB UGF={r['UGF_MHz']:.1f} MHz PM={r['PM_deg']:.1f} P={r['P_uW']:.0f} uW")
        if todo('noise'): res['noise'] = noise(); save(res)
        print('noise', res['noise'])
        if todo('swing'): res['swing'] = swing(); save(res)
        print('swing', res['swing'])
    if '--quick' not in sys.argv and '--post' not in sys.argv:
        if todo('icmr_tt'):
            ic = icmr(); res['icmr_tt'] = {k: ic[k] for k in ('valid', 'sat', 'ugf', 'gain')}; res['icmr_tt_points'] = ic['points']; save(res)
        ic = res['icmr_tt']
        print('ICMR (TT, 27 C, 1.8 V): valid', ic['valid'], ' [saturation', ic['sat'], ' UGF', ic['ugf'], ' gain', ic['gain'], ']')
        if todo('icmr_corners'):
            worst = []
            for c, t, vdd in itertools.product(CORNERS, TEMPS, (1.62, 1.8)):
                w = icmr(c, t, vdd, step=0.05); worst.append(dict(corner=c, temp=t, vdd=vdd, valid=w['valid']))
                print(f'  ICMR {c} {t:>4} C {vdd} V: valid {w["valid"]}', flush=True)
            res['icmr_corners'] = worst
            for vdd in (1.8, 1.62):
                at = [w for w in worst if w['vdd'] == vdd]
                failed = [f"{w['corner']} {w['temp']} C" for w in at if not w['valid']]
                if failed:       # a corner with no valid range at all is a failure, not something to skip
                    res[f'icmr_all_corners_{vdd}V'] = dict(failed_corners=failed)
                else:
                    lo, hi = max(w['valid'][0] for w in at), min(w['valid'][1] for w in at)
                    res[f'icmr_all_corners_{vdd}V'] = [lo, hi] if lo <= hi else dict(failed_corners=['no common range'])
            save(res)
        for vdd in (1.8, 1.62):
            r = res[f'icmr_all_corners_{vdd}V']
            print(f'ICMR valid at every corner, VDD = {vdd} V:', r if isinstance(r, list) else f'FAIL {r}')
        if todo('analysis'):
            a = dict(poles_zeros=poles_zeros(), mirror=mirror_cap(),
                     sat_tt=saturation_margins(), sat_sf_m40_1v62=saturation_margins('sf', -40, 1.62),
                     gain_sf_m40_1v62_vcm0v8=ac_open('sf', -40, 1.62, vcm=0.8)['A0_dB'],
                     passives_temp={t: passives(temp=t) for t in TEMPS})
            res['analysis'] = a; save(res)
        a = res['analysis']
        print('poles (MHz):', a['poles_zeros']['poles'], ' zeros (MHz):', a['poles_zeros']['zeros'])
        print('mirror node:', a['mirror'])
        print('saturation margins, SF -40 C 1.62 V:', a['sat_sf_m40_1v62'])
        print('gain at SF -40 C 1.62 V with VCM = 0.8 V:', a['gain_sf_m40_1v62_vcm0v8'], 'dB')
        print('Rz / Cc vs temperature:', a['passives_temp'])
    if '--quick' not in sys.argv and ('--post' not in sys.argv or '--rc' in sys.argv):
        if todo('rc_corners'): res['rc_corners'] = rc_corners(DUT); save(res)
        rc = res['rc_corners']
        sel = lambda r: {k: r[k] for k in ('rz', 'cc', 'rz_k', 'cc_p', 'corner', 'temp', 'vdd')}
        print('R/C spread corners (%d runs): worst PM %.1f deg at %s; worst UGF %.2f MHz at %s' % (
            rc['runs'], rc['worst_pm']['PM_deg'], sel(rc['worst_pm']), rc['worst_ugf']['UGF_MHz'], sel(rc['worst_ugf'])))
        if todo('rc_edges'): res['rc_edges'] = rc_edges(DUT); save(res)
        e = res['rc_edges']; sel = lambda r: {k: r[k] for k in ('rz', 'cc', 'corner', 'temp', 'vdd')}
        for vcm in (0.80, 1.05):
            w, u = e[f'worst_pm_{vcm}V'], e[f'worst_ugf_{vcm}V']
            print('R/C corners at VCM = %.2f V: worst PM %.1f deg at %s; worst UGF %.2f MHz at %s' % (vcm, w['PM_deg'], sel(w), u['UGF_MHz'], sel(u)))
    if '--nomc' not in sys.argv and '--quick' not in sys.argv:
        if todo('mc_offset_mV'):
            offs = montecarlo(int(os.environ.get('MC_N', 200)))
            m, s = statistics.mean(offs), statistics.pstdev(offs)
            res['mc_offset_mV'] = dict(n=len(offs), mean=m, sigma=s, std_error_of_mean=s / math.sqrt(len(offs)), data=offs); save(res)
        mc = res['mc_offset_mV']
        print('MC offset mean %.3f mV sigma %.3f mV (n=%d, standard error of mean %.3f mV)' % (mc['mean'], mc['sigma'], mc['n'], mc['std_error_of_mean']))
    save(res)
    print('done ->', sj)
