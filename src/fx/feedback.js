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
