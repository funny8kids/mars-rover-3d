import {testPage} from './browser.mjs';
import fs from 'node:fs';
const times=process.argv.length>2?process.argv.slice(2).map(Number):[0,3,5.4,6.9,7.55,8.6,10,11.8,13.4,15,17,20,22,23,24,26,29,32,37,42,45.8,46.2,47,48.6,50,52,54,58,62,64,65,68,74,79,82,84.9,85,88,91,93,95,97,99,102,104,106,111,117,123,128,134,138,141,146,151,156,160,163,167,169,170,172,174,175];
const dir='shots/'+(process.env.OUT||'screen');
fs.mkdirSync(dir,{recursive:true});
await testPage(async(p,shot)=>{
  await p.evaluate(()=>{__RSB.clean();});
  for(const s of times){
    const state=await p.evaluate(s=>{__RSB.filmAt(s);const f=__RSB.flight();return [f.mode,f.lens,f.tel.met]},s);
    console.log(s,...state);
    await shot(dir.slice(6)+'/'+(s*100).toFixed().padStart(5,'0'));
  }
  await p.evaluate(()=>{__RSB.endFilm();__RSB.frame();});
});
