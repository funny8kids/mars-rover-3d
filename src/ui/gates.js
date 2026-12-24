import {ghostSkin,timingCurtain} from '../fx/feedback.js';
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import { platformAt } from '../vehicle/physics.js';

// Reuse a pair of gates as the route advances. The far gate is a subdued
// outline so a driver can read the next turn before crossing the near one.
export function createGates(scene,base,rover) {
  const curtain=timingCurtain();
  const gates=[0,1].map(index=>{
    const group=new THREE.Group();
    const dark=new THREE.MeshStandardMaterial({color:0x172c35,metalness:.45,roughness:.4});
    const hot=new THREE.MeshBasicMaterial({color:index?0x97c7c2:0xff9c1a});
    const light=new THREE.MeshBasicMaterial({color:index?0x60878c:0xfff6cd});
    const bar=(x,y,w,h,material,angle=0,z=0)=>{
      const edge=Math.min(.09,Math.min(w,h)*.18);
      const part=new THREE.Mesh(new RoundedBoxGeometry(w,h,.23,edge,2),material);
      part.position.set(x,y,z);part.rotation.z=angle;group.add(part);
    };
    for(const s of [-1,1]){
      bar(s*5.8,2.25,.45,6,dark);
      bar(s*5.8,2.25,.25,5.8,hot,0,-.1);
      bar(5*s,5.9,.42,2.45,hot,s*.78);
      bar(s*5.8,.6,.84,1.5,dark);
      for(let y=1.6;y<4.6;y+=1.1) bar(s*5.8,y,.55,.22,light,s*.32,-.18);
      for(let x=1;x<4;x+=1.15) bar(x*s,6.68,.68,.16,light,s*.45,-.14);
    }
    bar(0,6.7,8.7,.55,dark);
    bar(0,6.45,8.7,.15,hot);
    if(!index)group.add(curtain);
    group.visible=false;scene.add(group);return group;
  });
  const ghost=new THREE.Group(), mat=ghostSkin();
  // Share the player's geometry; only the record's pose is animated.
  function useVehicle(rover){
    ghost.clear();
    rover.group.updateMatrixWorld(true);
    const inv=rover.group.matrixWorld.clone().invert();
    rover.group.traverseVisible(o=>{
      if(!o.isMesh || o.material.transparent || o.material.isShaderMaterial) return;
      const m=new THREE.Mesh(o.geometry,mat);
      m.matrix.multiplyMatrices(inv,o.matrixWorld);
      m.matrixAutoUpdate=false;ghost.add(m);
    });
  }
  useVehicle(rover);
  ghost.visible=false;scene.add(ghost);
  function apply(race,pose){
    curtain.material.uniforms.t.value=mat.uniforms.t.value=race.t||0;
    for(let j=0;j<gates.length;j++){
      const g=gates[j], index=race.idx+j, p=race.gates[index];
      g.visible=race.active && !!p;
      if(g.visible){
        const prev=index?race.gates[index-1]:{x:race.route.start[0],z:race.route.start[1]};
        g.position.set(p.x,platformAt(base.colliders,p.x,p.z),p.z);
        g.rotation.y=Math.atan2(p.x-prev.x,p.z-prev.z);
      }
    }
    ghost.visible=race.active && !!pose;
    if(ghost.visible){
      ghost.position.set(pose.x,platformAt(base.colliders,pose.x,pose.z)+.12,pose.z);
      ghost.rotation.y=pose.yaw;
    }
  }
  return {apply,gates,useVehicle};
}

