import { tr, read, write } from './expedition.js';
import { dist } from './ui/guidance.js';
import { fmtTime } from './ui.js';

export const deliveries=[
  {name:['给温室的第一场雨','Rain for the greenhouse'],day:.318,limit:95,
    story:['水培舱只剩最后一罐水。运送冰芯，停车卸货。','Get the ice cores to hydroponics. Stop to unload.'],
    start:[-67,30],stops:[[8,79,'科研区','Labs'],[50,85,'提纯站','Refinery'],[-54,64,'温室','Greenhouse']]},
  {name:['夜班来信','Night mail'],day:.91,limit:108,
    story:['地球的回信到了。在夜班结束前，把它送到每一座灯塔。','Bring messages from Earth to the four beacons before dawn.'],
    start:[28,-82],stops:[[53,-76,'通讯阵列','Relay'],[-2,-44,'整备场','Motor pool'],[-64,-42,'发射台','Pad'],[-54,64,'生活舱','Habitat']]},
  {name:['最后一枚陀螺仪','The last gyroscope'],day:.695,limit:125,fragile:true,
    story:['带着精密陀螺仪穿过风墙。碰撞损伤加倍。','Cross the dust front with a fragile gyro. Impacts do double damage.'],
    start:[-75,30],stops:[[-64,-42,'发射台','Pad'],[53,-76,'通讯阵列','Relay'],[86,44,'工厂','Plant'],[8,79,'科研区','Labs'],[-16,-17,'观礼台','Deck']]},
];

export const mineHaul={name:['深井矿石回收','Mine ore recovery'],day:.664,limit:112,
  story:['深井吊笼已经升到地面。把矿石送去风站、冰矿提炼厂和物流港。','The mine lift is up. Deliver the ore to the wind farm, ice refinery and cargo port.'],
  start:[0,-175],job:3,stops:[[0,175,'风力发电站','Wind farm'],[34,10,'冰矿提炼厂','Ice refinery'],[16,-34,'自动物流港','Cargo port']]};
mineHaul.path=mineHaul.stops.map(([x,z])=>[x,z]);
export const stormRelay={name:['风暴转运','Storm relay'],day:.048,limit:138,job:4,
  story:['沙暴将在外环闭合。沿四座边站转运耐候电池，货物完整度决定救援补给。','The storm is closing over the rim. Carry weather cells between all four frontier stations before the relief window shuts.'],
  start:[0,-175],stops:[[175,0,'风力发电站','Wind farm'],[0,175,'深井矿场','Mine lift'],[-175,0,'救援机库','Rescue hangar'],[0,-175,'深空天文台','Observatory']]};
stormRelay.path=stormRelay.stops.map(([x,z])=>[x,z]);

// ── Risk ↔ reward, made legible ──────────────────────────────────────────────
// One source of truth for the unload radius: the viewing-deck apron is roomier (19 m)
// than an ordinary 11 m pad. The HUD, the judge and main's nav ring all call this, so
// "park here" can never disagree with what actually counts as parked.
export const stopRadius=gate=>gate&&gate.x===-16?19:11;

// Integrity grades, best first. `min` is the lowest integrity that earns the grade;
// `mult` scales the (time + integrity) base, `flat` is the grade's PT thank-you, and
// zh/en is the title the HUD and the debrief print beside the percentage. The S grade
// is exactly "no hit at all": any impact deals more than 2 points (`hitScale` ≥ 2 and
// impact > 3), so 100 is only reachable by a clean run — and the gate is `>=100`, not
// a rounded percentage, so a displayed 100% can never lose the grade.
export const cargoTiers=[
  {id:'S',min:100,mult:1.25,flat:120,zh:'无瑕转运',en:'Flawless'},
  {id:'A',min:80, mult:1.10,flat:60, zh:'完好送达',en:'Intact'},
  {id:'B',min:50, mult:0.95,flat:20, zh:'带伤送达',en:'Bruised'},
  {id:'C',min:1,  mult:0.75,flat:0,  zh:'勉强送达',en:'Limping'},
];
// Time grade: the clock pays a multiplier at two visible thresholds, so "push for the
// rush bonus or protect the cargo" is a decision the HUD can name (`clockTier`).
export const clockTiers=[
  {id:'rush',min:.30,mult:1.25,zh:'疾风',en:'Rush'},
  {id:'steady',min:.12,mult:1.12,zh:'准点',en:'On time'},
  {id:'clutch',min:0,mult:1,zh:'压哨',en:'Clutch'},
];
export const cleanLegPt=25, cleanRunPt=75;
// `fragile` is authored on the gyro run; the old `job===2` test stays as a fallback so
// any stored race/cargo object from before this change keeps x4 damage.
export const hitScale=c=>c?.fragile||c?.job===2?4:2;
export function cargoTier(integrity){
  const v=Number.isFinite(integrity)?integrity:0;
  return cargoTiers.find(t=>v>=t.min)||cargoTiers[cargoTiers.length-1];
}
export function clockTier(c,t){
  const frac=c.limit>0?Math.max(0,(c.limit-t)/c.limit):0;
  return clockTiers.find(k=>frac>=k.min)||clockTiers[clockTiers.length-1];
}
// Display floor, matching the `>= min` gate: 79.9 shows 79% (B), never 80% (A).
export const cargoPct=integrity=>Math.max(0,Math.min(100,Math.floor((Number.isFinite(integrity)?integrity:0)+1e-9)));

export const freightBest=i=>read('rsb.cargo.'+i,0);
// The debrief adds a course top-up after packageStep returns; this is the one place
// that knows what it is (it used to be keyed on the trial index in main.js, so a gyro
// run launched from the menu — same index 5 as the mine — was paid the mine's +300).
export function cargoCourseBonus(c,race,result){
  if(!c||result?.failure)return 0;
  if(c.job===3)return 300;
  if(c.job===4)return cargoTier(race?.integrity).id==='S'?450:0;
  return 0;
}
export function recordFreight(c,score){
  if(!c||!Number.isFinite(score)||score<=0)return false;
  if(score>freightBest(c.job)){write('rsb.cargo.'+c.job,score);return true;}
  return false;
}
export function freight(index){
  const d=deliveries[index];
  return {...d,job:index,path:d.stops.map(([x,z])=>[x,z])};
}
// Per-run counters live under a private key on the race object so main's existing
// `Object.assign(race,{...})` keeps working: a fresh run shows up as t/idx moving
// backwards or integrity jumping back up. Nothing here is persisted.
function cargoRun(race,integrity){
  const prev=race._cargoRun;
  if(prev&&prev.course===race.course&&race.t>=prev.lastT&&race.idx>=prev.idx&&integrity<=prev.integrity+1e-9)return prev;
  return race._cargoRun={course:race.course,lastT:race.t,integrity,idx:race.idx,hits:0,legHit:false,cleanLegs:0};
}
export function packageStep(race,phys,dt,audio){
  const c=race.cargo,p=race.gates[race.idx];
  const step=Number.isFinite(dt)?Math.max(0,dt):0;
  if(!Number.isFinite(race.integrity))race.integrity=0;
  if(!Number.isFinite(race.hold))race.hold=0;
  const run=cargoRun(race,race.integrity);
  const impact=Number.isFinite(phys.impact)?phys.impact:0;
  race.hitDelay=Math.max(0,(Number.isFinite(race.hitDelay)?race.hitDelay:0)-step);
  if(impact>3&&!race.hitDelay){
    race.integrity=Math.max(0,race.integrity-(impact-2)*hitScale(c));
    race.hitDelay=.55;run.hits++;run.legHit=true;
    audio?.cue?.('miss');
  }
  const near=!!p&&dist(phys,p)<stopRadius(p);
  if(near&&phys.speed<1.55){
    race.hold+=step;
    if(race.hold>=1.4){
      race.hold=0;race.idx++;
      if(!run.legHit)run.cleanLegs++;
      run.legHit=false;
      audio?.cue?.('checkpoint');
    }
  }else race.hold=0;
  run.lastT=race.t;run.integrity=race.integrity;run.idx=race.idx;
  const failure=race.integrity<=0||race.t>=c.limit;
  if(!failure&&race.idx<c.stops.length)return null;
  const clock=clockTier(c,race.t);
  if(failure){
    return {score:0,failure:true,reason:race.integrity<=0?'integrity':'time',tier:'-',title:'',
      cleanLegs:run.cleanLegs,hits:run.hits,clean:0,bonus:0,clock:clock.id};
  }
  const {score,clean,tier}=cargoScore(c,race.t,race.integrity,run.cleanLegs,run.hits);
  recordFreight(c,score);
  return {score,failure:false,reason:'',tier:tier.id,title:tr(tier.zh,tier.en),clock:clock.id,
    cleanLegs:run.cleanLegs,hits:run.hits,clean,bonus:clean};
}
// Pure score for a finished run: time grade × integrity grade + clean-leg + clean-run.
// Exported so the debrief/tests read the same formula packageStep pays out.
export function cargoScore(c,t,integrity,cleanLegs,hits){
  const clock=clockTier(c,t),tier=cargoTier(integrity);
  const clean=cleanLegs*cleanLegPt+(hits===0?cleanRunPt:0);
  const base=Math.ceil(Math.max(0,c.limit-t)*10*clock.mult+Math.max(0,integrity)*6);
  return {score:Math.round(base*tier.mult)+tier.flat+clean,base,clean,tier,clock};
}
export function freightText(race,player){
  const c=race.cargo, s=c.stops[race.idx];
  if(!s)return {};
  const gate=race.gates[race.idx];
  const near=dist(player,gate)<stopRadius(gate);
  const clock=fmtTime(c.limit-race.t);
  const mine=c.name?.[0]==='深井矿石回收';
  const storm=c.name?.[0]==='风暴转运';
  const tier=cargoTier(race.integrity),ct=clockTier(c,race.t),pct=cargoPct(race.integrity);
  const run=race._cargoRun;
  const label=mine?['矿石完整度','Ore integrity']:storm?['电池完好度','Cell integrity']:['货物完好度','Cargo integrity'];
  return {
    tag:tr(mine?'深井运输':storm?'风暴转运':'货运',mine?'MINE HAUL':storm?'STORM RELAY':'CARGO')+'  '+(race.idx+1)+' / '+c.stops.length+'   ·   '+clock+'   ·   '+tr(ct.zh,ct.en),
    goal:tr(s[2],s[3]),
    task:tr(...label)+' '+pct+'%   '+tier.id+' '+tr(tier.zh,tier.en),
    progress:pct*.01,
    context:race.hitDelay?tr(mine?'颠簸 · 矿石受损':storm?'沙暴冲击 · 电池受损':'撞击 · 货物受损',mine?'Rough ground · ore damaged':storm?'Storm impact · cells damaged':'Impact · cargo damaged')
      :near?tr('刹停卸货  ','Park to unload  ')+Math.floor(race.hold/1.4*100)+'%'
      :ct.id==='clutch'?tr('压哨 · 剩余时间不足','Clutch · time nearly up')
      :run?.cleanLegs?tr('干净路段 ×','Clean legs ×')+run.cleanLegs:'',
    help:tr(mine?'避开坑洼　空格 刹停卸矿':storm?'穿过沙暴　空格 刹停卸货':'避开碰撞　空格 刹停卸货',
      mine?'Avoid rough ground · Space to unload ore':storm?'Through the storm · Space to stop & deliver':'Avoid impacts · Space to stop & deliver'),
    tier:tier.id,title:tr(tier.zh,tier.en),clock:ct.id,cleanLegs:run?.cleanLegs??0,
  };
}
