import {chromium} from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
export async function testPage(run,{width=1280,height=720,query='?film',menu=false}={}){
  const executablePath=process.env.CHROME || [chromium.executablePath(),...[1255,1248].map(n=>path.join(process.env.LOCALAPPDATA||'',`ms-playwright/chromium-${n}/chrome-win64/chrome.exe`))].find(f=>fs.existsSync(f));
  const browser=await chromium.launch({executablePath,args:['--enable-gpu','--ignore-gpu-blocklist','--use-angle=d3d11','--force_high_performance_gpu','--disable-background-timer-throttling','--mute-audio']});
  const errors=[];
  try {
    const p=await browser.newPage({viewport:{width,height},locale:process.env.LOCALE||'zh-CN'});
    p.on('pageerror',e=>{console.error(e);errors.push(String(e))});
    p.on('console',m=>{if(m.type()==='error'){console.error(m.text().slice(0,400));errors.push(m.text());}});
    await p.addInitScript(()=>{
      let state=6153903;
      Math.random=()=>((state=Math.imul(1664525,state)+1013904223>>>0)/4294967296);
    });
    await p.goto((process.env.RSB_URL||'http://127.0.0.1:5178/')+query,{waitUntil:'domcontentloaded'});
    const shot=async name=>p.screenshot({path:'shots/'+name+'.jpg',quality:94,timeout:20000});
    await p.waitForSelector('#menu:visible',{timeout:45000});
    if(!menu){
      await p.click('#start-btn');
      await p.waitForSelector('#hud:visible',{timeout:45000});
      console.log(await p.evaluate(()=>{
        const gl=document.getElementById('scene').getContext('webgl2');
        if(window.__RSB) __RSB.direct();
        return [gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),window.__RSB?.state.bootMs];
      }));
    }
    await run(p,shot);
    if(errors.length)throw new Error(errors.join(',').slice(0,500));
  } finally {await browser.close();}
}
