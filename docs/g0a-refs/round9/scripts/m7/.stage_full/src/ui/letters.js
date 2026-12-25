import * as T from 'three';
import { tr, read, write } from '../expedition.js';
import { platformAt } from '../vehicle/physics.js';
import { dist } from './guidance.js';

// Each signal is a fragment of the same departing crew's last transmission.
const letters=[
  [-37,57,['温室外的小路','Greenhouse lane'],['植物学家 · 乔','Qiao · Botanist'],
    ['你总把车停在温室外。起初我们以为你在充电。后来才发现，每次你挪开一点，番茄就能多晒一刻钟的太阳。','We thought you parked outside the greenhouse to charge. Then we noticed how you kept backing up to give the tomatoes fifteen more minutes of sun.']],
  [3,84,['科研区的尽头','Beyond the labs'],['地质学家 · 莫','Mo · Geologist'],
    ['那块有白线的石头没装船。你每次从它旁边经过都把镜头转过去，我猜那是你的。','I left the stone with the white stripe behind. You turned your camera to it every time you passed. I figured it was yours.']],
  [30,7,['观星丘的路口','Stargazer junction'],['领航员 · 米拉','Mira · Navigator'],
    ['你问过，地球是哪颗星。今晚找那颗最亮的蓝点。等它升起时，我们会从另一头朝你闪三次灯。','You asked which star was Earth. Look for the bright blue dot tonight. When it rises, we’ll blink our lights three times from the other side.']],
  [68,-33,['通信碟旁的弯道','Dish array bend'],['通信员 · 林','Lin · Radio operator'],
    ['每次校准，你都会多回一个短音。那段信号我没有删。我把它设成了家里门铃的声音。','Every time we calibrated the dish you added one extra chirp. I kept the recording. It’s the sound my doorbell makes back home.']],
  [-5,-34,['整备场外的直道','Garage straight'],['机械师 · 安','An · Mechanic'],
    ['你左后轮那点响动，我听得出来。备件放在老地方。还有，过弯的时候，别老拿天线去碰路灯。','I can still pick out the click in your left rear wheel. Spares are in the usual spot. And please stop clipping the lamps with your aerial on the turns.']],
  [-72,-34,['发射台的岔路','Launch pad fork'],['船长 · 叶','Ye · Captain'],
    ['清点乘员时，我照例多报了一位。六轮，橙色，工作地点暂时留在火星。等我们回来，记得来接。','I counted one extra crew member, as usual. Six wheels, orange, stationed on Mars for now. Meet us at the pad when we come back.']]
];
const slot='rsb.mail';
const mask=()=>Number(read(slot,0))&63;
const seen=(i,bits=mask())=>!!(bits&(1<<i));
export const hasLetters=()=>mask()!==0;
export function letterMenu(){
  return letters.map((l,i)=>`<button data-letter="${i}" ${seen(i)?'':'disabled'}><b>0${i+1}　${tr(...l[2])}</b><span>${seen(i)?tr(...l[3]):'···'}</span></button>`).join('');
}
const stamps=[
  'M-2 22Q-4 1 -20 2Q-20 18 -2 18L-2 22L2 22V6Q20 7 20-14Q1-13 -2 2Z',
  'M-20 1L-4 -20L16 -16L23 0L3 21L-13 14ZM-8 12L12 -11L1 10Z',
  'M0 -24L5 -5L21 0L5 5L0 24L-5 5L-21 0L-5 -5Z',
  'M-19 -11L12 14Q-21 28 -19 -11ZM-1 10L4 10L0 21H-10ZM-4 1L14 -15L17 -12L-2 4Z',
  'M-18 -3L-6 -6L-3 -18L4 -18L7 -6L18 -3V4L7 7L4 18H-3L-6 7L-18 4ZM-5 0A5 5 0 1 0 5 0A5 5 0 1 0 -5 0',
  'M0 -24Q12 -10 8 4L16 16L6 13L0 24L-6 13L-16 16L-8 4Q-12 -10 0 -24ZM-4 -4A4 4 0 1 0 4 -4A4 4 0 1 0 -4 -4'
];
export function letterCard(i){
  const l=letters[i],sky=['#5fd7c5','#ff9965','#86bdff','#e6bfff','#faca6d','#ff966a'][i];
  return `<article class="postcard">
   <svg viewBox="0 0 480 136" role="presentation">
     <rect width="480" height="136" fill="${sky}"/>
     <circle cx="${87+i*23}" cy="74" r="49" fill="#fff2cd"/>
     <path fill="#d75432" d="M0 110L58 90L81 87L122 99L180 62L210 63L245 77L280 69L320 93L395 81L480 90V136H0Z"/>
     <path fill="#192e3d" d="M0 126L61 107L138 122L177 117L228 99L268 105L325 86L376 93L480 71V136H0Z"/>
     <g fill="#fff0cf" transform="translate(246 96) rotate(8)">
       <rect x="-18" y="-9" width="36" height="10"/><path d="M-5 -10V-20H8V-10M15 -8V-27H16V-8Z"/>
       <circle cx="-13" r="5"/><circle cx="0" r="5"/><circle cx="13" r="5"/></g>
     <g transform="translate(418 54) rotate(10)" fill="#192e3d">
       <rect x="-36" y="-40" width="72" height="80" stroke="#ffefd4" stroke-width="5" stroke-dasharray="4 2"/>
       <path d="${stamps[i]}" fill="${sky}" fill-rule="evenodd"/>
     </g>
   </svg>
   <header>${tr('致 06 号','TO RD–06')}　 /　 SOL 40${i+1}</header>
   <p>${tr(...l[4])}</p><aside>${tr(...l[3])}</aside></article>`;
}
export function radioMail(scene,base,freeLanding){
  const sites=letters.map(([x,z])=>{const [a,b]=freeLanding(x,z);return {x:a,z:b};});
  let bits=mask(),current=-1;
  const marker=new T.Group();marker.visible=false;scene.add(marker);
  const paper=new T.MeshBasicMaterial({color:0xffdf85,side:T.DoubleSide});
  const trim=new T.MeshBasicMaterial({color:0xe9571d});
  const letter=new T.Group();marker.add(letter);
  const part=(w,h,d,x,y,z,roll,mat)=>{
    const mesh=new T.Mesh(new T.BoxGeometry(w,h,d),mat);
    mesh.position.set(x,y,z);mesh.rotation.z=roll;letter.add(mesh);
  };
  part(2.1,1.28,.23,0,0,0,0,paper);
  for(const side of [-1,1])for(const face of [-1,1])part(1.15,.1,.04,.51*side,.2,.124*face,.54*side,trim);
  const wave=new T.Mesh(new T.RingGeometry(5.32,5.5,80),paper);
  wave.rotation.x=-Math.PI/2;marker.add(wave);
  function update(active,p,t,press,open){
    marker.visible=false;current=-1;
    if(!active||bits===63)return;
    let best=Infinity;
    sites.forEach((q,i)=>{
      if(!seen(i,bits)&&dist(p,q)<best){best=dist(p,q);current=i;}
    });
    const q=sites[current];
    if(best<40){
      marker.visible=true;
      marker.position.set(q.x,platformAt(base.colliders,q.x,q.z)+.24,q.z);
      letter.position.y=2.8+.25*Math.sin(t*2.4);
      letter.rotation.y=Math.atan2(p.x-q.x,p.z-q.z);
    }
    if(press&&best<5.5&&p.speed<1.6){
      bits|=1<<current;write(slot,bits);marker.visible=false;
      open(current,bits===63);
      current=-1;
    }
  }
  function hud(p){
    const q=sites[current],d=dist(p,q);
    const err=Math.atan2(q.x-p.x,q.z-p.z)-p.yaw;
    const angle=Math.atan2(Math.sin(err),Math.cos(err));
    const dir=Math.abs(angle)<.24?'↑':Math.abs(angle)>2.75?'↓':angle>0?'◀':'▶';
    const count=sites.filter((_,i)=>seen(i,bits)).length;
    const strength=Math.round(100/(1+(d/52)**1.65));
    const context=d<5.5?(p.speed<1.6?tr('E　接收信件','E　Read message'):tr('空格　刹停收信','Space　Stop to receive')):'';
    return {tag:tr('余晖来信','AFTERGLOW MAIL')+'　'+count+' / 6',goal:tr(...letters[current][2]),task:dir+'　'+tr('信号强度','Signal')+'  '+strength+'%',progress:strength/100,context,help:count?tr('寻找金色信封　Esc 信箱','Find the gold envelope　Esc inbox'):tr('按信号方向寻找金色信封','Follow the signal to the gold envelope')};
  }
  return {update,hud,sites,get listening(){return current>=0;}};
}
