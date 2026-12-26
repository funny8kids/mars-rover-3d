// Shared real-GLB harness for m2 (megacity v6) probes. Writes scratch only inside m2/.scratch.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const OUT = path.resolve(HERE, '..');
export const ROOT = path.resolve(OUT, '..', '..', '..');
export const TMP = path.join(OUT, '.scratch', 'glb_tmp');

export function prepare(candidate = null) {
  fs.rmSync(TMP, { recursive: true, force: true });
  fs.mkdirSync(TMP, { recursive: true });
  if (candidate) fs.copyFileSync(candidate, path.join(TMP, 'megacity.mjs'));
  fs.writeFileSync(path.join(TMP, 'assets.js'),
    'export { loadModel } from ' + JSON.stringify(path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).split(path.sep).join('/')) + ';\n');
  fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
  globalThis.self = globalThis;
  globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
  if (typeof globalThis.ProgressEvent === 'undefined') globalThis.ProgressEvent = class { constructor(t, i = {}) { this.type = t; Object.assign(this, i); } };
  const OrigRequest = globalThis.Request;
  globalThis.Request = class extends OrigRequest { constructor(i, n) { if (typeof i === 'string' && i.startsWith('./assets/')) i = 'http://local/assets/' + i.slice(9); super(i, n); } };
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, ...rest) => {
    const u = typeof url === 'string' ? url : (url && url.url) || String(url);
    const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u);
    if (mm) {
      let p = path.join(ROOT, 'public', 'assets', mm[1]);
      if (!fs.existsSync(p)) {
        const envKey = 'RSB_' + mm[1].replace(/[^a-z0-9]+/gi, '_').toUpperCase() + '_PATH';
        if (process.env[envKey] && fs.existsSync(process.env[envKey])) p = process.env[envKey];
        else if (mm[1] === 'mega_sky_crown.glb') {
          const c = path.join(ROOT, '.ultramath', 'smy30sq63', 'm12', 'out', 'mega_sky_crown.glb');
          if (fs.existsSync(c)) p = c;
        } else if (mm[1] === 'mega_show_arrays.glb') {
          const c = path.join(ROOT, '.ultramath', 'smy2mscs2', 'm12', 'out', 'mega_show_arrays.glb');
          if (fs.existsSync(c)) p = c;
        } else if (mm[1] === 'mega_festival_kit.glb') {
          const c = path.join(ROOT, '.ultramath', 'smy3piz6g', 'm12', 'out', 'mega_festival_kit.glb');
          if (fs.existsSync(c)) p = c;
        }
      }
      if (!fs.existsSync(p)) return new Response('nf', { status: 404 });
      return new Response(fs.readFileSync(p), { status: 200 });
    }
    return origFetch(url, ...rest);
  };
  return TMP;
}

export async function loadCandidate(candidate) {
  prepare(candidate);
  return import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href + '?t=' + fs.statSync(path.join(TMP, 'megacity.mjs')).mtimeMs);
}
