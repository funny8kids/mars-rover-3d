import * as THREE from 'three';
import { loadModel, cloneMaterials, findByName } from './assets.js';
import { surfaceAt } from './height.js';

// Dimensions and pivot names are authored together in sol_outposts.py.
// +Z points toward the city. Signs occupy the matching metal recesses.
const STATIONS = {
  N: { color:'#70caff', label:['深空天文台','Observatory'], height:3.42, front:4.61, top:19 },
  E: { color:'#67eeba', label:['风力发电站','Wind farm'],   height:3.44, front:4.61, top:30 },
  S: { color:'#ffbd43', label:['深井矿场','Mine lift'],    height:11.526,front:4.266,top:17.3 },
  W: { color:'#ff795a', label:['救援机库','Rescue hangar'],height:6.893,front:3.871,top:8 },
};
const tau = Math.PI * 2;

function lettering(site, spec, side) {
  const cv = document.createElement('canvas');
  cv.width = side ? 192 : 1408;
  cv.height = 192;
  const c = cv.getContext('2d');
  c.fillStyle='#0c1d29';
  c.fillRect(0,0,cv.width,192);
  c.fillStyle=spec.color;
  c.fillRect(5,5,182,182);
  c.textAlign='center';
  c.textBaseline='middle';
  c.font='900 147px Arial, sans-serif';
  c.fillStyle='#0c1d29';
  c.fillText(site.id,96,106);
  if (!side) {
    const [cn,en] = site.name || spec.label;
    c.fillStyle='#fcf7eb';
    c.font='900 109px Arial, sans-serif';
    c.fillText(en.toUpperCase(),569,105,688);
    c.fillStyle=spec.color;
    c.fillRect(927,26,5,140);
    c.fillStyle='#fff9ed';
    c.font='700 89px "Microsoft YaHei", "Noto Sans SC", sans-serif';
    c.fillText(cn,1166,99,422);
  }
  const map=new THREE.CanvasTexture(cv);
  map.colorSpace=THREE.SRGBColorSpace;
  map.anisotropy=4;
  return new THREE.MeshBasicMaterial({map});
}

function lightboxes(node, site, spec) {
  const face = lettering(site,spec,false);
  const end = lettering(site,spec,true);
  // RETAINED RUNTIME PRIMITIVE — station lettering is a material panel fitted to the GLB recess.
  const fascia = new THREE.Mesh(new THREE.PlaneGeometry(9.31,1.27),face);
  fascia.name = site.id + '_sign';
  fascia.position.set(0,spec.height,spec.front+.092);
  node.add(fascia);
  // RETAINED RUNTIME PRIMITIVE — side station identifiers use two mirrored plates.
  const plate = new THREE.PlaneGeometry(1.492,1.492);
  for (const s of [-1,1]) {
    const side = new THREE.Mesh(plate,end);
    side.rotation.y = s*Math.PI/2;
    side.position.set(s*10.15,2.975,4.109);
    node.add(side);
  }
  return [face,end];
}

// The plinth has bevelled corners. Cover the occupied ground with overlapping
// circles in two staggered rows, leaving the road and both shoulders free.
function foundation(base, site, node, spec) {
  const sin = Math.sin(node.rotation.y), cos = Math.cos(node.rotation.y);
  const add = (dx,dz,r) => {
    const x=node.position.x+dx*cos+dz*sin;
    const z=node.position.z-dx*sin+dz*cos;
    base.colliders.push({x,z,r,top:node.position.y+spec.top,
      prop:'frontier:'+site.id,zone:'frontier'});
  };
  for (let j=-3;j<=3;j++) {
    add(j*2.748,2.8,2.632);
    add(j*2.42,-1.93,2.762);
  }
  for (const s of [-1,1]) add(s*8.763,.164,2.109);
}

// Local ambient occlusion from the parked aircraft, even in the shade of
// the hangar. Wheel patches are anchored to the four contact points.
function addLandingShadow(node) {
  // RETAINED RUNTIME PRIMITIVE — contact shadow is a shaped decal under the landing deck.
  const deck=new THREE.PlaneGeometry(13.32,8.74);
  deck.rotateX(-Math.PI/2).translate(0,.557,.668);
  const mat=new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,
    vertexShader:`
      varying vec2 deckPos;
      void main(){
        deckPos=position.xz;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec2 deckPos;
      float patchAt(vec2 point, vec2 size) {
        vec2 p=(vec2(abs(deckPos.x),deckPos.y)-point)/size;
        return 1.-smoothstep(.08,1.,dot(p,p));
      }
      void main(){
        float a=.51*patchAt(vec2(0.,1.),vec2(2.25,4.05))
               +.34*patchAt(vec2(4.604,.516),vec2(2.04))
               +.18*patchAt(vec2(2.,.05),vec2(3.,1.95))
               +.56*patchAt(vec2(1.207,2.742),vec2(.39,.51))
               +.56*patchAt(vec2(1.842,-.625),vec2(.39,.51));
        gl_FragColor=vec4(.006,.012,.019,min(.88,a));
      }`,
  });
  const shade=new THREE.Mesh(deck,mat);
  shade.name='W_undercarriage_shadow';
  node.add(shade);
}

function mechanisms(id, node) {
  const part = name => {
    const p = findByName(node,id+'_'+name);
    if (!p) throw new Error('Missing station part '+id+'_'+name);
    return p;
  };
  if (id==='N') {
    const turn=part('turn'), dish=part('dish');
    return (dt,t) => {
      turn.rotation.y=.385*Math.sin(t*.436-.57);
      dish.rotation.x=-.477-.139*Math.sin(t*.612);
    };
  }
  if (id==='E') {
    const fan=part('rotor'), left=part('helix_left'), right=part('helix_right');
    return (dt,t) => {
      fan.rotation.z=(.33+t*1.11+.18*Math.sin(t*.53))%tau;
      left.rotation.y=(t*2.39)%tau;
      right.rotation.y=(-t*2.19+.76)%tau;
    };
  }
  if (id==='S') {
    const lift=part('cage'), line=part('lines'), left=part('wheel_left'), right=part('wheel_right');
    return (dt,t) => {
      const travel=6.95*(.5-.5*Math.cos(t*.879));
      lift.position.y=.65+travel;
      line.scale.y=line.position.y-lift.position.y-2.85;
      left.rotation.z=travel/1.654;
      right.rotation.z=-left.rotation.z;
    };
  }
  const left=part('fan_left'),right=part('fan_right');
  return (dt,t) => {
    // Idle the lift fans with the landing legs firmly seated on the deck.
    left.rotation.y=t*4.1%tau;
    right.rotation.y=-t*4.1%tau;
  };
}

function wireStation(kit, group, base, site, index) {
  const spec=STATIONS[site.id];
  const node=findByName(kit,'station_'+site.id).clone();
  const radius=Math.hypot(site.x,site.z);
  const x=site.x*(1+13.5/radius),z=site.z*(1+13.5/radius);
  // The loader centres whole prop libraries. Reset each station at its
  // authored pivot before positioning it independently on the graded apron.
  node.position.set(x,surfaceAt(x,z),z);
  node.rotation.y=Math.atan2(-site.x,-site.z);
  group.add(node);
  foundation(base,site,node,spec);
  const lights={};
  const emissive = (_,mats) => mats.some(m => /^post_(power|room|warning)$/.test(m.name));
  for (const m of cloneMaterials(node,emissive).values()) {
    lights[m.name.replace('post_','')]=m;
  }
  if (site.id==='W') addLandingShadow(node);
  const signs=lightboxes(node,site,spec);
  const animate=mechanisms(site.id,node);
  const live=new THREE.Color(0x53ffe3);
  const standby=new THREE.Color(0xff8f2f);
  let power=0, motion=0;
  return (dt,time,night,mask) => {
    const enabled=(mask & (1<<index))!==0;
    const target=enabled?1:0;
    power += (target-power)*(1-Math.exp(-dt*3.35));
    motion += dt*power;
    animate(dt,motion);
    const flash=Math.pow(Math.max(0,Math.cos(time*2.914+index*1.107)),12);
    lights.warning.emissiveIntensity=.166+flash*(1.81+.66*night);
    lights.room.emissiveIntensity=.012+power*(.26+night*.98);
    lights.room.color.setScalar(.066+.76*power);
    lights.power.color.copy(standby).lerp(live,power);
    lights.power.emissive.copy(lights.power.color);
    lights.power.emissiveIntensity=.12+power*(.77+night*1.496)+.13*flash;
    for (const sign of signs) sign.color.setScalar(.643+.26*power+night*(.046+.31*power));
  };
}

export async function createOutposts(scene,base,sites) {
  const kit=await loadModel('sol_outposts');
  const group=new THREE.Group();
  group.name='Outer ring stations';
  group.userData.rsbNoMerge=1;
  const stations=sites.map((site,i)=>wireStation(kit,group,base,site,i));
  scene.add(group);
  function update(dt,time,nightF=0,mask=0) {
    for (const step of stations) step(dt,time,nightF,mask);
  }
  update(0,0);
  return {group,update};
}

