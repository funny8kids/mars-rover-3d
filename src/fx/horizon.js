import * as THREE from 'three';

const smooth = THREE.MathUtils.smoothstep;
const mix = THREE.MathUtils.lerp;
const sun = new THREE.Vector3(-.35, .065, -.934).normalize();

// The colours here and in the shaders are linear HDR. Retain the bright
// horizon and narrow sun glints through Three's roughness prefilter.
function reflectionMap(night, field) {
  const w = 512, h = w / 2;
  const texels = new Uint16Array(w * h * 4);
  const half = THREE.DataUtils.toHalfFloat;
  for (let j = 0, i = 0; j < h; ++j) {
    const phi = ((j + .5) / h - .5) * Math.PI, y = Math.sin(phi), c = Math.cos(phi);
    const rim = Math.exp(-Math.abs(y + (night ? 0 : .16)) * (night ? 5 : 22));
    const top = smooth(y, -.23, .04);
    for (let k = 0; k < w; ++k) {
      const a = ((k + .5) / w - .5) * Math.PI * 2;
      const x = Math.cos(a) * c, z = Math.sin(a) * c;
      const s = Math.max(0, x * sun.x + y * sun.y + z * sun.z);
      const glint = Math.pow(s, 68) * 3 + Math.pow(s, 1400) * 70;
      const bank = field[(j * w + k) * 4] / 255;
      const ground = (1 - top) * (.2 + smooth(bank, .27, .72) * 1.4);
      const strip = Math.pow(Math.max(0, .86*x + .4*y + .31*z), 56) * 5;
      const fill = (.027 + .19 * Math.max(0, -z)) * top + strip + .082 * bank;
      const shine = .12 + .88 * Math.pow(Math.max(0,x*.82+z*.57),5);
      texels[i++] = half(night ? .016 + rim * 1.37 * shine + glint * 1.6 + fill*.46 : ground * .37 + rim * 1.3 + glint + fill*.59);
      texels[i++] = half(night ? .03 + rim * .55 * shine + glint*.65 + fill*.68 : ground * .54 + rim * 1.95 + glint*.9 + fill*.77);
      texels[i++] = half(night ? .067 + rim * .36 * shine + glint*.19 + fill : ground * .76 + rim * 2.9 + glint*.76 + fill*1.29);
      texels[i++] = half(1);
    }
  }
  const tex = new THREE.DataTexture(texels, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.minFilter = tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

// Seamless octave stack. RG contain independent weather fields. BA carry
// short waves. Mip filtering keeps the cloud deck stable at grazing angles.
function fieldTexture() {
  const size = 512, bytes = new Uint8Array(size * size * 4);
  let seed = 13477;
  const random = () => ((seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296);
  const values = new Float32Array(size * size);
  const grid = new Float32Array(size * size);
  for (let channel = 0; channel < 4; ++channel) {
    values.fill(0);
    let scale = 1, sum = 0;
    for (let n = channel < 2 ? 8 : 128; n <= size; n *= 2) {
      for (let j = 0; j < n * n; ++j) grid[j] = random();
      const mask = n - 1;
      for (let j = 0, i = 0; j < size; ++j) {
        const v = j * n / size, y = v | 0, fy = smooth(v - y, 0, 1);
        const a = y * n, b = ((y + 1) & mask) * n;
        for (let k = 0; k < size; ++k) {
          const u = k * n / size, x = u | 0, fx = smooth(u - x, 0, 1);
          const r = (x + 1) & mask;
          values[i++] += mix(mix(grid[a+x], grid[a+r], fx), mix(grid[b+x], grid[b+r], fx), fy) * scale;
        }
      }
      sum += scale;
      scale *= .63;
    }
    for (let i = 0; i < values.length; ++i) {
      bytes[i * 4 + channel] = THREE.MathUtils.clamp(128 + (values[i] / sum - .5) * (channel < 2 ? 455 : 308), 0, 255);
    }
  }
  const tex = new THREE.DataTexture(bytes, size, size);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearMipMapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = tex.needsUpdate = true;
  return tex;
}

const common = `
uniform sampler2D field;
uniform float clock, heightKm, dusk, heat, impact;
uniform vec3 sunset, center, nose, belly;
uniform vec2 track, contact;
float sq(float x) { return x * x; }
vec4 noiseAt(vec2 p) { return texture2D(field,p); }
vec3 sunsetSky(vec3 d){
  float h = max(0.,d.y);
  float s = max(0.,dot(d,sunset));
  float forward = pow(s, 5.);
  vec3 gold = vec3(1.,.43,.116);
  vec3 base = mix(vec3(.52,.253,.225),vec3(.181,.16,.24),smoothstep(.01,.18,h));
  base = mix(base,vec3(.019,.054,.113),smoothstep(.12,.53,h));
  base += gold*(.34+1.28*forward)*exp(-h*11.);
  base += gold*(.3*pow(s,10.) + .72*pow(s,240.) + 1.54*pow(s,2100.));
  return base;
}`;

const skyVertex = `
varying vec3 ray;
void main(){
  ray = vec3((position.xy + projectionMatrix[2].xy) / vec2(projectionMatrix[0][0],projectionMatrix[1][1]),-1.) * mat3(viewMatrix);
  gl_Position = vec4(position.xy,1.,1.);
}`;

const skyFragment = common + `
varying vec3 ray;
float starLight(vec3 d) {
  vec2 p = vec2(atan(d.z,d.x),asin(clamp(d.y,-1.,1.))) * vec2(118.,143.);
  vec3 f = fract(floor(p).xyx*vec3(.1031,.103,.0973));
  f += dot(f,f.yzx+33.33);
  f = fract((f.xxy+f.yzz)*f.zyx);
  vec2 dp = fract(p)-.5-(f.xy-.5)*.52;
  float weight = smoothstep(.94,.999,f.z);
  return weight*(.02+.65*pow(f.x,4.))*exp(-dot(dp,dp)*94.);
}
vec3 cloudDeck(vec3 col, vec2 p, float light) {
  // Sheared cloud bands with a broken low layer and a displaced shadow.
  vec2 warp = noiseAt(p*.57).rg-.5;
  vec2 q = p + warp*.039;
  vec2 wind = vec2(.0013,.0027);
  vec4 wide = noiseAt(q);
  vec2 detail = noiseAt(q*4.9 + warp*.041).rg;
  vec2 fleck = noiseAt(q*17.1).gb;
  float core = wide.r*.52 + detail.r*.27 + fleck.x*.16 + noiseAt(p*48.).r*.05;
  float deck = smoothstep(.46,.65,core + (wide.b-.5)*.072);
  float shadow = noiseAt(q+wind*3.8).r*.65 + noiseAt((q+wind*3.8)*4.9).r*.35;
  float shade = clamp(.46 + (wide.r-noiseAt(q-wind).r)*4.9 + (detail.r-noiseAt(q*4.9-wind*3.).r)*1.3 + (fleck.x-.5)*.78,0.,1.);
  float veil = smoothstep(.47,.77,wide.g*.53 + detail.g*.21 + noiseAt(q*vec2(3.,19.)).g*.26);
  col *= 1.-.47*smoothstep(.43,.6,shadow);
  vec3 low = mix(vec3(.119,.232,.418),vec3(.091,.103,.193),dusk);
  vec3 high = mix(vec3(1.12,1.19,1.31),vec3(1.15,.469,.225)*(.52+.6*light),dusk);
  vec3 clouds = mix(low,high,shade*.69 + smoothstep(.41,.72,core)*.29);
  col = mix(col,clouds,deck*.94);
  return mix(col,high,.49*veil*(.55+fleck.y));
}
// Parallax between two banks of marine cumulus on the way down. The
// cloud field changes scale independently of the distant orbital layer.
vec3 weather(vec3 col,vec3 d,float h,float level,vec2 shift,float light) {
  float delta = h-level;
  vec2 ground = d.xz*delta/max(.064,-d.y);
  vec2 pos = (.5*shift+ground+track)*.03125;
  vec2 block = noiseAt(pos*.5).rg;
  vec4 p = noiseAt(pos + .055*block);
  vec2 edge = noiseAt(pos*3.8 + .081*p.rg).rg;
  vec2 tuft = noiseAt(pos*15.1+.035*edge).rg;
  float cover = p.g*.37 + block.x*.23 + edge.x*.22 + tuft.x*.12 + p.b*.06;
  float density = smoothstep(.41,.62,cover);
  vec2 sunstep = sunset.xz*.012;
  float shade = p.g-noiseAt(pos+.055*block+sunstep).g;
  shade += .48*(edge.x-noiseAt(pos*3.8+.081*p.rg+sunstep*2.).r);
  float core = clamp(.44+shade*.71+tuft.g*.31+(cover-.56)*.77,0.,1.);
  vec3 low = mix(vec3(.211,.313,.476),vec3(.074,.077,.145),dusk);
  vec3 high = mix(vec3(1.18,1.27,1.38),vec3(1.12,.535,.288)*(.68+.75*light),dusk);
  float volume = smoothstep(-.17,.98,delta)*smoothstep(.027,.23,-d.y);
  float occlusion = smoothstep(.42,.73,noiseAt(pos-sunstep*4.).g);
  col *= 1.-occlusion*.43*volume;
  return mix(col,mix(low,high,core),density*volume);
}
void main(){
  vec3 d = normalize(ray);
  float h = max(.003, heightKm);
  float r = 6371. + h;
  float limb = sqrt(h*(12742.+h)) / r;
  float y = d.y + limb;
  float orbit = smoothstep(8.,68.,h);
  float s = max(0.,dot(d,sunset));
  float light = pow(s,4.);
  vec3 voidCol = vec3(.0006,.0015,.0042);
  if(y>0. && orbit>.05) voidCol += vec3(.8,.9,1.)*starLight(d);
  vec3 horizon = mix(vec3(.68,.917,1.18),vec3(.48,.985,1.65),orbit);
  vec3 upper = mix(vec3(.036,.171,.44),vec3(.002,.02,.069),smoothstep(0.,28.,h));
  float rim = exp(-max(0.,y)*mix(8.,74.,orbit));
  vec3 air = mix(upper,horizon,rim);
  vec3 limbCol = vec3(.013,.229,1.07)*exp(-max(0.,y)*31.) + horizon*rim;
  vec3 sky = mix(air,voidCol+limbCol,orbit);
  vec3 evening = sunsetSky(d);
  vec3 haze = mix(horizon,evening,dusk);
  sky = mix(sky,evening,dusk*dusk);

  if (y < .002) {
    // True ray/sphere intersection in km, written to avoid cancellation near sea level.
    float v = max(-d.y,limb);
    float t = h*(12742.+h)/(r*(v+sqrt(max(0.,v*v-limb*limb))));
    vec2 surface = d.xz*t;
    vec2 p = surface + track;
    vec2 terrain = noiseAt(p*.00071).rg;
    vec2 coast = noiseAt(p*.0031+.1*terrain).rg;
    float land = smoothstep(.63,.68,terrain.g*.73+coast.x*.27) * (1.-dusk);
    vec3 sea = mix(vec3(.0055,.029,.091),vec3(.019,.112,.182),coast.g);
    sea += vec3(.007,.088,.096)*exp(-28.*abs(.62-terrain.g*.73-coast.x*.27));
    vec3 ground = mix(sea,mix(vec3(.043,.08,.084),vec3(.232,.169,.116),coast.y),land);
    ground = mix(ground,vec3(.015,.035,.056)+light*vec3(.43,.192,.095),dusk);
    float facing = sqrt(max(0.,v*v-limb*limb));
    if(h > 8.){
      vec2 location = (p - d.xz*min(t,3.3/max(.03,v)))*.0014;
      vec3 cloudy = cloudDeck(ground,location,light);
      ground = mix(ground,cloudy,smoothstep(8.,35.,h));
    }
    if(h<35.){
      vec2 water = surface + vec2(clock*.019,0.);
      vec4 swell = noiseAt(water*.072);
      vec4 chop = noiseAt(water*1.9);
      vec4 chop2 = noiseAt(water*.55 + swell.rg*.014);
      float ruffle = swell.g*.5 + chop.r*.26 + chop2.b*.24;
      float reflection = pow(s,4.)*(.18+.41*ruffle)+pow(s,19.)*(.43+chop.g);
      vec3 deep = mix(vec3(.004,.014,.046),vec3(.019,.045,.073),ruffle);
      vec3 sea = deep+vec3(1.,.438,.159)*reflection;
      sea += vec3(.053,.026,.016)*ruffle;
      ground = mix(ground,sea,(1.-smoothstep(6.,22.,h))*dusk);
      ground += vec3(.032,.121,.132)*(1.-dusk)*smoothstep(.52,.84,ruffle);
      if(h>1.25){
        float marine = 1.-smoothstep(12.,35.,h);
        vec3 cumulus = weather(ground,d,h,1.51,vec2(5.3,3.89),light);
        if(h>3.) cumulus = weather(cumulus,d,h,3.35,vec2(1.,61.3),light);
        ground = mix(ground,cumulus,marine);
      }
    }
    ground += vec3(.012,.084,.224)*exp(-facing*4.)*(1.-dusk);
    ground = mix(ground,haze,exp(-facing*mix(12.,8.7,orbit))*.93);
    sky = mix(ground,sky,smoothstep(-.0016,.0016,y));
  }
  if(h < 14. && d.y>0.) {
    vec2 cp = d.xz/max(.013,d.y);
    vec2 uv = cp*vec2(.048,.114) + track*.001;
    vec2 a = noiseAt(uv*.33).rg;
    vec4 b = noiseAt(uv+a*.06);
    float cloud = a.x*.47 + b.r*.28 + noiseAt(uv*3.1).g*.16 + noiseAt(uv*12.).r*.09;
    float mask = smoothstep(.42,.58,cloud);
    vec3 under = mix(vec3(.31,.43,.61),vec3(.12,.08,.117),dusk);
    vec3 edge = mix(vec3(1.41),vec3(1.14,.325,.086)*(.74+.67*light),dusk);
    vec3 lit = mix(under,edge,clamp((.63-cloud)*3.+(a.y-.5)*.8,0.,1.));
    float strength = (1.-smoothstep(4.,14.,h))*smoothstep(.009,.073,d.y);
    sky = mix(sky,lit,mask*strength*.86);
    sky += vec3(7.,4.5,1.86)*smoothstep(.999884,.99993,s)*smoothstep(.41,.98,dusk)*(1.-mask*strength*.74);
  }
  if(h<5.){
    float mist = exp(-sq((h-3.36)/.54))*.68 + exp(-sq((h-1.51)/.33))*.31;
    vec2 coord = ray.xy*.12+ray.zy*.06+vec2(.03,.14)*h;
    vec2 local = noiseAt(coord+clock*.008).rg;
    vec2 tuft = noiseAt(coord*5.+.09*local).gb;
    vec3 tint = mix(vec3(.73,.838,1.01),vec3(.84,.484,.341),dusk);
    sky = mix(sky,tint,mist*clamp(.58+.7*(local.r-.5)+.61*tuft.x,0.,1.));
  }
  gl_FragColor = vec4(sky,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export function createHorizon(scene, ship) {
  const field = fieldTexture();
  const dayMap = reflectionMap(false, field.image.data);
  const nightMap = reflectionMap(true, field.image.data);
  const previous = { environment: scene.environment, fog: scene.fog };
  const fog = new THREE.FogExp2(0xa8c9e4, .0001);
  const group = new THREE.Group();
  group.name = 'Earth • orbital coast to Indian Ocean';
  group.visible = false;
  scene.add(group);
  const u = {
    field: { value: field }, clock: { value: 0 }, heightKm: { value: 0 },
    dusk: { value: 0 }, heat: { value: 0 }, impact: { value: -1 }, sunset: { value: sun },
    center: { value: new THREE.Vector3() }, nose: { value: new THREE.Vector3() },
    belly: { value: new THREE.Vector3() },
    track: { value: new THREE.Vector2() }, contact: { value: new THREE.Vector2() }
  };
  function layer(name, geometry, vertexShader, fragmentShader, options = {}, order = 0) {
    const material = new THREE.ShaderMaterial({ uniforms: u, vertexShader, fragmentShader, ...options });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.name = name;
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    group.add(mesh);
    return mesh;
  }
  // RETAINED RUNTIME PRIMITIVE — full-screen atmospheric shader surface.
  layer('Atmospheric limb',new THREE.PlaneGeometry(2,2),skyVertex,skyFragment,{depthWrite:false},990);
  const position = new THREE.Vector3();
  const orientation = new THREE.Quaternion();
  const updateEffects = makeEffects(layer, u, group);
  let lastMet = NaN, normalSpeed = false;
  function restore() {
    group.visible = false;
    lastMet = NaN;
    normalSpeed = false;
    if (scene.fog === fog) scene.fog = previous.fog;
    if (scene.environment === dayMap || scene.environment === nightMap) scene.environment = previous.environment;
  }
  function update({mode, met = 0, alt, origin, axis, camera, heat = 0, splash = -1, dt = 0, down, realtime}) {
    if (mode === 'pad') return restore();
    group.visible = true;
    const dusk = (mode === 'entry' || mode === 'ocean' || met > 1600) ? 1-smooth(alt,14000,77000) : 0;
    scene.fog = fog;
    // Change reflection probe at the transonic camera cut, never mid-shot.
    scene.environment = mode === 'ocean' ? nightMap : dayMap;
    fog.color.setHex(dusk > .5 ? 0xe4a48e : 0x96c6e6);
    camera.getWorldPosition(position);
    u.heightKm.value = Math.max(0, position.y) * .001;
    const veil = Math.exp(-(((u.heightKm.value-3.36)/.55)**2));
    const low = Math.exp(-(((u.heightKm.value-1.51)/.33)**2));
    fog.density = .00012 + .0063*veil + .0037*low;
    u.dusk.value = dusk;
    u.heat.value = heat;
    u.impact.value = splash;
    u.center.value.copy(origin);
    u.nose.value.copy(axis);
    if (heat > .002) {
      const shield = u.belly.value;
      if (ship) shield.set(1,0,0).applyQuaternion(ship.getWorldQuaternion(orientation));
      if (!ship || Math.abs(shield.dot(axis)) > .02) {
        shield.set(0,-1,0).addScaledVector(axis,axis.y).normalize();
      }
    }
    if (splash >= 0) u.contact.value.set(0,0);
    else u.contact.value.set(origin.x-25*axis.x, origin.z-25*axis.z);
    u.clock.value += dt;
    const downrange = Number.isFinite(down) ? down*.001 : Math.max(0, met-80)*1.48;
    if (dt > 0 && met > lastMet) normalSpeed = met - lastMet < 1.2 * dt;
    lastMet = met;
    let distance = downrange;
    if (met >= 422 && !(realtime ?? normalSpeed)) {
      // The accelerated coast covers 2005 flight seconds in six screen
      // seconds. Compress only the background's travel to avoid strobing.
      // Anchor it at the landing point so a chapter seek lands on the same
      // cloud bank. Altitude, horizon curvature and telemetry stay physical.
      const remainingKm = Math.max(0,22398 - downrange);
      distance = 22398 - .106*Math.min(3548,remainingKm) - .014*Math.max(0,remainingKm-3548);
    }
    u.track.value.set(distance + position.x*.001, .284*distance + position.z*.001);
    updateEffects(mode, alt);
  }
  function dispose() {
    restore();
    scene.remove(group);
    group.traverse(obj => { obj.geometry?.dispose(); obj.material?.dispose(); });
    field.dispose();
    dayMap.dispose();
    nightMap.dispose();
  }
  return { update, dispose };
}

// Wavelengths here are in metres. Steepen the windward face of each swell
// and carry its analytic slope to the fragment stage for the moving glints.
const seaVertex = common + `
varying vec3 point;
varying vec2 slope;
varying float crest;
void swell(vec2 origin, vec2 dir, float k, float amp, float rate) {
  float t = dot(origin,dir)*k - clock*rate;
  float sn = sin(t);
  float cs = cos(t);
  point.y += amp*(sn + .115*sin(2.*t));
  point.xz -= dir * (amp*.56*cs);
  slope += dir * amp*k*(cs+.23*cos(2.*t));
}
void main(){
  vec2 c = position.xy*2.;
  vec2 g = c*(108.+130.*pow(abs(c),vec2(4.))+65000.*pow(abs(c),vec2(22.)));
  point = vec3(g.x+contact.x,0.,g.y+contact.y);
  slope = vec2(0.);
  swell(g,vec2(.36,.933),.246,.47,1.55);
  swell(g,vec2(-.41,.912),.37,.225,1.93);
  swell(g,vec2(.86,.51),.66,.124,2.54);
  swell(g,vec2(.78,-.626),1.08,.044,3.26);
  crest = point.y;
  float radial = length(g);
  if(impact>0.){
    float t = radial - 4. - 10.*impact;
    float wave = 1.56*exp(-.24*impact)*smoothstep(0.,.36,impact);
    point.y += wave*(exp(-.071*t*t) - .47*exp(-.12*sq(t+5.)));
    slope -= g/max(radial,.01)*.142*t*wave*exp(-.071*t*t);
  }
  gl_Position = projectionMatrix * viewMatrix * vec4(point,1.);
}`;

const seaFragment = common + `
varying vec3 point;
varying vec2 slope;
varying float crest;
void main(){
  vec2 p = point.xz;
  vec3 dir = normalize(cameraPosition-point);
  float dist = length(cameraPosition-point);
  float radius = length(p-contact);
  vec2 wind = vec2(.0033,.0091)*clock;
  vec2 local = p*vec2(.00176,.0048);
  vec4 rollers = noiseAt(local-wind);
  vec4 ripples = noiseAt(vec2(.84*p.x+.54*p.y,.54*p.x-.84*p.y)*vec2(.007,.016)-wind*1.5);
  vec4 rip = noiseAt(local*9.4-wind*2.7);
  vec4 chop = noiseAt((p+rollers.rg*.65)*.00236+wind*.19);
  vec2 detail = .18*(ripples.ba-.5) + .18*(rollers.ba-.5) + .17*(rip.rg-.5) + .09*(rip.ba-.5);
  vec2 wave = slope*(1.-smoothstep(125.,630.,dist));
  wave += (chop.rg-.5)*.34 + detail;
  wave += (noiseAt(p*.00019).rg-.5)*.22*smoothstep(210.,1270.,dist);
  float wash = (1.-smoothstep(0.,115.,center.y-25.))*(1.-smoothstep(0.,1.5,impact));
  float plume = wash * exp(-sq(radius/17.));
  wave += plume*(rollers.rb-.5)*.63;
  vec3 n = normalize(vec3(-wave.x,1.,-wave.y));
  float facing = max(0.,dot(n,dir));
  vec3 r = reflect(-dir,n);
  float fresnel = .038 + .76*pow(1.-facing,4.);
  vec3 reflected = sunsetSky(vec3(r.x,abs(r.y),r.z));
  float localWaves = 1.-smoothstep(112.,278.,dist);
  float height = smoothstep(-.82,.82,crest*localWaves + (rollers.g-.5)*.33);
  vec3 deep = mix(vec3(.004,.013,.031),vec3(.012,.066,.084),height);
  vec3 sea = mix(deep,reflected,fresnel*.48);
  float sunward = max(0.,dot(r,sunset));
  float mirror = .26*pow(sunward,30.) + .41*pow(sunward,240.) + 8.1*pow(sunward,2800.);
  sea += vec3(1.57,.63,.13)*mirror;

  // Reflection and shadow of the descending vehicle, broken up by chop.
  vec3 ship = center - point;
  float above = max(0.,r.y);
  vec2 aim = ship.xz-r.xz*max(0.,dot(ship.xz,r.xz))/max(.01,dot(r.xz,r.xz));
  float delta = abs(length(ship.xz)*above/max(.06,length(r.xz))-ship.y);
  float silhouette = exp(-.033*dot(aim,aim))*(1.-smoothstep(21.,31.,delta))*smoothstep(.0,.1,r.y);
  sea *= 1.-silhouette*.77;
  sea += vec3(1.29,.186,.029) * exp(-.5*sq(length(aim)/7.)) * exp(-.006*sq(delta-24.))*wash*(1.-smoothstep(.0,.24,impact));
  float froth = ripples.b*.25 + rip.g*.31 + chop.b*.29 + rollers.r*.15;
  float foam = smoothstep(.73,.9,crest*localWaves + (froth-.5)*.85)*smoothstep(.43,.65,froth);
  foam += plume*.58*smoothstep(.27,.66,froth);
  if(impact>0.){
    float waterline = 4.+10.*impact;
    float offset = radius - waterline + 2.5*(chop.g-.5) + 2.*(rollers.g-.5);
    float ring = exp(-sq(offset/3.6));
    float disturbance = (1.-smoothstep(-7.,0.,offset)) * (.96-.68*smoothstep(1.,8.,impact));
    foam += (.93*ring+disturbance)*smoothstep(.22,.64,froth);
  }
  sea = mix(sea,mix(vec3(.22,.334,.42),vec3(1.,.84,.661),froth),clamp(foam,0.,1.));
  float distanceFog = 1.-exp(-dist*.00041);
  vec3 mist = mix(vec3(.205,.117,.118),vec3(.837,.375,.136),pow(max(dot(-dir,sunset),0.),8.));
  sea = mix(sea,mist,distanceFog*.73);
  gl_FragColor = vec4(sea,1.-smoothstep(1.2,3.75,heightKm));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// A distorted, open shock envelope follows the vehicle, from the nose around
// the windward side to two shear layers peeling off behind the aft flaps.
const plasmaVertex = common + `
varying vec4 flow;
varying vec3 outward;
varying vec3 eye;
void main(){
  vec3 wing = normalize(cross(nose,belly));
  float x = uv.x*113.;
  float theta = (uv.y-.5)*4.48;
  float front = cos(theta);
  float side = sin(theta);
  float tail = max(0.,x-34.)*smoothstep(34.,73.,x);
  float shear = smoothstep(14.,89.,x);
  float spread = smoothstep(0.,12.,x);
  float fin = exp(-.053*sq(x-18.))*1.65 + exp(-.031*sq(x-46.))*2.73;
  vec2 q = vec2(x*.009-clock*.36, theta*.42);
  vec2 turbulence = noiseAt(q).rg-.5;
  vec2 finer = noiseAt(q*vec2(.67,4.4)+vec2(0.,turbulence.r*.12)).gb-.5;
  float jitter = (turbulence.x+.27*finer.x)*(.43+shear*3.4);
  float bow = sqrt(max(.0,1.-sq(1.-min(1.,x/17.))));
  float radius = bow*(5.54 + x*.041 + tail*.16 + jitter);
  radius += fin*pow(abs(side),5.);
  float start = 26.4;
  #ifdef OUTER
    radius += bow*(.77+2.*shear+(.29+3.*shear)*finer.r);
    start += .73;
  #endif
  float drift = x*.032 + tail*.45;
  float curl = turbulence.g*shear*3.4;
  vec3 positionW = center + nose*(start-x) + belly*(front*radius-drift+curl)
      + wing*(side*radius+shear*turbulence.x*5.);
  outward = belly*front + wing*side + nose*pow(1.-spread,2.);
  eye = cameraPosition-positionW;
  flow = vec4(x,theta,front,fin);
  gl_Position = projectionMatrix*viewMatrix*vec4(positionW,1.);
}`;
const plasmaFragment = common + `
varying vec4 flow;
varying vec3 outward;
varying vec3 eye;
void main(){
  float x = flow.x;
  float theta = flow.y;
  float front = flow.z;
  float aft = smoothstep(28.,105.,x);
  float facing = abs(dot(normalize(outward),normalize(eye)));
  float rim = pow(1.-min(1.,facing),3.);
  float side = abs(theta);
  float s = x*.005-clock*.21;
  vec2 q = vec2(s,theta*.23);
  vec2 wave = noiseAt(q).rg-.5;
  float shear = .54*smoothstep(0.,46.,x) + aft;
  q.y += (wave.x*shear*.072 + wave.y*.027);
  vec4 flowA = noiseAt(q*vec2(.94,2.5)+vec2(clock*.036,0.));
  vec4 flowB = noiseAt(q*vec2(2.7,8.2)+vec2(.24,0.));
  float braid = smoothstep(.48,.78,flowA.r*.5 + flowB.g*.35 + flowA.b*.15);
  float threads = smoothstep(.58,.78,flowA.g*.47 + flowB.r*.45 + flowB.b*.08);
  float edge = pow(max(0.,front),1.46);
  float fins = flow.w*.35*smoothstep(.64,1.37,side);
  float noseHeat = exp(-.13*x);
  float core = .43*edge + .54*noseHeat + .33*fins + .97*rim;
  float hot = core + (.36*threads+.53*braid)*(.46+edge+fins+aft*.56);
  hot *= 1.-smoothstep(35.,101.,x);
  float intensity = smoothstep(.02,.9,heat);
  float cut = smoothstep(0.,.8,x+.26)*(1.-smoothstep(1.29,2.24,side));
  cut *= 1.-smoothstep(.43,1.,x/113.+.11*wave.y);
  float alpha = clamp(.21+hot*.76+.13*wave.x,0.,1.);
  vec3 glow = mix(vec3(.67,.016,.014),vec3(2.35,.204,.017),smoothstep(.06,.83,hot));
  glow = mix(glow,vec3(5.7,1.85,.32),smoothstep(.72,1.56,hot)*intensity);
  glow += vec3(.63,.023,.1)*threads;
  #ifdef OUTER
    alpha = (.093+.27*threads+.32*braid+.097*rim)*(.56+.82*edge);
    glow = vec3(1.23,.041,.017)+vec3(1.43,.293,.05)*braid;
  #endif
  alpha *= heat * cut * (.48+.52*intensity);
  gl_FragColor = vec4(glow,clamp(alpha,0.,1.));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// Stretched trails advect down the shear layer. Spawn along the windward
// flank and both pairs of flap tips, so a roll changes their projected arcs.
const threadVertex = common + `
attribute vec4 seeds;
varying vec2 coords;
varying float gain;
void main(){
  vec3 wing = normalize(cross(nose,belly));
  float age = fract(seeds.x + clock*(.79+.57*seeds.w));
  float side = seeds.y>.5 ? 1. : -1.;
  bool fin = seeds.z>.53;
  float source = fin ? (seeds.w>.43 ? 47. : 19.) : 1.+seeds.z*58.;
  float span = mix(2.51,13.6,seeds.w);
  float along = age*(49.+36.*seeds.z) + uv.x*span;
  float x = source+along;
  float tail = max(0.,x-34.)*smoothstep(34.,73.,x);
  float theta = fin ? side*1.32 : (seeds.y-.5)*2.;
  float radius = (fin ? (source>40. ? 8.75 : 7.26) : 5.64) + along*(.017+.15*seeds.z);
  float twist = sin(x*.27+seeds.w*32.+clock*4.)*age*.29;
  float drift = x*.032 + tail*.45;
  float bend = sin(theta)*radius+twist*.61 + side*age*age*4.;
  float height = cos(theta)*radius-drift+twist;
  vec3 p = center + nose*(26.-x) + wing*bend + belly*height;
  vec3 dir = normalize(cross(nose+belly*(tail>0.?.45:0.),cameraPosition-p));
  p += dir*position.y*(.183+.24*seeds.x);
  gain = smoothstep(.0,.11,age)*(1.-smoothstep(.21,1.,age))*heat*heat;
  coords = uv;
  gl_Position = projectionMatrix*viewMatrix*vec4(p,1.);
}`;
const threadFragment = `
varying vec2 coords;
varying float gain;
void main(){
  float level = sin(coords.x*3.14159);
  float hair = 1.-smoothstep(.02,.48,abs(coords.y-.5));
  vec3 col = mix(vec3(.97,.034,.012),vec3(3.7,1.08,.17),hair*level);
  gl_FragColor = vec4(col,.58*level*hair*gain);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// Sheet, entrained air, ballistic drops, then a drifting cloud of steam.
// Each component evolves analytically from contact, including after a seek.
const splashCommon = common + `
float jet(float a){
  return .55 + .21*sin(5.*a+.9) + .15*sin(13.*a+1.9)+.09*cos(23.*a);
}
vec3 litSpray(float facing,float v) {
  vec3 low = vec3(.046,.083,.139);
  vec3 high = mix(vec3(.964,1.15,1.41),vec3(1.56,.984,.638),.46+.51*facing);
  return mix(low,high,v);
}
`;

const crownVertex = splashCommon + `
varying vec3 world;
varying vec2 coords;
varying float age;
void main(){
  float a = uv.x*6.2831853;
  vec2 dir = vec2(cos(a),sin(a));
  float v = uv.y;
  float t = max(0.,impact);
  float lobes = jet(a);
  vec2 churn = noiseAt(vec2(uv.x*3.,v*.31-t*.35)).rg-.5;
  float speed = 11.1 + lobes*13.3 + churn.x*3.2;
  float bottom = (1.7 + lobes*3.)*t;
  float spray = (7.5+lobes*11.)*t/(1.+.31*t);
  float radius = 4. + mix(bottom,spray,pow(v,1.47)) + churn.y*(1.3+t)*v;
  float top = max(0., t*(speed*.99-5.36*t));
  float y = v*top + (churn.y*.91+churn.x*.78)*v - .8*(1.-v);
  world = vec3(contact.x + dir.x*radius,y,contact.y+dir.y*radius);
  coords = vec2(uv.x,v);
  age = t;
  gl_Position = projectionMatrix*viewMatrix*vec4(world,1.);
}`;

const crownFragment = splashCommon + `
varying vec3 world;
varying vec2 coords;
varying float age;
void main(){
  float v = coords.y;
  vec2 p = vec2(coords.x*6.,v*.24-age*.39);
  vec2 a = noiseAt(p).rg;
  vec4 b = noiseAt(p*vec2(3.,2.)+a*.062);
  vec4 c = noiseAt(p*vec2(.77,1.54));
  float foam = .37*a.x + .27*b.g + .16*b.b + .2*c.b;
  float mist = smoothstep(.07,.42,foam-v*v*.37);
  vec3 dir = normalize(world-cameraPosition);
  float glow = max(0.,dot(dir,sunset));
  float face = dot(normalize(vec3(world.x,1.,world.z)),sunset);
  vec3 col = litSpray(glow*.56+face*.44,clamp(.19+.68*foam+.17*v+.21*face,0.,1.));
  col += vec3(.78,.61,.35)*smoothstep(.54,.91,foam)*glow;
  float alpha = mist*(1.-smoothstep(.69,1.,v))*(1.-smoothstep(1.42,3.51,age));
  alpha *= smoothstep(-.02,.15,age)*smoothstep(-.3,.66,world.y);
  gl_FragColor = vec4(col,alpha*.92);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function sprayGeometry(count, segments = 1) {
  // RETAINED RUNTIME PRIMITIVE — instanced particle quad source, driven by the splash shader.
  const base = new THREE.PlaneGeometry(1,1,segments,1);
  // RETAINED RUNTIME PRIMITIVE — custom instancing is required for thousands of splash particles.
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.index = base.index;
  geometry.setAttribute('position',base.attributes.position);
  geometry.setAttribute('uv',base.attributes.uv);
  let seed = 57451;
  const seeds = new Float32Array(count*4);
  for(let i=0;i<seeds.length;i++) seeds[i] = (seed=Math.imul(seed,16807)>>>0)/4294967296;
  geometry.setAttribute('seeds',new THREE.InstancedBufferAttribute(seeds,4));
  geometry.instanceCount = count;
  return geometry;
}

const sprayVertex = splashCommon + `
attribute vec4 seeds;
varying vec2 coords;
varying vec4 tint;
void main(){
  float t = max(0.,impact-.37*seeds.w*seeds.w);
  float a = seeds.x*6.2831853;
  vec2 dir = vec2(cos(a),sin(a));
  float power = jet(a);
  float vr = 5.+seeds.y*(11.+15.*power);
  float vy = (5.+16.*seeds.z)*(1.+.46*power);
  float r = 4.52+vr*t/(1.+.27*t);
  float y = t*(vy-4.91*t);
  vec3 p = vec3(contact.x+dir.x*r,y,contact.y+dir.y*r);
  vec4 view = viewMatrix*vec4(p,1.);
  float speed = vr/sq(1.+.27*t);
  vec3 velocity = mat3(viewMatrix)*vec3(dir.x*speed,vy-9.82*t,dir.y*speed);
  vec2 tangent = normalize(velocity.xy+.0001);
  float scale = mix(.039,.183,seeds.w*seeds.w);
  view.xy += tangent*position.y*(scale+length(velocity.xy)*.026) + vec2(-tangent.y,tangent.x)*position.x*scale;
  gl_Position = projectionMatrix*view;
  float facing = max(0.,dot(normalize(p-cameraPosition),sunset));
  float light = .47+.48*seeds.z;
  vec3 col = litSpray(facing,light);
  col += vec3(1.54,.86,.39)*pow(facing,6.)*seeds.y;
  tint = vec4(col,smoothstep(.07,.61,y)*(.43+.53*seeds.w));
  coords = uv;
}`;
const sprayFragment = `
varying vec2 coords;
varying vec4 tint;
void main(){
  vec2 c = coords*2.-1.;
  float smoothEdge = 1.-smoothstep(.06,1.,dot(c,c));
  gl_FragColor = vec4(tint.rgb,tint.a*smoothEdge);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const steamVertex = splashCommon + `
attribute vec4 seeds;
varying vec2 coords;
varying vec3 data;
varying vec3 world;
varying float opacity;
void main(){
  float a = seeds.x*6.2831853;
  vec2 dir = vec2(cos(a),sin(a));
  float power = jet(a);
  float time = max(0.,impact-seeds.w*.95);
  float t = time/(1.+.26*time);
  float radius = 5.+(3.+12.3*seeds.y)*t;
  float diameter = (3.1+10.*seeds.z)*(1.+.52*t);
  float rise = (2.+power*8.)*t*(.25+.75*seeds.w);
  float fade = smoothstep(0.,.7,time)*(1.-smoothstep(2.9,9.5,time));
  float aspect = .78;
  if(seeds.y < .29){
    float q = fract(clock*.7+seeds.w);
    radius = 5.3+q*(13.+12.*seeds.z);
    diameter = (5.+8.*seeds.z)*(1.+q);
    rise = q*(2.+6.*power);
    fade = smoothstep(.04,.31,q)*(1.-smoothstep(.45,1.,q));
    fade *= (1.-smoothstep(.12,1.66,impact))*(1.-smoothstep(0.,91.,center.y-25.));
    time = q;
    aspect = .57;
  }
  vec3 p = vec3(contact.x+dir.x*radius+.84*time,rise,contact.y+dir.y*radius+.54*time);
  vec3 offset = vec3(position.x*diameter,position.y*diameter*aspect,0.)*mat3(viewMatrix);
  world = p+offset;
  gl_Position = projectionMatrix*viewMatrix*vec4(world,1.);
  coords = uv*2.-1.;
  data = vec3(seeds.z+seeds.x,seeds.w,time);
  opacity = fade*(.26+.48*seeds.z);
}`;
const steamFragment = splashCommon + `
varying vec2 coords;
varying vec3 data;
varying vec3 world;
varying float opacity;
void main(){
  vec2 p = coords*.121 + data.xy - vec2(.008,.023)*data.z;
  vec4 a = noiseAt(p);
  vec4 b = noiseAt(p*2.9 + a.rg*.05);
  float m = a.r*.41 + b.g*.27 + a.b*.19 + b.a*.13;
  float radial = dot(coords,coords);
  float extinction = smoothstep(.23,.71,1.-radial+1.61*(m-.5));
  float alpha = opacity*extinction*(1.-smoothstep(.39,1.,radial));
  alpha *= smoothstep(-.39,1.1,world.y);
  float facing = max(0.,dot(normalize(world-cameraPosition),sunset));
  float edge = (m-noiseAt(p+vec2(-.013,.016)).r)*.91;
  float low = smoothstep(0.,17.,world.y);
  float back = dot(normalize(vec3(world.x,1.,world.z)),sunset);
  float tone = clamp(.09+.37*coords.y+edge+.19*m+.35*radial+.26*low+.17*back,0.,1.);
  vec3 col = litSpray(facing,tone*tone+.076);
  float burn = (1.-smoothstep(.12,1.82,impact))*(1.-smoothstep(0.,77.,center.y-25.));
  col += vec3(1.17,.284,.04)*burn*exp(-length(world.xz-contact)*.093);
  gl_FragColor = vec4(col,alpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function makeEffects(layer,u,group) {
  // RETAINED RUNTIME PRIMITIVE — ocean displacement surface for the launch safety replay.
  const sea = layer('Indian Ocean',new THREE.PlaneGeometry(1,1,188,188),seaVertex,seaFragment,
    {side:THREE.DoubleSide,transparent:true,forceSinglePass:true},-900);
  const translucent = {side:THREE.DoubleSide,transparent:true,depthWrite:false,forceSinglePass:true};
  // RETAINED RUNTIME PRIMITIVE — layered shader sheets create the controlled launch shock envelope.
  const core = layer('Shock layer',new THREE.PlaneGeometry(1,1,152,52),plasmaVertex,plasmaFragment,translucent,24);
  // RETAINED RUNTIME PRIMITIVE — second sheet adds the moving shear highlight.
  const glow = layer('Shear layer',new THREE.PlaneGeometry(1,1,140,48),plasmaVertex,plasmaFragment,
    {...translucent,defines:{OUTER:1}},25);
  const streaks = layer('Flap vortices',sprayGeometry(239,10),threadVertex,threadFragment,translucent,26);
  const hot = new THREE.PointLight(0xff5221,0,41,2);
  group.add(hot);
  // RETAINED RUNTIME PRIMITIVE — deformable crown sheet remains cheaper than a static mesh.
  const crown = layer('Splash crown',new THREE.PlaneGeometry(1,1,288,25),crownVertex,crownFragment,translucent,34);
  const spray = layer('Ballistic spray',sprayGeometry(9700),sprayVertex,sprayFragment,translucent,36);
  const steam = layer('Steam and sea mist',sprayGeometry(172),steamVertex,steamFragment,translucent,35);
  return (mode,alt) => {
    sea.visible = mode === 'ocean' && u.heightKm.value < 3.75;
    const splash = u.impact.value;
    crown.visible = sea.visible && splash >= 0 && splash < 3.51;
    spray.visible = sea.visible && splash >= 0 && splash < 6.72;
    steam.visible = sea.visible && alt < 119 && splash < 10.5;
    core.visible = glow.visible = streaks.visible = u.heat.value > .002;
    hot.position.copy(u.center.value).addScaledVector(u.belly.value,9.5).addScaledVector(u.nose.value,8);
    hot.intensity = u.heat.value * 305;
  };
}
