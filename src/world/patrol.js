import * as THREE from 'three';
import {loadModel,cloneModel,cloneMaterials} from './assets.js';
import {PODS,SITES} from './frontierPlan.js';
import {surfaceAt} from './height.js';

// The scanner projects an expanding survey across the actual heightfield. Only
// the origin change needs new elevation samples. The sweep is entirely on GPU.
function makePulse(){
  // RETAINED RUNTIME PRIMITIVE — scanner pulse is a subdivided heightfield decal.
  const geo=new THREE.PlaneGeometry(428,428,116,116);
  geo.rotateX(-Math.PI/2);
  const uniform={clock:{value:0}};
  const mat=new THREE.ShaderMaterial({uniforms:uniform,transparent:true,depthWrite:false,
    blending:THREE.AdditiveBlending,side:THREE.DoubleSide,
    vertexShader:`varying vec3 local;
    void main(){local=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`uniform float clock; varying vec3 local;
    void main(){
      float d=length(local.xz),phase=clock*124.-d;
      float line=exp(-abs(phase)*1.75);
      float trail=smoothstep(0.,.95,phase)*exp(-max(0.,phase)*.065);
      float grid=abs(fract((d+local.y*2.)*.27)-.5);
      float topo=(1.-smoothstep(.025,.05+fwidth(grid)*.33,grid));
      float fade=(1.-smoothstep(147.,213.,d))*(1.-smoothstep(1.5,2.35,clock));
      gl_FragColor=vec4(vec3(.065,.87,1.)*(line*1.19+trail*(.11+.36*topo)),fade);
    }`});
  const mesh=new THREE.Mesh(geo,mat);
  mesh.frustumCulled=false;
  let id=-1;
  function update(s){
    mesh.visible=!!s&&s.ping>1.65;
    if(!mesh.visible){id=-1;return;}
    if(id!==s.pulse){
      const p=geo.attributes.position;
      for(let i=0;i<p.count;i++)p.setY(i,surfaceAt(s.px+p.getX(i),s.pz+p.getZ(i))+.21);
      p.needsUpdate=true;
      mesh.position.set(s.px,0,s.pz);id=s.pulse;
    }
    uniform.clock.value=4-s.ping;
  }
  return {mesh,update};
}
export async function createPatrol(scene,base){
  const model=await loadModel('sol_kite');
  const group=new THREE.Group(),pulse=makePulse();
  group.name='Kite patrol';group.add(pulse.mesh);scene.add(group);
  const fleet=PODS.map((p,i)=>{
    const body=cloneModel(model);
    const materials=[...cloneMaterials(body).values()];
    const status=materials.find(m=>m.name.includes('light_rescue'));
    const eye=materials.find(m=>m.name.includes('light_optic'));
    const fans=Array.from({length:4},(_,i)=>body.getObjectByName('impeller_'+i));
    body.scale.setScalar(.87);
    body.traverse(m=>{if(m.isMesh)m.castShadow=true;});
    body.rotation.order='YXZ';
    const home=new THREE.Vector3(p.x,surfaceAt(p.x,p.z)+.03,p.z);
    group.add(body);
    // RETAINED RUNTIME PRIMITIVE — soft drone contact shadow follows each patrol unit.
    const shadow=new THREE.Mesh(new THREE.PlaneGeometry(3.7,3.5),new THREE.ShaderMaterial({
      transparent:true,depthWrite:false,uniforms:{strength:{value:.62}},
      vertexShader:`varying vec2 p;void main(){p=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader:`varying vec2 p;uniform float strength;
      void main(){gl_FragColor=vec4(.035,.021,.018,(1.-smoothstep(.08,.50,length(p)))*strength);}`}));
    shadow.rotation.x=-Math.PI/2;group.add(shadow);
    return {body,home,shadow,status,eye,fans,velocity:new THREE.Vector3(),mode:0};
  });
  const blocker={x:0,z:0,r:1.13,top:2.1,prop:'stranded drone'};
  function unlink(){
    const k=base.colliders.indexOf(blocker);
    if(k>=0)base.colliders.splice(k,1);
  }
  const goal=new THREE.Vector3(),force=new THREE.Vector3(),glow=new THREE.PointLight(0x55fff1,0,7);
  group.add(glow);
  function reset(){
    unlink();group.visible=false;
    for(const unit of fleet){
      unit.body.position.copy(unit.home);
      unit.body.rotation.set(0,Math.atan2(-unit.home.x,-unit.home.z),0);
      unit.mode=0;unit.velocity.setScalar(0);
    }
    glow.intensity=0;pulse.update(null);
  }
  reset();
  function update(dt,time,s,p){
    group.visible=!!s;if(!s)return;
    const target=PODS[s.count];
    if(s.search&&target){
      blocker.x=target.x;blocker.z=target.z;
      if(!base.colliders.includes(blocker))base.colliders.push(blocker);
    }else unlink();
    pulse.update(s);
    glow.intensity=0;
    for(const [i,u] of fleet.entries()){
      const {body,fans,home,status,eye,velocity:v,shadow}=u;
      const pos=body.position,near=Math.hypot(pos.x-p.x,pos.z-p.z)<100;
      const flying=i===s.count&&!s.search,done=i<s.count;
      const mode=done?2:flying?1:0;
      body.visible=near||flying;shadow.visible=body.visible;
      if(!body.visible&&!done)continue;
      if(mode){
        const a=p.yaw;
        if(flying){
          // Follow off the driver's right shoulder, leaving sight of the road.
          goal.set(p.x-Math.cos(a)*4.1+Math.sin(a)*3.3,0,p.z+Math.sin(a)*4.1+Math.cos(a)*3.3);
          goal.y=Math.max(p.y,surfaceAt(goal.x,goal.z))+2.32+.16*Math.sin(time*3.2);
        }else{
          const q=SITES[(i+1)%4];
          goal.set(q.x+q.z*.046,0,q.z-q.x*.046);
          goal.multiplyScalar(1.032);goal.y=surfaceAt(goal.x,goal.z)+.03;
        }
        const gain=flying?6.4:2.7;
        force.copy(goal).sub(pos).multiplyScalar(gain*gain).addScaledVector(v,-2*gain);
        v.addScaledVector(force,dt);v.clampLength(0,40);
        pos.addScaledVector(v,dt);pos.y=Math.max(pos.y,surfaceAt(pos.x,pos.z)+.02);
        const yaw=flying?p.yaw:Math.atan2(-pos.x,-pos.z);
        body.rotation.y+=Math.atan2(Math.sin(yaw-body.rotation.y),Math.cos(yaw-body.rotation.y))*(1-Math.exp(-5*dt));
        body.rotation.x=THREE.MathUtils.damp(body.rotation.x,Math.min(.21,v.length()*.009),5,dt);
        body.rotation.z=THREE.MathUtils.damp(body.rotation.z,flying?THREE.MathUtils.clamp(-p.wheelAngle*.5,-.24,.24):0,6,dt);
      }else if(i===s.count){
        body.rotation.y=Math.atan2(p.x-home.x,p.z-home.z);
      }
      const clearance=Math.max(0,pos.y-surfaceAt(pos.x,pos.z));
      const rotor=(flying||clearance>.2)?1:i===s.count?s.hold:0;
      for(let j=0;j<fans.length;j++)fans[j].rotation.y+=dt*rotor*(j%3===0?1:-1)*31;
      shadow.material.uniforms.strength.value=.68/(1+clearance*.5);
      shadow.position.set(pos.x,pos.y-clearance+.026,pos.z);
      status.emissiveIntensity=mode?.23:1.4+7*Math.max(0,Math.cos(time*5))**6;
      eye.emissiveIntensity=mode?3.4:.25+rotor*2;
      if(i===s.count){
        glow.color.setHex(flying?0x60ffde:0xff5317);
        glow.position.copy(pos);glow.position.y+=1.55;
        glow.intensity=flying?4:status.emissiveIntensity*1.6;
      }
      u.mode=mode;
    }
  }
  return {group,reset,update};
}
