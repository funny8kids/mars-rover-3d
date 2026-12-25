// Shared real-GLB harness for megacity.js probes: copies a candidate megacity.js into a temp
// dir next to an assets.js re-export (repo loadModel) and stubs the browser bits GLTFLoader needs.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const OUT = path.resolve(HERE, '..');
export const ROOT = path.resolve(OUT, '..', '..', '..');

export function prepare(candidate) {
  const TMP = path.join(OUT, '.scratch', 'probe_tmp');
  fs.rmSync(TMP, { recursive: true, force: true });
  fs.mkdirSync(TMP, { recursive: true });
  fs.copyFileSync(candidate, path.join(TMP, 'megacity.mjs'));
  fs.writeFileSync(path.join(TMP, 'assets.js'),
    "export { loadModel } from '" + path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).replace(/\\/g, '/') + "';\n");
  fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
  globalThis.self = globalThis;
  globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
  if (typeof globalThis.ProgressEvent === 'undefined') {
    globalThis.ProgressEvent = class ProgressEvent { constructor(type, init = {}) { this.type = type; Object.assign(this, init); } };
  }
  const OrigRequest = globalThis.Request;
  globalThis.Request = class extends OrigRequest {
    constructor(input, init) {
      if (typeof input === 'string' && input.startsWith('./assets/')) input = 'http://local/assets/' + input.slice(9);
      super(input, init);
    }
  };
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, ...rest) => {
    const u = typeof url === 'string' ? url : (url && url.url) || String(url);
    const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u);
    if (mm) {
      let p = path.join(ROOT, 'public', 'assets', mm[1]);
      // optional fallback for GLBs still living in another member's out/ (pre-integration)
      if (!fs.existsSync(p)) {
        const envKey = 'RSB_' + mm[1].replace(/[^a-z0-9]+/gi, '_').toUpperCase() + '_PATH';
        if (process.env[envKey] && fs.existsSync(process.env[envKey])) p = process.env[envKey];
        else if (mm[1] === 'mega_show_arrays.glb') {
          const c = path.join(ROOT, '.ultramath', 'smy2mscs2', 'm12', 'out', 'mega_show_arrays.glb');
          if (fs.existsSync(c)) p = c;
        } else if (mm[1] === 'mega_sky_crown.glb') {
          const c = process.env.RSB_SKY_CROWN_GLB || path.join(ROOT, '.ultramath', 'smy30sq63', 'm12', 'out', 'mega_sky_crown.glb');
          if (fs.existsSync(c)) p = c;
        }
      }
      if (!fs.existsSync(p)) return new Response('not found', { status: 404 });
      return new Response(fs.readFileSync(p), { status: 200 });
    }
    return origFetch(url, ...rest);
  };
  return TMP;
}

export async function loadCandidate(candidate) {
  const TMP = prepare(candidate);
  const M = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href + '?t=' + fs.statSync(path.join(TMP, 'megacity.mjs')).mtimeMs);
  return M;
}
