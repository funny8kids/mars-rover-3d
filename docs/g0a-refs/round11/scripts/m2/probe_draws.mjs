#!/usr/bin/env node
// Per-mesh draw dump of a megacity build: group, name, material, tris, verts, instancing.
import * as THREE from 'three';
import { loadCandidate, OUT } from './_glb.mjs';
import path from 'node:path';
const cand = process.argv[2] || path.join(OUT, '..', '..', '..', 'src', 'world', 'megacity.js');
const quality = process.argv[3] || undefined;
const M = await loadCandidate(cand);
const mg = await M.createMegacity(new THREE.Scene(), quality ? { quality } : {});
const rows = [];
mg.group.traverse((o) => {
  if (!o.isMesh) return;
  const g = o.geometry;
  const pos = g.getAttribute('position');
  const t = g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0);
  const v = pos ? pos.count : 0;
  const mult = o.isInstancedMesh ? o.count : 1;
  let p = o;
  while (p && p.parent !== mg.group) p = p.parent;
  const grp = p && p.name ? p.name : '?';
  const mat = Array.isArray(o.material) ? o.material.map(m => m && m.name).join(',') : (o.material && o.material.name) || 'none';
  rows.push({ grp, name: o.name, mat, tris: Math.round(t * mult), base: Math.round(t), mult, verts: Math.round(v * mult) });
});
const byGrp = {};
for (const r of rows) {
  byGrp[r.grp] = byGrp[r.grp] || { draws: 0, tris: 0, verts: 0, meshes: [] };
  byGrp[r.grp].draws++; byGrp[r.grp].tris += r.tris; byGrp[r.grp].verts += r.verts;
  byGrp[r.grp].meshes.push(r);
}
if (process.argv.includes('--json')) console.log(JSON.stringify({ stats: mg.stats, byGrp }, null, 1));
else {
  console.log('stats', JSON.stringify({ draws: mg.stats.draws, tris: mg.stats.tris, verts: mg.stats.verts, materials: mg.stats.materials, byGroup: mg.stats.drawsByGroup }));
  console.log('cull', JSON.stringify(mg.stats.cull));
  for (const [grp, d] of Object.entries(byGrp)) {
    console.log(`\n== ${grp}  draws=${d.draws} tris=${d.tris} verts=${d.verts}`);
    for (const r of d.meshes.sort((a, b) => b.tris - a.tris)) console.log(`  ${String(r.tris).padStart(7)} tris ${String(r.verts).padStart(7)} v  x${r.mult}  [${r.mat}]  ${r.name}`);
  }
}
