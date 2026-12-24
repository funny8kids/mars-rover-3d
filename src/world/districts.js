import * as THREE from 'three';

// Authored in tools/blender/sol_districts.py. The body is five metres deep.
// Clearance and collision use this occupied band, excluding awnings, braces
// and roof decks. The front of each building points down local +Z.
const QUARTER = Math.PI / 2;
export const FRONTAGES = [
  { name:'cargo',  zone:'motor',   x:14.7, z:-43.4,width:11, yaw:0,        code:'A', label:'CARGO',  sub:'自动物流港', color:'#ffb63a' },
  { name:'ice',    zone:'night',   x:43.7, z:10,   width:12, yaw:-QUARTER, code:'B', label:'ICE',    sub:'冰矿提炼厂', color:'#54d1ff' },
  { name:'farm',   zone:'science', x:13.7, z:44,   width:13, yaw:Math.PI,  code:'C', label:'FARM',   sub:'垂直农场',   color:'#99e568' },
  { name:'hab',    zone:'hub',     x:-17,  z:0,    width:11, yaw:-QUARTER, code:'D', label:'HAB',    sub:'中央公寓',   color:'#ff7751' },
  { name:'arcade', zone:'hub',     x:17,   z:-3,   width:13, yaw:QUARTER,  code:'↗', label:'EAST',   sub:'东街连廊',   color:'#54d1ff' },
  { name:'atrium', zone:'hub',     x:8,    z:17,   width:14, yaw:0,        code:'◎', label:'PLAZA',  sub:'中央广场',   color:'#ffb63a' },
];

function signMaterial(spec, side) {
  const canvas = document.createElement('canvas');
  canvas.width = side ? 256 : 1024;
  canvas.height = 160;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#101e29';
  ctx.fillRect(0,0,canvas.width,160);
  ctx.fillStyle = spec.color;
  ctx.fillRect(8,8,side ? 240 : 144,144);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = '900 120px Arial, sans-serif';
  ctx.fillStyle = '#101e29';
  const cx = side ? 128 : 80;
  // Draw the two wayfinding symbols without relying on a symbol font.
  if (spec.name === 'arcade' || spec.name === 'atrium') {
    ctx.strokeStyle = '#101e29';
    ctx.lineWidth = 14;
    ctx.lineCap = 'square';
    if (spec.name === 'arcade') {
      ctx.beginPath();
      ctx.moveTo(cx-34,114); ctx.lineTo(cx+34,46);
      ctx.moveTo(cx-20,46); ctx.lineTo(cx+34,46); ctx.lineTo(cx+34,100);
      ctx.stroke();
    } else {
      ctx.beginPath(); ctx.arc(cx,80,43,0,Math.PI*2); ctx.stroke();
      ctx.beginPath(); ctx.arc(cx,80,18,0,Math.PI*2); ctx.fill();
    }
  } else ctx.fillText(spec.code,cx,88);
  if (!side) {
    ctx.fillStyle = '#fffcf3';
    ctx.font = '900 106px Arial, sans-serif';
    ctx.fillText(spec.label,394,89,402);
    ctx.fillStyle = spec.color;
    ctx.fillRect(633,32,4,96);
    ctx.fillStyle = '#fffcf3';
    ctx.font = '700 69px "Microsoft YaHei", "Noto Sans SC", sans-serif';
    ctx.fillText(spec.sub,825,85,329);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return new THREE.MeshBasicMaterial({map:tex, color:0xdbdfe2});
}

// Project two recessed planes through each glazed wall. The service
// partition moves against the back wall as the rover passes a window.
// Both layers share the building light drive and the original draw call.
const windows = new WeakSet();
function glaze(mat) {
  if (windows.has(mat)) return;
  windows.add(mat);
  mat.customProgramCacheKey = () => 'sol-window';
  mat.onBeforeCompile = shader => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', /* glsl */`
      #include <emissivemap_fragment>
      vec3 wn = inverseTransformDirection(normal,viewMatrix);
      vec3 eye = (vec4(vViewPosition, 0.) * viewMatrix).xyz;
      vec3 ray = normalize(eye);
      vec3 face = cameraPosition-eye;
      float depth = clamp(dot(ray,wn),.28,1.);
      vec3 into = ray/depth;
      vec2 back = mix(face.xy-1.48*into.xy,face.zy-1.48*into.zy,step(abs(wn.z),abs(wn.x)));
      vec2 front = mix(face.xy-.42*into.xy,face.zy-.42*into.zy,step(abs(wn.z),abs(wn.x)));
      vec2 cell = fract((back-vec2(.19,.75))/vec2(2.335,3.02));
      float shelf = fract((front.y-.71)/3.02);
      float shade = smoothstep(.12,.62,cell.y)*.65 + .48;
      shade *= mix(.49,1.,smoothstep(.015,.062,abs(cell.x-.28)));
      shade *= mix(.47,1.,smoothstep(.014,.063,abs(shelf-.31)));
      float lamp = (1.-smoothstep(.012,.036,abs(cell.y-.78)))
                 * (1.-smoothstep(.18,.23,abs(cell.x-.61)));
      float grazing = pow(1.-depth,3.);
      float weight = (1.-smoothstep(28.,68.,length(eye)))
                   * (1.-smoothstep(.1,.36,abs(wn.y)));
      float lightBand = mix(1.,shade+lamp*1.92,weight);
      float sky = smoothstep(-.012,.24,reflect(-ray,wn).y);
      diffuseColor.rgb *= mix(vec3(.76),vec3(1.38,1.57,1.66),sky)*lightBand;
      totalEmissiveRadiance *= lightBand;
      totalEmissiveRadiance += vec3(.034,.091,.139)*weight*(grazing+.14*sky);
    `);
  };
}

export function districtBuilding(kit, spec) {
  const body = kit.getObjectByName(spec.name)?.clone();
  if (!body) throw new Error('Missing district in sol_districts.glb — ' + spec.name);
  body.traverse(node=>{
    if (!node.isMesh) return;
    const mat = node.material;
    if (mat.name === 'sol_hothouse') {
      mat.transparent = true;
      mat.opacity = .24;
      mat.depthWrite = false;
      node.userData.rsbPane = true;
    } else if (mat.name === 'light_room') {
      mat.userData.dimDay = .052;
      mat.userData.nightCap = .47;
    }
    if (mat.name === 'sol_glass' || mat.name === 'light_room') glaze(mat);
  });
  // RETAINED RUNTIME PRIMITIVE — sign face is a lit material panel on the authored building.
  const front = new THREE.Mesh(new THREE.PlaneGeometry(7.831,1.069),signMaterial(spec,false));
  front.position.set(0,4.485,4.935);
  body.add(front);
  const side = signMaterial(spec,true);
  for (const s of [-1,1]) {
    // RETAINED RUNTIME PRIMITIVE — side sign panel matches the building's recessed blade.
    const blade = new THREE.Mesh(new THREE.PlaneGeometry(1.776,1.036),side);
    blade.position.set((spec.width/2+.022)*s,4.487,3.52);
    blade.rotation.y = QUARTER*s;
    body.add(blade);
  }
  return body;
}

export function connectPlaza(kit, heights) {
  const bridge = kit.getObjectByName('skywalk').clone();
  const start = new THREE.Vector3(16.5,heights.arcade + 6.17,3.16);
  const end = new THREE.Vector3(12.98,heights.atrium + 6.17,15.91);
  const dir = end.clone().sub(start);
  bridge.position.lerpVectors(start,end,.5);
  bridge.scale.x = dir.length()/13.1;
  bridge.rotation.order = 'YXZ';
  bridge.rotation.y = -Math.atan2(dir.z,dir.x);
  bridge.rotation.z = Math.asin(dir.y/dir.length());
  return bridge;
}
