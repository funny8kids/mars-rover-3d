import * as THREE from 'three';
import { noMerge } from './merge.js';

// The glTF loader represents empty Blender pivots as Object3D. Expose a
// real Group to the flight director and preserve the authored rest frame.
export function prepareRing(booster) {
  const node = booster.getObjectByName('hot_ring');
  if (!node) throw new Error('Missing hot_ring in starship_stack.glb');
  const ring = noMerge(new THREE.Group());
  ring.name = node.name;
  ring.position.copy(node.position);
  ring.quaternion.copy(node.quaternion);
  ring.scale.copy(node.scale);
  for (const child of [...node.children]) ring.add(child);
  node.removeFromParent();
  booster.add(ring);
}

// The carriage and the two arms are in tower space. At open=0 each
// contact rail is level with the underside of the matching lifting lug
// on a booster suspended six metres above its launch position.
export function bindTower(rig, tower) {
  const left = tower.getObjectByName('catch_plus');
  const right = tower.getObjectByName('catch_minus');
  const feed = tower.getObjectByName('quick_release');
  if (!left || !right || !feed) throw new Error('Rebuild sol_tower.glb with the articulated gantry');
  rig.tower = tower;
  rig.arms = [left, right];
  rig.quickRelease = feed;
  rig.ring = rig.booster.getObjectByName('hot_ring');
  rig.rest.ring = rig.ring.position.clone();
  const y = left.position.y;
  rig.poseTower = ({ release=0, open=1, settle=0 } = {}) => {
    const swing = THREE.MathUtils.clamp(open, 0, 1) * 0.61;
    left.position.y = right.position.y = y - THREE.MathUtils.clamp(settle,0,0.22);
    left.rotation.y = -swing;
    right.rotation.y = swing;
    // Withdraw the couplers before slewing the truss away from the skirt.
    feed.position.x = 2.52 - .18 * THREE.MathUtils.smoothstep(release,0,.23);
    feed.rotation.y = THREE.MathUtils.smoothstep(release,.17,1) * 1.52;
  };
  rig.poseTower();
}

// Metallic streaks and shield joints are in object space. The island's
// world-space panel shader would slide over a stage throughout flight.
const INOX = `
  float angle = atan(vShell.z, vShell.x);
  float u = angle * 4.5;
  float h = vShell.y;
  float band = floor(h/1.802);
  vec2 line = vec2(u + band*0.73, h);
  float grit = fract(sin(dot(vec2(band, 7.0), vec2(13.47, 22.17))) * 724.86);
  float dy = abs(fract(h/1.802+0.5)-0.5)*1.802;
  float aa = clamp(fwidth(h), 0.006, 0.4);
  float bead = (1.0-smoothstep(0.012,0.018+aa,dy)) * min(1.0,0.042/aa);
  float brush = sin(line.y*79.0+sin(angle*14.0)*0.76) * 0.027 * (1.0-smoothstep(.03,.115,aa));
  float wash = sin(angle*31.0+sin(h*.753)) * .018 + cos(angle*12.0+h*.067) * .032;
  float stagger = abs(fract((u + band*3.57)/14.137+.5)-.5)*14.137;
  float lap = (1.0-smoothstep(.014,.028+aa,stagger)) * min(1.0,.042/aa);
  float roll = .5+.5*sin(h*6.974+sin(angle*5.0)*.17);
  diffuseColor.rgb *= vec3(.799,.917,1.042) * (0.917 + grit*.119 - bead*.42 + brush + wash - lap*.38 + roll*.064);
`;

const TILES = `
  // Nearest of two staggered rows gives the hex centre, including
  // across tile boundaries where square-grid UVs usually crack.
  vec2 tileP = vec2(atan(vShell.z,vShell.x)*4.50,vShell.y)*3.52;
  #ifdef SOL_FLAP
    tileP = vShell.zy*3.52;
  #endif
  vec2 cell = vec2(1.0,1.7320508);
  vec2 a = mod(tileP+cell*.5,cell)-cell*.5;
  vec2 b = mod(tileP,cell)-cell*.5;
  vec2 delta = dot(a,a)<dot(b,b) ? a : b;
  vec2 centre = tileP-delta;
  vec2 q = abs(delta);
  float edge = max(q.x, dot(q,vec2(.5,.8660254)));
  float aa = max(.003,max(fwidth(tileP.x),fwidth(tileP.y)));
  float fade = 1.0-smoothstep(.20,1.12,aa);
  float border = smoothstep(.448-aa*.3,.49+aa*.3,edge);
  float tileSeed = fract(sin(dot(centre,vec2(31.317,76.74))) * 941.98);
  float ridge = smoothstep(.404-aa*.3,.464+aa*.3,edge);
  diffuseColor.rgb *= mix(1.0, .826+tileSeed*.348-border*.613+ridge*.15, fade);
`;

function surface(material) {
  const tag = material.name;
  const tile = tag === 'sol_ablator' || tag === 'sol_wing_carbon';
  const metal = ['sol_inox','sol_aft_steel','sol_cryo'].includes(tag);
  if (metal) {
    material.roughness = tag === 'sol_cryo' ? .53 : tag === 'sol_aft_steel' ? .39 : .325;
    material.envMapIntensity = 1.11;
  }
  material.customProgramCacheKey = () => 'sol-stack-' + (tile || tag === 'sol_cryo' ? tag : metal ? 'metal' : 'plain');
  material.onBeforeCompile = shader => {
    if (!tile && !metal) return;
    const vary = 'varying vec3 vShell; varying vec3 vShellAxis;\n';
    shader.vertexShader = vary + shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\n vShell = position; vShellAxis = normalize(normalMatrix*vec3(0.,1.,0.));');
    // Fine irregularities in the rolled steel break up reflected bands.
    // Suppress them below a pixel to avoid a crawling edge at long range.
    if (metal && tag !== 'sol_cryo') {
      shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_maps>', `
        #include <normal_fragment_maps>
        {
          float h = vShell.y;
          float phi = atan(vShell.z,vShell.x);
          float a = 1.0 - smoothstep(.045,.65,fwidth(h));
          float run = sin(h*6.974+.21*sin(phi*5.0));
          float w = abs(fract(h/1.802+.5)-.5);
          float join = (1.0-smoothstep(.004,.105,w));
          float bevel = sin(h*3.4868)*join;
          normal = normalize(normal + vShellAxis*((.013*run-.18*bevel)*a));
        }
      `);
    }
    const define = tag === 'sol_wing_carbon' ? '#define SOL_FLAP\n' : '';
    shader.fragmentShader = define + vary + shader.fragmentShader.replace('#include <color_fragment>',
      '#include <color_fragment>\n {\n' + (tile ? TILES : INOX) + '\n}');
  };
}

// Each moving body can be heated or discoloured independently. Material
// clones are per stage, never per blade, tile or engine.
export function finishFlightMaterials(rig) {
  for (const body of [rig.booster,rig.upper,rig.ring]) {
    const copies = new Map();
    const visit = node => {
      if (node === rig.ring && node !== body) return;
      if (node.isMesh) {
        const mat = node.material;
        if (!copies.has(mat)) {
          const next = mat.clone();
          surface(next);
          copies.set(mat, next);
          if (next.name === 'sol_ship_lip') rig.upperLip = next;
        }
        node.material = copies.get(mat);
      }
      for (const child of node.children) visit(child);
    };
    visit(body);
    if (body === rig.ring) rig.ringMaterials = [...copies.values()];
  }
}
