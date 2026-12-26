#!/usr/bin/env python3
"""Apply the megacity v5 -> v6 patch (R11 night glow budget, festival kit mounts, LOD headroom)
to a copy of src/world/megacity.js -> out/megacity.js. Exact-once string replacements."""
import sys, io, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'out', 'megacity.js')
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
SRC = os.path.join(ROOT, 'src', 'world', 'megacity.js')
src = open(SRC, encoding='utf8').read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    if n != count:
        raise SystemExit('pattern count %d != %d for: %r' % (n, count, old[:90]))
    src = src.replace(old, new)

# ── 1. header ────────────────────────────────────────────────────────────────────────────────
rep("// Megacity assembly — round 10 \"Rain-night Neon · Show 2.0 + Performance\" (WP m10) — megacity.js v5.",
    "// Megacity assembly — round 11 \"Festival Finale · Skyline Balance + Fireworks\" (WP m2) — megacity.js v6.")
rep("""//   * new exports: `SKY_CROWN_ASSET`, `SKY_CROWN_NODE_NAMES`, `SKY_CROWN_MOUNT_TABLE`,
//     `SKY_CROWN_ANCHORS`, `computeCrownMounts(plan, layout)`, `CULL`.
//
// Determinism:""",
"""//   * new exports: `SKY_CROWN_ASSET`, `SKY_CROWN_NODE_NAMES`, `SKY_CROWN_MOUNT_TABLE`,
//     `SKY_CROWN_ANCHORS`, `computeCrownMounts(plan, layout)`, `CULL`.
//
// Round 11 additions (this WP — megacity.js v6; the 140-instance table, droppedSkyline,
// layoutHash f886802a…, the 27 R9 + 14 crown showMounts and every world pose are unchanged):
//   * NIGHT GLOW BUDGET (coordinator-authorised night-only emissive budget, day/dusk = 1):
//       - seven per-group multipliers for the seven emissive `materialGroups` buckets: windows
//         (16 mega_windows atlases), ads (4 mega_ads atlases), cyan / magenta / amber / white /
//         red (the five neon_* canonical materials). All other megacity palette materials are
//         non-emissive.
//       - `plan.nightGlow = { enabled, windows, ads, cyan, magenta, amber, white, red }`
//         (static budget, DEFAULT_PLAN all 1) + live `tune = { glow, glowWindows, ... }`
//         (default 1, clamp 0..4; `glow` is a 0..1 master) + `setNightGlow(partial)`.
//       - applied on each material's `emissive` COLOUR (uniform scalar -> neon hue preserved),
//         never on `emissiveIntensity` (night_show drives the neon_* intensities and neon_life
//         the mega_ads intensity; neither touches `emissive`), so the budget composes with both.
//       - night gate w = nightF * (1 - smoothstep(0.02, 0.25, duskF)): night 1, day 0, dusk
//         reference (dayT 0.7556, duskF ~0.72) exactly 0 -> day/dusk emissive stays bit-identical;
//         at the default multipliers (all 1) the factor is exactly 1 at every hour (R10 look).
//       - live state exposed as `nightGlow` ({ enabled, weight, nightF, duskF, stormF, groups,
//         scale, effective, materials, writes }), summary in `stats.glow`.
//   * PERFORMANCE HEADROOM (for the R11 fireworks / festival-kit budget):
//       - vertex-cluster LOD grid raised: CULL.lodPx 1.2 -> 2.4, lodCellMax 1.5 -> 2.2,
//         lodAllPx 2.4 -> 3.6, lodAllCellMax 1.8 -> 2.6. Worst-case vertex error at the camera
//         envelope: hardware <= 1.2 px, far static <= 1.8 px (both inside the R10 report's own
//         "<= 2.4 px" far-static bound); the photo tripod cameras all sit well inside the
//         envelope. With the R11 festival kit mounted: hi 536,969 -> 511,567 tris (<= 520k),
//         std 439,671 -> 419,078 tris (fx + fireworks still fit 470k).
//   * NEW ASSET `mega_festival_kit` (3-node kit: mortar_pod / lantern_rig / stage_sign), loaded
//     in its own try/catch and recorded in `missing` like every other GLB (entry #20 of
//     MEGACITY_ASSETS). 14 festival mounts are resolved by `computeFestivalMounts(plan, layout)`
//     from a host-local table: 6 mortar_pod on the free second tower cap of the six kept rimwall
//     chords (x +76 top 179.2 / x -80 top 178.9), 6 lantern_rig on every other light-pylon top
//     (mega_holo_ads light_pylon node-local top 52.0), 5 stage_sign on the three megablock
//     designs with a flat roof platform (megablock_a y 300, c 420, f 640). `plan.festivalKit =
//     { enabled, skip[] }` is the trim hook.
//     Records live in `festivalMounts` (NOT in `instances`, NOT in `showMounts` — that stays
//     the exact R10 41 = 27 + 14) and each installed mount adds one bbox-top anchor to `anchors`
//     (kind mortar / lantern / sign). `stats.festival` mirrors `stats.crown`.
//   * new exports: `GLOW_GROUPS`, `GLOW_TUNE_KEYS`, `GLOW_TUNE_DEFAULT`, `GLOW_DUSK`,
//     `NIGHT_GLOW_DEFAULT`, `glowClamp`, `nightGlowWeight`, `FESTIVAL_ASSET`,
//     `FESTIVAL_NODE_NAMES`, `FESTIVAL_ANCHORS`, `FESTIVAL_MOUNT_TABLE`, `computeFestivalMounts`.
//
// Determinism:""")
rep("""// Plan override: `opts.plan` may carry any top-level key of DEFAULT_PLAN (`landmarks`, `maglev`,
// `ads`, `skyline`, `airships`, the R8 keys `rimwall`, `skyring`, `pyramid`, `stadium`, `arch`,
// `holotower`, `megablocks`, `flagship`, and the R9 key `showArrays` = { enabled, skip[] });""",
"""// Plan override: `opts.plan` may carry any top-level key of DEFAULT_PLAN (`landmarks`, `maglev`,
// `ads`, `skyline`, `airships`, the R8 keys `rimwall`, `skyring`, `pyramid`, `stadium`, `arch`,
// `holotower`, `megablocks`, `flagship`, the R9 keys `showArrays` / `skyCrown`, and the R11 keys
// `nightGlow` = { enabled, <group multipliers> } / `festivalKit` = { enabled, skip[] });""")
rep("""// Returned: { group, assets, instances, missing, droppedSkyline, update, stats, materials, plan,
//             layout, dispose, materialGroups, anchors, showMounts }.""",
"""// Returned: { group, assets, instances, missing, droppedSkyline, update, stats, materials, plan,
//             layout, dispose, materialGroups, anchors, showMounts, tune, nightGlow,
//             setNightGlow, festivalMounts, spark }.""")
rep("""//   showMounts      — world-space records of the installed mega_show_arrays hardware""",
"""//   showMounts      — world-space records of the installed mega_show_arrays (+ sky_crown) hardware
//   tune            — live R11 night glow knobs (mutable, read every frame; default 1 = R10 look)
//   nightGlow       — live R11 glow state (weight / per-group effective + applied factors)
//   setNightGlow    — write the glow knobs from an object ({ glowWindows: .8, windows: .8, ... })
//   festivalMounts  — world-space records of the installed mega_festival_kit mounts (R11)""")

# ── 2. assets list ───────────────────────────────────────────────────────────────────────────
rep("""  // Round 10
  'mega_sky_crown',
];""",
"""  // Round 10
  'mega_sky_crown',
  // Round 11
  'mega_festival_kit',
];""")

# ── 3. DEFAULT_PLAN ──────────────────────────────────────────────────────────────────────────
rep("""  skyCrown: { enabled: true, skip: [] },
};""",
"""  skyCrown: { enabled: true, skip: [] },

  // Round 11 night glow budget (coordinator-authorised): night-only emissive group multipliers
  // for the seven emissive materialGroups buckets. enabled:false disables the whole budget;
  // every multiplier is a scalar on the group's emissive colour (hue preserved), clamp 0..4.
  // Defaults (all 1) are the exact R10 look at every hour; day / dusk are always 1 regardless.
  nightGlow: { enabled: true, windows: 1, ads: 1, cyan: 1, magenta: 1, amber: 1, white: 1, red: 1 },

  // Round 11 festival kit (mega_festival_kit): 14 mounts are resolved from the host placements
  // by computeFestivalMounts(). enabled:false disables the kit; skip drops mounts by mount name,
  // host name or node name ('mortar_pod' / 'lantern_rig' / 'stage_sign') — a quality trim hook.
  festivalKit: { enabled: true, skip: [] },
};""")

# ── 4. clonePlan ─────────────────────────────────────────────────────────────────────────────
rep("""    skyCrown: { ...(src.skyCrown || { enabled: true, skip: [] }), ...(Array.isArray(src.skyCrown && src.skyCrown.skip) ? { skip: src.skyCrown.skip.slice() } : {}) },
  };""",
"""    skyCrown: { ...(src.skyCrown || { enabled: true, skip: [] }), ...(Array.isArray(src.skyCrown && src.skyCrown.skip) ? { skip: src.skyCrown.skip.slice() } : {}) },
    nightGlow: { ...NIGHT_GLOW_DEFAULT, ...(src.nightGlow || {}) },
    festivalKit: { ...(src.festivalKit || { enabled: true, skip: [] }), ...(Array.isArray(src.festivalKit && src.festivalKit.skip) ? { skip: src.festivalKit.skip.slice() } : {}) },
  };""")

# ── 5. applyPlanOverride keys ────────────────────────────────────────────────────────────────
rep("const R9_OBJECT_KEYS = ['showArrays', 'skyCrown'];",
    "const R9_OBJECT_KEYS = ['showArrays', 'skyCrown'];\nconst R10_OBJECT_KEYS = ['nightGlow', 'festivalKit'];")
rep("  for (const key of [...R8_OBJECT_KEYS, ...R9_OBJECT_KEYS]) {",
    "  for (const key of [...R8_OBJECT_KEYS, ...R9_OBJECT_KEYS, ...R10_OBJECT_KEYS]) {")

# ── 6. CULL LOD values ───────────────────────────────────────────────────────────────────────
rep("""  lodPx: 1.2,
  lodCellMax: 1.5,
  lodAllPx: 2.4,
  lodAllCellMax: 1.8,
};""",
"""  lodPx: 2.4,           // R11: was 1.2 — show/festival hardware cluster grid (<= 1.2 px at the envelope)
  lodCellMax: 2.2,      // R11: was 1.5
  lodAllPx: 3.6,        // R11: was 2.4 — far static cluster grid (<= 1.8 px at the envelope)
  lodAllCellMax: 2.6,   // R11: was 1.8
};""")

# ── 7. glow budget section (before main) ─────────────────────────────────────────────────────
GLOW = r'''
// ───────────────────────── Round 11 night glow budget ─────────────────────────
// R10 m14 ablation: 83 % of the night top band is megacity skyline (windows / ads / neon_*) +
// fog + bloom, so a night-only emissive budget on the city is the direct T/B lever. Every
// emissive material in the megacity belongs to one of the seven `materialGroups` buckets
// (mega_windows atlases, mega_ads atlases, neon_cyan / magenta / amber / white / red); the six
// construction palette materials (mega_dark / steel / hull / trim / glass / rust) have
// emissive = 0.
//
// The budget scales each group's `material.emissive` COLOUR uniformly (r, g, b x k) and never
// `emissiveIntensity`: night_show drives the neon_* `emissiveIntensity` every show frame and
// neon_life drives the mega_ads `emissiveIntensity` holo pulse, while neither touches
// `emissive` — multiplying the colour composes with both and keeps the chromaticity (hue) of
// every group exactly intact. k = 1 - w * (1 - planMul * tuneMul).
//
// Night gate: w = nightF * (1 - smoothstep(GLOW_DUSK.lo, GLOW_DUSK.hi, duskF)). Day has
// nightF = 0 -> w = 0; the dusk reference (dayT 0.7556: nightF ~0.50, duskF ~0.72) has
// duskF >= hi -> w = 0 exactly; only clear night (dayT 0.02: nightF = 1, duskF = 0) gets
// w = 1. When w = 0 the factor is exactly 1 -> emissive = base * 1 === base (IEEE-754), so day
// and dusk stay bit-identical and the default multipliers (1) are a no-op at every hour.
export const GLOW_GROUPS = Object.freeze(['windows', 'ads', 'cyan', 'magenta', 'amber', 'white', 'red']);
export const GLOW_TUNE_KEYS = Object.freeze({
  windows: 'glowWindows', ads: 'glowAds', cyan: 'glowCyan', magenta: 'glowMagenta',
  amber: 'glowAmber', white: 'glowWhite', red: 'glowRed',
});
export const NIGHT_GLOW_DEFAULT = Object.freeze({
  enabled: true, windows: 1, ads: 1, cyan: 1, magenta: 1, amber: 1, white: 1, red: 1,
});
export const GLOW_DUSK = Object.freeze({ lo: 0.02, hi: 0.25 });
export const GLOW_TUNE_DEFAULT = Object.freeze({
  glow: 1, glowWindows: 1, glowAds: 1, glowCyan: 1, glowMagenta: 1, glowAmber: 1, glowWhite: 1, glowRed: 1,
});
// Multiplier clamp: 0 = group off, 1 = authored R10 look, up to 4 = boost. Non-finite -> 1.
export function glowClamp(v) {
  const x = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(x) ? (x < 0 ? 0 : x > 4 ? 4 : x) : 1;
}
function glowClamp01(v) {
  const x = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(x) ? (x < 0 ? 0 : x > 1 ? 1 : x) : 1;
}
// Night gate weight in [0, 1] from env.state nightF / duskF (pure; exported for the selftest).
export function nightGlowWeight(nightF, duskF) {
  let nf = Number(nightF), df = Number(duskF);
  if (!Number.isFinite(nf) || nf <= 0) return 0;
  if (nf > 1) nf = 1;
  if (!Number.isFinite(df)) df = 0;
  let t = (df - GLOW_DUSK.lo) / (GLOW_DUSK.hi - GLOW_DUSK.lo);
  t = t <= 0 ? 0 : t >= 1 ? 1 : t;
  return nf * (1 - t * t * (3 - 2 * t));
}

'''
rep("// ───────────────────────── main ─────────────────────────", GLOW + "// ───────────────────────── main ─────────────────────────")

# ── 8. festival kit section (after computeCrownMounts) ──────────────────────────────────────
FEST = r'''
// ───────────────────────── Round 11 festival kit (mega_festival_kit) ─────────────────────────
// The R11 `mega_festival_kit` (m12) carries three festival nodes, every one authored origin
// bottom-centre, +Y up, +Z front (the same authoring convention as mega_sky_crown):
//   mortar_pod   fireworks mortar battery (tube array on a plinth)
//   lantern_rig  lantern / light-string rack
//   stage_sign   festival light sign
// The mounts below are expressed in their HOST's local frame (the same measured host frames as
// SHOW_MOUNT_TABLE / SKY_CROWN_MOUNT_TABLE: host GLB local coordinates) and resolved to world
// space through the host record, so moving / rotating a host in opts.plan carries its festival
// kit along. Festival mounts never touch the 140-record `instances` table and are NOT appended
// to `showMounts` (that stays the exact R10 41 = 27 + 14): they live in `festivalMounts`, and
// each installed mount adds one anchor to `anchors` with kind mortar / lantern / sign — kinds
// that show_beams does not pool, so its 20-beam R10 choreography is unchanged.
export const FESTIVAL_ASSET = 'mega_festival_kit';
export const FESTIVAL_NODE_NAMES = ['mortar_pod', 'lantern_rig', 'stage_sign'];
export const FESTIVAL_ANCHORS = {
  mortar_pod: { color: 'amber', kind: 'mortar' },
  lantern_rig: { color: 'amber', kind: 'lantern' },
  stage_sign: { color: 'magenta', kind: 'sign' },
};
function festSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color, extra) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: false, ...(extra || {}) };
}
function festRepeatSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color, extra) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: true, ...(extra || {}) };
}
export const FESTIVAL_MOUNT_TABLE = (() => {
  const rows = [];
  // ── mortar_pod × 6: the FREE second tower of every kept rimwall chord — host-local x +76 on
  //    rimwall_a (top 179.2) and x -80 on rimwall_b (top 178.9), z 16 (the R9 laser_mast and the
  //    R10 holo_ribbon sit on the OTHER tower at -76 / +80). A ring of launchers at y ≈ 179.
  rows.push(festRepeatSpec('rimwall_a', 'mortar_pod', 76.0, 179.2, 16.0, 0, 1.0, 'mortar', 'amber'));
  rows.push(festRepeatSpec('rimwall_b', 'mortar_pod', -80.0, 178.9, 16.0, 0, 1.0, 'mortar', 'amber'));
  // ── lantern_rig × 6: every other light-pylon top (measured mega_holo_ads.glb light_pylon
  //    node-local bbox y max = 52.0; the pylon node origin is its base centre) — lantern strings
  //    around the 300 / 492 m ad ring.
  rows.push(festRepeatSpec('light_pylon', 'lantern_rig', 0.0, 52.0, 0.0, 0, 1.0, 'lantern', 'amber', { indices: [0, 2, 4, 6, 8, 10] }));
  // ── stage_sign × 5: on the three megablock designs that carry a real flat roof platform
  //    (measured mega_megablocks.glb node-local tops: megablock_a 33×18 m at y 300,
  //    megablock_c 31×14 m at y 420, megablock_f 41×33 m at y 640; b/d/e end in a 2 m spire).
  //    The 19.8 m wide × 10.4 m tall sign seats its twin pylons (x ±5) well inside all three.
  rows.push(festRepeatSpec('megablock_a', 'stage_sign', 0.0, 300.0, 0.0, 0, 1.0, 'sign', 'magenta'));
  rows.push(festRepeatSpec('megablock_c', 'stage_sign', 0.0, 420.0, 0.0, 0, 1.0, 'sign', 'magenta'));
  rows.push(festRepeatSpec('megablock_f', 'stage_sign', 0.0, 640.0, 0.0, 0, 1.0, 'sign', 'magenta'));
  return rows;
})();

// Resolve FESTIVAL_MOUNT_TABLE against the plan + R8 layout -> world-space festival mount
// records. Pure and deterministic (plan + layout only). Hosts: the four monuments, the plan
// landmarks (gate / spire / …; resolved with the same ryFrom / ry / faceCentre + ryOffset rule
// as the landmark loop), rimwall chords & skyring & megablock design repeats by node, and the
// holo-ad placements by node (light_pylon …). Missing hosts simply produce no mount.
export function computeFestivalMounts(plan, layout) {
  const P = plan || DEFAULT_PLAN;
  const L = layout || computeRound8Layout(P);
  const cfg = P.festivalKit || {};
  if (cfg.enabled === false) return [];
  const skip = new Set(Array.isArray(cfg.skip) ? cfg.skip.map(String) : []);
  const singles = new Map();
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    if (L.monuments[key]) singles.set(key, L.monuments[key]);
  }
  const resolvedRy = new Map();
  for (const spec of (P.landmarks || [])) {
    let ry = 0;
    if (spec.ryFrom && resolvedRy.has(spec.ryFrom)) ry = resolvedRy.get(spec.ryFrom);
    else if (Number.isFinite(spec.ry)) ry = spec.ry;
    else ry = faceCentre(spec.x || 0, spec.z || 0);
    if (Number.isFinite(spec.ryOffset)) ry += spec.ryOffset;
    resolvedRy.set(spec.name, ry);
    const s = spec.scale ?? 1;
    singles.set(spec.name, {
      name: spec.name, asset: spec.asset, node: spec.asset || spec.name, kind: 'landmark',
      x: spec.x || 0, y: spec.y || 0, z: spec.z || 0, ry, scale: s, sx: s, sy: s, sz: s,
    });
  }
  const repeats = new Map();
  const addRep = (node, rec) => { if (!repeats.has(node)) repeats.set(node, []); repeats.get(node).push(rec); };
  for (const rec of L.rimwall) addRep(rec.node, rec);
  for (const rec of L.skyring) addRep(rec.node, rec);
  for (const rec of L.megablocks) addRep(rec.node, rec);
  for (const [key, acfg] of Object.entries(P.ads || {})) {
    if (!acfg || typeof acfg !== 'object') continue;
    const nodeName = acfg.node || key;
    adPlacements(acfg).forEach((pl, i) => {
      const x = pl.radius * Math.cos(pl.angle), z = pl.radius * Math.sin(pl.angle);
      addRep(nodeName, {
        name: `${key}_${String(i).padStart(2, '0')}`, asset: 'mega_holo_ads', node: nodeName, kind: 'ad',
        x, y: acfg.y || 0, z, ry: faceCentre(x, z) + (acfg.ryOffset || 0), scale: pl.scale,
        sx: pl.scale, sy: pl.scale, sz: pl.scale,
      });
    });
  }
  const out = [];
  for (const spec of FESTIVAL_MOUNT_TABLE) {
    const picks = [];
    if (spec.repeat) {
      const list = repeats.get(spec.host) || [];
      const use = Array.isArray(spec.indices) ? spec.indices : null;
      list.forEach((rec, idx) => {
        if (use && use.indexOf(idx) < 0) return;
        picks.push({ rec, name: `festival_${rec.name}_${spec.tag}`, mult: 1 });
      });
    } else {
      const rec = singles.get(spec.host);
      if (rec) picks.push({ rec, name: `festival_${spec.host}_${spec.tag}`, mult: 1 });
    }
    for (const p of picks) {
      if (skip.has(p.name) || skip.has(spec.host) || skip.has(spec.node)) continue;
      const h = p.rec;
      const hsx = h.sx ?? h.scale ?? 1, hsy = h.sy ?? h.scale ?? 1, hsz = h.sz ?? h.scale ?? 1;
      const hry = h.ry || 0, hc = Math.cos(hry), hs = Math.sin(hry);
      const scale = Math.round(spec.scale * p.mult * 1e4) / 1e4;
      const x = (h.x || 0) + hsx * spec.lx * hc + hsz * spec.lz * hs;
      const y = (h.y || 0) + hsy * spec.ly;
      const z = (h.z || 0) - hsx * spec.lx * hs + hsz * spec.lz * hc;
      out.push({
        name: p.name, asset: FESTIVAL_ASSET, node: spec.node, kind: 'festival', festival: true,
        host: h.name, hostNode: h.node || null,
        x, y, z, ry: hry + spec.lry, scale, sx: hsx * scale, sy: hsy * scale, sz: hsz * scale,
        lx: spec.lx, ly: spec.ly, lz: spec.lz, lry: spec.lry, color: spec.color,
      });
    }
  }
  return out;
}

'''
rep("// ───────────────────────── main ─────────────────────────", FEST + "// ───────────────────────── main ─────────────────────────")

# ── 9. createMegacity: tune init after plan override ────────────────────────────────────────
rep("""  plan = applyPlanOverride(plan, opts.plan);
  const group = new THREE.Group();""",
"""  plan = applyPlanOverride(plan, opts.plan);
  // Round 11 live night-glow knobs (defaults all 1 = R10 look). opts.tune may carry any subset
  // under the tune names (glowWindows …) or the group names (windows …).
  const tune = { ...GLOW_TUNE_DEFAULT };
  if (opts.tune && typeof opts.tune === 'object') {
    for (let g = 0; g < GLOW_GROUPS.length; g++) {
      const key = GLOW_TUNE_KEYS[GLOW_GROUPS[g]];
      if (opts.tune[key] !== undefined) tune[key] = glowClamp(opts.tune[key]);
      else if (opts.tune[GLOW_GROUPS[g]] !== undefined) tune[key] = glowClamp(opts.tune[GLOW_GROUPS[g]]);
    }
    if (opts.tune.glow !== undefined) tune.glow = glowClamp01(opts.tune.glow);
  }
  const group = new THREE.Group();""")

# ── 10. presentHosts declared early + landmark/ad registration ──────────────────────────────
rep("""  const instances = [];
  const trisByAsset = {};""",
"""  const instances = [];
  const presentHosts = new Set();     // hosts whose geometry really made it into the scene
  const trisByAsset = {};""")
rep("""    addRootStatic(model, placementMatrix(rec), spec.asset, skip);
    instances.push(rec);
  }""",
"""    addRootStatic(model, placementMatrix(rec), spec.asset, skip);
    instances.push(rec);
    presentHosts.add(rec.name);
  }""")
rep("""        addNodeStatic(node, placementMatrix(rec), 'mega_holo_ads');
        instances.push(rec);
      });""",
"""        addNodeStatic(node, placementMatrix(rec), 'mega_holo_ads');
        instances.push(rec);
        presentHosts.add(rec.name);
      });""")
rep("""  // `presentHosts` = pieces that really made it into the scene; R9 show mounts and anchors only
  // attach to hosts in this set, so a missing host GLB never leaves hardware floating.
  const presentHosts = new Set();
""",
"""  // `presentHosts` (declared above) = pieces that really made it into the scene; R9/R10/R11
  // mounts and anchors only attach to hosts in this set, so a missing host never leaves hardware
  // floating.
""")

# ── 10b. megablocks are festival-kit hosts too: register them in presentHosts ────────────────
rep("""  for (const rec of layout.megablocks) { if (addKitPiece('mega_megablocks', rec.node, rec)) instances.push(rec); }""",
"""  for (const rec of layout.megablocks) { if (addKitPiece('mega_megablocks', rec.node, rec)) { instances.push(rec); presentHosts.add(rec.name); } }""")

# ── 11. festival build loop + anchors ───────────────────────────────────────────────────────
rep("""  // R10 `showMounts` superset: R9 27 records first (byte-identical), then the 14 crown records.
  const allMounts = showMounts.concat(crownMounts);
""",
"""  // R10 `showMounts` superset: R9 27 records first (byte-identical), then the 14 crown records.
  const allMounts = showMounts.concat(crownMounts);

  // ── 3c-ter. Round 11 festival kit (mega_festival_kit, same static batch) ────────────────────
  // mortar_pod / lantern_rig / stage_sign mounts resolved by computeFestivalMounts(plan, layout);
  // same host-presence + kit-node rules as show/crown. Records go to `festivalMounts` (never to
  // `instances` / `showMounts`); each installed mount adds one bbox-top anchor below.
  const festModel = models[FESTIVAL_ASSET] || null;
  const festSpecs = computeFestivalMounts(plan, layout);
  const festivalMounts = [];
  const festNodeMissing = new Set();
  const festTops = new Map();       // mount name -> node-local bbox top (m)
  if (festModel) {
    for (const rec of festSpecs) {
      if (!presentHosts.has(rec.host)) continue;
      const node = findNode(festModel, rec.node);
      if (!node) {
        if (!festNodeMissing.has(rec.node)) { festNodeMissing.add(rec.node); missing.push(`${FESTIVAL_ASSET}#${rec.node}`); }
        continue;
      }
      festTops.set(rec.name, nodeLocalTop(node));
      addNodeStatic(node, placementMatrix(rec), FESTIVAL_ASSET, mountLodCell(rec));
      festivalMounts.push(rec);
    }
  }
""")
rep("""  for (const m of crownMounts) {
    const meta = SKY_CROWN_ANCHORS[m.node];
    if (!meta) continue;
    const p = localToWorld(m, 0, crownTops.get(m.name) || 0, 0);
    pushAnchor(`${m.name}_${meta.kind}`, p[0], p[1], p[2], meta.color, meta.kind, m.host);
  }
""",
"""  for (const m of crownMounts) {
    const meta = SKY_CROWN_ANCHORS[m.node];
    if (!meta) continue;
    const p = localToWorld(m, 0, crownTops.get(m.name) || 0, 0);
    pushAnchor(`${m.name}_${meta.kind}`, p[0], p[1], p[2], meta.color, meta.kind, m.host);
  }
  // R11 festival anchors: one per installed festival mount at the mounted node's local bbox top.
  for (const m of festivalMounts) {
    const meta = FESTIVAL_ANCHORS[m.node];
    if (!meta) continue;
    const p = localToWorld(m, 0, festTops.get(m.name) || 0, 0);
    pushAnchor(`${m.name}_${meta.kind}`, p[0], p[1], p[2], meta.color, meta.kind, m.host);
  }
""")

# ── 12. update(): apply the glow budget ─────────────────────────────────────────────────────
rep("""      for (let m = 0; m < meshes.length; m++) meshes[m].instanceMatrix.needsUpdate = true;
    }
  }
""",
"""      for (let m = 0; m < meshes.length; m++) meshes[m].instanceMatrix.needsUpdate = true;
    }
    // Round 11 night glow budget: writes the per-group emissive colour scalars only when the
    // factor moved (zero allocation; no-op at day/dusk and at the default multipliers).
    applyNightGlow(state);
  }
""")

# ── 13. glow table build + applyNightGlow + setNightGlow after materialGroups ───────────────
rep("""  for (const m of materials) {
    const g = m && m.name !== undefined ? MATERIAL_GROUP_OF[m.name] : undefined;
    if (g) materialGroups[g].push(m);
  }
""",
"""  for (const m of materials) {
    const g = m && m.name !== undefined ? MATERIAL_GROUP_OF[m.name] : undefined;
    if (g) materialGroups[g].push(m);
  }

  // ── Round 11 night glow budget table (build-time allocation only) ───────────────────────────
  // Flat per-material records over the seven emissive groups; base emissive RGB captured once.
  const glowGroupMats = GLOW_GROUPS.map((g) => materialGroups[g] || []);
  const glowMat = [];
  const glowMatGroup = [];
  for (let g = 0; g < GLOW_GROUPS.length; g++) {
    const arr = glowGroupMats[g];
    for (let i = 0; i < arr.length; i++) {
      const m = arr[i];
      if (!m || !m.emissive) continue;
      glowMat.push(m); glowMatGroup.push(g);
    }
  }
  const glowMatCount = glowMat.length;
  const glowMatBase = new Float64Array(glowMatCount * 3);
  for (let i = 0; i < glowMatCount; i++) {
    const e = glowMat[i].emissive;
    glowMatBase[i * 3] = e.r; glowMatBase[i * 3 + 1] = e.g; glowMatBase[i * 3 + 2] = e.b;
  }
  const glowPlanMul = GLOW_GROUPS.map((g) => {
    const v = plan.nightGlow ? plan.nightGlow[g] : undefined;
    return v === undefined ? 1 : glowClamp(v);
  });
  let glowEnabled = !(plan.nightGlow && plan.nightGlow.enabled === false);
  const glowLastK = new Float64Array(GLOW_GROUPS.length).fill(1);
  const glowState = {
    enabled: glowEnabled, weight: 0, nightF: 0, duskF: 0, stormF: 0,
    groups: {}, scale: {}, effective: {}, materials: glowMatCount, writes: 0,
  };
  for (let g = 0; g < GLOW_GROUPS.length; g++) {
    glowState.groups[GLOW_GROUPS[g]] = glowGroupMats[g].length;
    glowState.scale[GLOW_GROUPS[g]] = 1;
    glowState.effective[GLOW_GROUPS[g]] = glowPlanMul[g];
  }
  function applyNightGlow(state) {
    let nf = 0, df = 0, sf = 0;
    if (state && typeof state === 'object') {
      if (typeof state.nightF === 'number' && Number.isFinite(state.nightF)) nf = state.nightF;
      if (typeof state.duskF === 'number' && Number.isFinite(state.duskF)) df = state.duskF;
      if (typeof state.stormF === 'number' && Number.isFinite(state.stormF)) sf = state.stormF;
    }
    nf = nf < 0 ? 0 : nf > 1 ? 1 : nf; df = df < 0 ? 0 : df > 1 ? 1 : df;
    const master = glowClamp01(tune.glow);
    const w = glowEnabled ? nightGlowWeight(nf, df) * master : 0;
    glowState.nightF = nf; glowState.duskF = df; glowState.stormF = sf;
    glowState.weight = w; glowState.enabled = glowEnabled;
    let writes = 0;
    for (let g = 0; g < GLOW_GROUPS.length; g++) {
      const eff = glowEnabled ? glowPlanMul[g] * glowClamp(tune[GLOW_TUNE_KEYS[GLOW_GROUPS[g]]]) : 1;
      glowState.effective[GLOW_GROUPS[g]] = eff;
      const k = 1 - w * (1 - eff);
      glowState.scale[GLOW_GROUPS[g]] = k;
      if (k === glowLastK[g]) continue;
      glowLastK[g] = k;
      for (let i = 0; i < glowMatCount; i++) {
        if (glowMatGroup[i] !== g) continue;
        const e = glowMat[i].emissive;
        e.r = glowMatBase[i * 3] * k;
        e.g = glowMatBase[i * 3 + 1] * k;
        e.b = glowMatBase[i * 3 + 2] * k;
        writes++;
      }
    }
    glowState.writes += writes;
    return w;
  }
  function restoreGlow() {
    for (let i = 0; i < glowMatCount; i++) {
      const e = glowMat[i].emissive;
      e.r = glowMatBase[i * 3]; e.g = glowMatBase[i * 3 + 1]; e.b = glowMatBase[i * 3 + 2];
    }
    glowLastK.fill(1);
  }
  // Write the glow knobs from an object: tune names (glowWindows …), group names (windows …),
  // and the 0..1 master `glow` / `enabled`. Returns the live nightGlow state.
  function setNightGlow(partial) {
    if (partial && typeof partial === 'object') {
      if (partial.enabled !== undefined) glowEnabled = !!partial.enabled;
      if (partial.glow !== undefined) tune.glow = glowClamp01(partial.glow);
      for (let g = 0; g < GLOW_GROUPS.length; g++) {
        const key = GLOW_TUNE_KEYS[GLOW_GROUPS[g]];
        if (partial[key] !== undefined) tune[key] = glowClamp(partial[key]);
        else if (partial[GLOW_GROUPS[g]] !== undefined) tune[key] = glowClamp(partial[GLOW_GROUPS[g]]);
      }
    }
    return glowState;
  }
""")

# ── 14. stats: festival + glow + asset instances ────────────────────────────────────────────
rep("""  assets[SHOW_ASSET].instances = showMounts.length;
  assets[SKY_CROWN_ASSET].instances = crownMounts.length;""",
"""  assets[SHOW_ASSET].instances = showMounts.length;
  assets[SKY_CROWN_ASSET].instances = crownMounts.length;
  assets[FESTIVAL_ASSET].instances = festivalMounts.length;""")
rep("""    mega_show_arrays: SHOW_NODE_NAMES,
    mega_sky_crown: SKY_CROWN_NODE_NAMES,
  };""",
"""    mega_show_arrays: SHOW_NODE_NAMES,
    mega_sky_crown: SKY_CROWN_NODE_NAMES,
    mega_festival_kit: FESTIVAL_NODE_NAMES,
  };""")
rep("""    cull: { ...cullStats },
  };""",
"""    festival: {
      asset: FESTIVAL_ASSET,
      ok: !!festModel,
      expected: festSpecs.length,
      placed: festivalMounts.length,
      byNode: Object.fromEntries(FESTIVAL_NODE_NAMES.map((n) => [n, festivalMounts.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      specByNode: Object.fromEntries(FESTIVAL_NODE_NAMES.map((n) => [n, festSpecs.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      missingNodes: [...festNodeMissing],
      tris: Math.round(trisByAsset[FESTIVAL_ASSET] || 0),
    },
    glow: {
      enabled: glowEnabled,
      materials: glowMatCount,
      groups: Object.fromEntries(GLOW_GROUPS.map((g, i) => [g, glowGroupMats[i].length])),
      plan: Object.fromEntries(GLOW_GROUPS.map((g, i) => [g, glowPlanMul[i]])),
      tuneKeys: Object.keys(GLOW_TUNE_DEFAULT).length,
    },
    cull: { ...cullStats },
  };""")

# ── 15. dispose + return ────────────────────────────────────────────────────────────────────
rep("""  function dispose() {
    group.traverse((o) => { if (o.isMesh && o.geometry) o.geometry.dispose(); });
    if (group.parent) group.parent.remove(group);
  }

  return { group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose, materialGroups, anchors, showMounts: allMounts };""",
"""  function dispose() {
    restoreGlow();     // R11: put the canonical emissives back to their authored colours
    group.traverse((o) => { if (o.isMesh && o.geometry) o.geometry.dispose(); });
    if (group.parent) group.parent.remove(group);
  }

  return {
    group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose,
    materialGroups, anchors, showMounts: allMounts,
    tune, nightGlow: glowState, setNightGlow, festivalMounts,
  };""")

open(OUT, 'w', encoding='utf8').write(src)
print('patched ->', OUT, len(src), 'bytes')
