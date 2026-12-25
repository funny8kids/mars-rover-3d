#!/usr/bin/env node
// Compatibility probe: megacity v5 -> m11 createShowBeams (real GLB build), prints counts.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';
const M = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const SB = await import('file://' + path.resolve(OUT, '..', 'm11', 'out', 'show_beams.js'));
const scene = new THREE.Scene();
const mg = await M.createMegacity(scene, {});
const beams = SB.createShowBeams(scene, { megacity: mg, pixelRatio: 1 });
console.log(JSON.stringify({ counts: beams.counts, hasUpdate: typeof beams.update, hasSetShow: typeof beams.setShow, keys: Object.keys(beams) }));
