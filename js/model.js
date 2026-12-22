/*
 * Synthetic data generation (fixed seed) and the MMM regression fit.
 * Money units: spend is in ₹ lakh per week; 100 lakh = 1 crore.
 */

export const T = 104,
  HOLD = 14,
  TR = T - HOLD;

function mulberry32(a) {
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rnd = mulberry32(20241223);
const gauss = () => {
  let u = 0,
    v = 0;
  while (!u) u = rnd();
  while (!v) v = rnd();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
};

/** th = true carryover decay, thF = decay assumed by the fitted model. */
export const CH = [
  { n: "Google Ads", col: "var(--c1)", base: 25, th: 0.3, thF: 0.35, beta: 1900 },
  { n: "Meta Ads", col: "var(--c2)", base: 18, th: 0.4, thF: 0.35, beta: 1400 },
  { n: "YouTube", col: "var(--c3)", base: 14, th: 0.5, thF: 0.4, beta: 500 },
  { n: "Television", col: "var(--c4)", base: 45, th: 0.7, thF: 0.6, beta: 2700 },
  { n: "Print", col: "var(--c5)", base: 10, th: 0.6, thF: 0.5, beta: 800 },
  { n: "Affiliate and partner", col: "var(--c6)", base: 12, th: 0.2, thF: 0.25, beta: 900 },
];
export const NC = CH.length;
const START = Date.UTC(2024, 11, 23);
export const dateOf = (t) => new Date(START + t * 7 * 864e5);
const doyOf = (t) => {
  const d = dateOf(t);
  return Math.floor((d - Date.UTC(d.getUTCFullYear(), 0, 0)) / 864e5);
};

export const sum = (a) => a.reduce((p, x) => p + x, 0);
export const mean = (a) => sum(a) / a.length;
const adstock = (x, th) => {
  const a = [];
  let p = 0;
  for (let t = 0; t < x.length; t++) {
    p = x[t] + th * p;
    a.push(p);
  }
  return a;
};

/* ---------- calendar and external drivers ---------- */
const wk = [];
for (let t = 0; t < T; t++) {
  const doy = doyOf(t);
  wk.push({
    t,
    doy,
    ang: (2 * Math.PI * (doy - 60)) / 365.25,
    tax: doy <= 90 ? 1 : 0,
    fest: doy >= 275 && doy <= 320 ? 1 : 0,
  });
}
export const price = wk.map((w) => (w.t < 58 ? 100 : 108));
export const comp = [];
{
  let c = 1;
  for (let t = 0; t < T; t++) {
    c = 0.85 * c + 0.15 * (1 + 0.4 * gauss());
    comp.push(c);
  }
}

/* ---------- channel spend ---------- */
export const spend = CH.map(() => []);
{
  let lvl = 1;
  for (let t = 0; t < T; t++) {
    const w = wk[t],
      sf = 1 + 0.2 * Math.cos(w.ang) + 0.15 * w.fest;
    spend[0].push(CH[0].base * sf * (0.75 + 0.5 * rnd()));
    lvl = 0.6 * lvl + 0.4 * (0.7 + 0.6 * rnd());
    spend[1].push(CH[1].base * sf * lvl);
    spend[2].push(CH[2].base * (t % 13 < 5 ? 1.7 : 0.45) * (0.9 + 0.2 * rnd()));
    spend[3].push(CH[3].base * (t % 10 < 6 ? 1.5 : 0.2) * (0.9 + 0.2 * rnd()));
    spend[4].push(CH[4].base * (rnd() < 0.3 ? 2.4 : 0.5));
    spend[5].push(CH[5].base * (0.8 + 0.4 * rnd()) * (t >= 40 ? 1.4 : 1));
  }
}

/* ---------- ground truth sales ---------- */
const sTrue = CH.map((c, i) => {
  const a = adstock(spend[i], c.th),
    k = 1.2 * mean(a);
  return a.map((v) => 1 - Math.exp(-v / k));
});
export const sales = [];
for (let t = 0; t < T; t++) {
  const w = wk[t];
  let y =
    3800 +
    550 * Math.cos(w.ang) +
    300 * w.tax +
    350 * w.fest -
    45 * (price[t] - 100) -
    450 * (comp[t] - 1) +
    140 * gauss();
  CH.forEach((c, i) => {
    y += c.beta * sTrue[i][t];
  });
  sales.push(Math.round(y));
}

/* ---------- regression fit (ridge-stabilised, channel coefficients >= 0) ---------- */
const aFit = CH.map((c, i) => adstock(spend[i], c.thF));
export const cFit = aFit.map((a) => 1.5 * mean(a));
const sFit = aFit.map((a, i) => a.map((v) => 1 - Math.exp(-v / cFit[i])));
export const NP = 7 + NC;
export const feat = [];
for (let t = 0; t < T; t++) {
  const w = wk[t];
  feat.push(
    [1, Math.sin(w.ang), Math.cos(w.ang), w.tax, w.fest, price[t] - 100, comp[t] - 1].concat(
      sFit.map((s) => s[t])
    )
  );
}

function solve(A, b) {
  const n = b.length;
  for (let i = 0; i < n; i++) {
    let p = i;
    for (let r = i + 1; r < n; r++) if (Math.abs(A[r][i]) > Math.abs(A[p][i])) p = r;
    [A[i], A[p]] = [A[p], A[i]];
    [b[i], b[p]] = [b[p], b[i]];
    for (let r = i + 1; r < n; r++) {
      const f = A[r][i] / A[i][i];
      for (let c = i; c < n; c++) A[r][c] -= f * A[i][c];
      b[r] -= f * b[i];
    }
  }
  const x = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) {
    let s = b[i];
    for (let c = i + 1; c < n; c++) s -= A[i][c] * x[c];
    x[i] = s / A[i][i];
  }
  return x;
}

function fit(t0, t1) {
  let active = [...Array(NP).keys()];
  for (let it = 0; it < NC + 1; it++) {
    const n = active.length,
      A = Array.from({ length: n }, () => new Array(n).fill(0)),
      b = new Array(n).fill(0);
    for (let t = t0; t < t1; t++) {
      const f = feat[t];
      for (let i = 0; i < n; i++) {
        b[i] += f[active[i]] * sales[t];
        for (let j = 0; j < n; j++) A[i][j] += f[active[i]] * f[active[j]];
      }
    }
    const tr = A.reduce((p, r, i) => p + r[i], 0) / n;
    for (let i = 1; i < n; i++) A[i][i] += 1e-4 * tr;
    const x = solve(A, b),
      coef = new Array(NP).fill(0);
    active.forEach((k, i) => (coef[k] = x[i]));
    const bad = active.filter((k) => k >= 7 && coef[k] < 0);
    if (!bad.length) return coef;
    active = active.filter((k) => !bad.includes(k));
  }
  return new Array(NP).fill(0);
}
const dot = (c, f) => {
  let s = 0;
  for (let i = 0; i < NP; i++) s += c[i] * f[i];
  return s;
};

/** mA: fitted on all weeks (used for ROI/optimizer). mT: fitted on training weeks only. */
export const mA = fit(0, T);
export const mT = fit(0, TR);
export const predT = feat.map((f) => dot(mT, f));
export const ape = (t) => (Math.abs(predT[t] - sales[t]) / sales[t]) * 100;
export const mape = (a, b) => {
  let s = 0;
  for (let t = a; t < b; t++) s += ape(t);
  return s / (b - a);
};

/* ---------- last-52-week aggregates ---------- */
export const L0 = T - 52;
export const incr = CH.map((c, i) => sum(sFit[i].slice(L0).map((s) => mA[7 + i] * s)));
export const spend52 = CH.map((c, i) => sum(spend[i].slice(L0))); // ₹ lakh
export const curW = CH.map((c, i) => mean(spend[i].slice(L0))); // ₹ lakh per week

/** Weekly incremental policies for steady weekly spend s (₹ lakh) in channel i. */
export const resp = (i, s) => mA[7 + i] * (1 - Math.exp(-(s / (1 - CH[i].thF)) / cFit[i]));
