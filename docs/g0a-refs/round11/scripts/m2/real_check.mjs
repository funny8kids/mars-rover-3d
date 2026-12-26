#!/usr/bin/env node
// R11 megacity.js v6 real-GLB audit: builds R10 (src/world/megacity.js) and v6 (out/megacity.js)
// against the 19 real mega_*.glb + m12's mega_festival_kit.glb and records before/after numbers,
// invariants (140 instances, layout, 41 showMounts, R8/R9/R10 anchors), glow material table and
// festival mounts. Writes audits/real_check.json (pass --out <path>).
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { loadCandidate, OUT, ROOT } from './_glb.mjs';
const args = process.argv.slice(2);
const outPath = args.includes('--out') ? args[args.indexOf('--out') + 1] : path.join(OUT, 'audits', 'real_check.json');
const sha = (o) => crypto.createHash('sha256').update(JSON.stringify(o)).digest('hex');
const KIT = path.join(ROOT, '.ultramath', 'smy3piz6g', 'm12', 'out', 'mega_festival_kit.glb');
const R10 = await loadCandidate(path.join(ROOT, 'src', 'world', 'megacity.js'));
const V6 = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const summ = (mg) => ({
  draws: mg.stats.draws, tris: mg.stats.tris, verts: mg.stats.verts, materials: mg.stats.materials,
  drawsByGroup: mg.stats.drawsByGroup, byAsset: mg.stats.byAsset,
  showArrays: mg.stats.showArrays, crown: mg.stats.crown, cull: mg.stats.cull,
  assets: mg.stats.assets, instances: mg.instances.length, anchors: mg.anchors.length,
  showMounts: mg.showMounts.length, missing: mg.missing,
  droppedSkyline: mg.droppedSkyline.length,
  layoutHash: sha(mg.layout), instancesHash: sha(mg.instances),
  showMountsHash: sha(mg.showMounts), anchorsHash: sha(mg.anchors),
});
const r10hi = await R10.createMegacity(new THREE.Scene(), {});
const r10std = await R10.createMegacity(new THREE.Scene(), { quality: 'std' });
const v6hi = await V6.createMegacity(new THREE.Scene(), {});
const v6std = await V6.createMegacity(new THREE.Scene(), { quality: 'std' });
const out = {
  tool: 'm2/scripts/real_check.mjs', kit: fs.existsSync(KIT) ? { path: KIT, bytes: fs.statSync(KIT).size } : null,
  r10: { hi: summ(r10hi), std: summ(r10std) },
  v6: { hi: summ(v6hi), std: summ(v6std) },
  invariants: {
    instancesIdenticalHi: JSON.stringify(r10hi.instances) === JSON.stringify(v6hi.instances),
    instancesIdenticalStd: JSON.stringify(r10std.instances) === JSON.stringify(v6std.instances),
    layoutIdenticalHi: JSON.stringify(r10hi.layout) === JSON.stringify(v6hi.layout),
    droppedSkylineIdentical: JSON.stringify(r10hi.droppedSkyline) === JSON.stringify(v6hi.droppedSkyline),
    showMountsIdentical: JSON.stringify(r10hi.showMounts) === JSON.stringify(v6hi.showMounts),
    anchorsPrefix90Identical: JSON.stringify(r10hi.anchors) === JSON.stringify(v6hi.anchors.slice(0, r10hi.anchors.length)),
    festivalMountsIsExtraAnchors: v6hi.anchors.length - r10hi.anchors.length === v6hi.festivalMounts.length,
    materialGroupsKeys: Object.keys(v6hi.materialGroups),
    materialGroupLens: Object.fromEntries(Object.entries(v6hi.materialGroups).map(([k, v]) => [k, v.length])),
  },
  glow: {
    tune: v6hi.tune, tuneDefaults: V6.GLOW_TUNE_DEFAULT, groups: V6.GLOW_GROUPS,
    stats: v6hi.stats.glow,
    materials: v6hi.materials.filter((m) => /^(neon_|mega_windows|mega_ads)/.test(m.name || '')).map((m) => ({ name: m.name, emissive: m.emissive.toArray().map((v) => +v.toFixed(4)), emissiveIntensity: m.emissiveIntensity })),
  },
  festival: { hi: v6hi.stats.festival, std: v6std.stats.festival, mountsHi: v6hi.festivalMounts, mountsStd: v6std.festivalMounts },
};
// per-asset before/after (hi / std)
out.byAssetDelta = {};
for (const k of Object.keys(v6hi.stats.byAsset)) {
  out.byAssetDelta[k] = {
    r10_hi: (r10hi.stats.byAsset[k] || {}).tris ?? null, v6_hi: v6hi.stats.byAsset[k].tris,
    r10_std: (r10std.stats.byAsset[k] || {}).tris ?? null, v6_std: v6std.stats.byAsset[k].tris,
    inst_hi: v6hi.stats.byAsset[k].instances,
  };
}
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
const P = out.invariants;
console.log(JSON.stringify({
  r10: { hi: [r10hi.stats.draws, r10hi.stats.tris], std: [r10std.stats.draws, r10std.stats.tris] },
  v6: { hi: [v6hi.stats.draws, v6hi.stats.tris], std: [v6std.stats.draws, v6std.stats.tris] },
  coreHi: v6hi.stats.tris - (v6hi.stats.festival.tris || 0), coreStd: v6std.stats.tris - (v6std.stats.festival.tris || 0),
  kitHi: v6hi.stats.festival.tris, kitStd: v6std.stats.festival.tris,
  festival: { hi: v6hi.stats.festival.byNode, std: v6std.stats.festival.byNode, mountsHi: v6hi.festivalMounts.length },
  anchors: [r10hi.anchors.length, v6hi.anchors.length],
  invariants: P,
  out: outPath,
}, null, 1));
