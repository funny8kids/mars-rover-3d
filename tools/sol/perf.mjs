// Real rAF times on a live renderer. This is a small sample, never a minimum hardware claim.
import {testPage} from './browser.mjs';
process.env.RSB_URL||='http://127.0.0.1:5189/';
await testPage(async(p)=>{
  const report=await p.evaluate(async()=>{
    const g=__RSB;
    const wait=()=>new Promise(resolve=>requestAnimationFrame(resolve)),results=[];
    async function sample(name,n){
      const frames=[];let t=await wait(),start=t;
      for(let i=0;i<n;i++){const now=await wait();frames.push(now-t);t=now;}
      frames.sort((a,b)=>a-b);
      const c=document.getElementById('scene');
      results.push({name,frames:n,elapsedMs:Math.round(t-start),fps:+(1000*n/(t-start)).toFixed(1),p95Ms:+frames[Math.floor(n*.95)].toFixed(2),buffer:[c.width,c.height],tier:g.state.quality,errors:g.state.faults});
    }
    g.direct(false);for(let j=0;j<100;j++)await wait();
    await sample('start',300);
    g.input().keys.add('KeyW');await sample('approach',180);g.input().keys.clear();
    g.place(30,-41,0);g.pinStorm('peak',-64,-Math.PI/2);
    for(let j=0;j<90;j++)await wait();
    await sample('dust',300);
    g.direct();g.unpinStorm();g.clearSky();g.trial(7);g.place(150,-156,1.3);g.direct(false);
    for(let i=0;i<45;i++)await wait();
    await sample('rescue',240);g.direct();g.leaveTrial();
    for(const [stage,second] of [['liftoff',11],['stage',45],['catch',97],['entry',127],['splash',170]]){
      g.filmAt(second);g.fly(null);g.direct(false);
      for(let i=0;i<12;i++)await wait();
      await sample(stage,90);
      g.direct();
    }
    return results;
  });
  console.log(report);
  if(report.some(r=>r.errors))throw Error('Frame update failed');
},{width:1920,height:1080})
