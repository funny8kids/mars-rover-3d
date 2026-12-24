// ─── the site plan ─── single source of truth for the street grid, frontage rule and footprint → disc geometry.
export const STREET_HW = 6; export const PAVEMENT = 1.5; export const SETBACK = 4;   // trafficable half-width; graded shoulder; first wall past shoulder
export const CORRIDOR = 3.2;     // daylight the rover needs between two footprints
// CORRIDOR = 2 × BODY_R. MOUTH is a *drivable* gap in daylight (1.2 m margin each side);
// shared by main.js `scan()` (seams) and props.js placement rules.
export const MOUTH = 1.2;
export const STREETS = [         // 3×3 lattice of 60 m blocks: two avenues + two streets
  { id: 'west-avenue', a: [-30, -90], b: [-30, 90] },
  { id: 'east-avenue', a: [30, -90], b: [30, 90] },
  { id: 'south-street', a: [-90, -30], b: [90, -30] },
  { id: 'north-street', a: [-90, 30], b: [90, 30] },
];
export const CELL_EDGE = 30;     // centreline of the streets that bound a block
// Furthest lot centre from its cell centre: half-width + shoulder + setback to the far corner.
export const frontageLimit = (w, d) =>
  CELL_EDGE - (STREET_HW + PAVEMENT + SETBACK) + Math.hypot(w, d) / 2 - Math.min(w, d) / 2;
// Nearest street direction a building presents its front to.
export function faceOf(x, z) {
  const ax = Math.abs(x), az = Math.abs(z);
  if (Math.max(ax, az) < CELL_EDGE) return 0;                 // inside the core: face south
  return ax > az ? (x < 0 ? Math.PI / 2 : -Math.PI / 2)       // west/east of the grid
                 : (z < 0 ? Math.PI : 0);                     // north/south of the grid
}

// Cover a rectangle with the fewest discs that hold the outline: n along the long axis, each
// through the corners it owns; share width floors at SHARE_MIN (1.2 m). `hw`/`hd` are the disc's
// share half-extents (bulge = r − min(hw,hd), read by tools/disc-audit-probe.js).
export const SHARE_MIN = 1.2;
export function coverDiscs(w, d, maxR = 9) {
  const L = Math.max(w, d), S = Math.min(w, d), wide = w >= d;
  let n = Math.max(1, Math.min(12, Math.ceil(L / Math.max(S, SHARE_MIN)))), r = Math.hypot(L / (2 * n), S / 2);
  while (r > maxR && n < 12) { n++; r = Math.hypot(L / (2 * n), S / 2); }
  const out = [], halfL = L / (2 * n), halfS = S / 2; for (let i = 0; i < n; i++) {
    const t = n === 1 ? 0 : -L / 2 + (L / n) * (i + 0.5);
    out.push({ dx: wide ? t : 0, dz: wide ? 0 : t, r, hw: wide ? halfL : halfS, hd: wide ? halfS : halfL });
  }
  return out;
}
// The same discs in world space, for pre-commit clearance tests.
export function discLayout(w, d, cx, cz, ry = 0) {
  const cos = Math.cos(ry), sin = Math.sin(ry);
  return coverDiscs(w, d).map(p => ({ x: cx + p.dx * cos + p.dz * sin, z: cz - p.dx * sin + p.dz * cos, r: p.r }));
}

// Cover a point cloud (boulder face, stair risers, pipe run) with discs. Long axis = two
// farthest-point sweeps and sets the reported hw/hd/ry frame (not the disc placement).
// Components join within `minShare`; inside each, a greedy nearest-neighbour walk budgeted by
// walk length (a curve costs its true length); each share's disc is measured from its own points
// (midpoint of farthest pair, r = furthest member). Deterministic (buffer order, strict `>` ties,
// components in first-index order, shared ceiling 12 discs). O(n²).
export function coverPointDiscs(pts, minShare = 3) {
  const n = pts.length / 2;
  if (!n) return [];
  const px = i => pts[2 * i], pz = i => pts[2 * i + 1];
  let mx = 0, mz = 0; for (let i = 0; i < n; i++) { mx += px(i); mz += pz(i); } mx /= n; mz /= n;
  let ia = 0, best = -1;
  for (let i = 0; i < n; i++) { const q = (px(i) - mx) ** 2 + (pz(i) - mz) ** 2; if (q > best) { best = q; ia = i; } }
  const ax = px(ia), az = pz(ia);
  let ib = ia; best = -1;
  for (let i = 0; i < n; i++) { const q = (px(i) - ax) ** 2 + (pz(i) - az) ** 2; if (q > best) { best = q; ib = i; } }
  const L = Math.sqrt(best);
  if (L < 1e-9) return [{ x: ax, z: az, r: 0, hw: 0, hd: 0, ry: 0 }];
  const bx = px(ib), bz = pz(ib), ux = (bx - ax) / L, uz = (bz - az) / L, cx = (ax + bx) / 2, cz = (az + bz) / 2;
  // world → cloud basis (matches tools/disc-audit-probe.js `outsideRect`): u = x·cos ry − z·sin ry;
  // the u axis is (ux, uz), so cos ry = ux and sin ry = −uz.
  const ry = Math.atan2(-uz, ux), uAt = (x, z) => (x - cx) * ux + (z - cz) * uz, vAt = (x, z) => (x - cx) * uz - (z - cz) * ux;

  // ─── 1. connected components, joined within one share ───
  const root = Int32Array.from({ length: n }, (_, i) => i), cellOf = new Map(), gi = v => Math.floor(v / minShare);
  const find = i => { while (root[i] !== i) { root[i] = root[root[i]]; i = root[i]; } return i; };
  for (let i = 0; i < n; i++) { const key = gi(px(i)) + ':' + gi(pz(i)); let list = cellOf.get(key); if (!list) cellOf.set(key, list = []); list.push(i); }
  const reach = minShare * minShare;
  for (let i = 0; i < n; i++) {
    const gx = gi(px(i)), gz = gi(pz(i));
    for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) {
      const list = cellOf.get((gx + dx) + ':' + (gz + dz));
      if (!list) continue;
      for (const j of list) {
        if (j === i) continue;
        const ddx = px(j) - px(i), ddz = pz(j) - pz(i);
        if (ddx * ddx + ddz * ddz < reach) { const ra = find(i), rb = find(j); if (ra !== rb) root[Math.max(ra, rb)] = Math.min(ra, rb); }
      }
    }
  }
  const comps = new Map(); for (let i = 0; i < n; i++) { const r = find(i); let c = comps.get(r); if (!c) comps.set(r, c = []); c.push(i); }

  // ─── 2. one disc per share of walk, measured off its own points ───
  let budget = 12;                       // same ceiling `coverDiscs` holds a footprint to
  const discs = [];
  for (const g of comps.values()) {
    const m = g.length, used = new Uint8Array(m), walk = new Int32Array(m), arc = new Float64Array(m);
    walk[0] = 0; used[0] = 1;
    for (let s = 1; s < m; s++) {
      const ci = walk[s - 1], cxp = px(g[ci]), czp = pz(g[ci]); let q = Infinity, h = -1;
      for (let t = 0; t < m; t++) {
        if (used[t]) continue;
        const dx = px(g[t]) - cxp, dz = pz(g[t]) - czp, d = dx * dx + dz * dz;
        if (d < q) { q = d; h = t; }
      }
      used[h] = 1; walk[s] = h; arc[s] = arc[s - 1] + Math.sqrt(q);
    }
    const P = arc[m - 1], want = Math.ceil(P / minShare) || 1, k = Math.max(1, Math.min(budget, want));   // ≥1 disc per component
    budget -= k;
    for (let s = 0; s < k; s++) {
      const lo = P * s / k, hi = P * (s + 1) / k, sh = [];   // share s = arc in [s·P/k, (s+1)·P/k]
      for (let t = 0; t < m; t++) if (arc[t] >= lo && arc[t] <= hi) sh.push(g[walk[t]]);
      if (!sh.length) continue;
      // Share diameter by two anchor-fixed sweeps (first → farthest → farthest).
      let a = 0, best = -1; const sx0 = px(sh[0]), sz0 = pz(sh[0]);
      for (let i = 0; i < sh.length; i++) { const q = (px(sh[i]) - sx0) ** 2 + (pz(sh[i]) - sz0) ** 2; if (q > best) { best = q; a = i; } }
      let b = a; best = -1; const sxa = px(sh[a]), sza = pz(sh[a]);
      for (let i = 0; i < sh.length; i++) { const q = (px(sh[i]) - sxa) ** 2 + (pz(sh[i]) - sza) ** 2; if (q > best) { best = q; b = i; } }
      // centre = midpoint of the farthest pair; r = furthest member from it.
      const x = (px(sh[a]) + px(sh[b])) / 2, z = (pz(sh[a]) + pz(sh[b])) / 2;
      let r = 0, hw = 0, hd = 0; const cu = uAt(x, z), cv = vAt(x, z);
      for (const i of sh) {
        const pxi = px(i), pzi = pz(i), d = Math.hypot(pxi - x, pzi - z); if (d > r) r = d;
        const au = Math.abs(uAt(pxi, pzi) - cu), av = Math.abs(vAt(pxi, pzi) - cv);
        if (au > hw) hw = au; if (av > hd) hd = av;
      }
      discs.push({ x, z, r, hw, hd, ry });
    }
  }
  return discs;
}

// ─── what counts as a wall ─── both emitters (terrain.js `stoneMeasurement`, props.js `solidify`)
// ask the same question: |normal·up| > BAND_NY is floor/plate, vertical run < BAND_STEP is a kerb lip;
// band [ground + RIDE, ground + ROOF] is the hull envelope from physics.js.
export const BAND_NY = 0.7;       // |normal·up| above this is a surface you drive over, not into
export const BAND_STEP = 0.12;    // vertical run below this is a step, not an obstacle
// Prop family: `${id}#${i}` legs are one rigid object (audit exempts same-family pairs).
export const discFamily = s => (s || '').replace(/#\d+$/, '');
// How far one disc reaches past the kerb and its shoulder. Positive = standing in the road.
export const streetEncroach = (x, z, r) => {
  let worst = -Infinity;
  for (const s of STREETS) worst = Math.max(worst, STREET_HW + PAVEMENT - (distToSeg(x, z, s.a, s.b) - r));
  return worst;
};
// Layout audit against the discs physics reads: no carriageway intrusion; different props must
// not overlap raw discs (two push-outs fight: "WASD stopped working"), gaps < CORRIDOR are tight;
// same-prop discs exempt (one axis, perpendicular escape).
export function audit(items) {
  const blocks = [], tight = [], intrusions = [], clearOf = STREET_HW + PAVEMENT, base = discFamily;
  for (let i = 0; i < items.length; i++) {
    const a = items[i], ax = a.x, az = a.z, ar = a.r, ap = a.prop, ab = ap ? base(ap) : null;
    for (const s of STREETS) { const d = distToSeg(ax, az, s.a, s.b) - ar; if (d < clearOf) intrusions.push({ id: a.id, street: s.id, encroach: +(clearOf - d).toFixed(1) }); }
    for (let j = i + 1; j < items.length; j++) {
      const b = items[j]; if (ap && ab === base(b.prop)) continue;
      const gap = Math.hypot(ax - b.x, az - b.z) - ar - b.r, at = [ax, az, ar, b.x, b.z, b.r];
      if (gap < 0) blocks.push({ a: a.id, b: b.id, gap: +gap.toFixed(1), at });
      else if (gap < CORRIDOR) tight.push({ a: a.id, b: b.id, gap: +gap.toFixed(1), at });
    }
  }
  return { blocks, tight, intrusions };
}

// Does a ring of discs actually close? `audit` exempts same-prop pairs, so a rampart ring is
// invisible to it: flood the annulus over cells no padded disc covers from the inner edge;
// reaching the outer edge is a hole (cell size ≈ 1.4 m of arc = test resolution).
export function sealCheck(discs, { r0 = 104, r1 = 130, body = 1.6, na = 480, nr = 28 } = {}) {
  const TAU = Math.PI * 2, open = new Uint8Array(na * nr), dr = (r1 - r0) / nr, pad = new Float64Array(discs.length);
  for (let k = 0; k < discs.length; k++) { const p = discs[k].r + body; pad[k] = p * p; }
  for (let j = 0; j < nr; j++) {
    const r = r0 + (j + 0.5) * dr;
    for (let i = 0; i < na; i++) {
      const th = (i / na) * TAU, x = Math.cos(th) * r, z = Math.sin(th) * r;
      let blocked = false; for (let k = 0; k < discs.length; k++) { const d = discs[k], dx = x - d.x, dz = z - d.z; if (dx * dx + dz * dz < pad[k]) { blocked = true; break; } }
      open[j * na + i] = blocked ? 0 : 1;
    }
  }
  // BFS from the inner edge outwards; `i` wraps, `j` does not.
  const seen = new Uint8Array(na * nr), queue = [], reachOuter = new Uint8Array(na); let outer = 0;
  for (let i = 0; i < na; i++) if (open[i]) { seen[i] = 1; queue.push(i); }
  for (let q = 0; q < queue.length; q++) {
    const c = queue[q], i = c % na, j = (c - i) / na;
    if (j === nr - 1) { outer++; reachOuter[i] = 1; }
    const nb = [((i + 1) % na) + j * na, ((i - 1 + na) % na) + j * na];
    if (j + 1 < nr) nb.push(i + (j + 1) * na); if (j > 0) nb.push(i + (j - 1) * na);
    for (const n of nb) if (open[n] && !seen[n]) { seen[n] = 1; queue.push(n); }
  }
  // Widest contiguous run of leaked angles, in metres of arc at the outer edge.
  let run = 0, widest = 0;
  for (let k = 0; k < na * 2 && run <= na; k++) { if (!reachOuter[k % na]) { run = 0; continue; } run++; widest = Math.max(widest, Math.min(run, na)); }
  let holes = 0; for (let i = 0; i < na; i++) if (reachOuter[i] && !reachOuter[(i - 1 + na) % na]) holes++;
  return { closed: outer === 0, holes, widest_m: +(widest / na * TAU * r1).toFixed(1) };
}

export function distToSeg(px, pz, a, b) {
  const dx = b[0] - a[0], dz = b[1] - a[1];
  const t = Math.max(0, Math.min(1, ((px - a[0]) * dx + (pz - a[1]) * dz) / (dx * dx + dz * dz || 1)));
  return Math.hypot(px - (a[0] + dx * t), pz - (a[1] + dz * t));
}
