#!/usr/bin/env node
// Batch-evaluate mount candidate sites: min/max/mean top-surface over the square footprint.
// Usage: node eval_sites.mjs <glb> <node> <half> <n> <sites.json>
//   sites.json: [{ "name": "...", "x": .., "z": .., "yaw": 0 }]
import fs from 'node:fs';
import { loadHost, footprint } from './ray_footprint.mjs';
const [file, nodeName, halfS, nS, sitesFile] = process.argv.slice(2);
const host = await loadHost(file, nodeName);
const sites = JSON.parse(fs.readFileSync(sitesFile, 'utf8'));
for (const s of sites) {
  const r = footprint(host, s.x, s.z, +halfS, s.yaw || 0, +(nS || 5));
  console.log(`${s.name.padEnd(28)} x=${s.x.toFixed(1).padStart(7)} z=${s.z.toFixed(1).padStart(7)} yaw=${(s.yaw || 0).toFixed(0).padStart(4)} half=${halfS} -> y min=${r.min.toFixed(1)} max=${r.max.toFixed(1)} mean=${r.mean.toFixed(1)} miss=${r.miss}`);
}
