import {RIM} from './config.js';
import { getLang } from './i18n.js';

export const tr=(zh,en)=>getLang()==='zh'?zh:en;
export const upgrades={
  launch:['快充回路 · 并网恢复 18% 电量','Capacitors · +18% power on link'],
  habitat:['再生制动 · 漂移回充加倍','Regen · double drift recharge'],
  science:['磁力探头 · 采样半径 +3 m','Magnet · +3 m sampling range'],
  motor:['涡轮增压 · 冲刺时间 +50%','Turbine · +50% boost duration'],
  industry:['高效电机 · 日常能耗减半','Motor · half running costs'],
  comms:['惯性导航 · 沙暴中保留路线','Inertial nav · routes in storms'],
};
export const upgrade=k=>upgrades[k]?tr(...upgrades[k]):'';
const slot='rsb.sol.v2';
export function read(key,fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
export function write(key,value) {
  try { localStorage.setItem(key,JSON.stringify(value)); return true; }
  catch {document.body.classList.add('storage-error'); return false;}
}
export function loadGame() {
  const data=read(slot,null);
  if(!data || data.version!==2 || !Array.isArray(data.rigs) || !Array.isArray(data.samples) ||
    ![data.time,data.power,data.day,...(Array.isArray(data.pose)?data.pose:[NaN])].every(Number.isFinite)
    || data.pose.length!==3 || Math.hypot(data.pose[0],data.pose[1])>RIM.face+1) return null;
  return data;
}
export const saveGame=data=>write(slot,{...data,version:2});
export const freshStats=()=>({distance:0,drift:0,max:0,perfect:0,fixes:0,miss:0,tows:0,boost:1,burst:0,cooling:false,chain:0,best:0,combo:0,started:false});
export function drive(dt,input,phys,stats,perks,enabled,audio) {
  const drift=phys.drifting && phys.speed>4;
  const request=enabled && input.gas>.2 && (input.keys.has('ShiftLeft')||input.keys.has('ShiftRight')||input.boost);
  if(!request || stats.boost>.38) stats.cooling=false;
  if(stats.boost<=0) stats.cooling=true;
  const on=request && !stats.cooling && stats.boost>0;
  if(on && !stats.burst) audio.cue('boost');
  stats.burst=on?1:0;
  stats.boost=Math.min(1,Math.max(0,stats.boost+dt*(on?-(perks.has('motor')?1/4.5:1/3):.075+(drift?(perks.has('habitat')?.6:.3):0))));
  stats.distance+=dt*phys.speed;
  stats.drift+=drift?dt*phys.speed:0;
  stats.max=Math.max(stats.max,phys.speed*3.6);
  stats.combo=Math.max(0,stats.combo-dt);
  if(!stats.combo) stats.chain=0;
  if(input.gas || input.brake || input.steer) stats.started=true;
}

// These routes use the same service roads as the campaign. Gates face their approach.
export const courses=[
  {name:['环站短道','Station loop'],par:[23,34,50],day:.34,start:[-33,-27],
    path:[[-33,5],[-31,28],[2,30],[29,28],[30,-6],[28,-32],[3,-34],[-31,-34]]},
  {name:['暮色折返','Sunset sprint'],par:[32,45,68],day:.706,start:[-80,30],
    path:[[-46,30],[-12,30],[27,30],[30,0],[30,-34],[30,-66],[47,-88],[66,-66],[78,-46],[87,-30],[54,-30],[18,-33],[-24,-34],[-65,-33]]},
  {name:['极夜穿越','Midnight run'],par:[46,65,95],day:.02,start:[28,82],
    path:[[30,50],[30,30],[57,30],[85,25],[78,14],[83,-2],[85,-30],[52,-30],[27,-33],[-2,-34],[-33,-34],[-33,0],[-33,30],[-32,62],[-23,86],[1,84],[28,84]]},
];
const lapKey=(i,truck)=>(truck?'rsb.lap.t8.':'rsb.lap.')+i;
export const bestLap=(i,truck=false)=>{const b=read(lapKey(i,truck),null);return b && b.time>0 && Array.isArray(b.trace)?b:null;};
export const medal=(c,t)=>tr(...[['金牌','Gold'],['银牌','Silver'],['铜牌','Bronze'],['完赛','Finisher']][c.par.filter(goal=>t>goal).length]);
export function recordLap(race) {
  const pb=!race.best || race.t<race.best.time;
  if(pb) write(lapKey(race.course,race.truck),{time:race.t,trace:race.trace,splits:race.splits});
  return pb;
}
export function raceFrame(race,p) {
  const i=Math.floor(race.t*10);
  if(i>=race.trace.length && i<3600) race.trace.push([p.x,p.z,p.yaw].map(x=>Math.round(x*100)/100));
  const trace=race.best?.trace;
  const a=trace?.[i], b=trace?.[i+1];
  if(a && b) {
    const u=race.t*10-i;
    return {x:a[0]+(b[0]-a[0])*u,z:a[1]+(b[1]-a[1])*u,yaw:a[2]+Math.atan2(Math.sin(b[2]-a[2]),Math.cos(b[2]-a[2]))*u};
  }
  return null;
}

