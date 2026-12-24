import { SITES,PODS,LANDMARKS,RING } from './world/frontierPlan.js';
import { read,write,tr } from './expedition.js';

export const siteColor=['#7fd3ff','#54f0ce','#ffd264','#ff8961'];
export const siteGuide=[
  ['监听失联巡检机的呼救','Track stranded survey drones'],
  ['接入储能塔，回满电量','Charge from the turbines'],
  ['清洁车身并补充冲刺','Clear dust and refill boost'],
  ['接取巡检机搜救任务','Start a rescue patrol'],
];
const fieldKey='rsb.frontier.v1';
export const records=()=>read(fieldKey,{})||{};
export const siteMask=()=>Number(records().sites)&15;
export const signalBest=()=>Number(records().score)||0;
const landmarkKey='rsb.landmarks.v1';
export const landmarkMask=()=>Number(read(landmarkKey,0))&((1<<LANDMARKS.length)-1);
export function scanLandmark(i){
  const before=landmarkMask(),after=before|(1<<i);
  if(after===before)return false;
  write(landmarkKey,after);return true;
}
export function visitSite(i){
  const mask=siteMask()|1<<i;
  if(mask!==siteMask())write(fieldKey,{...records(),sites:mask});
  return mask;
}
export const circuit={
  name:['赤峡环线','Rift circuit'],day:.301,start:[0,-RING],par:[58,79,115],
  path:Array.from({length:32},(_,i)=>{
    const a=(i+1)*Math.PI/16;
    return [Math.round(Math.sin(a)*RING),-Math.round(Math.cos(a)*RING)];
  }),
};
export const rescueRoute={
  name:['荒野救援','Lost signal'],day:.703,start:[0,-RING],
  path:PODS.flatMap((p,i)=>[p,SITES[(i+1)%4]]).map(({x,z})=>[x,z]),
};
export const patrolRadius=8.5;

// ── Rescue risk ↔ reward ─────────────────────────────────────────────────────
// GDD CP-13 promises "健康度分档": the drone's hull at the ring now pays a named
// grade instead of a linear 250+2·health. The table is the one source of truth for
// the HUD (which prints grade + PT before you commit) and the payout.
export const healthTiers=[
  {id:'S',min:90,pt:400,zh:'毫发无损',en:'Untouched'},
  {id:'A',min:60,pt:300,zh:'轻度受损',en:'Scuffed'},
  {id:'B',min:30,pt:220,zh:'严重受损',en:'Battered'},
  {id:'C',min:0, pt:150,zh:'濒临坠毁',en:'Critical'},
];
// Time grade: a fast return multiplies the clock bonus; a late one pays less than the
// old linear (limit−t)×6. At the 35 % gate 4×1.5 = 6, i.e. parity with the old rate.
export const patrolClockTiers=[
  {id:'rush',min:.35,mult:1.5,zh:'疾风返航',en:'Tailwind'},
  {id:'steady',min:.15,mult:1.2,zh:'准点返航',en:'On time'},
  {id:'clutch',min:0,mult:1,zh:'压哨返航',en:'Clutch'},
];
export const chainPt=25, chainCap=3, directPt=40, directAllow=1.2, directPad=6;
export const cleanRunPt=150, timeRate=4;
export const healthTier=health=>{
  const v=Number.isFinite(health)?health:0;
  return healthTiers.find(t=>v>=t.min)||healthTiers[healthTiers.length-1];
};
export function patrolClock(limit,time){
  const frac=limit>0?Math.max(0,(limit-time)/limit):0;
  return patrolClockTiers.find(k=>frac>=k.min)||patrolClockTiers[patrolClockTiers.length-1];
}

export function newPatrol(){
  return {limit:150,count:0,hold:0,ping:0,pulse:0,search:true,bonus:0,score:0,lock:0,
    bumps:0,health:100,grace:0,best:signalBest(),running:false,notice:0,
    clean:0,legHit:false,escortDist:0,lx:NaN,lz:NaN,last:null};
}
export function ping(race,car,audio){
  const s=race.patrol;
  if(!s||!s.search||s.ping>0||race.ready>0||!race.active)return;
  s.running=true;s.ping=4;s.pulse++;s.px=car.x;s.pz=car.z;s.lock=8;
  audio?.cue?.('sonar');
}
export function stepPatrol(race,car,dt,stats,audio){
  const s=race.patrol,t=race.gates[race.idx];
  const step=Number.isFinite(dt)?Math.max(0,dt):0;
  if(!s.running&&!stats.started&&car.speed<1)return;
  s.running=true;
  race.t+=step;
  for(const key of ['ping','lock','grace','notice'])s[key]=Math.max(0,s[key]-step);
  if(race.t>=s.limit)return finish(s,race.t,false);
  if(!s.search&&car.impact>4&&!s.grace){
    s.bumps++;s.grace=.77;s.legHit=true;
    s.health=Math.max(0,s.health-Math.ceil((car.impact-3)*2.6));
    audio?.cue?.('miss');
  }
  const d=Math.hypot(car.x-t.x,car.z-t.z);
  if(s.search&&d<34)s.lock=Math.max(1,s.lock);
  const inRange=d<patrolRadius;
  if(s.search){
    if(inRange&&car.speed<1.5)s.hold+=step;
    else s.hold=Math.max(0,s.hold-step*1.5);
    if(s.hold<1.2)return;
    s.lock=s.hold=s.ping=0;s.health=100;s.search=false;s.legHit=false;
    s.escortDist=0;s.lx=car.x;s.lz=car.z;
    race.idx++;stats.boost=1;stats.cooling=false;
    audio?.cue?.('sync');
  }else{
    // Odometer for the escort leg: the path actually driven from the pad to the ring.
    if(Number.isFinite(s.lx)&&Number.isFinite(s.lz))s.escortDist+=Math.hypot(car.x-s.lx,car.z-s.lz);
    s.lx=car.x;s.lz=car.z;
    if(inRange){
      // It is safe to pass the apron at speed. The repaired drone peels off on its own.
      const pod=race.gates[race.idx-1];
      const straight=pod?Math.hypot(t.x-pod.x,t.z-pod.z):0;
      const direct=straight>0&&s.escortDist<=straight*directAllow+directPad;
      const leg=patrolLegBonus(s.health,s.clean,direct);
      s.bonus=leg.bonus;
      s.score+=s.bonus;
      s.count++;
      s.last={bonus:s.bonus,tier:leg.tier.id,health:s.health,chain:leg.chain,chainBonus:leg.chainBonus,direct,
        straight:Math.round(straight),dist:Math.round(s.escortDist)};
      s.clean=s.legHit?0:s.clean+1;
      s.legHit=false;
      s.notice=2.6;race.idx++;
      visitSite(s.count%4);
      audio?.cue?.('checkpoint');
      if(race.idx===race.gates.length)return finish(s,race.t,true);
      s.limit+=12;s.search=true;s.lock=0;s.ping=0;
      stats.boost=1;stats.cooling=false;
    }
  }
}
// Pure per-drone and finish payouts: the same functions the HUD and the settle use.
export function patrolLegBonus(health,clean,direct){
  const tier=healthTier(health),chain=Math.min(chainCap,clean);
  return {bonus:tier.pt+chain*chainPt+(direct?directPt:0),tier,chain,chainBonus:chain*chainPt,direct:!!direct};
}
export function patrolFinishBonus(limit,time,won,bumps){
  const clock=patrolClock(limit,time);
  const timeBonus=won?Math.round(Math.max(0,limit-time)*timeRate*clock.mult):0;
  const cleanRun=!!won&&bumps===0;
  return {timeBonus,clock,cleanRun,cleanBonus:cleanRun?cleanRunPt:0,
    score:timeBonus+(cleanRun?cleanRunPt:0)};
}
function finish(s,time,won){
  const fin=patrolFinishBonus(s.limit,time,won,s.bumps);
  s.score+=fin.score;
  const pb=s.score>s.best&&write(fieldKey,{...records(),score:s.score});
  return {won,timeBonus:fin.timeBonus,pb,reason:won?'':'time',clock:fin.clock.id,cleanRun:fin.cleanRun,cleanBonus:fin.cleanBonus};
}
export function patrolText(race,car){
  const s=race.patrol;
  const t=race.gates[race.idx],d=Math.hypot(car.x-t.x,car.z-t.z);
  const left=Math.max(0,Math.ceil(s.limit-race.t));
  const tag='SAR　'+s.count+' / 4　·　'+Math.floor(left/60)+':'+String(left%60).padStart(2,'0')+'　'+s.score+' PT';
  if(!s.search){
    const h=healthTier(s.health);
    return {tag,goal:tr(...SITES[(s.count+1)%4].name),
      task:tr('穿过金圈 · ','Pass through the ring · ')+tr(h.zh,h.en)+' +'+h.pt+' PT'+(s.clean?tr(' · 连扫 ×',' · Chain ×')+Math.min(chainCap,s.clean):''),
      help:tr('巡检机跟飞中　避开撞击','Drone linked　Avoid impacts'),progress:s.health/100,
      context:s.grace?tr('强烈撞击 · 护送奖励下降','Impact · escort bonus reduced'):''};
  }
  const rel=Math.atan2(t.x-car.x,t.z-car.z)-car.yaw;
  const angle=Math.atan2(Math.sin(rel),Math.cos(rel));
  const dir=Math.abs(angle)>.24?(angle>0?tr('左转 ','Turn left '):tr('右转 ','Turn right '))+Math.round(Math.abs(angle)*180/Math.PI)+'°':tr('正前方','Straight ahead');
  const goal=tr('搜寻巡检机 ','Locate unit ')+'K–0'+(s.count+1);
  const task=s.lock>0?tr('信号锁定　','Locked　')+Math.round(d)+' m':dir+'　'+tr('信号 ','Signal ')+Math.max(1,100-Math.round(d*.55))+'%';
  const help=s.lock>0?tr('W 前进　Shift 冲刺　空格刹停修复','W drive　Shift boost　Space stop & repair')
    :s.ping>0?tr('脉冲冷却　','Pulse cooling　')+s.ping.toFixed(1)+' s'
    :tr('按 E 发射脉冲，显示路线','E to pulse and reveal the trail');
  const context=d<patrolRadius?(car.speed<1.5?tr('修复中　','Repairing　'):tr('空格刹停　','Space to stop　'))+Math.floor(s.hold/1.2*100)+'%':
    s.notice>0?tr('安全返航　+','Returned　+')+s.bonus+' PT　+12 s':'';
  return {tag,goal,task,context,help,progress:s.hold?s.hold/1.2:s.lock/8};
}
