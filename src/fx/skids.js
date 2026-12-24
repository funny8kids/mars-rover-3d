import * as THREE from 'three';
import { surfaceAt } from '../world/height.js';
import { RIDE } from '../vehicle/physics.js';

// Paired strips live in world space. One draw, incremental writes to a ring
// buffer, no canvas upload. The UV follows distance, so the printed tread
// matches RD-06's 24 opposing chevrons even at a variable frame rate.
const CAPACITY = 2304;
const PITCH = Math.PI * 2 * RIDE / 24;
const duration = 22;

export function createSkidMarks(scene) {
  // RETAINED RUNTIME PRIMITIVE — dynamic tire marks stream through one reusable buffer.
  const geo = new THREE.BufferGeometry();
  const pos = new THREE.BufferAttribute(new Float32Array(CAPACITY * 4 * 3), 3);
  const track = new THREE.BufferAttribute(new Float32Array(CAPACITY * 4 * 4), 4);
  const time = new THREE.BufferAttribute(new Float32Array(CAPACITY * 4), 1);
  const indices = new Uint16Array(CAPACITY * 6);
  for (let i = 0; i < CAPACITY; ++i) {
    const a = i * 4;
    indices.set([a, a + 1, a + 2, a + 1, a + 3, a + 2], i * 6);
  }
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  geo.setAttribute('position', pos.setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aTrack', track.setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('aBorn', time.setUsage(THREE.DynamicDrawUsage));
  geo.setDrawRange(0, 0);

  const clock = { value: 0 };
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uLife: { value: duration } },
    transparent: true, side: THREE.DoubleSide, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2,
    blending: THREE.MultiplyBlending,
    vertexShader: `
      attribute vec4 aTrack;
      attribute float aBorn;
      varying vec4 vTrack;
      varying float vAlive;
      uniform float uTime, uLife;
      void main(){
        vTrack = aTrack;
        vec4 p = modelViewMatrix * vec4(position, 1.);
        float age = (uTime - aBorn) / uLife;
        vAlive = (1.-smoothstep(.24,1.,age)) * (1.-smoothstep(24.,68.,-p.z));
        gl_Position = age < 1. ? projectionMatrix * p : vec4(2.,2.,2.,1.);
      }`,
    fragmentShader: `
      varying vec4 vTrack;
      varying float vAlive;
      void main(){
        float x = abs(vTrack.x), tread = vTrack.y - x * .46;
        float slip = vTrack.z, soft = vTrack.w;
        float resolvable = 1.-smoothstep(.16,.68,fwidth(tread));
        float lug = cos(6.283185*tread) * resolvable * (1.-slip);
        float stress = sin(x*40.+.16*sin(tread*4.)) * .10 + sin(x*13.) * .09;
        float groove = 1.-smoothstep(.53,.95,x);
        float wall = smoothstep(.72,.84,x) * (1.-smoothstep(.84,.99,x));
        float gap = smoothstep(.0,.16,x);
        float print = groove * (1.+stress+.47*lug*gap) * (.79+.21*gap);
        float force = (.055 + soft*.31 + slip*.45) * vAlive;
        vec3 loss = mix(vec3(.91,.95,1.),vec3(.69,.91,1.),soft);
        vec3 tone = 1.-loss * print * force + vec3(1.,.71,.49) * wall * soft * force * .54;
        gl_FragColor = vec4(max(vec3(.18),tone), 1.);
      }`,
  });
  mat.forceSinglePass = true;
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = 'RD-06 • tread impressions';
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  mesh.visible = false;
  scene.add(mesh);

  const last = [];
  let cursor = 0, count = 0, lastPrint = -duration;
  function update(dt, wheels, slip, yaw, grounded = true, soil = .5, floor = surfaceAt) {
    clock.value += dt;
    const skid = THREE.MathUtils.clamp((slip - 1.2) / 5, 0, 1);
    const start = cursor;
    const half = .252 + skid * .043;
    for (let i = 0; i < wheels.length; i++) {
      const p = wheels[i];
      // Both sets cross the same prints at cruise. On a slide, the front
      // axle breaks away into its own arc. Never join airborne/warped points.
      const tail = i >= wheels.length - 2;
      if (!grounded || (!tail && (i >= 2 || skid < .24)) || p.y - RIDE > floor(p.x,p.z)+.13) {
        last[i] = null;
        continue;
      }
      const a = last[i];
      const dist = a ? Math.hypot(p.x - a.x, p.z - a.z) : 0;
      if (a && dist < .18) continue;
      const nx = Math.cos(yaw) * half, nz = -Math.sin(yaw) * half;
      const b = {
        x:p.x, z:p.z, nx, nz, d:0,
        left:floor(p.x-nx, p.z-nz)+.016, right:floor(p.x+nx, p.z+nz)+.016,
      };
      last[i] = b;
      if (!a || dist > 2.5 || Math.abs(a.left-b.left) > .68 || Math.abs(a.right-b.right) > .68) continue;
      const base = cursor * 4;
      b.d = a.d + dist / PITCH;
      for (let j = 0; j < 4; ++j) {
        const s = j < 2 ? a : b, side = j % 2 ? 1 : -1;
        pos.setXYZ(base+j, s.x+s.nx*side, side < 0 ? s.left : s.right, s.z+s.nz*side);
        track.setXYZW(base+j, side, s.d, tail ? skid : skid*.65, soil);
        time.setX(base+j, clock.value);
      }
      b.d %= 256;
      lastPrint = clock.value;
      cursor = (cursor + 1) % CAPACITY;
      count = Math.min(count + 1, CAPACITY);
    }
    if (cursor !== start) {
      for (const attr of [pos, track, time]) {
        const stride = 4 * attr.itemSize;
        const stop = cursor < start ? CAPACITY : cursor;
        attr.addUpdateRange(start * stride, (stop - start) * stride);
        if (cursor && cursor < start) attr.addUpdateRange(0, cursor * stride);
        attr.needsUpdate = true;
      }
      geo.setDrawRange(0, count * 6);
    }
    mesh.visible = clock.value - lastPrint < duration;
  }
  return { update,reset(){last.fill(null);} };
}
