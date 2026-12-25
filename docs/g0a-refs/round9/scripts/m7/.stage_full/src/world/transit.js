import * as THREE from 'three';
import {surfaceAt} from './height.js';

// East Avenue. Span the entire playable crater from two outlying transfer
// halls. No feet, guides or counterweights stand in the driving area.
const LINE_X = 30;
const RAIL = 14.6;
const PIER = 249;
const STOP = PIER + 11;
const LENGTH = (PIER + 32) * 2;
const sides = [-1, 1];
const ivory = 0xddd9ca, silver = 0x949da0, dark = 0x273237;
const ink = 0x101f26, safety = 0xe75a1f, steel = 0x5e6c71;
const ice = 0x75ebff, amber = 0xffab4c;

// Build the frames directly into a few vertex-colour buffers. Faces own
// their normals so the bevels and the flat aluminium panels stay distinct.
class Batch {
  positions = [];
  indices = [];
  colours = [];
  tint = new THREE.Color();
  face(colour, points) {
    const index = this.positions.length / 3;
    this.tint.set(colour);
    for (const p of points) {
      this.positions.push(...p);
      this.colours.push(this.tint.r, this.tint.g, this.tint.b);
    }
    for (let k=2; k<points.length; ++k) this.indices.push(index,index+k-1,index+k);
  }
  join(colour, rings) {
    const first = rings[0], n = first.length;
    this.face(colour,first.slice().reverse());
    for(let j=1;j<rings.length;++j) {
      const a=rings[j-1], b=rings[j];
      for(let i=0;i<n;++i) {
        const k=(i+1)%n;
        this.face(colour,[a[i],a[k],b[k],b[i]]);
      }
    }
    this.face(colour,rings.at(-1));
  }
  // Each station is [z, centre height, width, height, corner bevel].
  shell(colour, stations, x=0) {
    this.join(colour,stations.map(([z,y,w,h,r=0])=>{
      const a=w/2, b=h/2;
      const verts = r ? [[-a+r,-b],[a-r,-b],[a,-b+r],[a,b-r],[a-r,b],[-a+r,b],[-a,b-r],[-a,-b+r]]
        : [[-a,-b],[a,-b],[a,b],[-a,b]];
      return verts.map(([u,v])=>[u+x,v+y,z]);
    }));
  }
  box(colour,x,y,z,w,h,d,r=0) {
    this.shell(colour,[[z-d/2,y,w,h,r],[z+d/2,y,w,h,r]],x);
  }
  beam(colour,p,q,w,h=w) {
    const n=new THREE.Vector3().fromArray(q).sub(new THREE.Vector3().fromArray(p)).normalize();
    const u=Math.abs(n.x)>.94 ? new THREE.Vector3(0,1,0) : new THREE.Vector3(1,0,0);
    const v=new THREE.Vector3().crossVectors(n,u).normalize();
    u.crossVectors(v,n);
    this.join(colour,[p,q].map(origin=>sides.flatMap(i=>[i,-i].map(j=>{
      return new THREE.Vector3().fromArray(origin).addScaledVector(u,j*w*.5).addScaledVector(v,i*h*.5).toArray();
    }))));
  }
  drum(colour,z,y,d,r) {
    this.join(colour,sides.map(sign=>Array.from({length:20},(_,k)=>{
      const a=k*Math.PI/10;
      return [Math.cos(a)*r,y+Math.sin(a)*r,z+sign*d*.5];
    })));
  }
  mount(parent,name,material,shadow=false) {
    // RETAINED RUNTIME PRIMITIVE — transit rails are assembled from measured route vertices.
    const geo=new THREE.BufferGeometry();
    geo.setIndex(this.indices);
    geo.setAttribute('position',new THREE.Float32BufferAttribute(this.positions,3));
    geo.setAttribute('color',new THREE.Float32BufferAttribute(this.colours,3));
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
    const mesh=new THREE.Mesh(geo,material);
    mesh.name=name;
    mesh.castShadow=shadow;
    mesh.receiveShadow=!!material.isMeshStandardMaterial;
    parent.add(mesh);
    return mesh;
  }
}

function guideway(frame,lighting,signals) {
  // Composite box girder with paired running flanges and a conduit spine.
  frame.box(steel,0,.51,0,1.04,.89,LENGTH,.095);
  frame.box(dark,0,.09,0,1.43,.18,LENGTH,.05);
  frame.box(silver,0,1.02,0,1.49,.19,LENGTH,.045);
  frame.box(dark,0,1.19,0,.58,.21,LENGTH,.06);
  for(const side of sides) {
    frame.box(safety,.541*side,.73,0,.08,.145,LENGTH);
    frame.box(ink,.677*side,-.012,0,.092,.094,LENGTH);
    for(let k=-30;k<=30;++k) {
      const z=k*8;
      frame.box(dark,.61*side,.54,z,.21,.78,.39,.066);
      frame.box(silver,.62*side,.55,z,.25,.23,.51);
      lighting.box(ice,.536*side,.325,z+2.9,.065,.088,4.27);
      signals.box(amber,.752*side,.558,z,.052,.156,.402);
    }
    // Paired main cables pass over saddles at the end portals. The short
    // vertical suspenders tie to the upper flange clear of the moving trucks.
    const cablePoint=z=>[side*.94,1.92+31.4*(z/PIER)**2,z];
    let last=cablePoint(-PIER);
    for(let i=1;i<=80;++i) {
      const next=cablePoint(-PIER+i*PIER/40);
      frame.beam(steel,last,next,.147,.147);
      last=next;
    }
    for(let z=-240;z<=240;z+=8) {
      frame.beam(dark,[side*.665,1.1,z],cablePoint(z),.066,.066);
      frame.box(silver,side*.718,1.29,z,.195,.43,.225);
      frame.box(safety,side*.94,cablePoint(z)[1],z,.225,.21,.37);
    }
    for(const end of sides) {
      const z=end*PIER;
      frame.beam(steel,cablePoint(z),[side*2,1.8,(PIER+30)*end],.18);
    }
  }
  for(const end of sides) {
    const z=end*PIER;
    for(const side of sides) {
      frame.box(steel,side*4.66,-9,z,2.17,28,3.9,.34);
      frame.box(safety,side*4.66,3.62,z,2.28,1.24,4.04,.22);
      frame.box(silver,side*4.66,-8.94,z,2.89,1.72,4.58,.36);
      frame.box(ink,side*4.66,-2.67,z-1.964*end,.68,9.23,.24,.17);
      lighting.box(ice,side*4.66,-2.7,z-2.09*end,.29,8.08,.046,.102);
      frame.beam(silver,[4.66*side,4,z],[1.14*side,33.36,z],1.64,2.49);
      frame.beam(dark,[4.66*side,4,z+1.41],[1.14*side,33.36,z+1.41],.37,.26);
      lighting.box(amber,side*1.26,34.57,z,.36,.41,.38);
    }
    frame.box(silver,0,1.94,z,10.6,1.25,3.6,.31);
    frame.box(ink,0,1.92,z-1.835*end,6.3,.67,.156,.15);
    for(const s of sides) lighting.box(amber,s*1.73,1.92,z-1.932*end,1.92,.193,.073,.072);
    frame.box(dark,0,33.53,z,4.47,1.64,3.52,.28);
    frame.box(safety,0,33.93,z,4.62,.51,3.64,.12);
    // Loading platforms straddle the terminal slot rather than closing it.
    for(const side of sides) {
      frame.box(steel,side*4,-12,(PIER+16)*end,3.21,23,28,.32);
      frame.box(ivory,side*4,-2.47,(PIER+16)*end,3.27,3.91,28,.42);
      frame.box(dark,side*4,-2.21,(PIER+16)*end,3.39,1.15,28.31);
      for(let i=0;i<8;i++) lighting.box(amber,side*5.72,-2.34,(PIER+4+i*3.33)*end,.12,.49,2.69);
      frame.box(safety,side*4,.7,(PIER+16)*end,3.13,1.06,28,.23);
    }
    frame.box(dark,0,1.57,(PIER+17)*end,11.57,.52,29,.09);
    frame.box(steel,0,-2,(PIER+31)*end,11.35,7.13,2.1,.36);
  }
}

// A reversible three-section pressure freight train. Local +Z is one cab.
function rollingStock(body,windows,lights,ends) {
  for(const middle of [-10.25,0,10.25]) {
    for(const side of sides) {
      const z=middle+side*2.9;
      // The wheel carriages clasp both running flanges. The clevis below
      // the trolley carries the load down through a pair of diagonal struts.
      for(const s of sides) {
        body.box(dark,s*.828,.023,z,.231,.637,1.41,.081);
        body.box(silver,s*.951,.062,z,.069,.302,.878,.032);
        body.beam(steel,[s*.754,-.133,z],[s*.33,-.908,z],.163,.38);
        lights.box(amber,s*.986,.086,z,.039,.127,.314);
        body.box(steel,s*.854,-.135,z,.246,.071,1.23);
      }
      body.box(dark,0,-.29,z,1.79,.135,1.29);
      body.box(steel,0,-.657,z,.58,.63,.622,.12);
      body.box(safety,0,-.832,z,1.56,.166,.95,.061);
    }
    body.box(dark,0,-.97,middle,2.23,.249,8.59,.099);
  }

  for(const dir of sides) {
    const along=(colour,material,stations)=>{
      const transformed=stations.map(([z,...v])=>[z*dir,...v]);
      material.shell(colour,dir<0?transformed.reverse():transformed);
    };
    along(ivory,body,[
      [5.47,-2.54,3.22,2.88,.43],[5.75,-2.54,3.54,3.12,.54],[12.53,-2.54,3.54,3.12,.54],
      [13.51,-2.635,3.36,2.82,.52],[14.9,-2.87,2.85,1.97,.41],[15.44,-2.94,2.46,1.29,.32]
    ]);
    // Black glazing wraps beneath the sloped crown.
    along(0x1b3743,windows,[
      [6.4,-2.06,3.592,1.034,.17],[12.51,-2.06,3.592,1.034,.17],
      [13.45,-1.925,3.469,1.461,.25],[14.91,-2.323,2.923,1.142,.21],
      [15.37,-2.484,2.61,.839,.173],[15.56,-2.611,2.384,.46,.114]
    ]);
    along(safety,body,[
      [5.75,-3.04,3.59,.53,.113],[12.5,-3.04,3.59,.53,.113],
      [13.58,-3.09,3.415,.49,.105],[15.52,-3.083,2.49,.438,.087]
    ]);
    body.box(dark,0,-3.985,dir*9.68,2.38,.35,7.57,.141);
    body.box(steel,0,-4.142,dir*9.68,1.36,.155,5.13,.043);
    // Inspection covers and recessed work lights read from the road below.
    for(let k=0;k<6;k++) {
      const z=dir*(7.6+k*.818);
      body.box(dark,0,-4.209,z,1.197,.073,.693,.033);
      body.box(steel,0,-4.253,z,1.084,.048,.531);
      for(const s of sides) body.box(silver,s*.455,-4.283,z,.087,.025,.315);
    }
    body.box(dark,0,-2.84,dir*5.16,1.49,.77,1.18,.12);
    body.box(ink,0,-3.076,dir*15.541,2.07,.32,.114,.084);
    for(const side of sides) {
      const x=side*1.804;
      ends[dir].box(0xffffff,side*.687,-3.065,dir*15.612,.586,.149,.065,.044);
      body.box(dark,side*.867,-4.14,dir*9.68,.272,.107,6.623,.041);
      for(const off of [-1.8,1.8]) lights.box(0xb7eefa,side*.86,-4.204,dir*(9.68+off),.126,.034,2.19);
      body.box(ink,side*1.045,-3.597,dir*14.17,.217,.156,1.63,.043);
      lights.box(amber,side*1.046,-3.679,dir*14.23,.148,.067,.807);
      body.box(dark,side*1.772,-2.51,dir*6.26,.076,1.81,.058);
      body.box(steel,side*1.778,-2.4,dir*7.75,.079,1.84,.052);
      body.box(dark,x,-2.089,dir*9.73,.065,1.08,.16);
      body.box(dark,x,-2.066,dir*11.91,.06,1.07,.135);
      for(const z of [7.02,8.73,10.83,12.48]) {
        const w=z===12.48?.781:z===7.02?1.018:1.665;
        lights.box(z>11.5?ice:0xb9e3ed,x,-1.794,z*dir,.041,.111,w);
        windows.box(0x4e808c,x,-2.14,z*dir,.033,.43,w);
        if(z<11.5) lights.box(0x93bd9f,side*1.83,-2.276,z*dir,.03,.063,w*.89);
      }
      lights.box(ice,side*1.81,-3.159,dir*10.132,.044,.106,4.307);
      body.box(dark,side*1.685,-3.544,dir*11.31,.17,.267,2.42,.065);
      for(let i=0;i<9;i++) body.box(steel,side*1.787,-3.545,(10.34+.236*i)*dir,.059,.21,.072);
      body.beam(silver,[side*1.49,-3.76,dir*6.02],[side*1.49,-3.76,dir*12.17],.123);
      body.box(silver,side*1.492,-3.729,dir*8.394,.072,.21,.09);
      body.box(silver,side*1.492,-3.729,dir*11.178,.072,.21,.09);
      // Stripes on the shoulder of the airlock.
      for(let i=0;i<3;i++) body.beam(ivory,[side*1.814,-3.24,dir*(6.04+i*.26)],
        [side*1.814,-2.84,dir*(6.29+i*.26)],.045,.098);
    }
  }

  // Removable cryogenic vessel between the two pressure cabins.
  body.drum(0xafb9b9,0,-2.54,9.68,1.34);
  body.drum(safety,0,-2.54,3.24,1.359);
  for(const z of [-4.47,-2.71,2.71,4.47]) {
    body.drum(dark,z,-2.54,.39,1.402);
    body.drum(silver,z,-2.54,.215,1.445);
  }
  body.box(dark,0,-3.986,0,3.32,.26,9.82,.092);
  for(let i=-4;i<=4;++i) body.box(steel,0,-4.135,i*1.06,2.96,.14,.134,.036);
  for(const s of sides) {
    body.box(safety,s*1.514,-3.81,0,.27,.286,9.71,.085);
    body.box(steel,s*1.36,-1.347,0,.19,.25,9.53,.08);
    for(const z of [-4.63,-2.7,2.7,4.63]) {
      body.box(steel,s*1.521,-2.55,z,.203,2.72,.29,.036);
      body.box(ivory,s*1.529,-2.64,z,.245,.84,.38,.081);
      lights.box(amber,s*1.677,-2.602,z,.057,.22,.172);
    }
    for(const z of [-3.68,3.68]) {
      body.beam(steel,[1.53*s,-1.37,z-.937],[1.53*s,-3.83,z+.937],.143);
      body.beam(steel,[1.53*s,-1.37,z+.937],[1.53*s,-3.83,z-.937],.143);
    }
    body.box(ink,1.405*s,-2.59,0,.085,1.144,2.67,.039);
    for(let i=0;i<3;i++) {
      const z=(i-1)*.614;
      body.beam(ivory,[1.487*s,-2.975,z-.239],[1.487*s,-2.203,z+.167],.063,.235);
    }
    lights.box(amber,s*1.651,-3.799,0,.06,.102,5.48);
  }
}

// Two light pools follow the downward-facing work lights. Sample the same
// triangulated road that supports the rover once when building the span.
function roadLight(group) {
  // RETAINED RUNTIME PRIMITIVE — subdivided light pool conforms to the full road heightfield.
  const geometry=new THREE.PlaneGeometry(13,352,12,336).rotateX(-Math.PI/2);
  const p=geometry.attributes.position;
  for(let i=0;i<p.count;i++) {
    p.setY(i,surfaceAt(LINE_X+p.getX(i),p.getZ(i))+.032-RAIL);
  }
  const uniforms={uZ:{value:0},uNight:{value:0}};
  const material=new THREE.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    vertexShader:`
      varying vec2 floorXZ;
      void main(){
        floorXZ=position.xz;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      uniform float uZ,uNight;
      varying vec2 floorXZ;
      void main() {
        float across=1.-smoothstep(.7,6.45,abs(floorXZ.x));
        float along=1.-smoothstep(1.,8.3,abs(abs(floorXZ.y-uZ)-9.68));
        float edge=1.-smoothstep(160.,176.,abs(floorXZ.y));
        gl_FragColor=vec4(.36,.69,.92,.088*uNight*across*along*edge);
      }`
  });
  const floor=new THREE.Mesh(geometry,material);
  floor.name='Work light spill';
  group.add(floor);
  return (z,night)=>{
    floor.visible=night>.02&&Math.abs(z)<194;
    uniforms.uZ.value=z;
    uniforms.uNight.value=night;
  };
}

export function createTransit(scene,base) {
  const group=new THREE.Group(), shuttle=new THREE.Group();
  group.name='Ares Skyrail';
  group.position.set(LINE_X,RAIL,0);
  group.userData.rsbNoMerge=1;
  shuttle.name='Cryogenic freight shuttle';
  group.add(shuttle);
  const frame=new Batch(), strips=new Batch(), signals=new Batch();
  const body=new Batch(), windows=new Batch(), cabin=new Batch(), ends={1:new Batch(),'-1':new Batch()};
  guideway(frame,strips,signals);
  rollingStock(body,windows,cabin,ends);
  const shell=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.49,metalness:.43});
  const light=()=>new THREE.MeshBasicMaterial({vertexColors:true});
  frame.mount(group,'Suspension span',shell,true);
  const route=strips.mount(group,'Line beacons',light());
  const aisle=signals.mount(group,'Block signals',light());
  body.mount(shuttle,'Cabins and cryostat',shell,true);
  windows.mount(shuttle,'Armoured glass',new THREE.MeshStandardMaterial({vertexColors:true,roughness:.19,metalness:.59}));
  const lamps=cabin.mount(shuttle,'Cabin lamps',light());
  const heads=sides.map(side=>ends[side].mount(shuttle,'Cab lamps',light()));
  const castLight=roadLight(group);
  scene.add(group);
  // Constant-velocity midspan, with matched acceleration and braking
  // ramps at the two end stops. Both cabs change light at each reversal.
  const duration=31, run=29, ease=3, cruise=2*STOP/(run-ease);
  const attr=aisle.geometry.attributes;
  const off=new THREE.Color(0x445964), on=new THREE.Color(amber), tint=new THREE.Color();
  const red=new THREE.Color(0xff3018), white=new THREE.Color(0xd1fbff);
  const voice={x:LINE_X,y:RAIL-2,z:0,vz:0};
  function update(dt,time,nightF=0) {
    const phase=(time+12.9)%(duration*2);
    const sign=phase<duration?1:-1;
    const t=phase%duration;
    const pos=t<ease ? .5*cruise*t*t/ease : t<run-ease ? cruise*(t-ease*.5)
      : 2*STOP-.5*cruise*Math.max(0,run-t)**2/ease;
    voice.z=shuttle.position.z=sign*(pos-STOP);
    voice.vz=sign*cruise*THREE.MathUtils.clamp(Math.min(t,run-t)/ease,0,1);
    shuttle.rotation.z=.004*Math.sin(time*2.1)*THREE.MathUtils.smoothstep(Math.min(t,run-t),0,ease);
    const direction=t>run+1 ? -sign:sign;
    route.material.color.setScalar(.64+nightF*1.21);
    lamps.material.color.setScalar(1.28+nightF*3.33);
    castLight(shuttle.position.z,nightF);
    for(let i=0;i<2;i++) {
      const ahead=sides[i]===direction;
      heads[i].material.color.copy(ahead?white:red).multiplyScalar((ahead?3.8:2.1)+nightF*2.1);
    }
    for(let i=0;i<attr.color.count;i+=24) {
      const z=attr.position.getZ(i), d=Math.abs(shuttle.position.z-z);
      const active=1-THREE.MathUtils.smoothstep(d,17,31);
      tint.copy(off).lerp(on,active).multiplyScalar(1+active*(1.2+nightF*1.37));
      for(let j=i;j<i+24;++j) attr.color.setXYZ(j,tint.r,tint.g,tint.b);
    }
    attr.color.needsUpdate=true;
  }
  update(0,0,0);
  return {group,update,voice};
}
