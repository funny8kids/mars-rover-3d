import {boundary} from '../fx/feedback.js';
import * as THREE from 'three';
import {RIM} from '../config.js';
import {SITES,RING,LANES} from '../world/frontierPlan.js';
import { STREETS } from '../world/plan.js';
import { BODY_R, platformAt } from '../vehicle/physics.js';

const mid=Math.ceil(RIM.face)+3, N=2*mid+1, len=N*N;
const idx = (x,z) => (Math.round(z)+mid)*N+Math.round(x)+mid;
const point = i => ({x:i%N-mid,z:Math.floor(i/N)-mid});
export const dist = (p,q) => Math.hypot(q.x-p.x,q.z-p.z);

// One-metre clearance field, in rover-centre coordinates. Pad posts and
// newly uncovered outcrops must block the projected route too.
export function makeField(colliders) {
  const gap = new Float32Array(len).fill(5);
  for(const c of colliders) {
    if(c.floor !== undefined) continue;
    const r = c.r+BODY_R, d = r+4;
    for(let z=Math.max(-mid,Math.ceil(c.z-d));z<=Math.min(mid,c.z+d);z++)
      for(let x=Math.max(-mid,Math.ceil(c.x-d));x<=Math.min(mid,c.x+d);x++){
        const i=idx(x,z);
        gap[i]=Math.min(gap[i],Math.sqrt((x-c.x)**2+(z-c.z)**2)-r);
      }
  }
  return gap;
}

// Solve once from the destination, then sample downhill as the car moves.
// The cost of clipping a corner is deliberately higher than following a road.
export function solve(field,target,radius) {
  const cost=new Float32Array(len).fill(Infinity), next=new Int32Array(len).fill(-1);
  const heap=[], key=i=>cost[i];
  function push(i) {
    let k=heap.length;
    while(k>0){
      const p=(k-1)>>1;
      if(key(heap[p])<=key(i)) break;
      heap[k]=heap[p]; k=p;
    }
    heap[k]=i;
  }
  function pop(){
    const result=heap[0], last=heap.pop();
    if(!heap.length) return result;
    let k=0;
    while(k*2+1<heap.length){
      let c=k*2+1;
      if(c+1<heap.length && key(heap[c+1])<key(heap[c])) c++;
      if(key(last)<=key(heap[c])) break;
      heap[k]=heap[c]; k=c;
    }
    heap[k]=last;
    return result;
  }
  const size=Math.ceil(radius);
  for(let x=-size;x<=size;x++) for(let z=-size;z<=size;z++){
    const i=idx(target.x+x,target.z+z);
    if(field[i]>.08 && dist(point(i),target)<radius-.3){
      cost[i]=dist(point(i),target)*.72+Math.max(0,1.5-field[i]);push(i);
    }
  }
  const done=new Uint8Array(len);
  const steps=[1,-1,N,-N,N+1,N-1,1-N,-N-1];
  // Expand only until the player's cell has a settled cost. Keep the
  // frontier for departures from the route and avoid a full map flood per gate.
  function reach(want){
  while(heap.length&&!done[want]){
    const i=pop();
    if(done[i]) continue;
    done[i]=1;
    if(i<N || i>=len-N || i%N===0 || i%N===N-1) continue;
    for(let k=0;k<8;k++){
      const j=i+steps[k];
      if(done[j] || field[j]<.05) continue;
      if(k>3 && (field[i+Math.sign(steps[k])*N]<0 || field[i+steps[k]-Math.sign(steps[k])*N]<0)) continue;
      const price = cost[i]+(k<4?1:1.4142)*(1+Math.max(0,2.5-field[j])**2*.8);
      if(price<cost[j]) { cost[j]=price; next[j]=i; push(j); }
    }
  }
  }
  return function route(p) {
    if(Math.abs(p.x)>mid||Math.abs(p.z)>mid)return [];
    let i=idx(p.x,p.z);
    if(field[i]>.049)reach(i);
    if(!done[i]){
      let min=Infinity;
      for(let x=-3;x<=3;x++) for(let z=-3;z<=3;z++){
        const j=idx(p.x+x,p.z+z), d=dist(p,point(j));
        if(d<min && field[j]>.049){i=j;min=d;}
      }
    }
    if(!done[i]&&field[i]>.049)reach(i);
    const list=[{x:p.x,z:p.z}];
    while(i!==-1 && list.length<768){list.push(point(i));i=next[i];}
    return list;
  };
}

export function makeGuidance(scene,base,canvas) {
  const layer=new THREE.Group(); scene.add(layer);
  const mint=0x54ffdc;
  const shape=new THREE.Shape();
  shape.moveTo(-.86,-.54); shape.lineTo(0,.04); shape.lineTo(.86,-.54);
  shape.lineTo(.86,-.13); shape.lineTo(0,.55); shape.lineTo(-.86,-.13);
  // RETAINED RUNTIME PRIMITIVE — the guidance chevron is a HUD-aligned decal shape.
  const chevron=new THREE.ShapeGeometry(shape);
  chevron.rotateX(-Math.PI/2); chevron.rotateY(Math.PI);
  const mat=new THREE.MeshBasicMaterial({color:mint,transparent:true,depthWrite:false,opacity:.8,side:THREE.DoubleSide});
  const marks=new THREE.InstancedMesh(chevron,mat,22);
  marks.frustumCulled=false;
  layer.add(marks);
  const pose=new THREE.Object3D();
  const ring=boundary();
  layer.add(ring);
  const point3=new THREE.Vector3(), flag=document.getElementById('beacon');
  const W=320; canvas.width=canvas.height=W;
  const ctx=canvas.getContext('2d');
  const half=mid+70;
  const tile=document.createElement('canvas');tile.width=tile.height=4*half;
  const bg=tile.getContext('2d');
  bg.translate(2*half,2*half);bg.scale(2,2);
  bg.fillStyle='#091621';bg.fillRect(-half,-half,half*2,half*2);
  bg.strokeStyle='#1d3441';bg.lineWidth=.55;
  for(let k=-mid;k<=mid;k+=10){bg.beginPath();bg.moveTo(k,-mid);bg.lineTo(k,mid);bg.moveTo(-mid,k);bg.lineTo(mid,k);bg.stroke();}
  bg.strokeStyle='#435962';bg.lineWidth=9;
  for(const s of STREETS){bg.beginPath();bg.moveTo(...s.a);bg.lineTo(...s.b);bg.stroke();}
  bg.beginPath();bg.arc(0,0,RING,0,Math.PI*2);bg.stroke();
  const end=Math.sqrt(RING*RING-30*30);
  for(const v of LANES){
    bg.beginPath();bg.moveTo(-end,v);bg.lineTo(end,v);
    bg.moveTo(v,-end);bg.lineTo(v,end);bg.stroke();
  }
  for(const p of SITES){
    bg.fillStyle='#70edd3';bg.fillRect(p.x-2.6,p.z-2.6,5.2,5.2);
  }
  bg.fillStyle='#654e45';
  for(const c of base.colliders) if(c.floor===undefined){bg.beginPath();bg.arc(c.x,c.z,c.r,0,7);bg.fill();}
  const dot=(x,z,r,color)=>{ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,z,r,0,7);ctx.fill();};
  let field,version='',route,previous='',last=-1;
  function drawMap(p,target,pts,race){
    ctx.save();ctx.translate(W/2,W/2);
    ctx.scale(2.45,2.45);
    ctx.rotate(Math.PI+p.yaw);
    ctx.translate(-p.x,-p.z);
    ctx.drawImage(tile,-half,-half,2*half,2*half);
    for(const s of base.gridRigs) dot(s.x,s.z,1.95,s.online?'#71e6c8':'#fca75f');
    if(pts.length>1){
      ctx.beginPath(); for(const pt of pts)ctx.lineTo(pt.x,pt.z);
      ctx.lineWidth=1.6;ctx.strokeStyle=race?'#ffc868':'#71ffe0';ctx.stroke();
    }
    if(target){
      const f=Math.min(1,56/Math.max(1,dist(p,target)));
      const x=p.x+(target.x-p.x)*f,z=p.z+(target.z-p.z)*f;
      dot(x,z,4,'#fff');dot(x,z,2.7,'#ee6a30');
    }
    ctx.restore();
    ctx.save();ctx.translate(160,160);ctx.beginPath();
    ctx.moveTo(0,-19);ctx.lineTo(14,14);ctx.lineTo(0,9);ctx.lineTo(-14,14);ctx.closePath();
    ctx.fillStyle='white';ctx.lineWidth=5;ctx.strokeStyle='#091621';ctx.stroke();ctx.fill();ctx.restore();
  }
  function update({phys:p,target,radius,camera,time,blind,hide,racing,cargo,assist}) {
    canvas.hidden=hide;
    layer.visible=!hide && !!target && !blind;
    flag.hidden=!layer.visible;
    if(hide) return;
    if(!layer.visible) target=null;
    const sig=base.samples.map(s=>+s.wallUp).join('');
    if(sig!==version||!field){field=makeField(base.colliders);version=sig;previous='';}
    const id=target && [target.x,target.z,radius].join(',');
    if(target && id!==previous){route=solve(field,target,radius);previous=id;}
    const pts=target?route(p):[];
    if(time-last>1/24 || last<0){drawMap(p,target,pts,racing);last=time;}
    if(!target) return;
    const d=dist(p,target);
    const color=racing?0xffb232:mint;
    mat.color.setHex(color);ring.material.uniforms.tint.value.setHex(color);
    ring.position.set(target.x,platformAt(base.colliders,target.x,target.z)+.22,target.z);
    ring.scale.setScalar(radius);
    ring.visible=!racing||cargo;
    ring.material.uniforms.time.value=time;
    let n=0, sum=0;
    for(let i=1;assist && i<pts.length-1 && n<22;i++){
      const q=pts[i], a=pts[Math.max(0,i-2)], b=pts[Math.min(pts.length-1,i+3)];
      sum+=dist(pts[i-1],q);
      if(sum<4.4 || dist(p,q)<4 || d<radius) continue;
      sum=0;
      pose.position.set(q.x,platformAt(base.colliders,q.x,q.z)+.19,q.z);
      pose.rotation.y=Math.atan2(b.x-a.x,b.z-a.z);
      pose.scale.setScalar(Math.min(1.4,.75+dist(p,q)*.014));
      pose.updateMatrix(); marks.setMatrixAt(n++,pose.matrix);
    }
    marks.count=n;marks.instanceMatrix.needsUpdate=true;
    if(d<radius+.3){flag.hidden=true;return;}
    point3.set(target.x,ring.position.y+(racing?5:4.3),target.z).project(camera);
    const back=point3.z>1;
    const x=back?(point3.x>0?-1:1):point3.x;
    const y=back?.04:Math.min(.5,Math.max(-.04,point3.y));
    flag.style.left=(50+Math.max(-43,Math.min(43,x*50)))+'%';
    flag.style.top=(50-y*50)+'%';
    flag.textContent=(x<-.86?'◀  ':'')+Math.round(d)+' m'+(x>.86?'  ▶':'');
    flag.classList.toggle('edge',Math.abs(x)>.86);
  }
  return {update,path:p=>route?.(p) || [],layer};
}


