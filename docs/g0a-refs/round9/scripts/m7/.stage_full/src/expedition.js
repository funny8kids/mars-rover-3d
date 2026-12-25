import {RIM} from './config.js';
import { getLang } from './i18n.js';
import {LIVERIES, liveryReady, liveryStatus} from './vehicle/livery.js';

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
// Progress / records live beside the 1.4 keys, never inside them:
//   rsb.progress.v1   cumulative counters (perfect links, deliveries, rescues) that the
//                     old save format had nowhere to keep across expeditions
//   rsb.lapmedal.v1   best medal per (course, truck) plus one-time medal rewards
// Old rsb.sol.v2 / rsb.lap.* / rsb.hangar / rsb.passport / rsb.mail / rsb.cargo.* /
// rsb.nightshift.v1 / rsb.frontier.v1 values are still read as the source of truth first,
// so a 1.4 save loads unchanged and keeps every unlock it already earned.
const PROGRESS_KEY='rsb.progress.v1';
const LAP_MEDAL_KEY='rsb.lapmedal.v1';
// frontier.js owns the Rift circuit; its par is mirrored here only to grade saved
// rsb.lap.8.* ghosts into the same medal ladder (asserted equal by fun-progress.mjs).
const CIRCUIT_PAR=[58,79,115];
const popcount=n=>{let c=0;for(let v=n>>>0;v;v&=v-1)c++;return c;};
const ledger=()=>{const p=read(PROGRESS_KEY,{});return p&&typeof p==='object'&&!Array.isArray(p)?p:{};};
function rawWrite(key,value){try{localStorage.setItem(key,JSON.stringify(value));return true;}catch{document.body.classList.add('storage-error');return false;}}
function foldPerfect(k){
  if(!Number.isFinite(k))return;
  const p=ledger(),last=Number(p.perfectRun)||0,total=Number(p.perfect)||0;
  if(Number.isFinite(Number(p.perfect))&&last===k)return; // unchanged since last save
  // A new expedition resets stats.perfect to 0, so a drop means a fresh run: add k.
  p.perfect=total+(k>=last?k-last:k);p.perfectRun=k;p.v=1;rawWrite(PROGRESS_KEY,p);
}

// ── medal ladder (WP-F4) ────────────────────────────────────────────────────────────
// Four tiers above completions: Platinum (ace, 3% inside gold) / Gold / Silver / Bronze.
// `par` stays the same 3-element [gold, silver, bronze] array the 1.4 UI expects, so
// shell.js keeps rendering it unchanged; the ace time is an explicit course field (or
// 0.97×gold for any course object that does not define one, e.g. the Rift circuit).
export const MEDAL_TIERS=[['白金','Platinum'],['金牌','Gold'],['银牌','Silver'],['铜牌','Bronze'],['完赛','Finisher']];
// One-time prize per medal tier, claimed on the first lap that reaches it (per course
// and vehicle). Stored in rsb.lapmedal.v1; a future wallet can read lapPoints().
export const MEDAL_REWARDS=[1000,600,300,120,0];
export function aceTime(c){
  if(!c||!Array.isArray(c.par)||!c.par.length)return Infinity;
  return Number.isFinite(c.ace)?c.ace:Math.round(c.par[0]*.97*10)/10;
}
export function medalTier(c,t){
  if(!c||!Array.isArray(c.par)||!Number.isFinite(t))return 4;
  if(t<=aceTime(c))return 0;
  if(t<=c.par[0])return 1;
  if(t<=c.par[1])return 2;
  if(t<=c.par[2])return 3;
  return 4;
}
export const medal=(c,t)=>tr(...MEDAL_TIERS[medalTier(c,t)]);
export function goalsFor(c){
  if(!c||!Array.isArray(c.par))return [];
  const out=[{key:'platinum',zh:'白金',en:'Platinum',time:aceTime(c)}];
  [['gold','金牌','Gold'],['silver','银牌','Silver'],['bronze','铜牌','Bronze']].forEach(([key,zh,en],i)=>{
    if(Number.isFinite(c.par[i]))out.push({key,zh,en,time:c.par[i]});
  });
  return out;
}
export const medalReward=tier=>MEDAL_REWARDS[tier]||0;

// ── courses: re-parred from the offline RoverPhysics + drive() bot in sim_trials.mjs ─
// Old pars let the no-boost audit bot take gold on courses 0 and 2 (20.5 < 23, 42.8 < 46)
// and put course 1 gold below what even a boost run could reach (32.0 < 32.55 bot). New
// gold sits between the best no-boost and best boost bot laps; silver is the no-boost
// line and bronze is a generous finish. Evidence table in REPORT.md.
export const courses=[
  {name:['环站短道','Station loop'],par:[20.2,22.0,26.0],ace:19.6,day:.34,start:[-33,-27],
    path:[[-33,5],[-31,28],[2,30],[29,28],[30,-6],[28,-32],[3,-34],[-31,-34]]},
  {name:['暮色折返','Sunset sprint'],par:[34.0,38.5,46.0],ace:32.0,day:.706,start:[-80,30],
    path:[[-46,30],[-12,30],[27,30],[30,0],[30,-34],[30,-66],[47,-88],[66,-66],[78,-46],[87,-30],[54,-30],[18,-33],[-24,-34],[-65,-33]]},
  {name:['极夜穿越','Midnight run'],par:[37.0,40.5,49.0],ace:35.5,day:.02,start:[28,82],
    path:[[30,50],[30,30],[57,30],[85,25],[78,14],[83,-2],[85,-30],[52,-30],[27,-33],[-2,-34],[-33,-34],[-33,0],[-33,30],[-32,62],[-23,86],[1,84],[28,84]]},
];
const circuitCourse={par:CIRCUIT_PAR};
const courseAt=i=>courses[i]||(i===8?circuitCourse:null);
const lapKey=(i,truck)=>(truck?'rsb.lap.t8.':'rsb.lap.')+i;
export const bestLap=(i,truck=false)=>{const b=read(lapKey(i,truck),null);return b && b.time>0 && Array.isArray(b.trace)?b:null;};

const medalLedger=()=>{const v=read(LAP_MEDAL_KEY,{});return v&&typeof v==='object'&&!Array.isArray(v)&&v.slots&&typeof v.slots==='object'?v:{v:1,slots:{}};};
export function lapMedalRecord(course,truck=false){
  const key=course+':'+(truck?1:0),led=medalLedger(),slot=led.slots[key];
  const c=courseAt(course);
  let best=slot&&Number.isInteger(slot.best)?slot.best:4;
  if(c&&Array.isArray(c.par)){
    const pb=bestLap(course,truck);
    if(pb){const tier=medalTier(c,pb.time);if(tier<best)best=tier;}
  }
  const claimed=Array.isArray(slot?.claimed)?[...slot.claimed].filter(k=>k>=0&&k<=3).sort((a,b)=>a-b):[];
  return {best,claimed,points:claimed.reduce((s,k)=>s+MEDAL_REWARDS[k],0)};
}
export function lapPoints(){
  const led=medalLedger();
  return Object.values(led.slots).reduce((s,slot)=>s+(Array.isArray(slot?.claimed)?slot.claimed.reduce((q,k)=>q+MEDAL_REWARDS[k],0):0),0);
}
export function recordLap(race) {
  if(!Number.isFinite(race.t)) return false;
  const pb=!race.best || race.t<race.best.time;
  if(pb) write(lapKey(race.course,race.truck),{time:race.t,trace:race.trace,splits:race.splits});
  const c=race.route || courseAt(race.course);
  if(c && Array.isArray(c.par) && Number.isFinite(race.t)){
    const tier=medalTier(c,race.t), key=race.course+':'+(race.truck?1:0), led=medalLedger();
    const slot=led.slots[key] ? {...led.slots[key]} : {best:4,claimed:[]};
    let changed=false;
    if(tier<slot.best){slot.best=tier;changed=true;}
    // Reaching a tier also clears every lower tier (gold claims gold+silver+bronze).
    for(let k=tier;k<=3;k++) if(!slot.claimed.includes(k)){slot.claimed.push(k);changed=true;}
    if(changed){slot.claimed.sort((a,b)=>a-b);led.v=1;led.slots={...led.slots,[key]:slot};rawWrite(LAP_MEDAL_KEY,led);syncLiveries([6,7]);}
  }
  return pb;
}

// ── progress snapshot used by livery unlocks / achievements ─────────────────────────
// Everything derivable from 1.4's keys is read live (so an old save immediately counts);
// only the two counters that old keys cannot express (cumulative perfects across runs
// and deliveries/rescues) are kept in rsb.progress.v1.
export function progressState(){
  const p=ledger(),save=read(slot,null);
  const savePerfect=Number(save?.stats?.perfect)||0,last=Number(p.perfectRun)||0;
  const perfect=(Number(p.perfect)||0)+Math.max(0,savePerfect-last);
  let routes=0;
  for(let i=0;i<5;i++) if((Number(read('rsb.cargo.'+i,0))||0)>0) routes++;
  const deliveries=Math.max(Number(p.deliveryCount)||0,routes);
  const nightBest=Math.max(Number(p.nightBest)||0,Number(read('rsb.nightshift.v1',0))||0);
  const stamps=popcount((Number(read('rsb.passport',0))||0)&15);
  const letters=popcount((Number(read('rsb.mail',0))||0)&63);
  const campaign=save?.complete===true||p.campaign===true;
  const golds=new Set(),aces=new Set(),trialTiers=[4,4,4];
  for(const i of [0,1,2,8]){
    const c=courseAt(i);if(!c||!Array.isArray(c.par))continue;
    for(const truck of [false,true]){
      const b=bestLap(i,truck);if(!b)continue;
      const tier=medalTier(c,b.time);
      if(tier<=1)golds.add(i);
      if(tier===0)aces.add(i);
      if(i<3&&tier<trialTiers[i])trialTiers[i]=tier;
    }
  }
  const frontier=read('rsb.frontier.v1',{})||{};
  return {v:1,perfect,deliveries,routes,nightBest,golds:[...golds].sort((a,b)=>a-b),
    aces:[...aces].sort((a,b)=>a-b),trialTiers,stamps,letters,campaign,
    rescues:Number(p.rescues)||0,rescueBest:Math.max(Number(p.rescueBest)||0,Number(frontier.score)||0)};
}
// Explicit counters for the cross-file patch in REPORT.md (main.js / deliveries.js hooks).
export function recordProgress(key,value=1){
  const p=ledger();
  if(key==='perfect'){foldPerfect(Number(value)||0);return true;}
  if(key==='delivery')p.deliveryCount=(Number(p.deliveryCount)||0)+1;
  else if(key==='rescue')p.rescues=(Number(p.rescues)||0)+1;
  else if(key==='night')p.nightBest=Math.max(Number(p.nightBest)||0,Number(value)||0);
  else if(key==='campaign')p.campaign=true;
  else return false;
  p.v=1;return rawWrite(PROGRESS_KEY,p);
}
// Award any liveries whose new requirements are now met (used by the write hook below,
// and exported so main.js can call + toast after progress events).
export function syncLiveries(ids=[1,2,3,4,5,6,7]){
  const prog=progressState(),h=read('rsb.hangar',{})||{},fresh=[];
  for(const i of ids){
    if(i>0&&i<LIVERIES.length&&h[i]!==true&&liveryReady(i,prog,h)){h[i]=true;fresh.push(i);}
  }
  if(fresh.length)rawWrite('rsb.hangar',h);
  return fresh;
}
export function liveryReport(){return liveryStatus(progressState(),read('rsb.hangar',{})||{});}

function afterWrite(key,value){
  if(key===slot){
    if(value?.stats&&Number.isFinite(Number(value.stats.perfect)))foldPerfect(Number(value.stats.perfect));
    // Perfect-link and campaign/stamp unlocks catch up on the next save tick.
    syncLiveries([1,6]);
  }else if(key==='rsb.nightshift.v1'){
    const p=ledger();p.nightBest=Math.max(Number(p.nightBest)||0,Number(value)||0);p.v=1;rawWrite(PROGRESS_KEY,p);
    syncLiveries([2]);
  }
}
export function write(key,value) {
  try {
    // Unlock pacing gate for rsb.hangar (WP-F4): a brand-new `true` flag is only
    // persisted when liveryReady() says its requirement is met. Existing true flags
    // from an old save are never stripped, and equipping (paint/truck) is untouched.
    if(key==='rsb.hangar'&&value&&typeof value==='object'){
      const prev=read('rsb.hangar',{})||{},out={...value},prog=progressState();
      let blocked=false;
      for(let i=1;i<LIVERIES.length;i++){
        // Index 7 is only ever passed by main.js when a full four-drone patrol wins
        // (unlock(7) on result.won), so a non-zero frontier best proves the win and the
        // gate reduces to campaign + three trial golds + one platinum without needing a main.js counter.
        const ready=liveryReady(i,prog,prev)||(i===7&&prog.campaign&&prog.trialTiers.filter(t=>t<=1).length>=3&&prog.trialTiers.some(t=>t===0)&&prog.rescueBest>0);
        if(out[i]===true&&prev[i]!==true&&!ready){delete out[i];blocked=true;}
      }
      localStorage.setItem(key,JSON.stringify(out));
      return !blocked;
    }
    if(key===slot){
      // Upgrade migration: an old 1.4 save has stats.perfect but no rsb.progress.v1.
      // Bank that count before the next run overwrites the save with a fresh 0.
      const p=ledger(),prevSave=read(slot,null);
      if(!Number.isFinite(Number(p.perfect))){
        p.perfect=Math.max(0,Number(prevSave?.stats?.perfect)||0);p.perfectRun=p.perfect;p.v=1;rawWrite(PROGRESS_KEY,p);
      }
    }
    localStorage.setItem(key,JSON.stringify(value));
    afterWrite(key,value);
    return true;
  }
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

// ── achievements (goal gradient, derived from progress + medal records) ─────────────
export const achievementDefs=[
  {id:'first_gold',goal:['计时赛首金','First trial gold'],need:1,of:p=>p.golds.length,done:p=>p.golds.length>=1},
  {id:'all_silver',goal:['三条计时赛全部银牌以上','Silver+ on all three trials'],need:3,of:p=>p.trialTiers.filter(t=>t<=2).length,done:p=>p.trialTiers.every(t=>t<=2)},
  {id:'all_gold',goal:['三条计时赛全部金牌以上','Gold+ on all three trials'],need:3,of:p=>p.trialTiers.filter(t=>t<=1).length,done:p=>p.trialTiers.every(t=>t<=1)},
  {id:'ace_any',goal:['任意赛道白金','Platinum on any course'],need:1,of:p=>p.aces.length,done:p=>p.aces.length>=1},
  {id:'campaign',goal:['完成发射与回收','Finish the launch and recovery'],need:1,of:p=>p.campaign?1:0,done:p=>p.campaign},
  {id:'letters_all',goal:['找齐六封信','Find all six letters'],need:6,of:p=>p.letters,done:p=>p.letters>=6},
  {id:'rescue_all',goal:['护航四架巡检机返航','Bring all four drones home'],need:1,of:p=>p.rescues>=1?1:0,done:p=>p.rescues>=1},
  {id:'full_garage',goal:['解锁全部 8 套涂装','Unlock all 8 paint swatches'],need:8,of:p=>liveryStatus(p,read('rsb.hangar',{})||{}).filter(x=>x.ready).length,done:p=>liveryStatus(p,read('rsb.hangar',{})||{}).every(x=>x.ready)},
];
export function achievements(prog=progressState()){
  return achievementDefs.map(d=>({id:d.id,goal:d.goal,done:d.done(prog),have:Math.min(d.need,d.of(prog)),need:d.need}));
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
