import {testPage} from './browser.mjs';
process.env.RSB_URL||='http://127.0.0.1:5189/';
await testPage(async(p,shot)=>{
  const key=k=>p.keyboard.press(k);
  await p.evaluate(()=>{
    const g=__RSB;
    g.paint(0);g.place(-33,-20,0);g.setDay(.704);
    for(let n=0;n<100;n++)g.frame(1/30);
  });
  await key('p');await key('h');await p.evaluate(()=>__RSB.direct(false));
  await p.mouse.move(910,500);await p.mouse.down();await p.mouse.move(780,487);await p.mouse.up();
  await p.mouse.wheel(0,-135);await p.waitForTimeout(900);await shot('front');
  await p.mouse.move(900,500);await p.mouse.down();await p.mouse.move(1060,495);await p.mouse.up();
  await p.waitForTimeout(780);await shot('portrait');
  await p.mouse.move(930,500);await p.mouse.down();await p.mouse.move(1080,552);await p.mouse.up();await p.waitForTimeout(760);await shot('scout');
  await key('p');
  await p.evaluate(()=>{__RSB.direct();__RSB.trial(5);__RSB.paint(2);});
  for(const n of [100,220,360,540,800]){
    await p.evaluate(n=>{
     const g=__RSB;for(let j=0;j<n-(window.rolling||0);j++)g.frame(1/30);
     window.rolling=n;g.filmRender();
    },n);
    await shot('crossing-'+n);
  }
},{width:1920,height:1080});
