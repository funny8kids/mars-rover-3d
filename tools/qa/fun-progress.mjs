// WP-F4 · time-trial medal ladder, records, rewards and livery unlock pacing.
// Run from the repo root:  .scratch/node/bin/node tools/qa/fun-progress.mjs
// Uses the minimum browser mocks needed by src/expedition.js (localStorage + document).
globalThis.localStorage={_d:{},getItem(k){return this._d[k]??null},setItem(k,v){this._d[k]=String(v)},removeItem(k){delete this._d[k]}};
globalThis.document={body:{classList:{add(){},remove(){},toggle(){}},appendChild(){}},getElementById(){return null},createElement(){return {style:{setProperty(){}},classList:{add(){}},append(){}}},addEventListener(){},querySelectorAll(){return []}};
globalThis.window=globalThis;

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const fs=u=>readFileSync(new URL(u,import.meta.url),'utf8');
const EXP=fs('../../src/expedition.js'), LIV=fs('../../src/vehicle/livery.js');

const exp=await import('../../src/expedition.js');
const liv=await import('../../src/vehicle/livery.js');
const {circuit}=await import('../../src/frontier.js');
const {
  courses,goalsFor,medalTier,medal,aceTime,medalReward,recordLap,bestLap,lapMedalRecord,lapPoints,
  progressState,recordProgress,write,read,freshStats,loadGame,saveGame,tr,syncLiveries,achievements,achievementDefs,
} = exp;
const {LIVERIES,LIVERY_UNLOCKS,liveryReady,liveryProgress,liveryStatus}=liv;

const reset=()=>{localStorage._d={};};
const put=(k,v)=>localStorage.setItem(k,JSON.stringify(v));
const get=k=>JSON.parse(localStorage.getItem(k)??'null');
let checks=0;
const ok=(cond,msg)=>{assert.ok(cond,msg);checks++;};
const eq=(a,b,msg)=>{assert.deepEqual(a,b,msg);checks++;};
const section=s=>console.log('\n── '+s+' ──');

// ── 1. static contract of the two touched source files ─────────────────────────────
section('1. source contracts (keeps existing static audits green)');
eq(courses.length,3,'3 time-trial courses');
eq(courses.map(c=>c.path.length),[8,14,17],'course gate counts unchanged');
eq(courses.map(c=>c.name[0]),['环站短道','暮色折返','极夜穿越'],'course names unchanged');
for(const [i,c] of courses.entries()){
  eq(c.par.length,3,`course ${i} par still [gold,silver,bronze] for ui/shell.js`);
  ok(Number.isFinite(c.ace)&&c.ace<c.par[0],`course ${i} ace sits inside gold`);
}
eq(LIVERIES.length,8,'8 liveries');
eq((LIV.match(/zh\s*:\s*'/g)||[]).length,8,'livery.js still has exactly 8 zh: palette labels (m15/m4 audits count this)');
eq(LIVERY_UNLOCKS.length,8,'8 unlock definitions');
for(const u of LIVERY_UNLOCKS) eq(u.goal.length,2,`unlock ${u.id} has zh+en goal`);
for(const s of ['stats.boost>.38',"perks.has('motor')?1/4.5:1/3",'.075+(drift?',"perks.has('habitat')?.6:.3",'export function drive'])
  ok(EXP.includes(s),'expedition.js keeps '+s);
eq((EXP.match(/\{name:\[/g)||[]).length,3,'3 time-trial course objects use {name:[');
ok(!new RegExp('^\\s*inertial\\s*:\\s*\\[','m').test(EXP),'no inertial:[ key collides with firstNightData check');
eq(circuit.par,[58,79,115],'frontier circuit par unchanged');

// ── 2. medal ladder boundaries and labels ──────────────────────────────────────────
section('2. medal boundaries (platinum / gold / silver / bronze / finisher)');
for(const [i,c] of courses.entries()){
  const g=goalsFor(c);
  eq(g.map(x=>x.key),['platinum','gold','silver','bronze'],`course ${i} 4-tier ladder`);
  eq([g[1].time,g[2].time,g[3].time],c.par,`course ${i} ladder times match par`);
  eq(g[0].time,aceTime(c),`course ${i} ace time`);
  eq(medalTier(c,c.ace),0); eq(medal(c,c.ace),'白金');
  eq(medalTier(c,c.ace+0.001),1,'just over ace -> gold');
  eq(medalTier(c,c.par[0]),1); eq(medal(c,c.par[0]),'金牌');
  eq(medalTier(c,c.par[0]+0.001),2); eq(medal(c,c.par[1]),'银牌');
  eq(medalTier(c,c.par[1]+0.001),3); eq(medal(c,c.par[2]),'铜牌');
  eq(medalTier(c,c.par[2]+0.001),4); eq(medal(c,c.par[2]+0.001),'完赛');
  eq(medalTier(c,NaN),4,'NaN -> finisher, never throws');
  for(const v of [-1,0,Infinity]) ok(medalTier(c,v)>=0&&medalTier(c,v)<=4,'pathological time stays in 0..4');
}
// Old 1.4 semantics for a synthetic course with no explicit ace: 0.97*par[0] is the only addition.
const syn={par:[10,20,30]};
eq(aceTime(syn),9.7,'default ace = round1(0.97*gold)');
eq([medalTier(syn,9.7),medalTier(syn,9.71),medalTier(syn,10),medalTier(syn,10.01),medalTier(syn,20),medalTier(syn,20.01),medalTier(syn,30),medalTier(syn,30.01)],
   [0,1,1,2,2,3,3,4],'synthetic boundary table');
// For every time above the ace line the old 1.4 medal index maps 1:1 onto the new ladder.
for(const c of courses){
  for(const t of [c.ace+0.01,c.par[0],c.par[0]+0.01,c.par[1],c.par[1]+0.01,c.par[2],c.par[2]+0.01,999]){
    const oldIdx=Math.min(4,c.par.filter(g=>t>g).length+1); // old 0 fails=Gold(1) .. 3 fails=Finisher(4)
    eq(medalTier(c,t),oldIdx,'old medal semantics preserved above ace for '+t);
  }
}
// Rift circuit (frontier.js object) is graded through the same ladder without editing frontier.js.
eq(medalTier(circuit,58),1,'Rift circuit 58 s still gold');
eq(medalTier(circuit,56.3),0,'Rift circuit implicit ace 56.3 s');

// ── 3. old 1.4 save compatibility ──────────────────────────────────────────────────
section('3. old save still loads; legacy unlocks and laps survive');
reset();
const oldSave={version:2,rigs:['launch','motor'],samples:[[true,false,true]],time:420,power:.72,day:.4,pose:[12,8,.5],
  stats:{...freshStats(),perfect:2,fixes:1},complete:false};
put('rsb.sol.v2',oldSave);
put('rsb.lap.0',{time:20.5,trace:[[0,0,0]],splits:[20.5]});
put('rsb.lap.t8.1',{time:36,trace:[[0,0,0]],splits:[36]});
put('rsb.hangar',{paint:3,truck:true,1:true,3:true,6:true,7:true});
put('rsb.passport',15); put('rsb.mail',63); put('rsb.nightshift.v1',3799);
put('rsb.cargo.0',1900); put('rsb.cargo.1',1800); put('rsb.frontier.v1',{score:1500,sites:15});
const loaded=loadGame();
ok(loaded&&loaded.version===2&&loaded.stats.perfect===2&&loaded.pose[0]===12,'loadGame reads 1.4 rsb.sol.v2 unchanged');
eq(bestLap(0,false).time,20.5,'old lap key readable');
eq(bestLap(1,true).time,36,'old T-8 lap key readable');
const oldHangar=get('rsb.hangar');
const ps=progressState();
eq([ps.perfect,ps.stamps,ps.letters,ps.deliveries,ps.nightBest,ps.campaign],[2,4,6,2,3799,false],'legacy keys hydrate progressState');
ok(liveryReady(1,ps,oldHangar)&&liveryReady(3,ps,oldHangar)&&liveryReady(6,ps,oldHangar)&&liveryReady(7,ps,oldHangar),'legacy awards stay unlocked even if new rules unmet');
eq(write('rsb.hangar',{...oldHangar,paint:1,truck:false}),true,'equip write is accepted');
eq(read('rsb.hangar',{}),{paint:1,truck:false,1:true,3:true,6:true,7:true},'old booleans preserved, paint/truck updated');
eq(lapMedalRecord(0,false).best,2,'old 20.5 s lap hydrated as silver on the new ladder');
eq(lapMedalRecord(0,false).claimed,[],'old save gets no retroactive reward claim');
eq(saveGame({...oldSave,time:421}),true,'saveGame write returns true');
eq(loadGame().time,421,'saveGame round-trips version 2');
eq(progressState().perfect,2,'old save perfect count banked into rsb.progress.v1 on first write');
saveGame({...oldSave,time:422,stats:{...freshStats(),perfect:0}});
eq(progressState().perfect,2,'new expedition resetting stats.perfect does not erase cumulative perfects');
saveGame({...oldSave,time:423,stats:{...freshStats(),perfect:1}});
eq(progressState().perfect,3,'next run perfect adds on top of the banked total');

// ── 4. fresh save: premature unlocks refused, reward ledger works ───────────────────
section('4. fresh save gate + first-time medal rewards');
reset();
eq(write('rsb.hangar',{3:true}),false,'livery 3 refused on blank save');
eq(write('rsb.hangar',{1:true}),false,'livery 1 refused on blank save');
eq(write('rsb.hangar',{6:true}),false,'livery 6 refused on blank save');
eq(write('rsb.hangar',{7:true}),false,'livery 7 refused on blank save');
eq(read('rsb.hangar',{}),{},'nothing persisted after refused awards');
eq(liveryStatus(progressState(),read('rsb.hangar',{})).filter(x=>x.ready).map(x=>x.index),[0],'fresh save only owns index 0');
const aFresh=achievements();
eq(aFresh.length,achievementDefs.length,'achievement list length');
ok(aFresh.every(a=>a.done===false),'all achievements false on a blank save');

// recordLap: PB + reward claims, idempotent, per truck.
const lap=(course,truck,t,best=null)=>({course,truck,t,best,trace:[[0,0,0]],splits:[t]});
eq(recordLap(lap(0,false,21.5)),true,'first lap is PB');
eq(lapMedalRecord(0,false).best,2,'21.5 s = silver on course 0');
eq(lapMedalRecord(0,false).claimed,[2,3],'silver claims silver+bronze');
eq(lapPoints(),medalReward(2)+medalReward(3),'lap points = silver+bronze rewards (420)');
eq(recordLap(lap(0,false,20.1,{time:21.5})),true,'faster lap is PB (20.1 < 21.5)');
eq(lapMedalRecord(0,false).best,1,'20.1 s = gold');
eq(lapMedalRecord(0,false).claimed,[1,2,3],'gold adds gold claim once');
eq(lapPoints(),600+300+120,'points now 1020');
eq(recordLap(lap(0,false,21.9,{time:20.1})),false,'slower lap is not PB');
eq(lapMedalRecord(0,false).best,1,'slower lap does not downgrade best ticket');
eq(lapPoints(),1020,'no double reward on slower lap');
eq(recordLap(lap(0,true,19.25)),true,'T-8 19.25 s platinum on course 0');
eq(lapMedalRecord(0,true).claimed,[0,1,2,3],'platinum claims all four tiers');
eq(lapPoints(),1020+1000+600+300+120,'T-8 slot pays 2020 once');
eq(bestLap(0,false).time,20.1,'RD-06 PB stored under rsb.lap.0');
eq(bestLap(0,true).time,19.25,'T-8 PB stored under rsb.lap.t8.0 (separate ghosts)');
eq(recordLap({course:0,truck:false,t:NaN,trace:[]}),false,'non-finite time does not throw or write');
recordProgress('perfect',1); recordProgress('perfect',2); recordProgress('perfect',3); recordProgress('perfect',4);
eq(progressState().perfect,4,'explicit perfect counter accumulates');
eq(liveryProgress(1,progressState()).done,false,'4 perfects is still one short');
recordProgress('perfect',5);
eq(progressState().perfect,5,'5th perfect reaches requirement');
eq(syncLiveries([1]),[1],'syncLiveries awards Polar Ice at 5 perfects');
eq(read('rsb.hangar',{})[1],true,'Polar Ice persisted');
eq(liveryProgress(2,{deliveries:2,nightBest:1799}).done,false,'Sakura refuses 2 routes/1799 PT');
eq(liveryProgress(2,{deliveries:3,nightBest:0}).done,true,'Sakura accepts 3 routes');
eq(liveryProgress(2,{deliveries:0,nightBest:1800}).done,true,'Sakura accepts a 1800 PT shift');

// ── 5. deterministic player timeline: when does each swatch unlock? ─────────────────
section('5. progression timeline (deterministic hasty-player model)');
reset();
const times={0:0};
const mark=()=>{const h=get('rsb.hangar')||{};for(let i=0;i<8;i++)if(h[i]===true&&times[i]===undefined)times[i]=now;};
let now=0;
const step=(dt,fn)=>{now+=dt;fn&&fn();mark();};
const tryUnlock=i=>{const h=get('rsb.hangar')||{};if(h[i])return false;h[i]=true;return write('rsb.hangar',h);};
const saveAt=(complete,perfect)=>write('rsb.sol.v2',{version:2,rigs:[],samples:[],time:now,power:.8,day:.4,pose:[0,0,0],
  stats:{...freshStats(),perfect},complete});
const lapRun=(course,truck,t,extra=0)=>{recordLap({course,truck,t,best:null,trace:[[0,0,0]],splits:[t]});if(t<=courses[course].par[0])tryUnlock(3);};

// 0:00-0:50  two exploratory runs of trial 1 without boost (silver, then silver again).
step(25,()=>lapRun(0,false,21.5));
step(25,()=>lapRun(0,false,21.0));
ok(times[3]===undefined,'no gold without boost -> Voltage still locked after two 21 s laps');
// 0:50-3:15  one full night shift (2200 PT) — unlocks Sakura at the end of the shift.
step(145,()=>write('rsb.nightshift.v1',2200));
eq(times[2],195,'Sakura unlocks at 195 s via a 2200 PT shift');
// 3:15-6:00  three distinct delivery routes (main.js calls unlock(2) after each).
for(let i=0;i<3;i++) step(50,()=>{write('rsb.cargo.'+i,1800);tryUnlock(2);});
// 5:15-6:30? A rescue win BEFORE the campaign must not award Lifeline any more.
step(0,()=>{write('rsb.frontier.v1',{score:1600,sites:15});tryUnlock(7);});
ok(times[7]===undefined,'pre-campaign rescue win does not unlock Lifeline');
// 6:00-15:00 campaign: four perfect links then launch+recovery.
step(75,()=>recordProgress('perfect',1));
step(80,()=>recordProgress('perfect',2));
step(80,()=>recordProgress('perfect',3));
step(80,()=>{recordProgress('perfect',4);saveAt(false,4);});
ok(times[1]===undefined,'4 perfect links not enough for Polar Ice');
step(75,()=>{recordProgress('perfect',5);saveAt(false,5);});
eq(times[1],735,'Polar Ice unlocks on the 5th cumulative perfect link (t=735 s)');
step(150,()=>{saveAt(true,5);tryUnlock(4);});
eq(times[4],885,'Eclipse unlocks at campaign completion (t=885 s)');
// 15:00-16:12 four pit-bay stops; stamps alone are no longer enough.
step(18,()=>write('rsb.passport',1)); step(18,()=>write('rsb.passport',3));
step(18,()=>write('rsb.passport',7)); step(18,()=>{write('rsb.passport',15);tryUnlock(6);});
ok(times[6]===undefined,'4 pit stamps without all-silver still locked');
// 16:12-17:32 two no-boost silver laps (courses 2 and 3) complete all-silver -> Aurora.
step(40,()=>lapRun(1,false,37.0));
step(40,()=>lapRun(2,false,39.5));
eq(times[6],1037,'Aurora unlocks when all three trials are silver+ with stamps+campaign (t=1037 s)');
ok(times[3]===undefined,'silver-only trial runs still have not unlocked Voltage');
// 17:17-21:17 six letters (4 min).
step(240,()=>{write('rsb.mail',63);tryUnlock(5);});
eq(times[5],1277,'Nightfall unlocks with all six letters (t=1277 s)');
// 21:17-22:37 three boosted gold laps (T-8 19.25 platinum, RD 33.5 gold, RD 36.5 gold).
step(25,()=>lapRun(0,true,19.25));
ok(times[3]===undefined,'one gold (even platinum) is not enough for Voltage');
step(25,()=>lapRun(1,false,33.5));
ok(times[3]===undefined,'two golds are not enough for Voltage');
step(30,()=>lapRun(2,false,36.5));
eq(times[3],1357,'Voltage unlocks on the third trial gold (t=1357 s)');
// 22:37-25:27 rescue run after campaign+golds, with the patched counter.
step(170,()=>{write('rsb.frontier.v1',{score:1800,sites:15});recordProgress('rescue');tryUnlock(7);});
eq(times[7],1527,'Lifeline unlocks on the post-campaign rescue win (t=1527 s)');
eq(Object.keys(times).map(Number).sort((a,b)=>a-b),[0,1,2,3,4,5,6,7],'all 8 swatches unlocked');
const full=Math.max(...Object.values(times));
ok(full>=1500,'full collection is not exhausted in the first 25 minutes under the hasty model');
eq(lapPoints(),420+1020+1020+2020,'first-time medal rewards paid exactly once per tier/slot (4480)');
eq(lapMedalRecord(0,true).claimed,[0,1,2,3],'platinum slot claims all four tiers');
ok(achievements().every(a=>a.done),'all 8 achievements done at full collection');
console.log('  unlock seconds:',JSON.stringify(times));
// Old 1.4 rules over the same activity stream for an apples-to-apples "before" line:
const oldTimes={0:0,3:25,2:58,6:195,7:195+0}; // trial0 gold 21.5<=23 at 25 s; first night order ~58 s; night stamps -> Aurora ~195 s
oldTimes[1]=580; // 3rd perfect in one campaign
oldTimes[4]=885; oldTimes[5]=1277; oldTimes[7]=365; // old rescue was title-farmable right after the night shift
const oldTitle=Math.max(oldTimes[2],oldTimes[3],oldTimes[6],170+195);
const old300=Object.values(oldTimes).filter(t=>t<=300).length;
const new300=Object.values(times).filter(t=>t<=300).length;
eq(new300,2,'new: default + Sakura only in the first 5 minutes');
ok(old300>=4,'old: default + 3 farmed swatches in the first 5 minutes');
ok(oldTitle<=400,'old: 4 title-farmable swatches (incl. default) within ~6 min');
console.log('  old-rule (before) earliest:',JSON.stringify(oldTimes),
  '| title-path 4 swatches before:',oldTitle,'s | swatches-incl-default <=300 s: old',old300,'-> new',new300);

// Rescue fallback without the main.js counter patch: campaign + 3 golds + frontier score.
reset();
saveGame({time:1,power:.8,day:.4,pose:[0,0,0],rigs:[],samples:[],stats:{...freshStats(),perfect:0},complete:true});
put('rsb.frontier.v1',{score:1800,sites:15});
for(const [ci,t] of [[0,19.25],[1,33.5],[2,36.5]]) recordLap({course:ci,truck:true,t,best:null,trace:[[0,0,0]],splits:[t]});
ok(!liveryReady(7,progressState(),{}),'strict liveryReady(7) stays false without the rescue counter (no false auto-award)');
eq(read('rsb.hangar',{})[7],undefined,'recordLap sync did not pre-award Lifeline');
eq(tryUnlock(7),true,'unlock(7) succeeds after campaign + 3 golds + rescue best (legacy main.js path)');
eq(get('rsb.hangar')[7],true,'Lifeline persisted through the no-patch path');

console.log(`\nPASS ${checks} assertions • time-trial ladder + old-save compatibility + livery pacing`);
