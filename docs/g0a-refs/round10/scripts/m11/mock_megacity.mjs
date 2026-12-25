// scripts/mock_megacity.mjs — deterministic CPU mock of megacity v3 (R9) and the Round 10
// crown-kit superset (m10 WP), used by out/selftest.mjs and scripts/preview.mjs.
//
// The R9 mock is rebuilt from megacity.js's own pure exports (computeRound8Layout /
// computeShowMounts / DEFAULT_PLAN / HOST_ANCHORS / AD_ANCHOR_TOPS / SHOW_ANCHORS), replaying the
// anchor emission order of createMegacity() without loading a single GLB.  It is cross-checked
// against the R9 real-GLB audit docs/g0a-refs/round9/audits/m10_show_mounts.json (76 anchors).
//
// The R10 mock adds the 14 crown mounts described by the m10 work package (pyramid 4×sky_fan,
// arch 2×sky_fan + 1×cloud_lens, stadium 1×cloud_lens, rimwall 6×holo_ribbon, all crown:true)
// plus their `_crown` anchors, so show_beams.js can be exercised on both the R9 and the R10
// megacity shape before the m10 deliverable exists.
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO = path.resolve(HERE, '../../../..');
const MEGACITY = path.join(REPO, 'src/world/megacity.js');
const DEG = Math.PI / 180;

function worldOf(rec, lx, ly, lz) {
  const sx = rec.sx ?? rec.scale ?? 1, sy = rec.sy ?? rec.scale ?? 1, sz = rec.sz ?? rec.scale ?? 1;
  const ry = rec.ry || 0, c = Math.cos(ry), s = Math.sin(ry);
  return [
    (rec.x || 0) + sx * lx * c + sz * lz * s,
    (rec.y || 0) + sy * ly,
    (rec.z || 0) - sx * lx * s + sz * lz * c,
  ];
}

function placements(cfg) {
  const out = [];
  const scaleAt = (i) => (Array.isArray(cfg.scale) ? cfg.scale[i % cfg.scale.length] : (Number.isFinite(cfg.scale) ? cfg.scale : 1));
  if (Array.isArray(cfg.angles)) {
    cfg.angles.forEach((a, i) => out.push({
      angle: a,
      radius: Array.isArray(cfg.radii) ? cfg.radii[i % cfg.radii.length] : (cfg.radius ?? 300),
      scale: scaleAt(i),
    }));
    return out;
  }
  const count = Number.isFinite(cfg.count) ? Math.max(0, Math.round(cfg.count)) : 0;
  const step = Number.isFinite(cfg.step) ? cfg.step : (count ? (Math.PI * 2) / count : 0);
  for (let i = 0; i < count; i++) {
    out.push({
      angle: (cfg.startAngle || 0) + i * step,
      radius: Array.isArray(cfg.radii) ? cfg.radii[i % cfg.radii.length] : (cfg.radius ?? 300),
      scale: scaleAt(i),
    });
  }
  return out;
}

export async function loadMegacityModule() {
  return import(pathToFileURL(MEGACITY).href);
}

// Replay createMegacity()'s anchor emission (megacity.js §3d) in the same order.
function buildAnchors(m, layout, mounts, extra) {
  const out = [];
  const seen = new Set();
  const push = (name, x, y, z, color, kind, host) => {
    if (seen.has(name)) return;
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) return;
    seen.add(name);
    out.push({ name, x, y, z, color: color || 'white', kind: kind || 'point', host: host || null });
  };
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    const host = layout.monuments[key];
    if (!host) continue;
    for (const a of (m.HOST_ANCHORS[key] || [])) {
      const p = worldOf(host, a.lx, a.ly, a.lz);
      push(`anchor_${key}_${a.tag}`, p[0], p[1], p[2], a.color, a.kind, key);
    }
  }
  for (const rec of layout.rimwall) {
    for (const a of (m.HOST_ANCHORS[rec.node] || [])) {
      const p = worldOf(rec, a.lx, a.ly, a.lz);
      push(`anchor_${rec.name}_${a.tag}`, p[0], p[1], p[2], a.color, a.kind, rec.name);
    }
  }
  for (const lm of m.DEFAULT_PLAN.landmarks) {
    if (lm.asset === 'mega_spire') {
      const p = worldOf({ x: lm.x || 0, y: lm.y || 0, z: lm.z || 0, ry: lm.ry || 0, scale: lm.scale ?? 1 }, 0, 900, 0);
      push('anchor_spire_crown', p[0], p[1], p[2], 'white', 'tower', lm.name);
    }
  }
  for (const [key, cfg] of Object.entries(m.DEFAULT_PLAN.ads)) {
    const node = cfg.node || key;
    const top = m.AD_ANCHOR_TOPS[node];
    if (!top) continue;
    placements(cfg).forEach((pl, i) => {
      const x = pl.radius * Math.cos(pl.angle);
      const z = pl.radius * Math.sin(pl.angle);
      const p = worldOf({ x, y: cfg.y || 0, z, ry: 0, scale: pl.scale }, 0, top.top, 0);
      push(`anchor_${key}_${String(i).padStart(2, '0')}_top`, p[0], p[1], p[2], top.color, top.kind, null);
    });
  }
  for (const mt of mounts) {
    const sp = m.SHOW_ANCHORS[mt.node];
    if (!sp) continue;
    const p = worldOf(mt, sp.offset[0], sp.offset[1], sp.offset[2]);
    push(`${mt.name}_${sp.kind}`, p[0], p[1], p[2], sp.color, sp.kind, mt.host);
    if (sp.ring) {
      const R = sp.ring;
      for (let k = 0; k < R.count; k++) {
        const a = (R.phaseDeg + (k * 360) / R.count) * DEG;
        const q = worldOf(mt, R.radius * Math.cos(a), R.y, R.radius * Math.sin(a));
        push(`${mt.name}_pod_${k}`, q[0], q[1], q[2], sp.color, 'emitter', mt.host);
      }
    }
  }
  if (extra) extra(out, push);
  return out;
}

export async function buildR9Mock() {
  const m = await loadMegacityModule();
  const layout = m.computeRound8Layout(m.DEFAULT_PLAN);
  const allMounts = m.computeShowMounts(m.DEFAULT_PLAN, layout);
  // Strip crown nodes so this stays the R9 shape even when megacity.js v5 lands in src/.
  const showMounts = allMounts.filter((x) => !x.crown && x.node !== 'sky_fan' && x.node !== 'cloud_lens' && x.node !== 'holo_ribbon');
  const anchors = buildAnchors(m, layout, showMounts);
  return { module: m, layout, anchors, showMounts };
}

// Round 10 crown mounts — mirrors megacity v5's computeCrownMounts() naming and anchor scheme
// (m10 out/megacity.js): names `crown_<host>_<tag>`, cloud_lens on arch uses the host's 0.98
// scale, and each installed mount emits one anchor `<name>_<fan|lens|ribbon>` at the measured
// m12 local bbox top (audits/anchors.json): sky_fan 17.45 / cloud_lens 141.53 / holo_ribbon 33.85.
// This is a pure mock for member-mode tests; the real megacity v5 replaces it after integration.
const CROWN_TOP = { sky_fan: 17.447, cloud_lens: 141.53, holo_ribbon: 33.854 };
const CROWN_KIND = { sky_fan: ['fan', 'cyan'], cloud_lens: ['lens', 'white'], holo_ribbon: ['ribbon', 'magenta'] };

function crownMounts(m, layout) {
  const out = [];
  const L = layout.monuments;
  const pushRec = (name, node, hostRec, lx, ly, lz, lryDeg, scale, color, tag) => {
    const p = worldOf(hostRec, lx, ly, lz);
    const sc = scale * (hostRec.scale ?? 1);
    out.push({
      name, asset: 'mega_sky_crown', node, kind: 'show', crown: true,
      host: tag, hostNode: hostRec.node || null,
      x: p[0], y: p[1], z: p[2], ry: (hostRec.ry || 0) + lryDeg * DEG,
      scale: sc, sx: sc, sy: sc, sz: sc, lx, ly, lz, lry: lryDeg * DEG, color,
    });
  };
  if (L.pyramid) {
    const h = L.pyramid;
    for (let i = 0; i < 4; i++) {
      const az = 45 + i * 90;
      pushRec(`crown_pyramid_fan_${i}`, 'sky_fan', h, 24 * Math.cos(az * DEG), 810, 24 * Math.sin(az * DEG),
        90 - az, [0.95, 1.0, 0.95, 1.05][i], 'cyan', 'pyramid');
    }
  }
  if (L.arch) {
    const h = L.arch;
    pushRec('crown_arch_fan_e', 'sky_fan', h, 240, 480.6, 0, 90, 0.95, 'cyan', 'arch');
    pushRec('crown_arch_fan_w', 'sky_fan', h, -240, 480.6, 0, -90, 1.0, 'cyan', 'arch');
    pushRec('crown_arch_lens', 'cloud_lens', h, 0, 537.5, 0, 0, 1.0, 'white', 'arch');
  }
  if (L.stadium) {
    const h = L.stadium;
    pushRec('crown_stadium_lens', 'cloud_lens', h, 0, 323.3, 0, 0, 0.95, 'white', 'stadium');
  }
  const ribbonSpec = (spec) => {
    for (const rec of layout.rimwall) {
      if (rec.node !== spec.host) continue;
      const p = worldOf(rec, spec.lx, spec.ly, spec.lz);
      const sc = spec.scale * (rec.scale ?? 1);
      out.push({
        name: `crown_${rec.name}_ribbon`, asset: 'mega_sky_crown', node: 'holo_ribbon', kind: 'show', crown: true,
        host: rec.name, hostNode: rec.node, x: p[0], y: p[1], z: p[2],
        ry: rec.ry || 0, scale: sc, sx: sc, sy: sc, sz: sc, lx: spec.lx, ly: spec.ly, lz: spec.lz,
        lry: 0, color: 'magenta',
      });
    }
  };
  ribbonSpec({ host: 'rimwall_a', lx: -76.0, ly: 184.0, lz: 16.0, scale: 1.0 });
  ribbonSpec({ host: 'rimwall_b', lx: 80.0, ly: 176.9, lz: 16.0, scale: 1.0 });
  return out;
}

export async function buildR10Mock() {
  const r9 = await buildR9Mock();
  const crowns = crownMounts(r9.module, r9.layout);
  const extra = (out, push) => {
    for (const c of crowns) {
      const [kind, color] = CROWN_KIND[c.node] || ['point', 'white'];
      const y = c.y + (CROWN_TOP[c.node] || 0) * c.scale;
      push(`${c.name}_${kind}`, c.x, y, c.z, color, kind, c.host);
    }
  };
  const anchors = buildAnchors(r9.module, r9.layout, r9.showMounts, extra);
  const showMounts = r9.showMounts.concat(crowns);
  return { module: r9.module, layout: r9.layout, anchors, showMounts, crowns };
}

export default { buildR9Mock, buildR10Mock, loadMegacityModule, REPO };
