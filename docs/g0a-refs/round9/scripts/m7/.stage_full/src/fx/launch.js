// Flight 5 visual reconstruction. Public event times, authored interpolated
// motion between the events. One monotone clock for the movie and 1:1 modes.
// A second clock advances the moving camera, vapor and short-lived effects.
import {MathUtils as M} from 'three';
export const EVENTS=[
 [-10,'count','末段倒计时','Final count'],
 [-5,'deluge','导流板喷水','Deluge'],
 [-3,'ignition','发动机依次点火','Engine startup'],
 [0,'release','发射台解锁','Release'],
 [2,'liftoff','离塔上升','Liftoff'],
 [62,'maxq','最大动压区','Max Q'],
 [155,'meco','助推器关闭大部分发动机','Most engines cutoff'],
 [160,'staging','星舰点火 · 热分离','Hot staging'],
 [165,'boostback','助推器返场点火','Boostback'],
 [221,'coast','返场制动结束','Boostback cutoff'],
 [223,'jettison','抛离热分离环','Ring jettison'],
 [368,'sonic','助推器高速下降','Supersonic descent'],
 [390,'brake','助推器着陆点火','Landing burn'],
 [414,'catch','塔臂捕获助推器','Tower catch'],
 [422,'ascent','星舰继续上升','Ship ascent'],
 [507,'seco','星舰关机 · 滑行','Ship coast'],
 [2883,'entry','星舰再入大气层','Atmospheric entry'],
 [3754,'transonic','跨声速下降','Transonic descent'],
 [3823,'belly','腹部迎风减速','Belly flop'],
 [3915,'flip','翻转机动','Landing flip'],
 [3920,'landing','星舰着陆点火','Ship landing burn'],
 [3940,'landing','基地回收','Pad recovery'],
];
export const CHAPTERS=[-10,2,62,153,165,219,367,390,407,422,507,2883,3754,3915,3934];
const TIME=[ [0,-10],[12,2],[22,14],[27,38],[32,62],[37,120],[42,155],
  [46,160],[51,165],[56,185],[61,221],[63,223],[66,231],[71,330],[75,368],
  [79,390],[85,400],[99,414],[105,422],[111,507],[113,545],[119,2550],[123,2883],
  [129,3160],[135,3520],[140,3754],[143,3823],[150,3915],[155,3920],[169,3940],[176,3947]];
export const RUN_TIME=TIME.at(-1)[0];
function linear(x,k){
  const i=+k,j=1-i;
  let n=1;
  while(n<TIME.length-1 && x>TIME[n][i])n++;
  const a=TIME[n-1],b=TIME[n];
  return M.lerp(a[j],b[j],M.clamp((x-a[i])/(b[i]-a[i]),0,1));
}
export const missionTime=s=>linear(s,0), screenTime=t=>linear(t,1);

// Cubic Hermite tracks. Values live in the film's moving reference frame.
// Endpoint tangents keep objects moving across editorial cuts.
function curve(t,keys){
  if(t<=keys[0][0])return keys[0][1];
  for(let i=1;i<keys.length;i++){
    const [b,y,v=0]=keys[i];
    if(t>b)continue;
    const [a,x,u=0]=keys[i-1], span=b-a, f=(t-a)/span;
    return M.lerp(x,y,f*f*(3-2*f))+span*f*(1-f)*(u*(1-f)-v*f);
  }
  return keys.at(-1)[1];
}
const ascent=[[2,0],[5,10,7],[10,78,20],[16,244,37],[26,850,88],[40,2680,175],[62,8050,312],[95,21900,502],[130,43900,720],[160,66200,753]];
const altitude=[...ascent,[200,94500,637],[300,136200,240],[507,149800,80],[1290,212000],[2430,153000,-88],
 [2883,102000,-153],[3160,72800,-48],[3460,51400,-92],[3620,33900,-123],[3754,14300,-131],[3823,7860,-81],
 [3915,1160,-72],[3920,818,-65],[3930,268,-41],[3937,50,-16],[3940,6,-8],[3941,5,1],[3944,4,0],[3947,4,0]];
const boosterAlt=[...ascent,[191,87900,523],[239,101900],[288,88800,-488],[340,50500,-913],[368,24300,-858],
 [390,4150,-520],[396,1770,-258],[400,930,-158],[404,407,-101],[408,118,-42],[411,35,-19],[413,9,-5],[414,6,-.6],[414.23,5.84],[415,6]];
const shipSpeed=[[2,0],[10,20,3],[62,373,6],[155,1500,12],[160,1520,5],[305,3600,15],[507,7340],[1250,7240],[2883,7430],[3180,6100,-10],[3550,1480,-7],[3754,330,-2.1],[3823,115,-1.2],[3915,72,-.25],[3920,65,-1.45],[3930,41,-2.3],[3940,8],[3941,0]];
const boosterSpeed=[[160,1520],[185,842,-20],[221,199,-6],[238,59],[288,495,9],[337,953],[368,865,-4],[390,525,-38],[396,263,-26],[400,166,-19],[408,43,-9],[413,5,-4],[414,0]];
const downrange=[[2,0],[62,3500,171],[155,77200,1300],[160,83780,1310]];
const bRange=[...downrange,[184,103500,475],[199,106200],[221,96000,-623],[304,40000,-673],[368,4500,-257],[390,689,-79],[404,106,-16],[410,10,-6],[414,0]];
const sRange=[...downrange,[300,409000,3490],[507,1493000,7340],[2883,18850000,7425],[3550,22232000,1480],[3754,22383000,300],[3900,22398000,1],[3940,22398016]];
const shipPitch=[[2,0],[20,2,.18],[62,27,.49],[135,56,.34],[160,63,.15],[250,78,.13],[507,89],[921,91],[2400,114],[2883,135],[3290,139],[3700,116],[3810,98],[3915,94],[3920,69,-11],[3926,-5],[3932,3],[3938,0],[3940,0],[3947,-14,-4]];
// Keep the sign of the full turn. The booster lands exactly vertical, without
// undoing the flip when the arms take the load.
const boostPitch=[[160,63,.15],[161.1,68,12],[165,211,26],[169,250,2],[192,261],[221,274],[241,320],[295,351],[355,358],[376,355],[386,349,-1],[390,348,1],[397,369],[403,356],[409,361],[413,360]];
const clamp=M.clamp,rad=M.degToRad;
export const ramp=(v,a,b)=>M.smoothstep(v,a,b);
export const windowAt=(s,a,b,c,d)=>ramp(s,a,b)*(1-ramp(s,c,d));
export function sample(t){
 const s=screenTime(t), alt=curve(t,altitude), bAlt=curve(t,boosterAlt), separated=t>=160, landed=t>=414;
 const bPitch=rad(!separated?curve(t,shipPitch):curve(t,boostPitch));
 const pitch=rad(curve(t,shipPitch));
 const ign=ramp(t,-3,-.2);
 const litBooster=t<155?Math.round(33*ign):t<165?3:t<221?13:t<390?0:t<395?13:t<414?3:0;
 const litUpper=t>=159.5&&t<507?6:t>=3920&&t<3940?(t<3933?3:1):0;
 const bThr=litBooster===0?0:t<155?ign*(1-.26*windowAt(t,48,62,65,93)):litBooster===3?.36:.84;
 const uThr=litUpper===0?0:litUpper===6?(.36+.64*ramp(t,159.5,160.15)):litUpper===3?.87:.54;
 const event=EVENTS.findLast(e=>t>=e[0])||EVENTS[0];
 const speed=curve(t,shipSpeed);
 const boosterSpeedNow=separated?curve(t,boosterSpeed):speed;
 const delta=(keys)=>(curve(t+.02,keys)-curve(t-.02,keys))/.04;
 return {s,met:t,alt,bAlt,separated,landed,litBooster,litUpper,bThr,uThr,pitch,bPitch,phase:event[1],event,
   down:curve(t,sRange),bDown:curve(t,bRange),vel:speed,bSpeed:boosterSpeedNow,accel:delta(shipSpeed),bVs:delta(boosterAlt),
   release:ramp(t,-.32,1.4),open:1-ramp(t,409,413.98),ring:t<223,
   heat:windowAt(s,122,128,132,140),splash:t-3940,compression:windowAt(t,50,61,66,79),
   bBurn:litBooster>0, engines:{booster:33,upper:6},gamma:pitch,mach:speed/335,
   done:s>=RUN_TIME,bTGo:Math.max(0,414-t)};
}
export function createLaunch(rig,launch={}){
  let pending=[],running=false;
  const f={clock:0,realtime:false,fast:false,log:[],rig};
  function setClock(sec,jump){
    const before=f.met??-11;
    f.clock=clamp(sec,0,RUN_TIME);
    const a=sample(missionTime(f.clock));Object.assign(f,a);
    f.tel=a;f.v=a.vel;
    if(jump){pending=[];f.log=[];}
    for(const [t,id,zh,en] of EVENTS){
      if(t>a.met || (!jump&&t<=before))continue;
      const record={id,t,zh,en,label:String(t)};
      if(!jump)pending.push(record);f.log.push(record);
    }
    Object.assign(launch,{y:a.alt,t:a.met,tilt:a.pitch,intensity:Math.max(a.bThr,a.uThr),separated:a.separated,boosterLanded:a.landed});
    return f;
  }
  f.start=()=>{running=true;return setClock(0,true);};
  f.seek=t=>setClock(screenTime(t),true);
  f.seekScreen=s=>setClock(s,true);
  f.jump=sign=>{
    const t=sign>0?CHAPTERS.find(c=>c>f.met+.18):CHAPTERS.findLast(c=>c<f.met-.65);
    return f.seek(t??(sign>0?3940:-10));
  };
  f.update=dt=>{
    if(running&&!f.done){
      const step=dt*(f.fast?4:1);
      setClock(f.realtime?screenTime(f.met+step):f.clock+step,false);
    }
    return f;
  };
  f.drain=()=>{const p=pending;pending=[];return p;};
  return setClock(0,true);
}
