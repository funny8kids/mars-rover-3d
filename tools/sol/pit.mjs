import assert from 'node:assert/strict';
import {testPage} from './browser.mjs';
const traps=[[-85.1,71.4],[-89.6,64.6],[-64.6,62.2],[18.4,108.8],[-68.3,62.2],[-82.2,53.2]];
await testPage(async(p,shot)=>{
 const tick=n=>p.evaluate(n=>{for(let j=0;j<n;j++)__RSB.frame(1/30);__RSB.filmRender()},n);
 const shotAt=async(x,z,yaw,day,name)=>{
   await p.evaluate(([x,z,yaw,day])=>{__RSB.setDay(day);__RSB.place(x,z,yaw)},[x,z,yaw,day]);
   await tick(60);await shot(name);
 };
 await p.evaluate(()=>{__RSB.vehicle();__RSB.setFilm(0,.62)});
 let i=0;
 for(const [x,z,angle] of [[16,-34,1.57],[34,10,0],[14,34,-1.57],[-26,0,3.14]]){
   await shotAt(x,z,angle,.72+i*.035,'pit-'+i);
   const s=await p.evaluate(()=>[+localStorage['rsb.passport'],document.getElementById('context').textContent,__RSB.sol().stats.boost]);
   console.log('bay',i,s);assert.equal(s[0],2**(++i)-1);assert.equal(s[2],1);
 }
 assert(await p.evaluate(()=>JSON.parse(localStorage['rsb.hangar'])[6]));
 await p.keyboard.press('Escape');await p.click('#paint');await p.waitForSelector('#showroom canvas');
 await p.click('#t8');await p.click('#swatches [data-paint="6"]');await p.click('#equip');
 await p.mouse.move(30,50);await p.waitForTimeout(320);await shot('pit-aurora');
 await p.keyboard.press('Escape');await p.keyboard.press('Escape');
 await p.evaluate(()=>__RSB.trial(6));await tick(32);await shot('pit-menu');
 await p.setViewportSize({width:960,height:600});await tick(5);
 await shot('pit-small');
 assert(!await p.isVisible('#jet'));
 await p.keyboard.press('3');await tick(22);assert(await p.isVisible('#jet'));
 await p.keyboard.press('Escape');await p.click('#lang-btn');await p.click('#resume');
 await p.keyboard.press('r');await tick(40);await shot('pit-small-en');
 assert(!await p.isVisible('#jet'));await p.click('#orders button:nth-of-type(2)');
 await tick(16);assert(await p.isVisible('#jet'));await p.evaluate(()=>__RSB.leaveTrial());
 // Sweep the six possible corner pockets in the previous housing district
 // and rim with both real physics bodies, 8 starting headings each.
 const runs=await p.evaluate(points=>{
   const g=__RSB,Physics=g.phys().constructor,cols=g.filmBase().colliders;
   const results=[];
   for(const truck of [false,true])for(const [x,z] of points){
     const runs=[];
     for(let i=0;i<8;i++){
       const v=new Physics(x,z,i*Math.PI/4);v.truck=truck;
       let reached=0;
       for(let k=0;k<210;k++){
         v.update(1/30,{gas:1,brake:0,steer:k<48?0:k<97?1:0,drift:0,boost:0},cols,{vx:0,vz:0,soft:0,gust:0});
         reached=Math.max(reached,Math.hypot(v.x-x,v.z-z));
         if(reached>6)break;
       }
       if(reached<=6){
         // Try a reverse arc when the nose faces a rim rock.
         console.log('reverse',x,z,i);
         for(let k=0;k<180;k++){
           v.update(1/30,{gas:0,brake:1,steer:k<40?-1:0,drift:0,boost:0},cols,{vx:0,vz:0,soft:0,gust:0});
           reached=Math.max(reached,Math.hypot(v.x-x,v.z-z));
           if(reached>6)break;
         }
       }
       runs.push(reached>6);
     }
     results.push({truck,x,z,exitHeadings:runs.filter(Boolean).length});
   }
   return results;
 },traps);
 console.table(runs);assert(runs.every(v=>v.exitHeadings===8));
 console.log('PASS stamp, reward, small layout, pocket exits');
},{width:1920,height:1080});
