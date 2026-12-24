// Offline sampling uses the game's production flight director and GLB actors.
import fs from 'node:fs';
import {testPage} from './browser.mjs';
import {EVENTS,screenTime,RUN_TIME} from '../../src/fx/launch.js';
process.env.RSB_URL||='http://127.0.0.1:5189/';
const root='shots/liftoff';
fs.mkdirSync(root,{recursive:true});
fs.writeFileSync(root+'/events.json',JSON.stringify(EVENTS.map(([t,k,zh,en])=>[screenTime(t),t,k,zh,en])));
const times=process.argv.slice(2).filter(arg=>!arg.startsWith('--'));
const start=+(times[0]||0),end=+(times[1]||RUN_TIME),fps=30,partial=process.argv.includes('--pad');
if(!(0<=start&&start<end&&end<=RUN_TIME))throw Error('Invalid edit range');
const log=fs.createWriteStream(root+(partial?'/ground.ndjson':'/camera.ndjson'),{flags:start?'a':'w'});
await testPage(async p=>{
 await p.evaluate(()=>{__RSB.clean();__RSB.filmAt(0);});
 for(let frame=start*fps;frame<end*fps;frame++){
   // At 30 Hz the first sky frame is 704. Cut back to pad at 2550.
   if(partial&&frame>=704&&frame<85*fps)continue;
   if(partial&&frame>=105*fps)break;
   const [data,state]=await p.evaluate(s=>{
     const g=__RSB;
     g.filmAt(s);
     const c=document.getElementById('scene');
     if(c.width!==1920||c.height!==1080)throw Error('Unexpected resolution '+c.width+'x'+c.height);
     const f=g.flight();
     return [c.toDataURL('image/jpeg',.975).split(',')[1],[s,f.tel.met,f.mode,f.lens,...g.camera().position.toArray()]];
   },frame/fps);
   fs.writeFileSync(root+'/'+String(frame).padStart(5,'0')+'.jpg',Buffer.from(data,'base64'));
   log.write(JSON.stringify(state)+'\n');
   if(frame%150===0)console.log(frame,...state.slice(0,4),new Date().toISOString());
 }
 await p.evaluate(()=>__RSB.endFilm());
 log.end();
},{width:1920,height:1080});
