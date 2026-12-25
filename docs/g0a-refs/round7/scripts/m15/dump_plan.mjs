#!/usr/bin/env node
// Dump the standard megacity instance table without needing the real GLBs:
// a stub loader returns a 12-triangle box tree with every kit node name and palette material,
// so createMegacity produces the exact placement records (x/y/z/ry/scale/…) that the real run
// will produce. Writes audits/megacity_instances.json + prints a summary table.
//
//   node scripts/dump_plan.mjs [out.json]

import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', 'out');
const AUDITS = path.resolve(HERE, '..', 'audits');
const TMP = path.join(HERE, '.selftest_dump');

fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'megacity.js'), path.join(TMP, 'megacity.mjs'));
fs.writeFileSync(path.join(TMP, 'assets.js'), "export function loadModel() { throw new Error('dump_plan stub'); }\n");
const { createMegacity } = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);

const mat = new THREE.MeshStandardMaterial({ name: 'mega_steel', color: 0x13161c, metalness: 0.85, roughness: 0.32 });
const geo = new THREE.BoxGeometry(1, 1, 1);
const mk = (name, mat2 = mat) => { const m = new THREE.Mesh(geo, mat2); m.name = name; return m; };
const grp = (name, ...kids) => { const g = new THREE.Group(); g.name = name; for (const k of kids) g.add(k); return g; };
const fixed = {
  mega_spire: grp('s', mk('spire_base')),
  mega_arcology_a: grp('s', mk('arcology_assembly')),
  mega_arcology_b: grp('s', grp('arcology_b_root', mk('twin_a'))),
  mega_skyline: grp('s', mk('sky_tower_00')),
  mega_gate: grp('s', mk('gate_ring')),
  mega_refinery: grp('s', mk('stack_1')),
};
const kit = (names) => grp('kit', ...names.map((n) => grp(n, mk(`${n}_mesh`))));
const models = new Map(Object.entries(fixed));
models.set('mega_maglev', kit(['maglev_span', 'maglev_pylon', 'maglev_station']));
models.set('mega_holo_ads', kit(['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon']));
models.set('mega_airships', kit(['airship_a', 'airship_b', 'flyer_a', 'flyer_b']));

const mg = await createMegacity(new THREE.Scene(), { loader: async (n) => { const m = models.get(n); if (!m) throw new Error('missing ' + n); return m; } });
const rows = mg.instances.map((r) => ({
  name: r.name, asset: r.asset, node: r.node ?? null, kind: r.kind,
  x: +r.x.toFixed(4), y: +r.y.toFixed(4), z: +r.z.toFixed(4), ry: +r.ry.toFixed(5), scale: +(r.scale ?? 1).toFixed(3),
  ...(r.sx !== undefined && (r.sx !== 1 || r.sy !== 1 || r.sz !== 1) ? { sx: +r.sx.toFixed(5), sy: +r.sy.toFixed(5), sz: +r.sz.toFixed(5) } : {}),
  ...(r.ring !== undefined ? { ring: r.ring } : {}),
  ...(r.mode ? { mode: r.mode } : {}),
  r: +Math.hypot(r.x, r.z).toFixed(2),
  azimuthDeg: +(((Math.atan2(r.z, r.x) * 180 / Math.PI) + 360) % 360).toFixed(2),
}));
const outFile = process.argv[2] ? path.resolve(process.argv[2]) : path.join(AUDITS, 'megacity_instances.json');
fs.mkdirSync(path.dirname(outFile), { recursive: true });
fs.writeFileSync(outFile, JSON.stringify({
  schema: 'rsb.megacity-instances.v1',
  source: 'megacity.js DEFAULT_PLAN via dump_plan.mjs (stub loader; placements identical to the real run)',
  count: rows.length,
  missing: mg.missing,
  statsStub: { draws: mg.stats.draws, tris: mg.stats.tris },
  instances: rows,
}, null, 1));

const by = {};
for (const r of rows) { const k = `${r.kind}:${r.node || r.name}`; by[k] = (by[k] || 0) + 1; }
console.log(`wrote ${outFile} — ${rows.length} instances`);
for (const [k, n] of Object.entries(by)) console.log(`  ${k.padEnd(34)} ${n}`);
const lm = rows.filter((r) => r.kind === 'landmark');
console.log('landmarks:');
for (const r of lm) console.log(`  ${r.name.padEnd(14)} x=${r.x.toString().padStart(7)} z=${r.z.toString().padStart(7)} r=${r.r.toString().padStart(7)} ry=${r.ry} scale=${r.scale}`);
fs.rmSync(TMP, { recursive: true, force: true });
