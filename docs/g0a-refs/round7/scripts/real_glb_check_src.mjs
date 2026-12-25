#!/usr/bin/env node
// Real-GLB check for out/megacity.js.
//
//   node scripts/real_glb_check.mjs [path/to/mega_x.glb ...]
//
// Without arguments: scans ../m*/out/mega_*.glb (the Blender members' deliverables), parses each
// GLB directly into THREE geometry/material/object trees (no DOM, no GLTFLoader — a compact glTF
// reader: accessors -> BufferAttribute, materials -> MeshStandardMaterial with emissive strength,
// node TRS hierarchy, one dummy DataTexture per texture so per-GLB mega_windows / mega_ads keep
// distinct signatures just as they will in the browser), feeds them to createMegacity through
// opts.loader, and reports the assembled instance table stats: missing assets/nodes, exact
// draws / tris / verts, material signatures, per-asset triangles, radial envelope, bounding box,
// station deck height, airship motion after 120 frames. Writes audits/real_glb_check.json.
//
// It is a verification harness only; the runtime path stays assets.js loadModel -> GLTFLoader.

import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', '..', 'src', 'world');
const AUDITS = path.resolve(HERE, 'rgc_audits');
const SWARM = path.resolve(HERE, 'nonexistent');
const TMP = path.join(HERE, '.selftest_real_src');

// ───────────────────────── minimal glTF binary reader ─────────────────────────

const CTOR = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const NCOMP = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

function parseGLB(file) {
  const buf = fs.readFileSync(file);
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  if (dv.getUint32(0, true) !== 0x46546c67) throw new Error(`${file}: not a GLB`);
  let off = 12, json = null, bin = null;
  while (off + 8 <= buf.byteLength) {
    const clen = dv.getUint32(off, true);
    const ctype = dv.getUint32(off + 4, true);
    const start = off + 8;
    if (ctype === 0x4e4f534a) json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf.buffer, buf.byteOffset + start, clen)));
    else if (ctype === 0x004e4942) bin = { buffer: buf.buffer, byteOffset: buf.byteOffset + start, byteLength: clen };
    off = start + clen;
  }
  if (!json || !bin) throw new Error(`${file}: missing JSON/BIN chunk`);
  return { json, bin };
}

function readAccessor(gltf, idx) {
  const { json, bin } = gltf;
  const acc = json.accessors[idx];
  const bv = json.bufferViews[acc.bufferView];
  const Ctor = CTOR[acc.componentType];
  const nc = NCOMP[acc.type];
  const elem = Ctor.BYTES_PER_ELEMENT;
  const base = (bv.byteOffset || 0) + (acc.byteOffset || 0);
  const stride = bv.byteStride || nc * elem;
  const count = acc.count;
  const out = new Ctor(count * nc);
  if (stride === nc * elem) {
    const ab = bin.buffer.slice(bin.byteOffset + base, bin.byteOffset + base + count * nc * elem);
    out.set(new Ctor(ab));
  } else {
    const dv = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
    const get = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[acc.componentType];
    for (let i = 0; i < count * nc; i++) out[i] = dv[get](base + Math.floor(i / nc) * stride + (i % nc) * elem, true);
  }
  return { array: out, itemSize: nc, count, normalized: !!acc.normalized };
}

function buildGltfScene(gltf) {
  const { json } = gltf;
  const texCache = new Map();
  const dummyTex = (ti) => {
    if (!texCache.has(ti)) {
      const t = new THREE.DataTexture(new Uint8Array(16), 2, 2, THREE.RGBAFormat);
      t.name = `tex${ti}`;
      texCache.set(ti, t);
    }
    return texCache.get(ti);
  };
  const materials = (json.materials || []).map((mj, mi) => {
    const mat = new THREE.MeshStandardMaterial({ name: mj.name || `mat${mi}` });
    const pbr = mj.pbrMetallicRoughness || {};
    if (pbr.baseColorFactor) mat.color.fromArray(pbr.baseColorFactor);
    mat.metalness = pbr.metallicFactor ?? 1;
    mat.roughness = pbr.roughnessFactor ?? 1;
    if (mj.emissiveFactor) mat.emissive.fromArray(mj.emissiveFactor);
    const strength = mj.extensions && mj.extensions.KHR_materials_emissive_strength && mj.extensions.KHR_materials_emissive_strength.emissiveStrength;
    if (strength != null) mat.emissiveIntensity = strength;
    if (pbr.baseColorTexture) mat.map = dummyTex(pbr.baseColorTexture.index);
    if (mj.emissiveTexture) mat.emissiveMap = dummyTex(mj.emissiveTexture.index);
    if (mj.alphaMode === 'BLEND') { mat.transparent = true; }
    return mat;
  });
  const geoCache = new Map();
  const geoFor = (meshIdx, primIdx) => {
    const key = `${meshIdx}:${primIdx}`;
    let g = geoCache.get(key);
    if (g) return g;
    const prim = json.meshes[meshIdx].primitives[primIdx];
    g = new THREE.BufferGeometry();
    for (const [sem, name] of [['POSITION', 'position'], ['NORMAL', 'normal'], ['TEXCOORD_0', 'uv']]) {
      if (prim.attributes[sem] != null) {
        const a = readAccessor(gltf, prim.attributes[sem]);
        g.setAttribute(name, new THREE.BufferAttribute(a.array, a.itemSize, a.normalized));
      }
    }
    if (prim.indices != null) {
      const a = readAccessor(gltf, prim.indices);
      g.setIndex(new THREE.BufferAttribute(a.array, 1));
    }
    g.computeBoundingBox();
    g.computeBoundingSphere();
    geoCache.set(key, g);
    return g;
  };
  const buildNode = (ni) => {
    const n = json.nodes[ni];
    let obj;
    if (n.mesh != null) {
      const prims = json.meshes[n.mesh].primitives;
      if (prims.length === 1) {
        const p = prims[0];
        obj = new THREE.Mesh(geoFor(n.mesh, 0), p.material != null ? materials[p.material] : new THREE.MeshStandardMaterial({ name: 'default' }));
      } else {
        obj = new THREE.Group();
        prims.forEach((p, pi) => {
          const m = new THREE.Mesh(geoFor(n.mesh, pi), p.material != null ? materials[p.material] : new THREE.MeshStandardMaterial({ name: 'default' }));
          m.name = `${n.name || 'mesh'}_prim${pi}`;
          obj.add(m);
        });
      }
    } else {
      obj = new THREE.Group();
    }
    obj.name = n.name || '';
    if (n.matrix) obj.applyMatrix4(new THREE.Matrix4().fromArray(n.matrix));
    else {
      if (n.translation) obj.position.fromArray(n.translation);
      if (n.rotation) obj.quaternion.fromArray(n.rotation);
      if (n.scale) obj.scale.fromArray(n.scale);
    }
    for (const c of n.children || []) obj.add(buildNode(c));
    return obj;
  };
  const sceneDef = (json.scenes && json.scenes[json.scene ?? 0]) || { nodes: [] };
  const root = new THREE.Group();
  root.name = 'glTF Scene';
  for (const ni of sceneDef.nodes || []) root.add(buildNode(ni));
  return root;
}

// ───────────────────────── run createMegacity on the real GLBs ─────────────────────────

fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'megacity.js'), path.join(TMP, 'megacity.mjs'));
fs.writeFileSync(path.join(TMP, 'assets.js'), "export function loadModel() { throw new Error('real_glb_check stub'); }\n");
const { createMegacity } = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);

const rawArgs = process.argv.slice(2);
const useStd = rawArgs.includes('--std');
const args = rawArgs.filter((a) => !a.startsWith('--'));
let files = [];
if (args.length) {
  files = args.map((f) => path.resolve(f));
} else if (fs.existsSync(SWARM)) {
  for (const d of fs.readdirSync(SWARM).sort()) {
    if (!/^m\d+$/.test(d)) continue;
    const dir = path.join(SWARM, d, 'out');
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir).sort()) {
      if (/^mega_[a-z_]+\.glb$/.test(f) && !f.includes('test')) files.push(path.join(dir, f));
    }
  }
}

const models = new Map();
const glbInfo = [];
for (const f of files) {
  const base = path.basename(f).replace(/\.glb$/, '');
  try {
    const buf = fs.readFileSync(f);
    const gltf = parseGLB(f);
    const root = buildGltfScene(gltf);
    models.set(base, root);
    glbInfo.push({ asset: base, path: f, kb: +(buf.byteLength / 1024).toFixed(1), ok: true });
  } catch (err) {
    glbInfo.push({ asset: base, path: f, ok: false, error: String(err && err.message || err) });
  }
}

const loader = async (name) => {
  const m = models.get(name);
  if (!m) throw new Error(`missing ${name}.glb`);
  return m; // like loadModel: the cached root is handed out once per name
};

const scene = new THREE.Scene();
const t0 = performance.now();
const mg = await createMegacity(scene, useStd ? { loader, quality: 'std' } : { loader });
const buildMs = +(performance.now() - t0).toFixed(1);

// radial envelope of the baked static geometry + overall bbox
let minR = Infinity, minRName = '', maxY = -Infinity, minY = Infinity, maxAbsXZ = 0, staticVerts = 0;
mg.group.traverse((o) => {
  if (!o.isMesh || o.isInstancedMesh) return;
  const pos = o.geometry.getAttribute('position');
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const r = Math.hypot(x, z);
    if (r < minR) { minR = r; minRName = o.name; }
    if (r > maxAbsXZ) maxAbsXZ = r;
    if (y > maxY) maxY = y;
    if (y < minY) minY = y;
  }
  staticVerts += pos.count;
});

// airship motion after 120 frames
const air = mg.group.getObjectByName('Airship fleet');
const airMeshes = air ? air.children.filter((c) => c.isInstancedMesh) : [];
const readPos = (mesh, i) => {
  const m = new THREE.Matrix4();
  mesh.getMatrixAt(i, m);
  return new THREE.Vector3().setFromMatrixPosition(m);
};
const firstOf = (type) => airMeshes.find((m) => m.name.startsWith(`${type}:`));
const before = {};
for (const t of ['airship_a', 'airship_b']) {
  const m = firstOf(t);
  before[t] = m ? [readPos(m, 0), readPos(m, 1)] : null;
}
for (let i = 1; i <= 120; i++) mg.update(1 / 60, i / 60, null, { nightF: 0.85, duskF: 0.1, stormF: 0, dayF: 0.05 });
const after = {};
for (const t of ['airship_a', 'airship_b']) {
  const m = firstOf(t);
  after[t] = m ? [readPos(m, 0), readPos(m, 1)] : null;
}
const motion = {};
for (const t of ['airship_a', 'airship_b']) {
  if (!before[t]) continue;
  motion[t] = before[t].map((p, i) => {
    const q = after[t][i];
    return { from: p.toArray().map((v) => +v.toFixed(1)), to: q.toArray().map((v) => +v.toFixed(1)), moved: +p.distanceTo(q).toFixed(2), r: +Math.hypot(q.x, q.z).toFixed(1) };
  });
}

const stationRecs = mg.instances.filter((r) => r.node === 'maglev_station');
const spanRecs = mg.instances.filter((r) => r.node === 'maglev_span');
const pylonRecs = mg.instances.filter((r) => r.node === 'maglev_pylon');

const report = {
  generatedAt: new Date().toISOString(),
  glbs: glbInfo,
  missing: mg.missing,
  assets: mg.assets,
  stats: mg.stats,
  buildMs,
  radial: { minR: +minR.toFixed(2), minRName, staticVerts, maxRadius: +maxAbsXZ.toFixed(1) },
  bboxY: { min: +minY.toFixed(2), max: +maxY.toFixed(2) },
  instances: { total: mg.instances.length, spans: spanRecs.length, pylons: pylonRecs.length, stations: stationRecs.length, ads: mg.instances.filter((r) => r.kind === 'ad').length, landmarks: mg.instances.filter((r) => r.kind === 'landmark').length, airships: mg.instances.filter((r) => r.kind === 'airship').length },
  stations: stationRecs.map((r) => ({ x: +r.x.toFixed(1), y: +r.y.toFixed(2), z: +r.z.toFixed(1), ry: +r.ry.toFixed(3) })),
  pylonScaleY: [...new Set(pylonRecs.map((r) => +(r.sy || 1).toFixed(4)))],
  spanSX: [...new Set(spanRecs.map((r) => +(r.sx || 1).toFixed(4)))],
  motion,
  materials: mg.stats.materialNames,
};

console.log('glbs found:');
for (const g of glbInfo) console.log('  ', g.asset, g.ok ? `${g.kb} KB` : `ERR ${g.error}`);
console.log('missing:', mg.missing.length ? mg.missing.join(', ') : '(none)');
console.log(`instances: ${mg.instances.length} (landmarks ${report.instances.landmarks}, ads ${report.instances.ads}, spans ${report.instances.spans}, pylons ${report.instances.pylons}, stations ${report.instances.stations}, airships ${report.instances.airships})`);
console.log(`stats: draws ${mg.stats.draws} (static ${mg.stats.drawsByGroup.static} / maglev ${mg.stats.drawsByGroup.maglev} / airships ${mg.stats.drawsByGroup.airships}), tris ${mg.stats.tris}, verts ${mg.stats.verts}, materials ${mg.stats.materials} [${mg.stats.materialNames.join(', ')}]`);
console.log('byAsset:', JSON.stringify(mg.stats.byAsset));
console.log(`build ${buildMs} ms; static radial min ${report.radial.minR} m on ${report.radial.minRName}; max r ${report.radial.maxRadius} m; y [${report.bboxY.min}, ${report.bboxY.max}]`);
console.log('stations:', JSON.stringify(report.stations), 'pylonScaleY', report.pylonScaleY, 'spanSX', report.spanSX);
console.log('motion:', JSON.stringify(motion));

fs.mkdirSync(AUDITS, { recursive: true });
const outFile = path.join(AUDITS, useStd ? 'real_glb_check_std.json' : 'real_glb_check.json');
fs.writeFileSync(outFile, JSON.stringify(report, null, 1));
console.log(`wrote audits/${useStd ? 'real_glb_check_std.json' : 'real_glb_check.json'}`);
fs.rmSync(TMP, { recursive: true, force: true });
