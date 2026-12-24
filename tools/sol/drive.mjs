// Drive the actual controls and physics, without placing or granting any items.
import {testPage} from './browser.mjs';
import assert from 'node:assert/strict';
const track=process.argv[2], press=!!process.env.PRESS;
await testPage(async(p,shot)=>{
 if(process.env.TRUCK)await p.evaluate(()=>__RSB.vehicle());
 if(track!=null){
   await p.keyboard.press('r');
   if(+track>2 && +track<=6)await p.click('#jobs');
   await p.click('[data-track="'+track+'"]');
 }
 await p.evaluate(()=>{
   const keys=new Set();
   window.pedal=(key,on)=>{
     if(keys.has(key)===!!on) return;
     dispatchEvent(new KeyboardEvent(on?'keydown':'keyup',{code:key}));
     if(on)keys.add(key);else keys.delete(key);
   };
   window.control=()=>{
     const g=__RSB,s=g.sol(),p=g.phys(),a=g.state;
     const patrol=s.race.patrol;
     if(patrol?.search&&!patrol.lock&&s.race.active){
       pedal('KeyE',true);pedal('KeyE',false);
       return;
     }
     const path=s.path, goal=s.target;
     if(!goal||a.launch!=='idle'){ for(const k of keys)pedal(k,false);return; }
     const d=Math.hypot(goal[0]-p.x,goal[1]-p.z);
     const q=path[Math.min(path.length-1,Math.ceil(4+p.speed*.42))]||{x:goal[0],z:goal[1]};
     const yaw=Math.atan2(q.x-p.x,q.z-p.z),err=yaw-p.yaw;
     const angle=Math.atan2(Math.sin(err),Math.cos(err))-.19*g.input().steer;
     const stopped=(!s.race.active||s.race.cargo) && a.mission!==2 && d<s.radius-.25;
     const station=(!s.race.active||s.race.cargo) && a.mission!==2;
     const limit=station?Math.sqrt(24*Math.max(0,path.length-2)):16;
     let gas=!stopped && Math.abs(angle)<.91 && p.speed<Math.min(limit,15-Math.min(10,Math.abs(angle)*13));
     pedal('KeyW',gas);pedal('Space',stopped||p.speed>limit+2);
     pedal('KeyA',!stopped&&angle>.1);pedal('KeyD',!stopped&&angle<-.1);
     if(!s.race.active){
       const n=s.stats.fixes;
       const use=stopped&&p.speed<1.6&&(a.mission===3 || (a.mission===0&&s.tuneClock>.55) ||
         (a.mission===1&&s.tuneClock>([.33,.72,.50][n]||0)/(.79+.09*n)));
       pedal('KeyE',use);pedal('KeyF',a.mission===2&&d<9);
     }
   };
 });
 let prev='',lastChange=0,lastFlight=0,won=false;
 for(let k=0;k<=360;k++){
   const data=await p.evaluate(()=>{
     for(let j=0;j<30;j++){
       if(__RSB.state.paused)break;
       const s=__RSB.sol().race;
       if(s.dispatch&&!s.dispatch.job){
         control();
         dispatchEvent(new KeyboardEvent('keydown',{code:'Digit1'}));
         dispatchEvent(new KeyboardEvent('keyup',{code:'Digit1'}));
         __RSB.frame(1/30);
       }
       control();__RSB.frame(1/30);}
     const g=__RSB,s=g.sol(),a=g.state;
     return [a.mission,a.gridOnline,s.stats.fixes,a.samples,a.launch,s.race.dispatch?.count??s.race.idx,a.paused,Math.round(a.battery*100),
       a.pos[0].toFixed(1),a.pos[2].toFixed(1),a.speed.toFixed(1),s.path.length,Math.round(s.elapsed),s.stats.perfect,g.flight()?.tel.met];
   });
   const next=data.slice(0,7).join('/');
   const timed=data[4]==='flight'&&k-lastFlight>=10;
   if(prev!==next||timed||k%20===0||press){
     if(prev!==next||timed) {
       if(timed)lastFlight=k;
       prev=next;lastChange=k;
       if(!process.env.FAST&&!press){
         await p.evaluate(()=>__RSB.post().composer.render());
         await shot('drive-'+(track??'campaign')+'-'+k);
       }
     }
     if(press && (k%4===1||timed||data[4]==='flight' && [4,6,22,23,26,54,55].includes(Math.floor(data[14])))){
       await p.evaluate(()=>__RSB.filmRender());
       await shot('press-'+k);
     }
     console.log(k,data.join(' '));
   }
   if(data[6]){won=true;break;}
   if(k-lastChange>32)break;
 }
 if(!won)console.log(await p.evaluate(()=>[__RSB.sol().path.slice(0,10),__RSB.sol().target,__RSB.unstick(),document.body.innerText.slice(0,220)]));
 assert(won,'drive stalled');
 if(track!=null){
   if(+track===7){
      const s=await p.evaluate(()=>__RSB.sol().race.patrol);
      console.log('patrol',s);
      assert.equal(s.count,4);
      assert(await p.evaluate(()=>JSON.parse(localStorage['rsb.hangar'])[7]));
   }
   if(+track===6){
     const s=await p.evaluate(()=>__RSB.sol().race.dispatch);
     console.log('Night shift',s.count,'orders',s.score,'points',s.visited);
     assert(s.count>=4 && s.score>0 && s.visited===15);
     assert.equal(s.score,await p.evaluate(()=>+localStorage['rsb.nightshift.v1']));
   }
   const html=await p.textContent('#sheet-content');
   console.log(html);
   assert(!/配送中断|Delivery failed/.test(html));
 }else assert(await p.evaluate(()=>__RSB.flight().landed&&__RSB.flight().separated&&__RSB.state.mission===4));
},{width:press?1920:1152,height:press?1080:648,query:'?driveTest'});
