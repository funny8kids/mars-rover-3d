import {testPage} from './browser.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const folder='frontier';
fs.mkdirSync('shots/'+folder,{recursive:true});
await testPage(async(p,shot)=>{
 const click=s=>p.click(s,{timeout:12000}), key=k=>p.keyboard.press(k);
 const snap=async n=>{await p.mouse.move(3,3);await p.evaluate(()=>document.fonts.ready);await shot(folder+'/'+n)};
 const tick=n=>p.evaluate(n=>{for(let k=0;k<n;k++)__RSB.frame(1/30);__RSB.filmRender()},n);
 const hud=async()=>{await p.waitForSelector('#hud:visible');await p.evaluate(()=>__RSB.direct());};
 await snap('title');
 await click('#mode-race');await snap('races');await key('Escape');
 await click('#start-btn');await hud();await tick(5);
 await snap('city');await key('m');await snap('city-map');await key('Tab');await p.waitForSelector('.field-site');await snap('map');await key('1');await tick(3);
 assert.equal(await p.evaluate(()=>__RSB.field().fieldPin),0);
 console.log('route',await p.evaluate(()=>[__RSB.sol().path.length,__RSB.sol().target,__RSB.state.faults]));
 await snap('guided');
 for(const [i,x,z] of [[0,0,-175],[1,175,0],[2,0,175],[3,-175,0]]){
   await p.evaluate(([x,z,i])=>{
    const g=__RSB;g.setDay(i%2?.73:.332);g.place(x*.921,z*.921,Math.atan2(x,z));
   },[x,z,i]);await tick(24);await snap('approach-'+i);
   await p.evaluate(([x,z])=>__RSB.place(x,z,Math.atan2(-z,x)),[x,z]);await tick(50);
   console.log('dock',i,await p.evaluate(()=>[__RSB.field(),__RSB.state.pos,document.querySelector('#context').innerText]));
   await snap('dock-'+i);
 }
 assert.equal(await p.evaluate(()=>__RSB.field().outside),15);
 await key('m');await key('1');await tick(5);
 assert(await p.evaluate(()=>Math.abs(__RSB.phys().z+175)<1));
 await key('r');await click('[data-track="7"]');await tick(6);await snap('patrol');
 await key('e');await tick(6);await snap('ping');await tick(17);await snap('echo');
 await p.evaluate(()=>{__RSB.place(144,-156,1.42);});
 await tick(6);await snap('robot');
 await p.evaluate(()=>__RSB.place(149,-155,1.52));await tick(20);await snap('fix');
 await tick(37);await snap('acquired');
 await p.evaluate(()=>{__RSB.input().keys.add('KeyW');});await tick(18);assert(await p.evaluate(()=>__RSB.sol().race.idx===1));await snap('escort');
 await key('Escape');await click('#cancel');await tick(2);
 await p.setViewportSize({width:960,height:600});
 await key('m');await snap('small-map');await key('Escape');await key('Escape');await click('#paint');await p.waitForSelector('#showroom canvas');await snap('garage');
 await key('Escape');await key('Escape');await tick(150);
 const saved=await p.evaluate(()=>[JSON.parse(localStorage['rsb.sol.v2'])?.pose,__RSB.state.faults]);console.log('save',saved);
 assert(saved[0]&&Math.hypot(saved[0][0],saved[0][1])>164);
 await p.reload();await p.waitForSelector('#menu:visible',{timeout:45000});
 await p.evaluate(()=>{document.getElementById('exit-game').hidden=false;});await snap('small-menu');
 await click('#start-btn');await hud();await tick(2);
 console.log('restored',await p.evaluate(()=>[__RSB.state.pos,__RSB.field(),__RSB.state.faults]));
 assert(await p.evaluate(()=>__RSB.field().outside===15&&Math.abs(__RSB.phys().z+175)<1&&!__RSB.state.faults));
 console.log('PASS frontier guidance, landing, persistence, field map and patrol');
},{menu:true,query:'?field',width:process.env.PRESS?1920:1280,height:process.env.PRESS?1080:720});
