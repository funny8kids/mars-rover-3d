import {_electron as electron} from 'playwright-core';
import path from 'node:path';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const executablePath=path.resolve(process.env.GAME_EXE||'release/RedStarbase-Win64/RedStarbase.exe');
const dir=path.resolve('shots','desktop-'+Date.now());
fs.mkdirSync(dir,{recursive:true});
const boot=async (round)=>{
 const app=await electron.launch({executablePath,args:['--user-data-dir='+dir,'--mute-audio'],timeout:24000});
 const errors=[];
 try{
   await app.evaluate(({app},dir)=>app.setPath('pictures',dir),dir);
   const p=await app.firstWindow({timeout:20000});
   await app.evaluate(({BrowserWindow})=>{
     const win=BrowserWindow.getAllWindows()[0];
     win.webContents.setBackgroundThrottling(false);
     win.setFocusable(false);
     win.setIgnoreMouseEvents(true);
     win.setSkipTaskbar(true);
     win.setOpacity(0);
     win.showInactive();
   });
   p.on('pageerror',e=>{errors.push(String(e));console.error(e);});
   p.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,220));errors.push(m.text());}});
   p.on('requestfailed',r=>{
     console.log('network',r.failure()?.errorText,r.url().slice(0,160));
     if(!r.failure()?.errorText?.includes('ABORTED'))errors.push(r.url());
   });
   const shot=n=>process.env.GAME_EXE?Promise.resolve():p.screenshot({path:'shots/exe-'+n+'.jpg',quality:95,timeout:12000});
   await p.waitForSelector('#menu:visible, #reload:visible',{timeout:75000});
   console.log(p.url(),await p.evaluate(()=>document.body.innerText.slice(0,160)));
   assert(await p.evaluate(()=>window.desktop && !window.__RSB && document.querySelector('#reload').hidden));
   if(!round){
     await shot('menu');
     await p.click('#garage');await p.waitForSelector('#showroom canvas');
     await p.click('#t8');await p.click('#equip');
     assert(await p.evaluate(()=>JSON.parse(localStorage['rsb.hangar']).truck));
     await p.waitForTimeout(280);await shot('garage');await p.keyboard.press('Escape');
     await p.focus('#start-btn');
   }
   if(round===2){
     const before=await p.evaluate(()=>localStorage['rsb.sol.v2']);
     await p.evaluate(()=>{
       const NativeAudio=window.Audio;
       window.stageTracks=[];
       window.Audio=function(...args){
         const audio=new NativeAudio(...args);
         if(args[0]?.includes('flight-'))window.stageTracks.push(audio);
         return audio;
       };
     });
     await p.click('#flight');
     await p.waitForSelector('#broadcast:visible',{timeout:75000});
     await p.waitForTimeout(850);
     await p.keyboard.press('ArrowRight');await p.waitForTimeout(550);
     await p.waitForFunction(()=>stageTracks.length===2&&stageTracks.every(t=>t.currentTime>12&&t.readyState>=2&&!t.paused&&!t.error));
     console.log('Flight stereo',await p.evaluate(()=>stageTracks.map(t=>[t.currentSrc,t.duration,t.currentTime])));
     await shot('flight');await p.keyboard.press('l');
     await p.waitForFunction(()=>/原速|Real time/.test(document.querySelector('#film-tools').textContent));
     await p.keyboard.press('h');assert(!await p.isVisible('#broadcast'));
     await p.keyboard.press('Escape');await p.waitForSelector('#resume');await p.click('#resume');
     await p.keyboard.press('h');await p.keyboard.press('l');
     for(let j=0;j<16;j++)await p.keyboard.press('ArrowRight');
     await p.keyboard.down('Space');await p.waitForSelector('#continue',{timeout:32000});
     await p.keyboard.up('Space');await shot('flight-result');
     await p.click('#continue');await p.waitForSelector('#broadcast:visible');
     await p.keyboard.press('Escape');await p.click('#home');
     await p.waitForSelector('#menu:visible',{timeout:75000});
     assert.equal(before,await p.evaluate(()=>localStorage['rsb.sol.v2']));
     assert.equal(errors.length,0);
     console.log('PASS flight and replay with saved campaign intact');
     return;
   }
   if(round)assert.match(await p.textContent('#start-btn'),/继续|Continue/);
   await p.keyboard.press('Enter');
   await p.waitForSelector('#hud:visible',{timeout:60000});
   if(round){
     assert(await p.evaluate(()=>JSON.parse(localStorage['rsb.hangar']).truck));
     await p.keyboard.press('m');await p.waitForSelector('#teleport-ui:visible');
     await p.keyboard.press('Tab');await p.waitForSelector('.field-site:visible');
     assert.equal(await p.locator('.field-site').count(),4);
     await p.keyboard.press('1');await p.waitForSelector('#teleport-ui',{state:'hidden'});
     for(const mode of [7,8]){
       await p.keyboard.press('r');await p.click('[data-track="'+mode+'"]');
       await p.waitForSelector('#hud:visible');
       if(mode===7){
         await p.keyboard.press('e');
         await p.waitForFunction(()=>/锁定|Locked/.test(document.querySelector('#task').textContent));
       }
       await p.keyboard.press('Escape');await p.click('#cancel');await p.waitForSelector('#hud:visible');
     }
     console.log('PASS regional map, patrol, scan, circuit, return');
     await p.keyboard.press('r');await p.click('[data-track="6"]');
     await p.waitForSelector('#orders:visible');await p.keyboard.press('2');
     await p.waitForSelector('#orders',{state:'hidden'});
     await p.keyboard.press('Escape');await p.click('#cancel');
     await p.waitForSelector('#hud:visible');console.log('PASS T-8 save / shift / return');
     console.log('save',await p.evaluate(()=>document.querySelector('#stage').textContent));assert.equal(errors.length,0);return;}
   await p.waitForTimeout(1500);await shot('start');
   await p.keyboard.down('w');await p.waitForFunction(()=>+document.querySelector('#speed-val').textContent>20);
   await p.waitForTimeout(850);await shot('drive');await p.keyboard.up('w');await p.keyboard.down('Space');await p.waitForTimeout(1000);await p.keyboard.up('Space');
   await p.keyboard.press('m');await p.waitForSelector('#teleport-ui:visible');
   await p.keyboard.press('Escape');await p.keyboard.press('Escape');
   await p.click('#settings');await p.click('[data-q="std"]');await p.click('#back');await p.click('#resume');
   await p.keyboard.press('p');await p.waitForTimeout(450);
   await p.keyboard.press('c');
   await p.waitForFunction(()=>document.querySelector('#capture-note').textContent.includes('Red Starbase'),{},{timeout:6000});
   const folder=path.join(dir,'Red Starbase'),files=fs.readdirSync(folder);
   const pic=fs.readFileSync(path.join(folder,files[0]));
   assert(pic.readUInt32BE(0)===0x89504e47 && pic.length>50000);console.log('Saved PNG',pic.length);
   await p.keyboard.press('p');
   await p.keyboard.press('v');await p.waitForTimeout(1000);await shot('drone');await p.keyboard.press('v');
   const data=await p.evaluate(()=>[JSON.parse(localStorage['rsb.sol.v2'])?.stats?.distance,JSON.parse(localStorage['rsb.settings'])?.quality,performance.getEntriesByType('resource').filter(e=>e.name.endsWith('.glb')).length]);
   data[2]=await p.evaluate(async()=>{
     const list=['sol_rover','sol_truck','sol_districts','sol_kite','sol_outposts','sol_tower','starship_stack','kenney/space/rover','drone'];
     for(const m of list){
       const bytes=await (await fetch('./assets/'+m+'.glb')).arrayBuffer();
       if(new DataView(bytes).getUint32(0,true)!==0x46546c67)throw Error(m);
     }
     return list.length;
   });
   console.log('distance / tier / critical models',data);
   assert(data[0]>0&&data[1]==='std'&&data[2]===9);
 }finally {await app.close();}
 assert.equal(errors.length,0);
};
await boot(0);await boot(1);await boot(2);console.log('PASS offline & reload');
