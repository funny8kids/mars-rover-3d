import {createShore} from './shore.js';
import * as T from 'three';
import {ramp,windowAt} from './launch.js';
import {createCombustion} from './combustion.js';
import {createHorizon} from './horizon.js';
const V=T.Vector3, Y=new V(0,1,0), Z=new V(0,0,1);
const lerp=T.MathUtils.lerp;
function place(body,rest,height,center,origin,tilt,roll=0){
 body.quaternion.setFromAxisAngle(Z,-tilt);
 if(roll)body.rotateY(roll);
 body.position.copy(rest).sub(new V(0,height,0)).applyQuaternion(body.quaternion).add(center).sub(origin);
}
export function dock(rig,landed){
 rig.poseTower?.({open:landed?0:1,release:+landed});
 for(const key of ['upper','booster']){
   const body=rig[key];body.position.copy(rig.rest[key]);body.quaternion.identity();body.visible=key!=='upper'||!landed;
 }
 rig.booster.position.y+=landed?6:0;
 if(rig.ring){rig.ring.visible=!landed;rig.ring.position.set(0,69.9,0);rig.ring.quaternion.identity();}
}
export function createDirector(world,rig,cam,post){
 const orbit=new T.Scene();
 const key=new T.DirectionalLight(0xfff5dd,3.15),bounce=new T.HemisphereLight(0xdcedff,0x697489,.82);
 const edge=new T.DirectionalLight(0x87bfff,1.25);
 const gimbal=new T.Group();orbit.add(key,bounce,edge,gimbal,key.target,edge.target);
 const sky=createHorizon(orbit,rig.upper),fx=createCombustion();
 const ground=rig.stack.parent, pass=post.composer.passes[0];
 const initial={far:cam.far,near:cam.near};
 let ssaoEnabled=null,prev=-5,shakeTimer=0;
 const pad=new V(...rig.pad),origin=new V(),bc=new V(),uc=new V(),ba=new V(),ua=new V(),focus=new V(),position=new V(),q=new V();
 const home=rig.tower.parent,coast=createShore(orbit,pad);
 function stagePad(active){
   coast.visible=active;
   const parent=active?orbit:home;
   if(rig.tower.parent!==parent)parent.attach(rig.tower);
 }
 function show(f,dt,motion){
   if(ssaoEnabled===null)ssaoEnabled=!!post.ssao?.enabled;
   if(post.ssao)post.ssao.enabled=false;
   const {met:t,s,bAlt,alt,pitch:phi,bPitch:beta}=f;
   const ship=t>=422, returnPad=ship&&t>=3915, padShot=t<21 || t>=400 && !ship || returnPad;
   const stage=t>=154&&t<168, climbing=t<160;
   let mode=padShot?'pad':ship&&t>=3754?'ocean':ship&&t>=2883?'entry':(ship?alt:bAlt)>19000?'space':'sky';
   const historic=padShot&&!!f.earth;
   const inGame=padShot&&!historic;
   stagePad(historic);
   const target=inGame?world:orbit;
   pass.scene=target;
   const mount=inGame?ground:gimbal;
   if(rig.stack.parent!==mount)mount.add(rig.stack);
   origin.set(0,0,0);
   if(inGame)ground.getWorldPosition(origin);
   const showB=!ship,showU=climbing || stage || ship;
   rig.upper.visible=showU;rig.booster.visible=showB;
   rig.poseTower?.({open:f.open,release:f.release,settle:f.landed?6-f.bAlt:0});
   ba.set(Math.sin(beta),Math.cos(beta),0);ua.set(Math.sin(phi),Math.cos(phi),0);
   if(padShot){
     bc.copy(pad);bc.y+=bAlt+48.5;
     if(t<21)bc.x+=Math.pow(Math.max(0,t-2),2)*.018;
     else bc.x+=f.bDown*.72;
   }else bc.set(0,bAlt+35.5,0);
   if(climbing)uc.copy(bc).addScaledVector(ba,60.5);
   else if(!ship){
     const d=t-160;
     uc.copy(bc).addScaledVector(ua,60.5+1.6*d+.92*d*d);
     uc.y+=.29*d*d;
   }else if(returnPad)uc.copy(pad).add(new V(0,alt+96,0));
   else uc.set(0,alt+25,0);
   place(rig.booster,rig.rest.booster,35.5,bc,origin,beta);
   place(rig.upper,rig.rest.upper,96,uc,origin,phi,ship?2*Math.PI*ramp(t,525,2500):0);
   if(rig.ring){
     const j=Math.max(0,s-63);
     rig.ring.visible=s<68;
     rig.ring.position.set(-1.7*j,69.9+6*j+2.7*j*j,2*j);
     rig.ring.rotation.set(j*.86,0,j*.57);
   }
   rig.stack.updateMatrixWorld(true);
   const at=(obj,x,y,z,ax,ay,az,fov,roll=0)=>{
     position.copy(obj).add(q.set(x,y,z));focus.copy(obj).add(q.set(ax,ay,az));
     cam.fov=fov;cam.userData.roll=roll;
   };
   const wide=Math.max(1,1.56/cam.aspect);
   // Launch rail, engine gallery, pad long lens, then a rising tracking shot.
   let lens='';
   if(s<5){
     const k=s/5;
     at(pad,58-k*30,26-k*11,147-k*12,0,67,0,57,0);
     lens='01';
   }else if(s<9){
     const k=(s-5)/4;
     at(pad,12-8*k,6.7+2.8*k,38,0,14-2*k,0,39+k*5,.017-.024*k);
     lens='02';
   }else if(s<13.6){
     const k=(s-9)/4.6;
     at(pad,64-11*k,17+9*k,93+9*k,0,21+bAlt,0,33+4*k);lens='02B';
   }else if(s<18.4){
     const k=(s-9)/9.4;
     at(pad,59-40*k,8+7*k,131+19*k,0,65+bAlt*.71,0,59+k*4);lens='03';
   }else if(t<21){
     const k=ramp(s,18.4,23.5);
     at(bc,47-33*k,-39-29*k,62+k*42,0,-29,0,49,.024);lens='04';
   }else if(s<32.8){
     const k=ramp(s,24,33);
     at(bc,83-128*k,62-104*k,159+23*k,ba.x*21,ba.y*14,0,56,-.065);lens='05';
   }else if(s<40){
     const k=(s-32.8)/7.2;
     at(bc,52-87*k,-26-35*k,110+38*k,ba.x*16,ba.y*23,0,58,lerp(-.055,.04,k));lens='06';
   }else if(s<49.5){
     const k=ramp(s,40,49.5);
     const joint=q.copy(bc).lerp(uc,.54);
     const x=joint.x-bc.x,y=joint.y-bc.y;
     at(bc,x-14+25*k,y-21,91+35*k,x,y,0,47+k*8,.058);lens='07';
   }else if(s<58){
     const k=(s-49.5)/8.5;
     at(bc,-73+101*k,24-50*k,163-k*62,25*(1-k),5,0,51,-.024);lens='08';
   }else if(s<67.5){
     const k=(s-58)/9.5;
     at(bc,24-42*k,39-47*k,108,ba.x*16,ba.y*16,0,47+k*6,.038);lens='09';
   }else if(s<76){
     const k=(s-67.5)/8.5;
     at(bc,68-77*k,113-80*k,115-k*22,0,-4,0,48,-.044);lens='10';
   }else if(t<400){
     const k=ramp(s,76,85);
     at(bc,24+27*k,-47+31*k,141-k*13,0,-12,0,49,.015);lens='11';
   }else if(t<407.7){
     const k=ramp(t,400,407.7);
     if(historic)at(bc,57-32*k,146-41*k,61+55*k,-7,-5,0,42+6*k,.074*(1-k));
     else at(pad,104+28*k,6,195,bc.x-pad.x+8*Math.cos(4*k),bc.y-pad.y,0,3.35+20*k);
     lens='12';
   }else if(t<412.8){
     const k=(t-407.7)/5.1;
     at(pad,53-25*k,14+11*k,140-33*k,(bc.x-pad.x)*.87-2,bc.y-pad.y-7,0,54);lens='13';
   }else if(t<417.8){
     const k=(t-412.8)/5;
     at(pad,32-15*k,78+24*k,44,-3,84,0,39);lens='14';
   }else if(!ship){
     at(pad,48-(t-417.8)*4,21,128,-5,67,0,62);lens='15';
   }else if(s<111.8){
     const k=ramp(s,105,112);
     at(uc,-56+74*k,31-38*k,90,0,0,0,38,.03);lens='16';
   }else if(s<123){
     const k=ramp(s,111.8,123);
     at(uc,55-113*k,21+42*k,105+23*k,4,3,0,42,-.028);lens='17';
   }else if(s<132){
     const k=(s-123)/9;
     at(uc,31-64*k,-13+43*k,78+k*23,0,0,0,48,.068);lens='18';
   }else if(s<140){
     const k=(s-132)/8;
     at(uc,-45+63*k,96-50*k,85,0,5,0,46,-.072);lens='19';
   }else if(s<149){
     const k=(s-140)/9;
     at(uc,60-49*k,108-65*k,105-12*k,0,-10,0,45,.015);lens='20';
   }else if(s<162){
     const k=ramp(s,149,162);
     at(uc,-21+75*k,27-k*16,88+k*28,0,-6,0,45,-.035+.03*k);lens='21';
   }else if(returnPad){
     const k=ramp(t,3915,3947);
     at(pad,48-20*k,22-10*k,128-54*k,0,70,0,52-k*10);lens='23-return';
   }else{
     const h=uc.y;
     at(uc,47-2*(s-162),7-h,157,0,-Math.min(11,h*.05),0,32+(1-ramp(s,162,166))*13);
     lens='22';
   }
   cam.aspect=innerWidth/innerHeight;
   cam.fov=T.MathUtils.radToDeg(2*Math.atan(Math.tan(T.MathUtils.degToRad(cam.fov*.5))*wide));
   cam.near=.28;cam.far=padShot?initial.far:200000;
   cam.up.set(0,1,0);cam.position.copy(position);cam.lookAt(focus);
   const shock=windowAt(t,-2.5,.1,5,18)+windowAt(t,159.52,160,160.3,161.6)*.69+windowAt(t,390,390.3,391,392)*.7+windowAt(t,3939.7,3940.1,3940.3,3942.1)*.43;
   shakeTimer+=Math.min(.06,dt);
   if(motion){
     const h=shakeTimer;
     cam.rotateX(shock*(Math.sin(h*105)+.43*Math.cos(h*167))*.00165);
     cam.rotateY(shock*(Math.cos(h*71)+.61*Math.sin(h*37))*.00124);
     cam.rotateZ(cam.userData.roll);
   }
   cam.updateProjectionMatrix();cam.updateMatrixWorld();
   if(!inGame){
     const pivot=ship?uc:bc;
     key.target.position.copy(pivot);edge.target.position.copy(pivot);
     key.position.copy(pivot).add(q.set(-110,75,60));key.intensity=3.4;
     edge.position.copy(pivot).add(q.set(55,45,-90));edge.intensity=1.8;
     if(historic){key.position.copy(pivot).add(q.set(-68,102,52));key.intensity=2.5;edge.intensity=1.45;}
     if(mode==='ocean'){key.position.copy(pivot).add(q.set(-35,8,-93));key.intensity=4;edge.position.copy(pivot).add(q.set(29,11,40));}
   }
   sky.update({mode:historic?'sky':mode,realtime:f.realtime,met:t,alt:ship?alt:bAlt,origin:ship?uc:bc,axis:ship?ua:ba,camera:cam,heat:f.heat,splash:f.splash,dt,down:ship?f.down:f.bDown});
   if(historic)orbit.fog.density=t>400?.00043:.00172;
   const plume=fx.draw(target,cam,f,{mode,bCenter:bc,bAxis:ba,uCenter:uc,uAxis:ua,deck:pad,showB,showU,dt});
   const u=post.final.uniforms;
   u.uTime.value=shakeTimer;u.uGodRay.value=0;u.uFlash.value=0;u.uCA.value=0;
   u.uGrain.value=.007;u.uStorm.value=u.uDirt.value=0;
   u.uNight.value=padShot?.2:mode==='ocean'?.7:.36;u.uVignette.value=.22;
   u.uHeat.value=plume.heat;const pixel=q.copy(plume.center).project(cam);
   u.uHotspot.value.set(pixel.x*.5+.5,pixel.y*.5+.5);
   post.bloom.strength=(t>3939?.12:.24)+f.heat*.29;
   post.bloom.threshold=1.4;
   f.lens=lens;f.mode=mode;
   f.point=(out,h)=>h<71?out.copy(bc).addScaledVector(ba,h-35.5):out.copy(uc).addScaledVector(ua,h-96);
   prev=t;
 }
 function exit(){
   stagePad(false);fx.hide();sky.update({mode:'pad'});ground.add(rig.stack);dock(rig,true);
   pass.scene=world;
   if(post.ssao&&ssaoEnabled!==null)post.ssao.enabled=ssaoEnabled;
   ssaoEnabled=null;post.final.uniforms.uHeat.value=0;
   cam.near=initial.near;cam.far=initial.far;cam.fov=56;cam.up.set(0,1,0);cam.updateProjectionMatrix();
 }
 return {show,exit};
}
