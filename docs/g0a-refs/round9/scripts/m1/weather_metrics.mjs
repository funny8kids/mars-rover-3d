#!/usr/bin/env node
// m1 weather metrics — deterministic audit numbers for out/neon_weather.js (round 9 v3).
// Usage: .scratch/node/bin/node .ultramath/smy2mscs2/m1/scripts/weather_metrics.mjs
// Writes audits/metrics.json and prints a short summary.
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import crypto from 'node:crypto';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.dirname(HERE);
const SRC = path.join(OUT, 'out', 'neon_weather.js');
const AUD = path.join(OUT, 'audits');
fs.mkdirSync(AUD, { recursive: true });

const raw = fs.readFileSync(SRC);
const sha256 = crypto.createHash('sha256').update(raw).digest('hex');
const mod = await import(pathToFileURL(SRC).href);
const createNeonWeather = mod.createNeonWeather;

const DEG = 180 / Math.PI;
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.1, 2000);
camera.position.set(12, 2.6, -18);
camera.updateProjectionMatrix();
const night = { nightF: 1, duskF: 0, stormF: 0, dayF: 0, stormWindX: 0.8, stormWindZ: 0.6 };

const w = createNeonWeather(new THREE.Scene(), {});
const tiers = {};
for (const t of ['low', 'std', 'hi', 'ultra']) {
  w.setQuality(t);
  const visible = Math.round(w.counts.splashes * Math.PI * 40 * 40 / (88 * 88));
  tiers[t] = {
    density: +w.counts.density.toFixed(6),
    rainDrops: w.counts.rainDrops,
    splashes: w.counts.splashes,
    splashVisibleIn40m: visible,
    emberMotes: w.counts.emberMotes,
    mistActive: w.counts.mistActive,
    draws: w.counts.draws,
    maxDraws: w.counts.maxDraws,
    tris: w.counts.tris,
    maxTris: w.counts.maxTris,
  };
}
w.setQuality('std');
w.update(1 / 60, 0, camera, night);

const rain = w.group.getObjectByName('neon-rain');
const vel = rain.geometry.getAttribute('aVel').array;
const par = rain.geometry.getAttribute('aParams').array;
let leanMin = 1e9, leanMax = -1e9, fallMin = 1e9, fallMax = -1e9, lenMin = 1e9, lenMax = -1e9;
for (let i = 0; i < 2800; i++) {
  const vx = vel[i * 3], vy = vel[i * 3 + 1], vz = vel[i * 3 + 2];
  const lean = Math.atan2(Math.hypot(vx, vz), Math.abs(vy)) * DEG;
  leanMin = Math.min(leanMin, lean); leanMax = Math.max(leanMax, lean);
  fallMin = Math.min(fallMin, -vy); fallMax = Math.max(fallMax, -vy);
  lenMin = Math.min(lenMin, par[i * 4]); lenMax = Math.max(lenMax, par[i * 4]);
}
// storm slant bound
w.update(1 / 60, 1, camera, { nightF: 1, stormF: 1, stormWindX: 1, stormWindZ: 0 });
const wx = w.uniforms.rain.uWind.value.x, wz = w.uniforms.rain.uWind.value.y;
let stormLeanMax = 0;
for (let i = 0; i < 2800; i++) {
  const vx = vel[i * 3] + wx, vy = vel[i * 3 + 1], vz = vel[i * 3 + 2] + wz;
  stormLeanMax = Math.max(stormLeanMax, Math.atan2(Math.hypot(vx, vz), Math.abs(vy)) * DEG);
}
// gust envelope over two cycles
let gMin = 1e9, gMax = -1e9;
for (let i = 0; i < 2000; i++) {
  w.update(1 / 60, i * (2 / 0.15) / 2000, camera, night);
  const gv = w.uniforms.rain.uGust.value;
  gMin = Math.min(gMin, gv); gMax = Math.max(gMax, gv);
}
w.update(1 / 60, 0.7, camera, night);
const g0 = w.uniforms.rain.uGust.value;
w.update(1 / 60, 0.7 + 1 / 0.15, camera, night);
const g1 = w.uniforms.rain.uGust.value;

// height field accuracy with a synthetic sloped ground
const ground = (x, z) => 1.5 + 0.01 * x - 0.02 * z + 0.35 * Math.sin(x * 0.05) * Math.cos(z * 0.04);
const wG = createNeonWeather(new THREE.Scene(), { groundAt: ground });
const hd = wG.uniforms.rain.uHeightTex.value.image.data;
const step = 192 / 48;
let maxEncErr = 0;
for (let j = 0; j < 49; j++) {
  for (let i = 0; i < 49; i++) {
    const wxw = -96 + i * step, wzw = -96 + j * step;
    const idx = (j * 49 + i) * 4;
    const h = -64 + ((hd[idx] * 256 + hd[idx + 1]) / 65535) * 128;
    maxEncErr = Math.max(maxEncErr, Math.abs(h - ground(wxw, wzw)));
  }
}

const uniforms = {};
for (const k of ['rain', 'embers', 'mist', 'splash']) {
  uniforms[k] = Object.keys(w.materials[k].uniforms);
}
const metrics = {
  module: 'neon_weather.js v3 (round 9)',
  sha256,
  bytes: raw.length,
  lines: raw.toString('utf8').split('\n').length,
  tiers,
  rain: {
    maxDrops: 2800,
    leanDeg: [+leanMin.toFixed(3), +leanMax.toFixed(3)],
    stormLeanMaxDeg: +stormLeanMax.toFixed(3),
    fallMs: [+fallMin.toFixed(3), +fallMax.toFixed(3)],
    streakM: [+lenMin.toFixed(3), +lenMax.toFixed(3)],
    streakQuadTrisMax: 5600,
    nearGroundFadeM: [0.25, 3.2],
  },
  gust: { hz: 0.15, min: +gMin.toFixed(6), max: +gMax.toFixed(6), periodDelta: Math.abs(g1 - g0) },
  splash: {
    maxRings: 900,
    cycleS: 0.35,
    radiusM: [0.15, 0.70],
    discM: 40,
    tileM: 88,
    quadTrisMax: 1800,
    drawCalls: 1,
    color: 'cold cyan-white (0.66, 0.90, 1.0)',
  },
  groundAt: {
    res: 49,
    spanM: 192,
    recenterM: 12,
    quantM: 16,
    encoding: '16-bit RG (RGBA8 DataTexture, NearestFilter, manual bilinear)',
    maxEncodeErrM: +maxEncErr.toFixed(6),
  },
  budgets: {
    maxDraws: 4,
    maxTris: 7406,
    textures: '0 file textures + 1 procedural 49x49 RGBA8 height DataTexture (9.6 KB)',
  },
  uniforms,
};
fs.writeFileSync(path.join(AUD, 'metrics.json'), JSON.stringify(metrics, null, 1) + '\n');
console.log(JSON.stringify({ sha256, tiers, rain: metrics.rain, gust: metrics.gust, splash: metrics.splash, groundAt: metrics.groundAt, budgets: metrics.budgets }, null, 1));
