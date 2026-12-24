// Render alternate layouts of the game's title screen with its real local typeface.
import fs from 'node:fs';
import path from 'node:path';
import {chromium} from 'playwright-core';
const executablePath=process.env.CHROME || [chromium.executablePath(),...[1255,1248].map(n=>path.join(process.env.LOCALAPPDATA||'',`ms-playwright/chromium-${n}/chrome-win64/chrome.exe`))].find(f=>fs.existsSync(f));
const b=await chromium.launch({executablePath});
const p=await b.newPage();
const art='data:image/png;base64,'+fs.readFileSync('public/afterglow.png','base64');
const font='data:font/woff2;base64,'+fs.readFileSync('src/fonts/big-shoulders-600-800.woff2','base64');
const ico=fs.readFileSync('desktop/icon.svg','utf8');
const folder='release/Steam/';
fs.mkdirSync(folder+'Screenshots',{recursive:true});
try{
for(const [id,width,height] of [
  ['Header',920,430],['Small',462,174],['Main',1232,706],['Vertical',748,896],
  ['Library-Capsule',600,900],['Library-Hero',3840,1240],['Library-Logo',1280,720],
  ['AppIcon',184,184],['Shortcut',256,256]
]){
  const vertical=height>width,logo=id==='Library-Logo',hero=id==='Library-Hero',icon=width<=256;
  await p.setViewportSize({width,height});
  await p.setContent(`<!doctype html><style>
    @font-face{font-family:Brand;src:url(${font});font-weight:600 800}
    *{box-sizing:border-box;margin:0}body{background:${width===184?'#102135':'transparent'}}
    img,svg{position:absolute;width:100%;height:100%;object-fit:cover;object-position:${vertical?'80% 48%':hero?'50% 30%':'50% 42%'}}
    article{position:absolute;inset:0;background:${vertical?'linear-gradient(transparent 46%,#04152bcd 100%)':'none'}}
    h1{position:absolute;left:${vertical?'9%':logo?'3.4%':'5%'};top:${vertical?'79%':logo?'49%':'47%'};
      color:#fff1d4;font:800 ${vertical?25:logo?27.6:id==='Small'?10.6:10.7}vw/.83 Brand;letter-spacing:-.025em;
      transform:translateY(-50%) skew(-8deg);transform-origin:bottom left;text-shadow:-.025em .04em 0 #001a22;}
    span{color:#ff7538}</style>
    ${icon?ico:(logo?'':`<img src="${art}">`)+(hero?'':'<article><h1><span>RED</span><br>STARBASE</h1></article>')}`);
  await p.evaluate(async()=>{await document.fonts.ready;if(document.images.length)await document.images[0].decode();});
  await p.screenshot({path:folder+id+(width===184?'.jpg':'.png'),omitBackground:true,...(width===184?{quality:98}:{})});
}
fs.copyFileSync(folder+'Header.png',folder+'Library-Header.png');
}finally{await b.close();}
for(const [i,f] of [[1,321],[2,98],[3,648],[4,195]]){
  fs.copyFileSync('shots/frames/'+String(f).padStart(4,'0')+'.jpg',folder+'Screenshots/0'+i+'.jpg');
}
for(const [n,take] of ['scout','pit-menu','frames/0232','crossing-360','press-117','press-149'].entries()){
  const photo='shots/'+take+'.jpg';
  if(fs.existsSync(photo))fs.copyFileSync(photo,folder+'Screenshots/'+String(n+5).padStart(2,'0')+'.jpg');
}
