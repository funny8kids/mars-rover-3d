import * as THREE from 'three';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const p = new URL('../../m4/out/fireworks.js', import.meta.url).pathname;
const m = await import(pathToFileURL(p).href);
const scene = new THREE.Scene();
const fw = m.createFireworks(scene, { pixelRatio: 1, anchors: [] });
for (let pi = 0; pi < 3; pi++) {
  const P = m.FIREWORKS_PROGRAMS[pi];
  console.log(P.id, 'n=' + P.bursts.length, 't=' + P.bursts.map(b => b.t).join(','));
  console.log(P.id, 's=' + P.bursts.map(b => b.s).join(','));
  console.log(P.id, 'pat=' + P.bursts.map(b => b.pat).join(','));
  const rises = fw.events.filter(e => e.program === pi).map(e => e.rise);
  console.log(P.id, 'rise min/max/mean=' + Math.min(...rises).toFixed(3) + '/' + Math.max(...rises).toFixed(3) + '/' + (rises.reduce((a,b)=>a+b,0)/rises.length).toFixed(3));
  console.log(P.id, 'rise=' + rises.join(','));
  console.log(P.id, 'ev t match=' + fw.events.filter(e => e.program === pi).map(e => e.t).join(','));
}
console.log('schedule', JSON.stringify(m.FIREWORKS_SCHEDULE));
console.log('events[0]', JSON.stringify(fw.events[0]));
console.log('counts', JSON.stringify(fw.counts));
console.log('fw keys', Object.keys(fw).sort().join(','));
