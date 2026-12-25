import * as THREE from 'three';
import {RING,LANES,SITES} from './frontierPlan.js';
import {surfaceAt} from './height.js';
import {siteColor} from '../frontier.js';

// Inset solar studs keep the edge readable at night without a fence across the desert.
export function createMarkers(scene){
  const group=new THREE.Group();group.name='Rift guide lights';scene.add(group);
  const info=[];
  function stud(x,z,angle,idx){
    info.push([x,surfaceAt(x,z),z,angle,idx]);
  }
  for(let k=0;k<112;k++){
    const th=k*Math.PI/56;
    for(const r of [RING-5.45,RING+5.45]){
      const x=-Math.sin(th)*r,z=-Math.cos(th)*r;
      if(Math.abs(Math.abs(x)-30)<7||Math.abs(Math.abs(z)-30)<7)continue;
      stud(x,z,th,Math.round(-k/28+4)%4);
    }
  }
  for(const line of LANES)for(const side of [-1,1])for(const sign of [-1,1]){
    for(let d=106;d<167;d+=10){
      stud(line+side*5.45,d*sign,Math.PI/2,sign>0?2:0);
      stud(d*sign,line+side*5.45,0,sign>0?1:3);
    }
  }
  const pose=new THREE.Object3D();
  const insert=(w,h,d,y,mat,colored)=>{
    // RETAINED RUNTIME PRIMITIVE — tiny route studs are instanced for low draw cost.
    const m=new THREE.InstancedMesh(new THREE.BoxGeometry(w,h,d),mat,info.length);
    info.forEach(([x,f,z,a,j],i)=>{
      pose.position.set(x,f+y,z);pose.rotation.y=a;
      pose.updateMatrix();m.setMatrixAt(i,pose.matrix);
      if(colored)m.setColorAt(i,new THREE.Color(siteColor[j]));
    });
    group.add(m);
  };
  insert(.88,.078,.23,.026,new THREE.MeshStandardMaterial({color:0x243039,metalness:.35,roughness:.6}),false);
  const lenses=new THREE.MeshBasicMaterial();
  insert(.65,.044,.168,.075,lenses,true);
  for(const [i,p] of SITES.entries()){
    const tile=document.createElement('canvas');tile.width=768;tile.height=320;
    const c=tile.getContext('2d');
    c.fillStyle='#102432ad';c.fillRect(0,0,768,320);
    c.fillStyle=siteColor[i];
    for(const side of [0,1]){
      c.save();
      if(side){c.translate(768,320);c.rotate(Math.PI);}
      c.fillRect(0,0,768,8);c.fillRect(0,0,8,70);c.fillRect(760,0,8,70);
      c.font='900 104px Arial';c.textAlign='center';c.fillText(p.id+'–0'+(i+1),384,130);
      for(let j=0;j<4;j++)for(const dx of [24,591]){
        const x=dx+j*36;
        c.beginPath();c.moveTo(x,40);c.lineTo(x+20,40);c.lineTo(x+41,127);c.lineTo(x+21,127);c.fill();
      }
      c.restore();
    }
    const map=new THREE.CanvasTexture(tile);map.colorSpace=THREE.SRGBColorSpace;map.anisotropy=8;
    // RETAINED RUNTIME PRIMITIVE — station marker is a ground-facing printed sign.
    const m=new THREE.Mesh(new THREE.PlaneGeometry(9.4,4),new THREE.MeshBasicMaterial({map,opacity:.86,transparent:true,depthWrite:false}));
    m.geometry.rotateX(-Math.PI/2);m.rotation.y=-i*Math.PI/2;
    m.position.set(p.x,surfaceAt(p.x,p.z)+.017,p.z);group.add(m);
  }
  return {group,update(night){lenses.color.setScalar(.83+2.25*night);}};
}
