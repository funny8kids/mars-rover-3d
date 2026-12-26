#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const M = await loadCandidate(path.join(OUT, '.scratch', 'mg_instr.mjs'));
const mg = await M.createMegacity(new THREE.Scene(), {});
const rows = globalThis.__BUCKET_AUDIT__ || [];
rows.sort((a,b)=>a.tris-b.tris);
for (const r of rows) console.log(String(r.tris).padStart(7), r.mat.padEnd(14), (r.side===2?'DS':'FS'), r.assets.join(','));
