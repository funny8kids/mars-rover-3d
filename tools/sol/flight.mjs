import assert from 'node:assert/strict';
import {createLaunch,EVENTS,RUN_TIME,CHAPTERS,screenTime,missionTime,sample} from '../../src/fx/launch.js';
for(const [t] of EVENTS)assert(Math.abs(t-missionTime(screenTime(t)))<1e-6);
for(const fps of [15,24,30,60,90,120,144]){
 const f=createLaunch({}).start(),events=[];
 let n=0;
 while(!f.done && n<(RUN_TIME+1)*fps){
   const prev=f.met;f.update(1/fps);n++;
   assert(f.met>prev || f.done);events.push(...f.drain());
   assert(f.alt>=-.0001||f.met>=3940);
   assert(!(f.landed&&f.litBooster));
   assert(f.litUpper<=6&&f.litBooster<=33);
   assert(Number.isFinite(f.bSpeed+f.vel+f.bAlt+f.pitch+f.bPitch+f.down+f.bDown));
 }
 assert.deepEqual(events.map(e=>e.id),EVENTS.slice(1).map(e=>e[1]));
 assert(f.separated && f.landed && f.done && f.met===3947);
 assert(Math.abs(n/fps-RUN_TIME)<=1.01/fps);
 console.log('PASS',fps,'fps',n,'frames',events.length+1,'events');
}
const f=createLaunch({}).start();
f.realtime=true;
for(let n=1;n<=3957;n++){f.update(1);assert(Math.abs(n-10-f.met)<1e-5);}
assert(f.done || (f.update(.001),f.done));
assert.equal(sample(-.1).litBooster,33);
assert.equal(sample(155).litBooster,3);
assert.equal(sample(160).litUpper,6);
assert.equal(sample(165).litBooster,13);
assert.equal(sample(223).ring,false);
assert.equal(sample(414).open,0);
assert.equal(sample(507).litUpper,0);
assert.equal(sample(3940).splash,0);
f.start();f.fast=true;f.realtime=false;
f.update(1);assert.equal(f.clock,4);
for(const t of CHAPTERS.slice(1)){f.jump(1);assert(Math.abs(f.met-t)<1e-5);}
for(const t of [...CHAPTERS].reverse().slice(1)){f.jump(-1);assert(Math.abs(f.met-t)<1e-5);}
console.log('PASS original time, step, seek, engine groups, catch and splash');
