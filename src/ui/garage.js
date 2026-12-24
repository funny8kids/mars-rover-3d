import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {createRover} from '../vehicle/rover.js';
import {stamps} from '../world/bays.js';
import {LIVERIES} from '../vehicle/livery.js';
import {tr,read,write} from '../expedition.js';

const getAwards=()=>read('rsb.hangar',{})||{};
export const isTruck=()=>getAwards().truck===true;
export function equipped(){
  const a=getAwards();
  return LIVERIES[a.paint] && a[a.paint]?a.paint:0;
}
export function unlock(i){
  const a=getAwards();
  if(a[i])return '';
  a[i]=true;
  if(!write('rsb.hangar',a))return '';
  return tr('新涂装　','New paint　')+tr(LIVERIES[i].zh,LIVERIES[i].en);
}
let studio;
async function showroom(){
  const render=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});
  render.setSize(912,420,false);render.toneMapping=THREE.ACESFilmicToneMapping;
  const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(26,912/420,.1,90);
  const sun=new THREE.DirectionalLight(0xffedd2,3.7), rim=new THREE.DirectionalLight(0x72cec7,4.3);
  sun.position.set(3,5,3);rim.position.set(-5,3,-2);
  scene.add(new THREE.HemisphereLight(0xe3edff,0xe7b08c,1.55),sun,rim);
  const room=new RoomEnvironment(), generator=new THREE.PMREMGenerator(render);
  scene.environment=generator.fromScene(room,.04).texture;
  scene.environmentIntensity=.78;
  generator.dispose();room.dispose();
  const cars=await Promise.all([createRover(scene),createRover(scene,true)]);
  return {render,camera,cars,scene};
}
export function garageContent(){
  return `<div id="fleet"><button id="rd06">RD–06<span>${tr('六轮探测车','Rover')}</span></button><button id="t8">T–8<span>${tr('电动皮卡','Pickup')}</span></button></div><div id="showroom"></div><div id="handling"></div><div id="swatches"></div><p id="badge"></p><button id="equip"></button>`;
}
export async function mountGarage(onEquip,motion){
  const $=id=>document.getElementById(id);
  const host=$('showroom');
  const {render,camera,scene,cars}=await(studio??=showroom());
  if(!host?.isConnected)return;
  host.append(render.domElement);
  let truck=isTruck(),rover=cars[+truck];
  let pick=equipped(), angle=-.92, dragging=false, lastX=0;
  host.onpointerdown=e=>{dragging=true;lastX=e.clientX;host.setPointerCapture(e.pointerId);};
  host.onpointermove=e=>{if(dragging){angle+=(e.clientX-lastX)*.02;lastX=e.clientX;}};
  host.onlostpointercapture=()=>dragging=false;
  const awards=getAwards();
  const steps=[['初始涂装','Standard paint'],['一次行动内精准并网 3 次','Make 3 perfect links in one expedition'],
    ['完成任意货运委托','Complete any delivery'],['任意赛段获得金牌','Win gold on any course'],['完成发射与回收','Launch the ship and recover the booster'],['找齐留给 06 号的六封信','Find all six letters for RD–06'],
    ['停靠四个补给位　'+stamps(),'Visit all four pit stops　'+stamps()],
    ['在荒野救援中护送四架巡检机返航','Return all four drones in Lost signal']];
  function choose(i){
    pick=i;rover.setLivery(i);
    for(const [j,b] of [...$('swatches').children].entries())b.classList.toggle('chosen',i===j);
    const allowed=i===0||awards[i];
    $('badge').textContent=(allowed?'✓  ':'')+tr(...steps[i]);
    const selected=i===equipped()&&truck===isTruck();
    $('equip').textContent=!allowed?tr('尚未解锁','Locked'):selected?tr('使用中','Equipped'):tr('选定座驾与涂装','Equip vehicle and paint');
    $('equip').disabled=!allowed||selected;
  }
  for(const [i,color] of LIVERIES.entries()){
    const b=document.createElement('button');
    b.innerHTML=`<i style="background:linear-gradient(115deg,${color.body} 54%,${color.accent} 55%)"></i>${tr(color.zh,color.en)}`;
    b.dataset.paint=i;
    b.onclick=()=>choose(i);$('swatches').append(b);
  }
  function preview(t){
    truck=t;rover=cars[+t];angle=-.92;
    for(const [i,c] of cars.entries()){
      c.group.visible=i===+t;
      $(i?'t8':'rd06').setAttribute('aria-pressed',String(i===+t));
    }
    camera.position.set(0,t?3.2:3.3,t?8.1:8.35);camera.lookAt(0,t?.94:1.24,0);
    $('handling').textContent=t?tr('双电机　/　起步快 · 易甩尾 · 可装货','Dual motor　/　Quick launch · Loose rear · Cargo bed'):
      tr('六轮驱动　/　转向灵活 · 抓地稳','Six-wheel drive　/　Tight turns · High grip');
    const first=$('swatches').firstElementChild;
    first.firstChild.style.background=t?'linear-gradient(115deg,#b2c0ce 54%,#243847 55%)':'linear-gradient(115deg,#f5eedc 54%,#ff6d1e 55%)';
    first.lastChild.textContent=t?tr('原钢','Steel'):tr(LIVERIES[0].zh,LIVERIES[0].en);
    choose(pick);
  }
  $('rd06').onclick=()=>preview(false);
  $('t8').onclick=()=>preview(true);
  $('equip').onclick=()=>{
    if(pick && !awards[pick])return;
    write('rsb.hangar',{...getAwards(),paint:pick,truck});
    onEquip(pick,truck);choose(pick);
  };
  preview(truck);
  let at=0;
  function frame(t){
    if(!host.isConnected)return;
    if(t-at>=32){
      if(motion&&!dragging)angle-=Math.min(.05,(t-at)/1000)*.28;
      rover.group.rotation.y=angle;at=t;
      render.render(scene,camera);
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
