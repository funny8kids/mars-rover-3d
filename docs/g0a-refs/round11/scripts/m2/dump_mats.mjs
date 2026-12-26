#!/usr/bin/env node
// Dump every mega GLB material: emitted groups, emissive intensity, colour, texture maps.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const dir = path.join(ROOT, 'public', 'assets');
const files = fs.readdirSync(dir).filter(f => /^mega_.*\.glb$/.test(f)).map(f => f.replace(/\.glb$/, ''));
const seen = new Map();
const perAsset = {};
for (const name of files) {
  const root = await loadModel(name);
  const matSet = new Map();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m) continue;
      const tr = (o.geometry.index ? o.geometry.index.count : o.geometry.getAttribute('position').count) / 3;
      const key = `${m.name}`;
      if (!seen.has(key)) seen.set(key, new Map());
      const grp = seen.get(key);
      if (!grp.has(m.uuid)) grp.set(m.uuid, { m, tris: 0, assets: new Set(), meshes: 0 });
      const e = grp.get(m.uuid); e.tris += tr; e.meshes++; e.assets.add(name);
      matSet.set(m.name, (matSet.get(m.name) || 0) + tr);
    }
  });
  perAsset[name] = Object.fromEntries([...matSet.entries()].sort());
}
for (const [nm, grp] of [...seen.entries()].sort()) {
  console.log(`== ${nm} (${grp.size} distinct material objects)`);
  for (const { m, tris, assets, meshes } of grp.values()) {
    const c = m.color ? [m.color.r, m.color.g, m.color.b].map(v => v.toFixed(3)).join(',') : '';
    const e = m.emissive ? [m.emissive.r, m.emissive.g, m.emissive.b].map(v => v.toFixed(3)).join(',') : '';
    console.log(`   type=${m.type} c=${c} e=${e} ei=${(m.emissiveIntensity ?? 1).toFixed(3)} metal=${(m.metalness ?? 0).toFixed(2)} rough=${(m.roughness ?? 0).toFixed(2)} op=${(m.opacity ?? 1).toFixed(2)} tr=${m.transparent?1:0} side=${m.side} map=${m.map?1:0} emap=${m.emissiveMap?1:0} tris=${tris} meshes=${meshes} assets=${[...assets].join('+')}`);
  }
}
console.log('\n== per-asset tris by material');
for (const [a, o] of Object.entries(perAsset)) console.log(a, JSON.stringify(o));
