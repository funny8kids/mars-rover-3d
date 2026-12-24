import {testPage} from './browser.mjs';
import assert from 'node:assert/strict';
await testPage(async(p,shot)=>{
 const click=q=>p.click(q,{timeout:30000});
 const press=k=>p.keyboard.press(k);
 const tick=n=>p.evaluate(n=>{for(let i=0;i<n&&!__RSB.state.paused;i++)__RSB.frame(1/30);__RSB.filmRender();},n);
 await click('#garage');
 await p.waitForSelector('#showroom canvas');
 await p.waitForTimeout(330);await shot('garage');
 await click('#swatches [data-paint="5"]');assert(await p.isDisabled('#equip'));
 await press('Escape');assert(!await p.$('#showroom'));
 await click('#lang-btn');await shot('en-menu');
 await click('#mode-race');await click('#jobs');await click('[data-track="3"]');
 await p.waitForSelector('#hud:visible');
 await p.evaluate(()=>__RSB.direct());
 await tick(95);await shot('delivery');
 await tick(3000);console.log('timeout',await p.innerText('#sheet-content'));await shot('timeout');
 assert.match(await p.innerText('#sheet-content'),/Delivery failed/);
 await click('#retry');await tick(110);
 assert(await p.evaluate(()=>__RSB.sol().race.active && __RSB.sol().race.t<2));
 await press('Escape');await click('#cancel');
 await p.waitForSelector('#menu:visible',{timeout:40000});
 await click('#lang-btn');
 await p.evaluate(()=>{
   const s={version:2,rigs:['launch','habitat','comms','science','motor','industry'],day:.705,
     time:185,power:.9,samples:Array(4).fill([true,0,true]),pose:[-32,-24,0],complete:true,leak:true};
   localStorage.setItem('rsb.sol.v2',JSON.stringify(s));
 });
 await click('#start-btn');
 await p.waitForSelector('#hud:visible');
 console.log(await p.evaluate(()=>{__RSB.direct();return [__RSB.state,__RSB.mailSites()]}));
 await tick(5);
 for(let i=0;i<6;i++){
   await p.evaluate(i=>{const s=__RSB.mailSites()[i];__RSB.place(s.x,s.z-4,0);},i);
   await tick(20);
   if(i===0)await shot('letter-marker');
   await press('e');await tick(2);
   console.log('mail',i,await p.evaluate(()=>[localStorage['rsb.mail'],__RSB.state.pos,document.body.innerText.slice(0,130)]));
   assert(await p.isVisible('.postcard'));
   if(!i||i===5)await shot('letter-'+i);
   await press('Escape');
 }
 await press('Escape');await click('#inbox-open');await shot('letters');await click('[data-letter="2"]');
 await press('Escape');await press('Escape');await click('#paint');await p.waitForSelector('#showroom canvas');
 await click('#swatches [data-paint="5"]');await click('#equip');await p.waitForTimeout(250);await shot('nightfall');
 await press('Escape');await press('Escape');await tick(6);
 assert(await p.evaluate(()=>JSON.parse(localStorage['rsb.hangar']).paint===5 && !__RSB.state.paused && !__RSB.state.faults));
 console.log('PASS extras');
},{menu:true,query:'?verify',width:1366,height:768})
