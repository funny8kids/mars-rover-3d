import assert from 'node:assert/strict';
import {openShift,takeOrder,advanceShift,finishShift,shiftBest} from '../../src/dispatch.js';
import {bestLap,recordLap} from '../../src/expedition.js';
const saved=new Map();
globalThis.localStorage={getItem:k=>saved.get(k),setItem:(k,v)=>saved.set(k,v)};
const s=openShift();
assert(!takeOrder(s,-1,0));
assert(!advanceShift(s,{},0,300));
let tours=0;
for(let n=0;n<28;n++){
  const offer=s.offers[0],old=s.score,chain=s.chain;
  assert.equal(new Set(s.offers.map(q=>q.to)).size,3);
  assert(!s.offers.some(q=>q.to===s.at));
  assert.equal(offer.bonus,[85,60,110][offer.kind]+Math.min(5,chain)*25);
  const p=takeOrder(s,0,9),car={...p,speed:0,impact:0};
  assert(!takeOrder(s,1,0));
  const ok=n<12||n>14;
  if(!ok&&offer.kind===0)s.job.time+=offer.limit;
  if(!ok&&offer.kind===1)car.impact=5;
  assert(!advanceShift(s,car,9,.5));
  car.speed=2;car.impact=0;assert(!advanceShift(s,car,9,.21));
  assert.equal(s.job.hold,0);car.speed=0;
  const result=advanceShift(s,car,ok?17:16,.851);
  assert.equal(result.earned,ok);
  assert.equal(s.score-old,offer.base+(ok?offer.bonus:0));
  assert.equal(s.chain,ok?chain+1:0);
  if(result.firstTour)tours++;
}
assert.equal(tours,1);
assert(finishShift(s));assert.equal(shiftBest(),s.score);
assert(!finishShift(openShift()));
for(const truck of [false,true]){
  const time=truck?24:20;
  assert(recordLap({truck,best:null,t:time,course:0,trace:[[1,2,3]],splits:[time]}));
}
assert.equal(bestLap(0,false).time,20);assert.equal(bestLap(0,true).time,24);
console.log('PASS 28 contracts • timeout, impact, drift, interrupted stop, bonus cap, tour bonus, personal best and separate ghosts');
