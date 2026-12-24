import * as THREE from 'three';
import { loadModel, cloneModel, cloneMaterials, findByName } from '../world/assets.js';
import { platformAt, RIDE } from './physics.js';
import { LIVERIES } from './livery.js';

const clamp = THREE.MathUtils.clamp;
const datum = 0.12; // chassis group is placed this far above the simulated contact plane

// Keep the rolling direction of the satin finish in vehicle space. Filter
// the fine striations at a distance, and let the dust roughness bury them.
function truckFinish(materials) {
  const panel = materials.ivory;
  panel.metalness = .66;
  panel.roughness = .278;
  panel.envMapIntensity = 1.13;
  panel.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 vPanel;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n vPanel=position;');
    shader.fragmentShader = 'varying vec3 vPanel;\n' + shader.fragmentShader.replace(
      '#include <roughnessmap_fragment>', `
      #include <roughnessmap_fragment>
      float grainAxis = vPanel.y + vPanel.z * .014 + vPanel.x * .009;
      float distanceFade = 1.-smoothstep(.002,.032,fwidth(grainAxis));
      float polish = (1.-smoothstep(.34,.69,roughnessFactor)) * metalness;
      float satin = (.62*sin(grainAxis*327.) + .38*sin(grainAxis*491.)) * distanceFade;
      float roll = sin(12.*grainAxis) * .4 + sin(22.*grainAxis) * .25;
      diffuseColor.rgb *= 1. + polish * (.06*satin + .08*roll);
      roughnessFactor = clamp(roughnessFactor + polish*(.052*satin+.052*roll),.13,1.);
    `);
  };
  materials.glass.envMapIntensity = 1.66;
  materials.glass.roughness = .11;
  materials.glass.metalness = .58;
}

function tailLights(parent, truck) {
  const uniforms = {
    braking:{value:0}, boost:{value:0}, phase:{value:0},
    velocity:{value:0}, bend:{value:0},
  };
  // Paint a narrow glow around the tail lamp openings. This is additive in
  // the scene's linear pass; no extra lights, shadow maps or full-screen pass.
  // RETAINED RUNTIME PRIMITIVE — additive tail-light halo follows the authored vehicle apertures.
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 1.6), new THREE.ShaderMaterial({
    defines: truck ? { T8: 1 } : {},
    uniforms, transparent:true, blending:THREE.AdditiveBlending, depthWrite:false,
    vertexShader:`
      varying vec2 p;
      void main(){
        p = position.xy;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader:`
      varying vec2 p;
      uniform float braking, boost;
      void main(){
        #ifdef T8
          vec2 brake = vec2(max(0.,abs(p.x)-.866),p.y-.319);
          vec2 cell = vec2(max(0., abs(p.x)-.29), p.y+.339);
        #else
          vec2 brake = vec2(max(0.,abs(abs(p.x)-.59)-.06),abs(p.y-.14)-.066);
          vec2 cell = vec2(max(0., abs(p.x)-.29), p.y+.13);
        #endif
        float tail = exp(-dot(brake,brake)*109.)+.14*exp(-dot(brake,brake)*24.);
        float overdrive = exp(-dot(cell,cell)*65.) + .14*exp(-abs(cell.y)*46.-cell.x*4.);
        vec3 c = vec3(1.,.026,.004)*tail*braking*.62 + vec3(.025,.49,1.)*overdrive*boost*.67;
        gl_FragColor = vec4(c,1.);
      }`,
  }));
  if (truck) halo.position.set(0,.926-datum,-2.47);
  else halo.position.set(0,.894-datum,-1.557);
  halo.rotation.y = Math.PI;
  parent.add(halo);
  return uniforms;
}

// Nine short ribbons of ionised air, each coaxial with an aperture of the
// overdrive strip. Generate their cross sections once and advect brightness
// down the same surface whether viewed from behind, above or alongside.
function powerWake(parent, signals, truck) {
  const vertices = [], indices = [];
  const slices = 24, sides = 12;
  for (let port = -4; port <= 4; port++) {
    for (let j = 0; j <= slices; j++) {
      const base = vertices.length / 3;
      for (let k = 0; k < sides; k++) {
        vertices.push(port, j/slices, k/sides * Math.PI*2);
        if (!j) continue;
        const a = base + k, b = base + (k+1)%sides;
        indices.push(a-sides,b-sides,a,b-sides,b,a);
      }
    }
  }
  // RETAINED RUNTIME PRIMITIVE — animated overdrive wake is generated from a compact ribbon buffer.
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geo.setIndex(indices);
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0,0,-1.1),1.6);
  const mat = new THREE.ShaderMaterial({
    uniforms:signals, transparent:true, blending:THREE.AdditiveBlending,
    side:THREE.DoubleSide, depthWrite:false,
    vertexShader:`
      uniform float boost, phase, velocity, bend;
      varying vec3 vPulse;
      void main(){
        float port = position.x, s = position.y, angle = position.z;
        float wave = s * 14. - phase * 14. + port * 2.3;
        float noise = sin(wave) + .46*sin(wave*1.83+port);
        float extent = .68+velocity*.87 + .144*sin(port*1.43) + .04*noise;
        float z = s*boost*extent;
        vec2 radial = vec2(cos(angle),sin(angle));
        float radius = (.031+.09*sqrt(s)) * (1.-.29*s) * (1.+noise*.10);
        vec2 line = vec2(port*(.079+.011*z)+z*z*bend*.13, .017*z);
        line += vec2(sin(wave*.69),noise) * (.001+.026*s*s);
        vec3 p = vec3(line + radial*radius, -z);
        vec3 eye = (modelViewMatrix*vec4(p,1.)).xyz;
        vec2 view = vec2(dot(modelViewMatrix[0].xyz,eye),dot(modelViewMatrix[1].xyz,eye));
        vPulse = vec3(s, noise, dot(radial,view/max(length(view),.01)));
        gl_Position = projectionMatrix * vec4(eye,1.);
      }`,
    fragmentShader:`
      uniform float boost;
      varying vec3 vPulse;
      void main(){
        float s = vPulse.x;
        vec3 core = mix(vec3(.48,1.60,1.98),vec3(.01,.54,1.62),smoothstep(.03,.44,s));
        core = mix(core,vec3(.06,.21,1.30),smoothstep(.23,.87,s));
        float thick = abs(vPulse.z);
        float fade = (1.-s)*(1.-s)*(.68+.11*vPulse.y)*thick*thick;
        gl_FragColor = vec4(core, fade*boost*.77);
      }`,
  });
  mat.forceSinglePass = true;
  const wake = new THREE.Mesh(geo,mat);
  wake.name = parent.name + ' • overdrive';
  if (truck) wake.position.set(0,.587-datum,-2.463);
  else wake.position.set(0,.762-datum,-1.543);
  wake.visible = false;
  parent.add(wake);
  return wake;
}

// Supplement the district shadow map under the wheels in shade and on rough ground.
function contactPatch(parent, signals, truck) {
  // RETAINED RUNTIME PRIMITIVE — subdivided ground decal conforms to changing terrain height.
  const geo = new THREE.PlaneGeometry(3.9, truck ? 7.75 : 6.1, 8, truck ? 18 : 14).rotateX(-Math.PI / 2).translate(0,0,-.78);
  const mat = new THREE.ShaderMaterial({
    defines: truck ? { T8: 1 } : {},
    transparent: true, depthWrite: false, polygonOffset: true,
    polygonOffsetFactor: -2, polygonOffsetUnits: -1,
    uniforms: { opacity: { value: 1 }, ...signals },
    vertexShader: `
      varying vec2 p;
      void main(){
        p = position.xz;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader: `
      varying vec2 p;
      uniform float opacity, braking, boost;
      void main(){
        vec2 q = abs(p);
        #ifdef T8
          float belly = 1. - smoothstep(.44, 1.08, length(max(q-vec2(.19,1.24),vec2(0.)) / vec2(1.21,1.34)));
          float d = length(vec2(q.x-.97,q.y-1.49)/vec2(.42,.58));
          vec2 tail = vec2(max(0.,q.x-.65), p.y+2.31);
          vec2 jet = vec2(max(0.,q.x-.20), .56*(p.y+2.90));
        #else
          float belly = 1. - smoothstep(.38, 1.08, length(q / vec2(1.6, 2.04)));
          float d = length(vec2(q.x-1.078, min(q.y, abs(q.y-1.13))) / vec2(.42, .58));
          vec2 tail = vec2((q.x-.59)*1.37, p.y+1.56);
          vec2 jet = vec2(max(0.,q.x-.20), .56*(p.y+1.97));
        #endif
        float pad = 1. - smoothstep(.2, 1., d);
        float red = exp(-dot(tail,tail)*3.6)*braking;
        float blue = exp(-dot(jet,jet)*4.3)*boost;
        vec3 tint = vec3(.007,.009,.016) + vec3(.41,.013,.003)*red + vec3(.01,.22,.49)*blue;
        gl_FragColor = vec4(tint, opacity * min(.95,.48*belly+.54*pad+.47*(red+blue)));
      }`,
  });
  const patch = new THREE.Mesh(geo, mat);
  parent.add(patch);
  return patch;
}

export async function createRover(scene, truck = false) {
  const inner = cloneModel(await loadModel(truck ? 'sol_truck' : 'sol_rover'));
  const g = new THREE.Group();
  g.name = truck ? 'T-8' : 'RD-06';
  g.userData.rsbNoMerge = 1; // the hull's low-albedo seals need their authored graphite colour
  g.add(inner);
  // The asset registry recentres asymmetric bumpers. Restore the axle datum
  // so the suspension, lamps and cargo use the authored local coordinates.
  if (truck) {
    const offset = findByName(inner,'T8_shell').position.clone();
    for (const child of inner.children) child.position.sub(offset);
  }
  inner.position.y = -datum;
  const materials = {};
  for (const m of cloneMaterials(inner).values()) materials[m.name.replace(/^sol_/, '')] = m;
  if (truck) truckFinish(materials);
  const wheels = [];
  for (let i = 0; i < (truck ? 4 : 6); i++) {
    const pv = findByName(inner, 'wheelpivot_' + i);
    const spin = new THREE.Group();
    for (const child of [...pv.children]) spin.add(child);
    pv.add(spin);
    pv.userData = { spin, row: Math.floor(i / 2), side: i % 2 === 0 ? -1 : 1 };
    pv.rotation.order = 'YXZ';
    wheels.push(pv);
  }
  const head = findByName(inner, 'sensor_pan');
  const cargo = truck ? findByName(inner, 'field_case') : null;
  let cargoTarget = 0, cargoProgress = 0;
  if (cargo) cargo.visible = false;
  function setCargo(on) {
    cargoTarget = on ? 1 : 0;
  }
  function seatCargo(dt) {
    if (!cargo || cargoTarget === cargoProgress) return;
    const step = Math.min(Math.abs(cargoTarget-cargoProgress),dt/.35);
    cargoProgress += Math.sign(cargoTarget-cargoProgress)*step;
    if (Math.abs(cargoProgress-cargoTarget) < 1e-6) cargoProgress = cargoTarget;
    cargo.visible = cargoProgress > 0;
    // The case mesh shares the truck's origin. Reveal around its own
    // centre, lower onto the liner, then let the restraints take up slack.
    const t = cargoProgress;
    const size = THREE.MathUtils.smoothstep(t,0,.35);
    const lift = .57 * (1-THREE.MathUtils.smoothstep(t,.16,.82));
    const lock = t > .82 ? .026*Math.sin((t-.82)*Math.PI/.18) : 0;
    cargo.scale.setScalar(size);
    cargo.position.set(0, (1-size)*1.4 + lift + lock, -(1-size)*1.488);
  }
  const lampMat = materials.lamp;
  g.userData.spots = [-1, 1].map(side => {
    const lamp = new THREE.SpotLight(0xfff1da, 0, 90, .36, .62, 1.8);
    if (truck) lamp.position.set(side*.778, 1.005-datum, 2.41);
    else lamp.position.set(side * .59, 1.03 - datum, 1.53);
    lamp.target.position.set(side * 1.4, -1.85, 23);
    g.add(lamp, lamp.target);
    return lamp;
  });

  const dust = new THREE.Color(.53, .295, .158);
  const paintKeys = { ivory: 'body', orange: 'accent' };
  const layers = Object.entries({ivory: .95, orange: .82, cell: .9, alloy: .62, graphite: .35, tyre: .46,
    ...(truck ? {glass:.31,case:.52,stripe:.42} : {})})
    .map(([name, amount]) => {
      const m = materials[name];
      const original = { color: m.color.clone(), roughness: m.roughness, metalness: m.metalness };
      return { m, amount, key: paintKeys[name] || name, original, color: m.color.clone(), roughness: m.roughness };
    });
  let livery = 0;
  let film = -1;
  function setDust(value, force = false) {
    const f = clamp(value || 0, 0, 1);
    if (!force && Math.abs(film - f) < .0015) return;
    film = f;
    for (const {m, amount, color, roughness} of layers) {
      m.color.copy(color).lerp(dust, f * amount);
      m.roughness = THREE.MathUtils.lerp(roughness, .85, f * amount);
    }
  }
  function setLivery(index) {
    const id = Number.isInteger(index) && LIVERIES[index] ? index : 0;
    if (id === livery) return;
    livery = id;
    const palette = LIVERIES[id];
    // Switch clean paint first, then reapply the existing film in linear space.
    // Keep the signal lamps, tyre compound and shared GLB source untouched.
    for (const layer of layers) {
      const { key, original, m, color } = layer;
      if (id && palette[key]) color.set(palette[key]);
      else color.copy(original.color);
      const coat = key === 'body' || key === 'accent' ? palette : original;
      layer.roughness = coat.roughness ?? original.roughness;
      m.metalness = coat.metalness ?? original.metalness;
    }
    setDust(film, true);
  }

  const signals = tailLights(g, truck);
  const wake = powerWake(g,signals,truck);
  const shadow = contactPatch(g, signals,truck);
  const sample = new THREE.Vector3();
  let platforms, source, previousYaw;
  function update(dt, {brake=0, drift=0, speed=0, boost=0, time=0, colliders}) {
    seatCargo(dt);
    const k = 1 - Math.exp(-dt * 12);
    const steer = wheels[0].rotation.y;
    const survey = Math.sin(time * .84) * .27 * (1 - clamp(speed / 4, 0, 1));
    if (head) head.rotation.y += (steer * .6 + survey - head.rotation.y) * k;
    signals.braking.value = clamp(Math.max(brake, drift), 0, 1);
    const power = signals.boost;
    const target = clamp(boost,0,1) * (1-signals.braking.value);
    power.value += (target - power.value) * (1 - Math.exp(-dt*23));
    signals.phase.value = time;
    signals.velocity.value = clamp(speed/24,0,1);
    signals.bend.value += (steer - signals.bend.value) * k;
    wake.visible = power.value > .025;
    materials.brake.emissiveIntensity = .47 + signals.braking.value * 4;
    materials.boost.emissiveIntensity = .12 + signals.boost.value * 5.6;
    materials.link.emissiveIntensity = 1.5 + .2 * Math.sin(time * 2.7) + boost * .8;
    materials.nav.emissiveIntensity = .86 + .85 * Math.max(0, Math.cos(time * 3.6)) ** 8;

    // Solve each axle on the same triangles and ramps that hold up the hull.
    // The suspension has finite travel so the rollers stay attached in a jump.
    if (source !== colliders || !platforms) {
      source = colliders;
      platforms = (colliders || []).filter(c => c.floor !== undefined);
    }
    g.updateMatrix();
    const up = Math.max(.6, g.matrix.elements[5]);
    const terrain = (x, z) => platformAt(platforms, x, z);
    const dyaw = g.rotation.y - (previousYaw ?? g.rotation.y);
    previousYaw = g.rotation.y;
    for (const wheel of wheels) {
      // Add the wheel's differential travel to the shared forward spin.
      // A pivot turn makes the left and right sides roll in opposite directions.
      if (Math.abs(dyaw) < .24) wheel.userData.spin.rotation.x -= dyaw * wheel.position.x / RIDE;
      sample.set(wheel.position.x, RIDE - datum, wheel.position.z).applyMatrix4(g.matrix);
      const dy = (terrain(sample.x, sample.z) + RIDE - sample.y) / up;
      wheel.position.y = RIDE + clamp(dy, -.19, .134);
    }

    // Conform the patch to the ground instead of floating it with the shell.
    const p = shadow.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      sample.set(p.getX(i), -datum, p.getZ(i)).applyMatrix4(g.matrix);
      p.setY(i, (terrain(sample.x, sample.z) + .014 - sample.y) / up - datum);
    }
    p.needsUpdate = true;
    const air = g.position.y - terrain(g.position.x, g.position.z) - datum;
    shadow.material.uniforms.opacity.value = 1 - clamp(air * 1.75, 0, .95);
  }
  scene.add(g);
  return { group:g, wheels, lampMat, setDust, setLivery, setCargo, update };
}
