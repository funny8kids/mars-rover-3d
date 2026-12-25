#!/usr/bin/env node
// dump_attributes.mjs — writes the deterministic GPU buffers built by
// neon_weather.js to audits/attributes_hi.json so scripts/sim_preview.py can
// simulate the exact same drops / motes / sheets for the schematic previews.
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createNeonWeather } from '../out/neon_weather.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const outIdx = process.argv.indexOf('--out');
const outFile = outIdx >= 0 ? process.argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'attributes_hi.json');
const density = process.argv.includes('--std') ? 'std' : 'hi';
const w = createNeonWeather(null, { density });
const rain = w.group.getObjectByName('neon-rain');
const embers = w.group.getObjectByName('neon-embers');
const mist = w.group.getObjectByName('neon-mist');
const m = rain.instanceMatrix.array;
const base = [];
for (let i = 0; i < rain.instanceMatrix.count; i++) base.push([m[i * 16 + 12], m[i * 16 + 13], m[i * 16 + 14]]);
const mp = mist.geometry.attributes.position.array;
const heights = [mp[1], mp[13], mp[25]];
const data = {
  density,
  counts: { ...w.counts },
  rain: {
    count: rain.count,
    radius: w.uniforms.rain.uRadius.value,
    height: w.uniforms.rain.uHeight.value,
    base,
    vel: Array.from(rain.geometry.attributes.aVel.array),
    par: Array.from(rain.geometry.attributes.aParams.array),
    colHead: w.uniforms.rain.uColHead.value.toArray(),
    colTail: w.uniforms.rain.uColTail.value.toArray(),
    colWarm: w.uniforms.rain.uColWarm.value.toArray(),
  },
  embers: {
    count: embers.geometry.drawRange.count,
    radius: w.uniforms.embers.uRadius.value,
    height: w.uniforms.embers.uHeight.value,
    pos: Array.from(embers.geometry.attributes.position.array),
    col: Array.from(embers.geometry.attributes.aColor.array),
    par: Array.from(embers.geometry.attributes.aParams.array),
  },
  mist: {
    heights,
    size: 164,
    colA: w.uniforms.mist.uColA.value.toArray(),
    colB: w.uniforms.mist.uColB.value.toArray(),
    colWarm: w.uniforms.mist.uColWarm.value.toArray(),
  },
};
writeFileSync(outFile, JSON.stringify(data));
w.dispose();
console.log(`dumped ${density}: rain=${data.rain.count} embers=${data.embers.count} mist=${heights.length} -> ${outFile}`);
