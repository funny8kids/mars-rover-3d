import * as T from 'three';
import {ramp, windowAt} from './launch.js';

const V=T.Vector3, Y=new V(0,1,0), Z=new V(0,0,1);
const field=`
float hash(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float noise(vec2 p){
  vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);
}
float fb(vec2 p){return noise(p)*.56+noise(p*2.13+21.)*.28+noise(p*4.02-4.)*.16;}
`;

// Analytic plume cross sections. A broad translucent exhaust envelope merges
// the individual nozzle columns. Keep the lightest part close to the steel.
function pipes(ship){
 const ports=[[0,0]];
 const row=(n,r,shift)=>{for(let i=0;i<n;i++){
   const a=2*Math.PI*i/n+shift;ports.push([Math.cos(a)*r,-Math.sin(a)*r]);
 }};
 if(ship){ports.length=0;row(3,.906,Math.PI/3);row(3,2.78,0);}
 else {ports.length=0;row(3,.735,.11);row(10,2.03,.17);row(20,3.53,0);}
 ports.push([0,0]);
 const geo=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(1,1,1,14));
 geo.instanceCount=ports.length;
 geo.setAttribute('port',new T.InstancedBufferAttribute(new Float32Array(ports.flatMap(([x,z],i)=>[x,z,i===ports.length-1?-1:i])),3));
 const u={time:{value:0},lit:{value:0},thrust:{value:0},ship:{value:+ship},vac:{value:0},reach:{value:0},foot:{value:new V()},axis:{value:new V()},span:{value:new V()}};
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,side:T.DoubleSide,
   uniforms:u,vertexShader:`
   attribute vec3 port;
   uniform float time,lit,thrust,ship,vac,reach;
   uniform vec3 foot,axis,span;
   varying vec2 v;
   varying float seed,field;
   void main(){
     float h=1.-uv.y,w=uv.x*2.-1.;
     v=vec2(w,h);seed=port.z+2.;field=port.z<0.?1.:0.;
     bool wide=field>.5;
     if(port.z>=lit){gl_Position=vec4(2.,2.,2.,1.);return;}
     vec3 origin=foot+port.x*span+port.y*vec3(0,0,1);
     vec3 side=normalize(cross(cameraPosition-origin,axis));
     float width=wide?mix(2.5,6.3,smoothstep(1.,20.,lit)):mix(.92,1.8,ship*step(3.,port.z));
     width+=wide?pow(h,.86)*mix(4.,30.,vac):h*mix(.64,4.,vac);
     float len=wide?reach:min(reach*.85,(11.+3.*sin(seed*3.+time*18.))*(.7+thrust*.6+vac));
     vec3 point=origin+side*w*width-axis*(h*len-.22);
     gl_Position=projectionMatrix*viewMatrix*vec4(point,1.);
   }`,fragmentShader:`
   varying vec2 v;
   varying float seed,field;
   uniform float time,lit,thrust,ship,vac,reach;
   ${field}
   void main(){
     float h=v.y,x=v.x;
     float t=time*(field>.5?6.:13.);
     float f=fb(vec2(x*4.+seed,h*8.-t));
     float f2=fb(vec2(x*11.-t*.37,h*15.-t*1.4+3.));
     float turb=(f-.5)*.8+(f2-.5)*.48;
     float r=abs(x+turb*(.092+h*.48));
     float rad=max(0.,1.-r*r);
     float wave=.5+.5*cos(34.*h-1.3+turb*1.65+time*1.6);
     float gain=thrust*(1.+.057*sin(time*93.));
     vec3 outCol;
     if(field<.5){
       float core=pow(rad,3.)*(1.-smoothstep(.25,1.,h+turb*.26));
       float diamonds=exp(-18.*r*r)*pow(wave,3.);
       vec3 col=mix(vec3(5.3,6.7,11.),vec3(7.,2.55,1.),smoothstep(.12,.72,h));
       outCol=col*.077*(core*(.55+f)+diamonds*(1.-h)*.43)*gain;
     }else{
       float fringe=1.-smoothstep(.33,.95,r+.18*turb);
       float body=exp(-7.*r*r)*(1.-smoothstep(.02,1.,h+turb*.46));
       float fire=fringe*pow(rad,2.)*(.4+f*.8)*smoothstep(.02,.23,h)*(1.-smoothstep(.32,1.,h+turb*.5));
       vec3 hot=mix(vec3(2.8,.77,.105),vec3(1.65,.326,.054),smoothstep(.12,.58,h));
       vec3 cool=mix(vec3(.49,.245,.37),vec3(.035,.06,.19),smoothstep(.0,.58,h));
       float rip=fb(vec2(x*9.+t*.35,h*23.-t));
       float striae=.51+1.3*pow(f2,1.4)+.56*(rip-.5);
       outCol=mix(hot,cool,vac)*gain*(body*(1.48+.75*wave)+fire)*striae;
     }
     gl_FragColor=vec4(outCol*(1.-smoothstep(.93,1.,h)),1.);
   }`});
 m.forceSinglePass=true;
 const mesh=new T.Mesh(geo,m);mesh.frustumCulled=false;mesh.renderOrder=5;
 return {mesh,show(pos,axis,lit,level,time,alt,len){
   mesh.visible=lit>0 && len>.2;
   if(!mesh.visible)return;
   u.foot.value.copy(pos);u.axis.value.copy(axis);u.span.value.crossVectors(axis,Z).normalize();
   u.lit.value=lit;u.thrust.value=level;u.time.value=time;u.vac.value=ramp(alt,16000,79000);u.reach.value=len;
 }};
}

// Seamless multi-octave density volume sampled on advecting, depth-sorted
// slices. Analytic particle ages make scrubbing in either direction stable.
function densityMap(){
 let seed=539132;
 const rand=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
 const n=256, pixels=new Uint8Array(n*n*4);
 for(let c=0;c<4;c++){
   const f=new Float32Array(n*n);let amp=.5;
   for(let k=4;k<=128;k*=2){
     const grid=Float32Array.from({length:k*k},rand);
     for(let y=0;y<n;y++)for(let x=0;x<n;x++){
       let a=x/n*k,b=y/n*k;const i=Math.floor(a),j=Math.floor(b);
       a-=i;b-=j;a*=a*(3-2*a);b*=b*(3-2*b);
       const row=q=>T.MathUtils.lerp(grid[q*k+i],grid[q*k+(i+1)%k],a);
       f[y*n+x]+=amp*T.MathUtils.lerp(row(j),row((j+1)%k),b);
     }
     amp*=.53;
   }
   f.forEach((v,i)=>pixels[i*4+c]=Math.min(255,v*246));
 }
 const tex=new T.DataTexture(pixels,n,n);
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.generateMipmaps=true;tex.magFilter=T.LinearFilter;tex.minFilter=T.LinearMipMapLinearFilter;tex.needsUpdate=true;
 return tex;
}
function banks(){
 const geo=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(2,2));
 const count=400;
 const attrs=['orb','detail','ink'].map(key=>{
  const a=new T.InstancedBufferAttribute(new Float32Array(4*count),4);a.setUsage(T.DynamicDrawUsage);geo.setAttribute(key,a);return a;
 });
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{density:{value:densityMap()},time:{value:0}},
 vertexShader:`
   attribute vec4 orb,detail,ink;
   varying vec2 coord;
   varying vec4 tint,d;
   void main(){
     coord=position.xy;d=detail;tint=ink;
     vec4 center=viewMatrix*vec4(orb.xyz,1.);
     center.xy+=position.xy*vec2(1.,detail.x)*orb.w;
     gl_Position=projectionMatrix*center;
   }`,fragmentShader:`
   uniform sampler2D density;uniform float time;
   varying vec2 coord;
   varying vec4 tint,d;
   void main(){
     float r=dot(coord,coord);
     if(r>1.)discard;
     vec2 st=coord*.53+d.y;
     vec2 velocity=vec2(.029,-.056)*time;
     vec4 a=texture2D(density,st+velocity*.42);
     vec4 b=texture2D(density,st*1.72+a.xy*.22+velocity*.82);
     float vapor=dot(vec4(a.r,b.g,a.b,b.a),vec4(.47,.30,.15,.08));
     float body=clamp((.53-r+(vapor-.52)*2.05)*2.,0.,1.);
     float rim=smoothstep(.0,.45,body)*(1.-body);
     float trans=smoothstep(.04,.97,body);
     float slope=texture2D(density,st+velocity*.42+vec2(.015,-.055)).r-a.r;
     float key=clamp(.43+.36*coord.y-.30*coord.x+1.1*slope+.47*(b.g-.4),.19,1.);
     vec3 color=tint.rgb*(key+.45*rim+.19*trans);
     color+=vec3(2.7,.82,.19)*d.z*(.46+.54*body)*(.94-.67*coord.y);
     float alpha=(trans+.56*rim)*tint.a*(1.-smoothstep(.67,1.,r));
     gl_FragColor=vec4(color,alpha);
   }`});
 const mesh=new T.Mesh(geo,m);mesh.frustumCulled=false;mesh.renderOrder=7;
 const pool=Array.from({length:count},()=>({p:new V()}));let used=0;
 function puff(center,x,y,z,r,h,id,opacity,col,fire=0){
   if(opacity<.002||r<.05||used>=count)return;
   const obj=pool[used++];
   obj.p.copy(center);obj.p.x+=x;obj.p.y+=y;obj.p.z+=z;
   obj.radius=r;obj.h=h;obj.id=id;obj.a=opacity;obj.c=col;obj.fire=fire;
 }
 function draw(camera,t){
   const sorted=pool.slice(0,used);
   for(const a of sorted)a.depth=a.p.distanceToSquared(camera.position);
   sorted.sort((a,b)=>b.depth-a.depth);
   sorted.forEach(({p,radius,h,id,a,c,fire},i)=>{
     attrs[0].setXYZW(i,p.x,p.y,p.z,radius);
     attrs[1].setXYZW(i,h,id*1.782,fire,0);
     attrs[2].setXYZW(i,c[0],c[1],c[2],a);
   });
   for(const attr of attrs)attr.needsUpdate=true;
   geo.instanceCount=used;mesh.visible=used>0;m.uniforms.time.value=t;used=0;
 }
 return {mesh,puff,draw};
}
const rnd=k=>{const f=Math.sin(k*21.873+7.036)*83944.249;return f-Math.floor(f);};
const cream=[1.11,1.00,.93],cold=[1.06,1.24,1.42],ochre=[.64,.34,.19],smoke=[.41,.32,.30];
export function createCombustion(){
 const group=new T.Group(),b=pipes(false),u=pipes(true),cloud=banks(),flameLight=new T.PointLight(0xff984e,0,132,1.67);
 const hotLight=new T.PointLight(0xffc28a,0,80,1.74);
 group.add(b.mesh,u.mesh,cloud.mesh,flameLight,hotLight);
 const pad=new V(),foot=new V(),upper=new V(),tip=new V();
 let seconds=0;
 function draw(scene,cam,F,{mode,bCenter,bAxis,uCenter,uAxis,deck,showB,showU,dt}){
   if(group.parent!==scene)scene.add(group);
   const {met:t,s}=F;seconds+=Math.min(.1,dt);
   const tick=s*.55+seconds*.45;
   const ground=mode==='pad';
   foot.copy(bCenter).addScaledVector(bAxis,-35.5);
   upper.copy(uCenter).addScaledVector(uAxis,-25);
   const onPad=ground&&t<50,catching=ground&&t>350;
   const bLen=F.litBooster===3?29:F.litBooster<20?60:117;
   b.show(foot,bAxis,showB?F.litBooster:0,F.bThr,tick,F.bAlt,
     ground?Math.min(Math.max(foot.y-deck.y+.6,0),bLen):bLen);
   u.show(upper,uAxis,showU?F.litUpper:0,F.uThr,tick,F.alt,t>3900?Math.min(41,Math.max(.05,upper.y)):3+80*ramp(t,160,165));
   flameLight.position.copy(foot).addScaledVector(bAxis,-4);
   flameLight.intensity=showB?F.bThr*(onPad?730:360)*(1+.08*Math.sin(tick*93)):0;
   hotLight.position.copy(upper).addScaledVector(uAxis,-4);
   hotLight.intensity=showU?F.uThr*510:0;
   if(ground){
     pad.copy(deck);
     const age=onPad?t+3.1:t-403;
     const fire=onPad?windowAt(t,-3,-1,6,16):windowAt(t,405,411,413.88,414.25);
     const water=onPad?windowAt(t,-5,-4,5,18):windowAt(t,404,407,413,415);
     const jets=onPad?windowAt(t,-3,-1.5,5.5,12):fire;
     for(let i=0;i<82&&water>0;i++){
       const a=i*2.39996,k=rnd(i+7);
       const f=(k+.67*seconds)%1;
       const R=5+f*(7+5*k);
       cloud.puff(pad,Math.sin(a)*R,1.1+f*(1-f)*9,Math.cos(a)*R,.72+f*3.52,1,i+312,(1-f)*water*.84,cold,jets*(1-f));
     }
     // A flat, fast dust shelf, followed by slower towers of steam at the base.
     for(let i=0;i<181&&age>0;i++){
       const a=i*2.4,k=rnd(3*i+5),l=rnd(i+845),lo=i%4===0;
       const g=age-l*(lo?2.5:5.7)+(onPad?0:-1.8);
       if(g<0)continue;
       const end=onPad?23:15;
       const lift=(1-Math.exp(-g*.32));
       const R=(4+lift*(4+k*(lo?72:50)))*(onPad?1:.55);
       const radius=(onPad?1:.62)*(.8+(1-Math.exp(-g*.28))*(6+l*l*21));
       const alpha=(lo?.36:.72)*ramp(g,0,1.1)*(1-ramp(g,end*.54,end));
       const y=lo?1.3+g*.18:1+lift*(2+(.12+k*k*.92)*radius*.8)+g*(.45+l*.36);
       cloud.puff(pad,Math.cos(a)*R+(lo?0:g*.84),y,Math.sin(a)*R,radius,lo?.23:.7+.42*l,i,alpha,
         lo?ochre:i%4===1?smoke:cream,fire*2.24*Math.exp(-R/22)*(lo?.24:1));
     }
     if(onPad&&t>-2.7){
       // Deflected exhaust fans out along the surface before it rises.
       for(let i=0;i<70;i++){
         const k=rnd(i*2+831),j=rnd(i+333);
         const age=t+2.7-j*2.85;
         if(age<0)continue;
         const radius=2+(1-Math.exp(-age*.29))*(6+10*j);
         const off=age*(4.3+k*5.8);
         const amount=ramp(age,0,1.2)*(1-ramp(age,7,16));
         cloud.puff(pad,(i%2?1:-1)*(6+off),1+age*1.15*k,off*(j-.5)*.61,radius*1.5,.34+.31*j,i+873,
           .68*amount,i%3===0?ochre:cream,fire*1.97*Math.exp(-off/25));
       }
     }
     if(onPad && t<4.5){
       for(let i=0;i<86;i++){
         const j=i%3,g=(rnd(i)+seconds*(j===0?.24:.31))%1;
         const strength=1-ramp(t,-1,4);
         const h=[113,85,35][j];
         cloud.puff(pad,(-4-g*9)*(j===0?1:-1),h-4*g*g+Math.sin(4*i)*g,3+g*rnd(i)*3,
           .52+g*3.9,.8,i,.55*strength*Math.sin(g*3.14),cold);
       }
     }
   }
   if(showB && t>2 && t<135){
     const mist=windowAt(t,2,8,22,55);
     for(let i=0;i<60;i++){
       const a=i*2.4,g=(rnd(i+42)+seconds*.59)%1;
       const r=2.7+g*16;
       cloud.puff(foot,r*Math.cos(a)*.68,-36-g*160,r*Math.sin(a)*.68,6+g*16,1.45,i,
         .23*(1-g)*mist,cream,.15*(1-g));
     }
     if(F.compression>.001)for(let i=0;i<92;i++){
       const a=i*2.4,age=(rnd(i)+seconds*1.9)%1,w=4+age*14;
       tip.copy(uCenter).addScaledVector(uAxis,13-age*35-(i%2?22:0));
       cloud.puff(tip,w*Math.cos(a)*Math.cos(F.pitch),-w*Math.cos(a)*Math.sin(F.pitch),w*Math.sin(a),
         2+age*6.3,1,i,.48*F.compression*(1-age),cold);
     }
   }
   const stage=windowAt(t,159.45,159.96,160.22,162.18);
   if(stage>0){
     for(let i=0;i<73;i++){
       const a=i*2.4,v=rnd(i+8),r=3+v*(5+(t-159.45)*17);
       tip.copy(bCenter).addScaledVector(bAxis,35-v*(4+(t-159.45)*14));
       cloud.puff(tip,Math.cos(a)*bAxis.y*r,-Math.cos(a)*bAxis.x*r,Math.sin(a)*r,1.15+v*6.1,1,i,
          .34*stage*(1-.54*v),smoke,stage*3.5*(1-v*.95));
     }
   }
   cloud.draw(cam,tick);
   return {heat:ground?(onPad?windowAt(t,-3,-1,7,16):windowAt(t,404,410,414,416)):.1*stage,
     center:ground?foot:upper};
 }
 return {draw,hide(){group.removeFromParent();}};
}
