import * as THREE from 'three';
import {loadModel,cloneModel} from './assets.js';
import {LANDMARKS} from './frontierPlan.js';
import {surfaceAt} from './height.js';

// Remote landmarks are authored assets placed on graded hardstands. They are deliberately
// separate from the four service stations, so their silhouette enlarges the region without
// changing the station interaction rules.
export async function createFrontierLandmarks(scene,base){
  const group=new THREE.Group();group.name='Outer ring landmarks';group.userData.rsbNoMerge=1;
  for(const spec of LANDMARKS){
    const source=await loadModel(spec.asset);
    if(!source)continue;
    const node=cloneModel(source);
    node.name=`landmark_${spec.id}`;
    node.position.set(spec.x,surfaceAt(spec.x,spec.z),spec.z);
    node.rotation.y=spec.heading;
    node.scale.setScalar(spec.scale);
    node.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;}});
    group.add(node);
    base.colliders.push({x:spec.x,z:spec.z,r:spec.r,top:surfaceAt(spec.x,spec.z)+spec.top,prop:`landmark:${spec.id}`,zone:'frontier'});
  }
  scene.add(group);
  return {group,update(){}};
}
