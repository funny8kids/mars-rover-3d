import * as THREE from 'three';
import {depots,bayColors} from '../dispatch.js';
import {tr,read,write} from '../expedition.js';
import {platformAt} from '../vehicle/physics.js';


const key='rsb.passport';
let mask=Number(read(key,0))&15;
export const stamps=()=>depots.map((s,i)=>mask&(1<<i)?s.id:'·').join(' ');
export function stamp(index,unlock){
  if(mask&(1<<index))return null;
  mask|=1<<index;
  write(key,mask);
  if(mask===15)return {award:unlock(6)};
  return {progress:tr('站点印章  ','Stamped  ')+stamps()};
}

// Conform each parking stencil to the same roadway as the suspension.
export function createBays(scene,base){
  const group=new THREE.Group();group.name='Express bays';scene.add(group);
  for(const [i,p] of depots.entries()){
    const canvas=document.createElement('canvas');
    canvas.width=1024;canvas.height=512;
    const c=canvas.getContext('2d'),color=bayColors[i];
    c.fillStyle='#15222c99';c.fillRect(0,0,1024,512);
    c.fillStyle=color;
    for(const side of [0,1]){
      c.save();if(side){c.translate(1024,512);c.rotate(Math.PI);}
      c.fillRect(0,0,1024,10);c.fillRect(0,0,13,95);c.fillRect(1011,0,13,95);
      for(let x=22;x<985;x+=60){
        c.beginPath();c.moveTo(x,17);c.lineTo(x+32,17);c.lineTo(x+51,40);c.lineTo(x+19,40);c.fill();
      }
      c.fillRect(23,174,104,164);
      c.font='900 128px Arial';c.fillStyle='#182631';
      c.textBaseline='middle';c.textAlign='center';c.fillText(p.id,75,268);
      c.restore();
    }
    c.globalAlpha=.5;c.fillStyle='#ecf4ea';c.font='900 133px Arial';
    c.textAlign='center';c.fillText('PIT  0'+(i+1),512,302);
    const map=new THREE.CanvasTexture(canvas);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=8;
    // RETAINED RUNTIME PRIMITIVE — parking stencil is a deformable decal over the road mesh.
    const geo=new THREE.PlaneGeometry(8,4,20,10);
    geo.rotateX(-Math.PI/2);if(i%2)geo.rotateY(Math.PI/2);
    const xyz=geo.attributes.position;
    for(let n=0;n<xyz.count;n++)xyz.setY(n,platformAt(base.colliders,p.x+xyz.getX(n),p.z+xyz.getZ(n))+.023);
    const mesh=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({map,transparent:true,opacity:.82,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}));
    mesh.position.set(p.x,0,p.z);mesh.renderOrder=-1;group.add(mesh);
  }
  let at=-1,t=0;
  function step(dt,car,enabled,onStop){
    const bay=enabled?depots.findIndex(({x,z},i)=>{
      const dx=Math.abs(car.x-x),dz=Math.abs(car.z-z);
      return i%2?dz<4.4&&dx<2.55:dx<4.4&&dz<2.55;
    }):-1;
    if(bay!==at){at=bay;t=0;}
    if(at<0)return '';
    if(t<1){
      t=car.speed<1.4?t+dt:0;
      if(t>=1)onStop(at);
      else return tr('空格刹停 · 补给与盖章 ','Space to stop · Resupply ')+Math.floor(100*t)+'%';
    }
    return '';
  }
  return {group,step};
}
