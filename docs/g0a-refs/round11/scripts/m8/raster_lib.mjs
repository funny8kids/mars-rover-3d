// raster_lib.mjs — exact CPU z-buffer rasterizer for the real megacity geometry (std), used to
// answer "is this 3D point visible from this R9 photo/chase camera?" without Chrome.
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { pathToFileURL } from 'node:url';
import { REPO, stageSrc } from './stage_mg.mjs';

export async function buildWorldTris(quality = 'std') {
  globalThis.self = globalThis;
  globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
  const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
  const mgFile = stageSrc(path.join(OUT, 'tmp', 'mgstage'));
  const m = await import(pathToFileURL(mgFile).href + '?q=' + quality);
  const loader = new GLTFLoader();
  const cache = new Map();
  const loadOne = async (file) => {
    const buf = fs.readFileSync(file);
    const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    const gltf = await loader.parseAsync(ab, '');
    const root = gltf.scenes[0]; root.updateMatrixWorld(true); return root;
  };
  const load = async (name) => {
    if (!cache.has(name)) {
      const file = path.join(REPO, 'public', 'assets', name + '.glb');
      cache.set(name, fs.existsSync(file) ? loadOne(file) : Promise.reject(new Error('missing ' + name)));
    }
    return cache.get(name);
  };
  const scene = new THREE.Scene();
  const mg = await m.createMegacity(scene, { loader: load, quality });
  scene.updateMatrixWorld(true);
  // gather world-space positions + triangle indices
  const pos = []; let triCount = 0;
  const v = new THREE.Vector3();
  const mats = [];
  const pushMesh = (geo, matrix) => {
    const p = geo.getAttribute('position');
    if (!p) return;
    const e = matrix.elements;
    const base = pos.length / 3;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      pos.push(e[0] * x + e[4] * y + e[8] * z + e[12], e[1] * x + e[5] * y + e[9] * z + e[13], e[2] * x + e[6] * y + e[10] * z + e[14]);
    }
    const idx = geo.getIndex();
    if (idx) {
      const arr = idx.array;
      for (let i = 0; i < arr.length; i += 3) mats.push(base + arr[i], base + arr[i + 1], base + arr[i + 2]);
      triCount += arr.length / 3;
    } else {
      for (let i = 0; i < p.count; i += 3) mats.push(base + i, base + i + 1, base + i + 2);
      triCount += p.count / 3;
    }
  };
  const tmp = new THREE.Matrix4();
  scene.traverse(o => {
    if (o.isInstancedMesh) {
      const g = o.geometry;
      for (let i = 0; i < o.count; i++) {
        o.getMatrixAt(i, tmp);
        tmp.premultiply(o.matrixWorld);
        pushMesh(g, tmp);
      }
    } else if (o.isMesh) {
      pushMesh(o.geometry, o.matrixWorld);
    }
  });
  const positions = new Float32Array(pos);
  const indices = new Uint32Array(mats);
  return { positions, indices, triCount, mg };
}

// Rasterize depth for a camera into a W×H NDC-z buffer. Returns Float32Array zbuf (init +2).
export function rasterize(cam, positions, indices, W = 320, H = 180) {
  const zbuf = new Float32Array(W * H).fill(2.0);
  const vp = new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
  const e = vp.elements;
  const P = positions, I = indices;
  const nTri = I.length / 3;
  for (let t = 0; t < nTri; t++) {
    const i0 = I[t * 3] * 3, i1 = I[t * 3 + 1] * 3, i2 = I[t * 3 + 2] * 3;
    const x0 = P[i0], y0 = P[i0 + 1], z0 = P[i0 + 2];
    const x1 = P[i1], y1 = P[i1 + 1], z1 = P[i1 + 2];
    const x2 = P[i2], y2 = P[i2 + 1], z2 = P[i2 + 2];
    const w0 = e[3] * x0 + e[7] * y0 + e[11] * z0 + e[15];
    if (w0 <= 0.05) continue;
    const w1 = e[3] * x1 + e[7] * y1 + e[11] * z1 + e[15];
    if (w1 <= 0.05) continue;
    const w2 = e[3] * x2 + e[7] * y2 + e[11] * z2 + e[15];
    if (w2 <= 0.05) continue;
    const cx0 = (e[0] * x0 + e[4] * y0 + e[8] * z0 + e[12]) / w0;
    const cy0 = (e[1] * x0 + e[5] * y0 + e[9] * z0 + e[13]) / w0;
    const cz0 = (e[2] * x0 + e[6] * y0 + e[10] * z0 + e[14]) / w0;
    const cx1 = (e[0] * x1 + e[4] * y1 + e[8] * z1 + e[12]) / w1;
    const cy1 = (e[1] * x1 + e[5] * y1 + e[9] * z1 + e[13]) / w1;
    const cz1 = (e[2] * x1 + e[6] * y1 + e[10] * z1 + e[14]) / w1;
    const cx2 = (e[0] * x2 + e[4] * y2 + e[8] * z2 + e[12]) / w2;
    const cy2 = (e[1] * x2 + e[5] * y2 + e[9] * z2 + e[13]) / w2;
    const cz2 = (e[2] * x2 + e[6] * y2 + e[10] * z2 + e[14]) / w2;
    // screen coords (flip y)
    const sx0 = (cx0 * 0.5 + 0.5) * W, sy0 = (0.5 - cy0 * 0.5) * H;
    const sx1 = (cx1 * 0.5 + 0.5) * W, sy1 = (0.5 - cy1 * 0.5) * H;
    const sx2 = (cx2 * 0.5 + 0.5) * W, sy2 = (0.5 - cy2 * 0.5) * H;
    const minX = Math.max(0, Math.floor(Math.min(sx0, sx1, sx2)));
    const maxX = Math.min(W - 1, Math.ceil(Math.max(sx0, sx1, sx2)));
    const minY = Math.max(0, Math.floor(Math.min(sy0, sy1, sy2)));
    const maxY = Math.min(H - 1, Math.ceil(Math.max(sy0, sy1, sy2)));
    if (minX > maxX || minY > maxY) continue;
    const area = (sx1 - sx0) * (sy2 - sy0) - (sx2 - sx0) * (sy1 - sy0);
    if (Math.abs(area) < 1e-9) continue;
    const inv = 1 / area;
    for (let py = minY; py <= maxY; py++) {
      const fy = py + 0.5;
      for (let px = minX; px <= maxX; px++) {
        const fx = px + 0.5;
        const w0b = ((sx1 - fx) * (sy2 - fy) - (sx2 - fx) * (sy1 - fy)) * inv;
        const w1b = ((sx2 - fx) * (sy0 - fy) - (sx0 - fx) * (sy2 - fy)) * inv;
        const w2b = 1 - w0b - w1b;
        if (w0b < -1e-6 || w1b < -1e-6 || w2b < -1e-6) continue;
        const z = w0b * cz0 + w1b * cz1 + w2b * cz2;
        const k = py * W + px;
        if (z < zbuf[k]) zbuf[k] = z;
      }
    }
  }
  return zbuf;
}

export function cameraFromPose(rec, fov, aspect = 1280 / 720) {
  const c = new THREE.PerspectiveCamera(fov, aspect, 0.4, 9000);
  c.position.fromArray(rec.pos);
  c.quaternion.fromArray(rec.quat);
  c.updateMatrixWorld(true);
  c.updateProjectionMatrix();
  return c;
}

export function ndcOf(cam, x, y, z) {
  const e = cam.projectionMatrix.elements;
  const ve = cam.matrixWorldInverse.elements;
  const vx = ve[0] * x + ve[4] * y + ve[8] * z + ve[12];
  const vy = ve[1] * x + ve[5] * y + ve[9] * z + ve[13];
  const vz = ve[2] * x + ve[6] * y + ve[10] * z + ve[14];
  const w = -vz;
  if (w <= 0.05) return null;
  return [e[0] * vx / w, e[5] * vy / w, (e[10] * vz + e[14]) / w];
}
