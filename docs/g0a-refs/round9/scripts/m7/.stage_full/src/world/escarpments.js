import * as THREE from 'three';
import { mulberry32, smoothstep } from '../utils/noise.js';
import { RING, SITES, PODS } from './frontierPlan.js';
import { TERRAIN } from '../config.js';
import { frontierDistance, groundIndex } from './outerTerrain.js';

// Sedimentary ledges are generated in place. The rock at vehicle height is
// fitted to a surveyed contact circle. Above it the beds erode independently,
// leaving flutes in the soft shale and overhangs along the harder capstone.
function sandstoneMaterial() {
  const material = new THREE.MeshStandardMaterial({
    name:'sandstone',vertexColors:true,roughness:.93,metalness:.018,
  });
  material.onBeforeCompile = shader=>{
    shader.vertexShader = 'varying vec3 vBed;\n' + shader.vertexShader
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vBed=position;');
    shader.fragmentShader = `
      varying vec3 vBed;
      float hashR(vec3 p) {
        p = fract(p*.1031);
        p += dot(p,p.yzx+31.32);
        return fract((p.x+p.y)*p.z);
      }
      float rockGrain(vec3 p) {
        vec3 i = floor(p), t = fract(p);
        t *= t*(3.-2.*t);
        return mix(mix(mix(hashR(i),hashR(i+vec3(1,0,0)),t.x),
                       mix(hashR(i+vec3(0,1,0)),hashR(i+vec3(1,1,0)),t.x),t.y),
                   mix(mix(hashR(i+vec3(0,0,1)),hashR(i+vec3(1,0,1)),t.x),
                       mix(hashR(i+vec3(0,1,1)),hashR(i+vec3(1,1,1)),t.x),t.y),t.z);
      }
    ` + shader.fragmentShader.replace('#include <color_fragment>', `
      #include <color_fragment>
      float slope = sin(vBed.z*.123+vBed.x*.086)*.42 + vBed.z*.071;
      float grain = rockGrain(vBed*1.28);
      float strata = vBed.y+slope+rockGrain(vBed*.17)*.65+grain*.067;
      float px = length(fwidth(vBed));
      float close = 1.-smoothstep(.05,.4,px);
      float layer = .5+.5*sin(strata*2.2+1.4*sin(strata*.965));
      float seam = abs(fract(strata*.54+.17)-.5);
      float iron = (1.-smoothstep(.016,.086+px*.1,seam))*(.5+.5*close);
      float talc = smoothstep(.73,.96,layer);
      float seep = rockGrain(vBed*vec3(1.37,.081,1.37));
      diffuseColor.rgb *= vec3(.78,.747,.73) + vec3(.219,.24,.25)*layer
        + talc*vec3(.131,.192,.18) - iron*.213 + (seep-.5)*.47 + (grain-.5)*.32;
      diffuseColor.rgb *= 1.+close*(.071*cos(strata*19.5)+.29*(rockGrain(vBed*8.2)-.5));
    `);
  };
  material.customProgramCacheKey = ()=>'frontier-stone-v1';
  return material;
}

class Beds {
  constructor() {
    this.positions=[];
    this.colors=[];
  }
  tri(a,b,c) {
    for (const p of [a,b,c]) {
      this.positions.push(p[0],p[1],p[2]);
      this.colors.push(p[3],p[4],p[5]);
    }
  }
  stitch(last,row) {
    for(let j=0;j<row.length;j++) {
      const k=(j+1)%row.length;
      this.tri(last[j],row[j],last[k]);
      this.tri(last[k],row[j],row[k]);
    }
  }
  draw(group,material,name) {
    if (!this.positions.length) return;
    // RETAINED RUNTIME PRIMITIVE — heightfield cliff mesh is generated from the authored contour.
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(this.positions,3));
    geometry.setAttribute('color',new THREE.Float32BufferAttribute(this.colors,3));
    geometry.computeVertexNormals();
    geometry.computeBoundingSphere();
    const mesh=new THREE.Mesh(geometry,material);
    mesh.name=name;
    mesh.receiveShadow=true;
    mesh.castShadow=true;
    group.add(mesh);
  }
}

const tau=Math.PI*2;
const DEG=Math.PI/180;
const OXIDE=[.391,.111,.048], DUST=[.488,.174,.082], SHALE=[.194,.089,.057];
const vertex=(x,y,z,c,k)=>[x,y,z,c[0]*k,c[1]*k,c[2]*k];

function spire(batch,random,x,z,bottom,r,h,c,remote=false,shard=false) {
  const n=remote||shard ? 11 : 21;
  const phase=random()*tau;
  const lean=remote?.46:.29;
  const driftX=lean*(random()*2-1), driftZ=lean*(random()*2-1);
  const narrow=random()*.47;
  const cap=.78-narrow;
  const land=Math.min(.44,2.75/h);
  const t0=land+(.6-land)*random(), t1=.70+random()*.19;
  const sides=[];
  for (let j=0;j<n;j++) {
    const a=phase+(j+random()*.33)*tau/n;
    sides.push([Math.cos(a),Math.sin(a),
      .064*Math.sin(4*a+phase)+.025*Math.cos(7*a+phase),
      .15*Math.cos(a*3-phase)+.12*Math.sin(a*2+phase)+.27*(random()-.5),
      .115*Math.sin(a+phase)+.076*Math.sin(3*a-phase)+.126*(random()-.5)]);
  }
  const toe=remote?-.43:-Math.max(.32,4.5/h);
  const waist=.71+random()*.17;
  const beds=remote||shard
    ? [[toe,1.09,.52],[.14,.98,.89],[t0,waist,.98],[t1,cap+.083,1.04],[1,cap*.74,1.26]]
    : [[toe,1.03,.49],[0,1.02,.69],[land*.69,.98,.89],[land,.94,.94],
       [t0,waist,.83],[t0+.058,waist+random()*.135,1.13],[t1,cap+.115,.72],
       [t1+.045,cap+.042+random()*.112,1.09],[.958,cap,.97],[1,cap*.65,1.24]];
  let last;
  for(const [t,width,shade] of beds) {
    const strength=remote||shard?1:smoothstep(land*.54,.57,t);
    const row=[];
    for(const [u,v,base,ridge,cut] of sides) {
      const radius=r*width*(1+base+strength*(ridge+.082*Math.sin(8*t+u*6+phase)+.114*(random()-.5)));
      const sx=x+r*t*driftX*strength+u*radius;
      const sz=z+r*t*driftZ*strength+v*radius;
      const sy=bottom+h*t*(1+strength*cut)+(.5-random())*.19;
      row.push(vertex(sx,sy,sz,c,shade*(.919+random()*.154)));
    }
    if(last)batch.stitch(last,row);
    last=row;
  }
  const lid=vertex(x+driftX*r,bottom+h*1.026,z+driftZ*r,c,1.23);
  for(let j=0;j<n;j++)batch.tri(last[j],lid,last[(j+1)%n]);
  if (remote||shard) return;
  // Fins break from the parent column along steep joints. Their feet
  // stay inside its contact patch so there are no detached obstacles.
  for(let i=0;i<6;i++){
    const a=phase+(i+random()*.53)*tau/6;
    const radius=r*(.18+random()*.126);
    const d=r*.996-radius;
    spire(batch,random,x+d*Math.cos(a),z+d*Math.sin(a),bottom,radius,
          h*(.17+random()*.58),c,false,true);
  }
}

// A freestanding wind arch over the north-west highway. The underside
// curves upward over the traffic lane. End sections overlap the two
// uprights to hide the join when the sun is low.
function arch(batch,random,u,v) {
  let last;
  for (let i=0;i<=30;i++) {
    const t=(i-15)/15;
    const d=RING+17*t;
    const lower=15.7-7.81*t*t-.75*Math.sin(3.43*t);
    const top=21.46+2.58*t+.56*Math.sin(7.35*t)+.31*Math.cos(16.81*t);
    const row=[];
    for(let j=0;j<16;j++){
      const a=tau*j/16;
      const p=Math.cos(a), q=Math.sin(a);
      const offset=4.33*Math.sign(p)*Math.pow(Math.abs(p),.59)*(1+.21*t*t)+.54*Math.sin(t*3)+.389*(random()-.5);
      const y=(lower+top)*.5+(top-lower)*.5*Math.sign(q)*Math.pow(Math.abs(q),.64)+(random()-.5)*.58;
      row.push(vertex(u*d-v*offset,y,v*d+u*offset,OXIDE,.916+q*.255+random()*.122));
    }
    if(last)batch.stitch(last,row);
    last=row;
  }
}

// Sun shadows cover just the active area. Bake the narrow belt of
// darkened, coarse material under each outcrop into the existing grid.
function talus(scene,ground,rocks,batch) {
  const terrain=scene.getObjectByName('terrain');
  const attrs=terrain?.geometry.attributes;
  const rand=mulberry32(0x716c4d3);
  for (const {x,z,r} of rocks) {
    if (attrs) {
      const {position:pos,color:rgb}=attrs;
      const xMin=Math.floor(groundIndex(x-r-6)), xMax=Math.ceil(groundIndex(x+r+6));
      const zMin=Math.floor(groundIndex(z-r-6)), zMax=Math.ceil(groundIndex(z+r+6));
      for(let j=zMin;j<=zMax;j++) for(let i=xMin;i<=xMax;i++) {
        const k=j*(TERRAIN.seg+1)+i;
        const d=Math.hypot(pos.getX(k)-x,pos.getZ(k)-z)-r;
        const amount=(1-smoothstep(-1,5.8,d))*.65;
        rgb.setXYZ(k,rgb.getX(k)*(1-amount),rgb.getY(k)*(1-amount*.85),rgb.getZ(k)*(1-amount*.63));
      }
    }
    for(let j=0;j<36;j++) {
      const a=rand()*tau, d=r+.2+3.3*rand()**2;
      const sx=x+Math.cos(a)*d,sz=z+Math.sin(a)*d;
      if (frontierDistance(sx,sz)<6.88) continue;
      const bottom=ground(sx,sz)-.043;
      const length=.16+.4*rand(), width=length*(.51+rand()*.41);
      const height=length*(.36+rand()*.29);
      const row=[],top=[];
      const yaw=rand()*tau;
      const c=rand()>.52?SHALE:OXIDE;
      for(let i=0;i<5;i++) {
        const th=i*tau/5+yaw;
        const dx=length*Math.sin(th),dz=width*Math.cos(th);
        row.push(vertex(sx+dx,bottom-height,sz-dz,c,.38));
        top.push(vertex(sx+dx*.86,bottom+height*(.36+rand()*.52),sz-dz*.81,c,.83));
      }
      batch.stitch(row,top);
      const apex=vertex(sx+length*.28,bottom+height,sz,c,1.03);
      for(let i=0;i<5;i++) batch.tri(top[i],apex,top[(i+1)%5]);
    }
  }
  if (attrs) attrs.color.needsUpdate=true;
}

export function addEscarpments(scene,ground,avoid) {
  const group=new THREE.Group();
  group.name='frontier-escarpments';
  const material=sandstoneMaterial();
  const random=mulberry32(0xbe81da);
  const rocks=[];
  const near=new Beds();
  function pillar(degrees,d,r,h,color) {
    const x=Math.cos(degrees*DEG)*d,z=Math.sin(degrees*DEG)*d;
    const pad=r+6;
    if (frontierDistance(x,z)<pad+2 || d+r>230) return false;
    if (SITES.some(p=>Math.hypot(x-p.x,z-p.z)<pad+24) ||
        PODS.some(p=>Math.hypot(x-p.x,z-p.z)<pad+15)) return false;
    if (avoid.some(p=>Math.hypot(x-p.x,z-p.z)<pad+p.r) ||
        rocks.some(p=>Math.hypot(x-p.x,z-p.z)<pad+p.r)) return false;
    const y=ground(x,z);
    spire(near,random,x,z,y,r,h,color);
    rocks.push({x,z,r,prop:'frontier:rock-'+rocks.length,zone:'frontier'});
    return true;
  }
  const bearing=-140;
  const left=pillar(bearing,RING-17,7.26,24.5,OXIDE);
  const right=pillar(bearing,RING+17,7.92,28.2,OXIDE);
  if (left&&right) arch(near,random,Math.cos(bearing*DEG),Math.sin(bearing*DEG));
  for (const [angle,d,r,h,c] of [
    [-147,150,8.6,22,OXIDE],[-145,199,6.7,19,DUST],[-130,150,9,16,SHALE],
    [-129,201,8.2,25,OXIDE],[-120,151,6.1,11,DUST],[-118,203,8.1,21,SHALE],
    [-152,219,7.4,13,DUST],[-154,145,6.9,13,DUST],[-163,134,5.9,9,OXIDE],
    [-54,205,4,13,SHALE],[-49,199,5.1,19,SHALE],[-44,197,3.1,8,DUST],
    [-45,139,6.3,18,SHALE],[-52,143,4.4,14,SHALE],[-60,144,3.8,7,SHALE],
    [115,141,7,11,OXIDE],[125,133,6,5,SHALE],[132,143,6.2,13,OXIDE],
    [145,146,7.1,11,OXIDE],[152,205,5.4,16,DUST],[159,203,5.2,11,OXIDE],
    [61,215,5.5,8,DUST],[68,224,4.4,4.5,DUST],[30,144,4.7,6.1,DUST],
  ]) pillar(angle,d,r,h,c);
  talus(scene,ground,rocks,near);
  near.draw(group,material,'ring-canyons');

  // Distant, broken massifs. Each sector culls as a batch, and each
  // footprint is outside the drive limit even on the tallest formations.
  for(let region=0;region<8;region++){
    const beds=new Beds();
    const centre=region*45+20;
    const count=[2,2,4,6,4,6,5,3][region];
    for(let i=0;i<count;i++){
      const angle=centre+(random()-.5)*39;
      const r=6+random()*10;
      const height=14+random()*23+(region===5?12:0);
      const color=region===6||region===7?SHALE:region<=1?DUST:OXIDE;
      for(let j=0;j<5;j++){
        const phi=(angle+(j-2)*(1.8+random()*1.66))*DEG;
        const distance=261+random()*5;
        const x=Math.cos(phi)*distance,z=Math.sin(phi)*distance;
        if (Math.abs(x-30)<r+12) continue;
        spire(beds,random,x,z,-1,r*(1-.18*Math.abs(j-2)),
          height*(1-.18*Math.abs(j-2))*(.82+random()*.32),color,true);
      }
    }
    beds.draw(group,material,'rim-beds-'+region);
  }
  scene.add(group);
  return rocks;
}

