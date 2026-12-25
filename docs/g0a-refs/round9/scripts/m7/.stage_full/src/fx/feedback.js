import * as T from 'three';

// Project a calibrated perimeter and an inward scan onto the service area.
// A shared plane keeps the ticks and the fine line aligned at any distance.
const plane=new T.PlaneGeometry(2.24,2.24);
export function boundary(){
 const material=new T.ShaderMaterial({
   transparent:true,depthWrite:false,side:T.DoubleSide,
   uniforms:{tint:{value:new T.Color(0x67ffda)},time:{value:0},age:{value:-1}},
   vertexShader:`varying vec2 p;void main(){
     p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
   }`,
   fragmentShader:`varying vec2 p;
   uniform vec3 tint;uniform float time,age;
   void main(){
     float d=length(p),angle=atan(p.y,p.x)/6.283185+.5;
     float aa=max(.002,fwidth(d)*.74);
     float major=1.-smoothstep(.4,.48,abs(fract(angle*8.+.5)-.5));
     float mark=1.-smoothstep(.15,.27,abs(fract(angle*64.+.5)-.5));
     float r=age<0.?1.:.24+.75*(1.-pow(max(.0,1.-age),3.));
     float runner=fract(angle+time*.14);
     float stroke=1.-smoothstep(.009,.015+aa,abs(d-r));
     float inside=1.-smoothstep(r-aa,r+aa,d);
     float light=exp(-abs(d-r)*15.);
     float grid=inside*smoothstep(r-.079,r-.039,d)*mark;
     float sweep=age<0.?pow(runner,6.):1.;
     float a=stroke*major*.79+grid*.6+light*(.16+.38*sweep);
     a+=inside*exp(-abs(r-d-.14)*12.)*(age>=0.?.37:.07);
     if(age>=0.)a*=1.-smoothstep(.39,1.,age);
     if(a<.01)discard;
     gl_FragColor=vec4(tint*(.93+sweep*.52)+vec3(.31*stroke*sweep),min(1.,a));
     #include <tonemapping_fragment>
     #include <colorspace_fragment>
   }`});
 material.forceSinglePass=true;
 const mesh=new T.Mesh(plane,material);
 mesh.rotation.x=-Math.PI/2;
 return mesh;
}

export function feedbackPool(scene){
 const slots=Array.from({length:4},()=>{const b=boundary();scene.add(b);b.visible=false;return b;});
 let next=0;
 return {
   fire(x,y,z,color,r){
     const b=slots[next++%slots.length],u=b.material.uniforms;
     b.position.set(x,y,z);b.scale.setScalar(r);b.visible=true;
     u.age.value=0;u.tint.value.setHex(color);
   },
   step(dt){
     for(const b of slots)if(b.visible){
       const u=b.material.uniforms;
       u.age.value+=dt/.98;
       if(u.age.value>=1)b.visible=false;
     }
   }
 };
}

// A single translucent skin. Silhouette thickness follows the view angle.
export function ghostSkin(){
 return new T.ShaderMaterial({
   uniforms:{t:{value:0}},transparent:true,depthWrite:false,
   vertexShader:`varying float rim,level;
     void main(){
       vec4 mv=modelViewMatrix*vec4(position,1.);
       level=(modelMatrix*vec4(position,1.)).y;
       rim=pow(1.-abs(dot(normalize(normalMatrix*normal),normalize(mv.xyz))),2.);
       gl_Position=projectionMatrix*mv;
     }`,
   fragmentShader:`varying float rim,level;uniform float t;
     void main(){
       float scan=pow(.5+.5*cos(level*3.-t*3.),15.);
       gl_FragColor=vec4(.12+.45*rim,.67+.45*rim,.96+.5*scan,.035+.37*rim+.088*scan);
       #include <tonemapping_fragment>
       #include <colorspace_fragment>
     }`
 });
}
export function timingCurtain(){
 const mesh=new T.Mesh(new T.PlaneGeometry(11.3,6.35),new T.ShaderMaterial({
   transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{t:{value:0}},
   vertexShader:`varying vec2 v;
   void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
   fragmentShader:`varying vec2 v;uniform float t;
   void main(){
     float edge=abs(v.x-.5)*2.;
     float pulse=exp(-abs(v.y-fract(t*.56))*36.);
     float energy=pow(edge,12.)+pow(v.y,10.)+pow(1.-v.y,19.);
     float a=energy*(.2+pulse*.52)+pulse*.074;
     gl_FragColor=vec4(1.33,.49+.46*pulse,.07+.6*pulse,a);
     #include <tonemapping_fragment>
     #include <colorspace_fragment>
   }`
 }));
 mesh.position.y=3.25;mesh.material.forceSinglePass=true;
 return mesh;
}

// ───────────────────────── pure feel envelopes ─────────────────────────
// What the driver feels is modelled as a handful of scalar channels rather than as
// ad-hoc constants scattered through the camera. Every channel is a 0..1 intensity
// stepped with an exact exponential (`v += (target - v) * (1 - exp(-rate*dt))`), so
// the value at time T is the same whether the frame ran at 30, 60 or 240 Hz. The
// impact recoil is a damped spring integrated in closed form for the same reason:
// the lens lurches back on a hit, rebounds once and settles — no frame-rate drift.
export const FEEL_ENV = Object.freeze({
  boostRise: 6.0, boostFall: 3.4,      // sprint/boost envelope (1/s)
  driftRise: 6.5, driftFall: 3.4,      // slide envelope
  stormRise: 1.8, stormFall: 1.5,      // slow weather lean (0.5 s time constant)
  droneRise: 5.0, droneFall: 3.0,      // free-flight channel (reserved for the drone rig)
  hitDecay: 2.4,                       // impulse envelope after an impact
  springOmega: 17,                     // recoil spring rad/s
  springZeta: 0.72,                    // damping ratio — one visible rebound, no ringing
  recoilKick: 14,                      // m/s of boom kick per full-strength impact
  recoilMax: 2.4,                      // m — hard bound on the boom displacement
  recoilVMax: 40,                      // m/s — hard bound on the spring velocity
  hitMax: 1,
});

const numOr = (v, d) => (typeof v === 'number' && Number.isFinite(v)) ? v : d;
const clamp01 = v => v <= 0 ? 0 : v >= 1 ? 1 : v;
const approachExp = (v, target, rate, dt) => target === v ? v : v + (target - v) * (1 - Math.exp(-rate * dt));

export class FeelFeedback {
  constructor() { this.reset(); }
  reset() {
    this.boost = 0; this.drift = 0; this.storm = 0; this.drone = 0; this.hit = 0;
    this.recoil = 0; this.recoilV = 0; this.impact = 0;
    return this;
  }
  // Add an impulse in 0..1. Direct callers (tests, tools) and step()'s impact term
  // share this path so a hit and a scripted kick produce the exact same spring.
  kick(strength) {
    const s = Math.min(FEEL_ENV.hitMax, Math.max(0, numOr(strength, 0)));
    if (s > 0) {
      this.hit = Math.min(FEEL_ENV.hitMax, this.hit + s);
      this.recoilV = Math.min(FEEL_ENV.recoilVMax, this.recoilV + s * FEEL_ENV.recoilKick);
    }
    return this;
  }
  // dt is held to the same 0.25 s cap as the physics step, so a backgrounded tab
  // that resumes with a 3 s frame cannot fling the spring across the screen.
  step(dt, boostT, driftT, stormT, droneT, impact) {
    dt = numOr(dt, 0);
    if (dt <= 0) { this.impact = 0; return this; }
    if (dt > 0.25) dt = 0.25;
    const bT = clamp01(numOr(boostT, 0)), dT = clamp01(numOr(driftT, 0));
    const sT = clamp01(numOr(stormT, 0)), rT = clamp01(numOr(droneT, 0));
    this.boost = approachExp(this.boost, bT, bT > this.boost ? FEEL_ENV.boostRise : FEEL_ENV.boostFall, dt);
    this.drift = approachExp(this.drift, dT, dT > this.drift ? FEEL_ENV.driftRise : FEEL_ENV.driftFall, dt);
    this.storm = approachExp(this.storm, sT, sT > this.storm ? FEEL_ENV.stormRise : FEEL_ENV.stormFall, dt);
    this.drone = approachExp(this.drone, rT, rT > this.drone ? FEEL_ENV.droneRise : FEEL_ENV.droneFall, dt);
    const imp = clamp01(numOr(impact, 0));
    this.impact = imp;
    if (imp > 0) this.kick(imp);
    if (this.hit > 0) {
      this.hit *= Math.exp(-FEEL_ENV.hitDecay * dt);
      if (this.hit < 1e-4) this.hit = 0;
    }
    // closed-form damped oscillator: x'' + 2ζω x' + ω² x = 0. Skip the trig while
    // the spring is at rest — the common cruise frame pays nothing for it.
    if (this.recoil !== 0 || this.recoilV !== 0) {
      const w = FEEL_ENV.springOmega, z = FEEL_ENV.springZeta;
      const wd = w * Math.sqrt(1 - z * z), decay = Math.exp(-z * w * dt);
      const c = Math.cos(wd * dt), s = Math.sin(wd * dt);
      const x0 = this.recoil, v0 = this.recoilV;
      const x1 = decay * (x0 * c + ((v0 + z * w * x0) / wd) * s);
      const v1 = decay * (v0 * c - ((z * w * v0 + w * w * x0) / wd) * s);
      this.recoil = x1 < -FEEL_ENV.recoilMax ? -FEEL_ENV.recoilMax : x1 > FEEL_ENV.recoilMax ? FEEL_ENV.recoilMax : x1;
      this.recoilV = v1 < -FEEL_ENV.recoilVMax ? -FEEL_ENV.recoilVMax : v1 > FEEL_ENV.recoilVMax ? FEEL_ENV.recoilVMax : v1;
      if (Math.abs(this.recoil) < 1e-5 && Math.abs(this.recoilV) < 1e-4) { this.recoil = 0; this.recoilV = 0; }
    }
    return this;
  }
}
