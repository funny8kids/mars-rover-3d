#!/usr/bin/env node
// render_smoke.mjs — drives three.js r169 WebGLRenderer against a recording
// mock WebGL2 context (no GPU/browser in this VM). It cannot compile GLSL (that
// is scripts/glsl_validate.mjs's job), but it exercises the real JS render path:
// WebGLProperties, buffer uploads, InstancedMesh/Points/Mesh draw arguments,
// attribute binding, uniform parsing/upload and material state. Draw calls and
// uploaded uniform values are recorded and checked against counts.* / state.
import * as THREE from 'three';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createNeonWeather } from '../out/neon_weather.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const outIdx = process.argv.indexOf('--out');
const outFile = outIdx >= 0 ? process.argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'render_smoke.json');

class MockWebGL2RenderingContext {}

const TYPE = { float: 0x1406, vec2: 0x8B50, vec3: 0x8B51, vec4: 0x8B52, mat2: 0x8B5A, mat3: 0x8B5B, mat4: 0x8B5C };

function parseDecls(src, keyword) {
  const out = [];
  const re = new RegExp(`\\b${keyword}\\s+(\\w+)\\s+([^;]+);`, 'g');
  let m;
  while ((m = re.exec(src))) {
    for (const raw of m[2].split(',')) out.push({ type: m[1], name: raw.trim() });
  }
  return out;
}
function countWord(src, w) {
  const m = src.match(new RegExp(`\\b${w}\\b`, 'g'));
  return m ? m.length : 0;
}

function makeGL() {
  const constName = new Map();
  const names = new Map();
  const draws = [];
  const programs = [];
  const shaders = [];
  const uniformUploads = {};
  let uid = 1;

  const overrides = {
    canvas: null,
    drawingBufferWidth: 1280,
    drawingBufferHeight: 720,
    getContextAttributes: () => ({ alpha: true, antialias: false, depth: true, stencil: false, premultipliedAlpha: true, preserveDrawingBuffer: false, powerPreference: 'default', failIfMajorPerformanceCaveat: false }),
    getExtension: () => null,
    getSupportedExtensions: () => [],
    getShaderPrecisionFormat: () => ({ precision: 23, rangeMin: 127, rangeMax: 127 }),
    getParameter(p) {
      const n = names.get(p);
      switch (n) {
        case 'VERSION': return 'WebGL 2.0 (mock)';
        case 'SHADING_LANGUAGE_VERSION': return 'WebGL GLSL ES 3.00 (mock)';
        case 'VENDOR': case 'RENDERER': return 'mock';
        case 'MAX_TEXTURE_IMAGE_UNITS': case 'MAX_VERTEX_TEXTURE_IMAGE_UNITS': return 16;
        case 'MAX_COMBINED_TEXTURE_IMAGE_UNITS': return 32;
        case 'MAX_TEXTURE_SIZE': case 'MAX_CUBE_MAP_TEXTURE_SIZE': case 'MAX_RENDERBUFFER_SIZE': return 8192;
        case 'MAX_VERTEX_ATTRIBS': return 16;
        case 'MAX_VERTEX_UNIFORM_VECTORS': case 'MAX_FRAGMENT_UNIFORM_VECTORS': return 1024;
        case 'MAX_VARYING_VECTORS': return 30;
        case 'MAX_SAMPLES': return 4;
        case 'MAX_UNIFORM_BUFFER_BINDINGS': return 24;
        case 'MAX_TEXTURE_MAX_ANISOTROPY_EXT': return 16;
        case 'IMPLEMENTATION_COLOR_READ_FORMAT': return 0x1908;
        case 'IMPLEMENTATION_COLOR_READ_TYPE': return 0x1401;
        case 'UNMASKED_RENDERER_WEBGL': case 'UNMASKED_VENDOR_WEBGL': return 'mock';
        default: return 8;
      }
    },
    createShader(type) { const s = { id: uid++, type, src: '' }; shaders.push(s); return s; },
    shaderSource(sh, src) { sh.src = src; },
    createProgram() { const p = { id: uid++, shaders: [], uniforms: null, attribs: null }; programs.push(p); return p; },
    attachShader(prog, sh) { if (prog && sh) prog.shaders.push(sh); },
    linkProgram(prog) {
      const src = prog.shaders.map(s => s.src).join('\n');
      const uMap = new Map();
      const aMap = new Map();
      const vs = prog.shaders.filter(s => names.get(s.type) === 'VERTEX_SHADER').map(s => s.src).join('\n');
      const all = [];
      for (const d of parseDecls(src, 'uniform')) {
        // Only uniforms that are actually referenced in a main() body count as active
        // (the real GLSL compiler strips unused declarations such as three's prefix).
        if (countWord(vs, d.name) + countWord(src.replace(vs, ''), d.name) <= 1) continue;
        if (!uMap.has(d.name)) uMap.set(d.name, { name: d.name, type: TYPE[d.type] || TYPE.float, size: 1 });
      }
      for (const d of parseDecls(vs, 'attribute')) {
        // "position" etc. appear in the prefix declaration and in the shader body.
        if (countWord(vs, d.name) <= 1) continue;
        if (!aMap.has(d.name)) aMap.set(d.name, { name: d.name, type: TYPE[d.type] || TYPE.float, size: 1 });
      }
      prog.uniforms = [...uMap.values()];
      prog.attribs = [...aMap.values()];
    },
    getShaderParameter: () => true,
    getProgramParameter(prog, p) {
      const n = names.get(p);
      if (n === 'LINK_STATUS') return true;
      if (n === 'ACTIVE_UNIFORMS') return prog.uniforms ? prog.uniforms.length : 0;
      if (n === 'ACTIVE_ATTRIBUTES') return prog.attribs ? prog.attribs.length : 0;
      return 0;
    },
    getShaderInfoLog: () => '',
    getProgramInfoLog: () => '',
    getActiveUniform(prog, i) { return prog.uniforms[i]; },
    getActiveAttrib(prog, i) { return prog.attribs[i]; },
    getUniformLocation: (prog, name) => ({ program: prog.id, name }),
    getAttribLocation(prog, name) { return prog.attribs ? prog.attribs.findIndex(a => a.name === name) : -1; },
    checkFramebufferStatus: () => 0x8CD5,
    isContextLost: () => false,
    getError: () => 0,
    drawArrays(mode, first, count) { draws.push({ fn: 'drawArrays', mode, first, count }); },
    drawElements(mode, count, type, offset) { draws.push({ fn: 'drawElements', mode, count, type, offset }); },
    drawElementsInstanced(mode, count, type, offset, instanceCount) { draws.push({ fn: 'drawElementsInstanced', mode, count, type, offset, instanceCount }); },
    drawArraysInstanced(mode, first, count, instanceCount) { draws.push({ fn: 'drawArraysInstanced', mode, first, count, instanceCount }); },
    getUniformLocationRecord(name, args) {
      if (!(name in uniformUploads)) uniformUploads[name] = { calls: 0, args: null };
      uniformUploads[name].calls++;
      uniformUploads[name].args = args;
    },
  };
  // Record every uniform* upload with the location name (which is carried on the mock location object).
  for (const fn of ['uniform1f', 'uniform1i', 'uniform2f', 'uniform2fv', 'uniform3f', 'uniform3fv', 'uniform4f', 'uniform4fv', 'uniformMatrix3fv', 'uniformMatrix4fv']) {
    overrides[fn] = (loc, ...rest) => {
      const name = loc && loc.name ? loc.name : '?';
      if (!(name in uniformUploads)) uniformUploads[name] = { calls: 0, args: null };
      uniformUploads[name].calls++;
      uniformUploads[name].args = rest;
    };
  }

  const proto = Object.create(MockWebGL2RenderingContext.prototype);
  const gl = new Proxy(proto, {
    get(t, prop) {
      if (prop in overrides) return overrides[prop];
      if (typeof prop === 'string' && /^[A-Z][A-Z0-9_]*$/.test(prop)) {
        if (!constName.has(prop)) {
          const v = 0x10000 + constName.size;
          constName.set(prop, v);
          names.set(v, prop);
        }
        return constName.get(prop);
      }
      return (..._args) => 0;
    },
    set(t, prop, v) { overrides[prop] = v; return true; },
  });
  return { gl, draws, programs, shaders, overrides, uniformUploads };
}

const { gl, draws, programs, shaders, overrides, uniformUploads } = makeGL();
globalThis.WebGL2RenderingContext = MockWebGL2RenderingContext;

const canvas = {
  width: 1280, height: 720, style: {},
  addEventListener() {}, removeEventListener() {},
  getContext: () => gl,
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 1280, height: 720 }),
};
overrides.canvas = canvas;

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, context: gl, antialias: false, alpha: false });
} catch (e) {
  console.error('renderer construction failed:', e && e.stack || e);
  process.exit(2);
}
renderer.setPixelRatio(1);
renderer.setSize(1280, 720, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(55, 1280 / 720, 0.1, 9000);
camera.position.set(-22, 6, -33.6);
camera.lookAt(0, 14, 0);
camera.updateMatrixWorld();

const w = createNeonWeather(scene, { density: 'hi' });
const result = { ok: false, frames: [], programs: 0, shaders: 0, errors: [] };
function frame(label, state, elapsed, cam) {
  camera.position.set(-22 + 6 * Math.sin(elapsed * 0.2), 6 + Math.sin(elapsed * 0.3), -33.6 + 4 * Math.cos(elapsed * 0.2));
  camera.lookAt(0, 14, 0);
  camera.updateMatrixWorld();
  w.update(1 / 60, elapsed, cam === undefined ? camera : cam, state);
  const before = draws.length;
  try {
    renderer.render(scene, camera);
  } catch (e) {
    result.errors.push(label + ': ' + (e && e.stack || e));
    throw e;
  }
  const list = draws.slice(before);
  result.frames.push({
    label,
    camPos: [camera.position.x, camera.position.y, camera.position.z],
    activeDraws: w.counts.activeDraws,
    draws: list.map(d => ({ fn: d.fn, count: d.count, instanceCount: d.instanceCount })),
    uniformsFinite: [w.uniforms.rain, w.uniforms.embers, w.uniforms.mist].every(u =>
      Object.values(u).every(s => {
        const v = s.value;
        if (typeof v === 'number') return Number.isFinite(v);
        return ['x', 'y', 'z', 'r', 'g', 'b'].every(c => !(c in v) || Number.isFinite(v[c]));
      })),
  });
}

const S = (o) => Object.assign({ nightF: 0, duskF: 0, stormF: 0, dayF: 0, stormWindX: 1, stormWindZ: 0 }, o);
frame('night', S({ nightF: 1 }), 1.0);
frame('night-2', S({ nightF: 1 }), 1.016);
frame('dusk', S({ duskF: 1 }), 2.0);
frame('day', S({ dayF: 1 }), 3.0);
frame('storm-night', S({ nightF: 1, stormF: 1 }), 4.0);

result.programs = programs.length;
result.shaders = shaders.length;
result.programUniforms = programs.map(p => p.uniforms.map(u => u.name));
result.programAttribs = programs.map(p => p.attribs.map(a => a.name));
result.uniformUploads = uniformUploads;
result.counts = { ...w.counts };

const night = result.frames[0].draws;
const night2 = result.frames[1].draws;
const day = result.frames[3].draws;
const checks = [];
const ck = (name, ok, detail = '') => { checks.push({ name, ok: !!ok, detail }); if (!ok) result.errors.push(name + ' ' + detail); };
ck('night: 3 draw calls', night.length === 3, JSON.stringify(night));
ck('night: instanced rain 1920 × 6 idx', night.some(d => d.fn === 'drawElementsInstanced' && d.count === 6 && d.instanceCount === 1920));
ck('night: embers drawArrays 416', night.some(d => d.fn === 'drawArrays' && d.count === 416));
ck('night: mist drawElements 18', night.some(d => d.fn === 'drawElements' && d.count === 18));
ck('night: second frame identical draw set', JSON.stringify(night2) === JSON.stringify(night));
ck('day: 1 draw (faint embers only)', day.length === 1 && day[0].fn === 'drawArrays' && day[0].count === 416, JSON.stringify(day));
ck('programs cached: 3 programs, 6 shaders', programs.length === 3 && shaders.length === 6, `${programs.length}/${shaders.length}`);
ck('all frames finite uniforms', result.frames.every(f => f.uniformsFinite));
ck('no render exceptions', result.errors.length === 0, result.errors.join(' | '));
// Attribute binding: rain binds position + aVel + aParams + instanceMatrix.
const rainAttribs = result.programAttribs.find(a => a.includes('aVel'));
ck('rain attributes active', rainAttribs && ['position', 'aVel', 'aParams', 'instanceMatrix'].every(n => rainAttribs.includes(n)), JSON.stringify(rainAttribs));
const emberAttribs = result.programAttribs.find(a => a.includes('aColor'));
ck('ember attributes active', emberAttribs && ['position', 'aColor', 'aParams'].every(n => emberAttribs.includes(n)), JSON.stringify(emberAttribs));
const mistAttribs = result.programAttribs.find(a => a.includes('aMist'));
ck('mist attributes active', mistAttribs && ['position', 'aMist'].every(n => mistAttribs.includes(n)), JSON.stringify(mistAttribs));
// Uniform upload: the last night frame is frame 1 → uNight=1, uCamPos = camera pos at t=1.016.
const up = uniformUploads;
ck('uniform uploads seen', up.uLevel && up.uLevel.calls >= 3 && up.uCamPos && up.uCamPos.calls > 0 && up.uNight && up.uNight.calls > 0, `uLevel=${up.uLevel && up.uLevel.calls} uCamPos=${up.uCamPos && up.uCamPos.calls}`);
ck('uNight uploaded as 1 at night', up.uNight && up.uNight.args && up.uNight.args[0] === 1, JSON.stringify(up.uNight && up.uNight.args));
const lastCam = result.frames[result.frames.length - 1].camPos;
ck('uCamPos uploaded tracks camera (last frame)', up.uCamPos && Math.abs(up.uCamPos.args[0] - lastCam[0]) < 1e-4 && Math.abs(up.uCamPos.args[1] - lastCam[1]) < 1e-4 && Math.abs(up.uCamPos.args[2] - lastCam[2]) < 1e-4, JSON.stringify(up.uCamPos && up.uCamPos.args) + ' vs ' + JSON.stringify(lastCam));
ck('uStorm uploaded as 1 on final storm frame', up.uStorm && up.uStorm.args[0] === 1, JSON.stringify(up.uStorm && up.uStorm.args));
ck('uColHead uploaded via .r/.g/.b path', up.uColHead && Math.abs(up.uColHead.args[0] - 0.66) < 1e-6 && up.uColHead.args[2] === 1, JSON.stringify(up.uColHead && up.uColHead.args));
ck('uWind uploaded vec2', up.uWind && up.uWind.args && up.uWind.calls > 0, JSON.stringify(up.uWind && up.uWind.args));
result.checks = checks;
result.ok = checks.every(c => c.ok);
writeFileSync(outFile, JSON.stringify(result, null, 2) + '\n');
for (const c of checks) console.log(`${c.ok ? 'PASS' : 'FAIL'}  ${c.name}${c.ok ? '' : ' — ' + c.detail}`);
console.log(`RENDER SMOKE ${result.ok ? 'PASS' : 'FAIL'}  programs=${result.programs} shaders=${result.shaders} uniformNames=${Object.keys(uniformUploads).length}`);
process.exit(result.ok ? 0 : 1);
