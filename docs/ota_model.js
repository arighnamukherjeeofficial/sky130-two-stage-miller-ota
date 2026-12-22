// OTA behavioural model, calibrated to ngspice (SKY130 TT, 27 C, VDD 1.8 V)
// Small signal: two-stage nodal model with Miller Cc + Rz, mirror pole, excess delay.
// Large signal: tanh input pair (slews at Itail), clipped second stage, output swing limits.
const OTA = {
  base: {gm1: 207.4e-6, g1: 1.643e-6, gm6: 1.3316e-3, g2: 11.67e-6, C1: 0.98e-12, Cn1: 0.212e-12,
         gm3: 125.1e-6, C2x: 0.104e-12, CL: 2e-12, Cc: 1.4e-12, Rz: 3305, Itail: 18.65e-6, I7: 101.6e-6,
         tau: 0.54e-9, vlo: 0.155, vhi: 1.658},
  // scale bias-dependent parameters with Ibias (uA, nominal 10)
  params(o) {
    const b = this.base, k = o.ib / 10, p = Object.assign({}, b);
    p.gm1 = b.gm1 * k ** 0.8; p.gm3 = b.gm3 * k ** 0.6; p.gm6 = b.gm6 * k ** 0.55;
    p.g1 = b.g1 * k; p.g2 = b.g2 * k; p.Itail = b.Itail * k; p.I7 = b.I7 * k;
    p.CL = o.cl * 1e-12; p.Cc = o.cc * 1e-12; p.Rz = o.rz * 1e3;
    return p;
  },
  H(p, f) { // complex response vo/vid at f (Hz), returns [re, im]
    const w = 2 * Math.PI * f, C = (a, b) => [a, b];
    const add = (a, b) => [a[0] + b[0], a[1] + b[1]], mul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
    const div = (a, b) => { const d = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d]; };
    const pm = p.gm3 / p.Cn1;
    const Gm = mul(C(p.gm1 / 2, 0), add(C(1, 0), div(C(1, 0), C(1, w / pm))));
    const Yc = div(C(1, 0), C(p.Rz, -1 / (w * p.Cc)));           // 1/(Rz + 1/sCc)
    const a11 = add(C(p.g1, w * p.C1), Yc), a12 = [-Yc[0], -Yc[1]];
    const a21 = add(C(p.gm6, 0), [-Yc[0], -Yc[1]]), a22 = add(C(p.g2, w * (p.CL + p.C2x)), Yc);
    const det = add(mul(a11, a22), [-mul(a12, a21)[0], -mul(a12, a21)[1]]);
    const vo = div(mul(a21, Gm), det);
    return mul(vo, C(Math.cos(-w * p.tau), Math.sin(-w * p.tau)));
  },
  bode(p) {
    const out = []; let ph0 = null, prev = 0, unwrap = 0;
    for (let i = 0; i <= 360; i++) {
      const f = 10 ** (i / 40), h = this.H(p, f);
      let ph = Math.atan2(h[1], h[0]) * 180 / Math.PI;
      if (ph0 !== null) { while (ph + unwrap - prev > 180) unwrap -= 360; while (ph + unwrap - prev < -180) unwrap += 360; }
      ph += unwrap; prev = ph; ph0 = ph;
      out.push([f, 20 * Math.log10(Math.hypot(h[0], h[1])), ph]);
    }
    const r = {a0: out[0][1], ugf: null, pm: null, data: out};
    for (let i = 1; i < out.length; i++) if (out[i - 1][1] >= 0 && out[i][1] < 0) {
      const t = out[i - 1][1] / (out[i - 1][1] - out[i][1]);
      r.ugf = 10 ** (Math.log10(out[i - 1][0]) + t * (Math.log10(out[i][0]) - Math.log10(out[i - 1][0])));
      r.pm = 180 + out[i - 1][2] + t * (out[i][2] - out[i - 1][2]); break;
    }
    return r;
  },
  step(p, v0 = 0.6, v1 = 1.2, T = 1e-6) { // unity-gain follower, input step at t = 0.1T
    const dt = 2e-11, n = Math.round(T / dt), C2 = p.CL + p.C2x, pm = p.gm3 / p.Cn1, Rz = Math.max(p.Rz, 200); // 200 ohm floor keeps the explicit solver stable
    let v1n = 0, vo = v0, vc = 0, im = p.Itail / 2;  // deviations of n2 from op, output, Cc-branch voltage, mirror current
    const vdel = [], nd = Math.max(1, Math.round(p.tau / dt)); for (let i = 0; i < nd; i++) vdel.push(v0);
    const res = []; const every = Math.round(n / 500);
    for (let i = 0; i < n; i++) {
      const t = i * dt, vin = t < 0.1 * T ? v0 : v1;
      const vfb = vdel[i % nd]; vdel[i % nd] = vo;            // excess delay in the feedback path
      const x = p.gm1 * (vin - vfb) / p.Itail, th = Math.tanh(x);
      const iM2 = p.Itail / 2 * (1 + th), iM1 = p.Itail / 2 * (1 - th);
      im += dt * pm * (iM1 - im);                              // mirror pole
      const inj = im - iM2;                                    // current into n2
      const ic = (v1n - (vo - v0) - vc) / Rz;                // Cc branch current n2 -> out
      const i6 = Math.max(0, p.I7 - p.gm6 * v1n);              // M6 current (clipped)
      v1n += dt * (inj - p.g1 * v1n - ic) / p.C1;
      vc += dt * ic / p.Cc;
      vo += dt * (i6 - p.I7 - p.g2 * (vo - v0) + ic) / C2;
      vo = Math.min(p.vhi, Math.max(p.vlo, vo));
      if (i % every === 0) res.push([t, vin, vo]);
    }
    // slew (10-90 %) and 0.1 % settling of the step
    const dv = v1 - v0, lo = v0 + 0.1 * dv, hi = v0 + 0.9 * dv; let t10 = null, t90 = null, ts = null;
    for (const [t, , v] of res) { if (t10 === null && v >= lo) t10 = t; if (t90 === null && v >= hi) t90 = t; }
    for (let i = res.length - 1; i >= 0; i--) if (Math.abs(res[i][2] - v1) > 1e-3 * Math.abs(dv)) { ts = res[i][0] - 0.1 * T; break; }
    return {data: res, sr: (t10 !== null && t90 !== null) ? 0.8 * dv / (t90 - t10) / 1e6 : null, ts};
  }
};
if (typeof module !== 'undefined') module.exports = OTA;
