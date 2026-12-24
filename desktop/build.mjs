import {cpSync,unlinkSync,copyFileSync as copy,readFileSync,writeFileSync,mkdirSync,readdirSync,existsSync} from 'node:fs';
import path from 'node:path';
import {rcedit} from 'rcedit';
import {chromium} from 'playwright-core';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const binary=path.dirname(require('electron'));
const executablePath=process.env.CHROME || [chromium.executablePath(),...[1255,1248].map(n=>path.join(process.env.LOCALAPPDATA||'',`ms-playwright/chromium-${n}/chrome-win64/chrome.exe`))].find(f=>existsSync(f));
const browser=await chromium.launch({executablePath});
const tab=await browser.newPage(), sizes=[16,32,48,64,128,256];
const pngs=[];
for(const n of sizes){
  const data=await tab.evaluate(async([s,n])=>{
    const img=new Image(n,n);img.src='data:image/svg+xml;charset=utf8,'+encodeURIComponent(s);await img.decode();
    const canvas=document.createElement('canvas');canvas.width=canvas.height=n;
    canvas.getContext('2d').drawImage(img,0,0,n,n);
    return canvas.toDataURL().split(',')[1];
  },[readFileSync('desktop/icon.svg','utf8'),n]);
  pngs.push(Buffer.from(data,'base64'));
}
await browser.close();
const header=Buffer.alloc(6+sizes.length*16);header[2]=1;header[4]=sizes.length;
let offset=header.length;
pngs.forEach((buf,i)=>{
  const base=6+i*16;
  header[base]=header[base+1]=sizes[i]%256;
  header[base+4]=1;header[base+6]=32;
  header.writeUInt32LE(buf.length,base+8);header.writeUInt32LE(offset,base+12);offset+=buf.length;
});
const out=path.resolve('release/RedStarbase-Win64');
const app=path.join(out,'resources/app');
mkdirSync(app,{recursive:true});
copy('desktop/PLAY.txt',path.join(out,'PLAY.txt'));
const icon=path.join(app,'starbase.ico');
writeFileSync(icon,Buffer.concat([header,...pngs]));
const version=JSON.parse(readFileSync('package.json','utf8')).version;
for(const name of readdirSync(binary)){
  if(name==='resources'||name==='electron.exe')continue;
  cpSync(path.join(binary,name),path.join(out,name),{recursive:true});
}
const exe=path.join(out,'RedStarbase.exe');
copy(path.join(binary,'electron.exe'),exe);
await rcedit(exe,{icon,'product-version':version,'file-version':version,'version-string':{
  ProductName:'RED STARBASE',CompanyName:'',FileDescription:'RED STARBASE · Afterglow',
  OriginalFilename:'RedStarbase.exe',InternalName:'RedStarbase',LegalCopyright:''}});
for(const f of ['main.cjs','preload.cjs'])copy('desktop/'+f,path.join(app,f));
writeFileSync(path.join(app,'package.json'),JSON.stringify({name:'red-starbase',version,main:'main.cjs'}));
const code=readdirSync('dist/assets').filter(f=>f.endsWith('.js')).map(f=>readFileSync('dist/assets/'+f,'utf8')).join('');
if(/skipMissions|__RSB|127\.0\.0\.1:8123/.test(code))throw Error('Development module in build');
const web=path.join(app,'web');
// Remove only obsolete hashed chunks from previous local exports.
const chunks=path.join(web,'assets');
if(existsSync(chunks))for(const f of readdirSync(chunks)){
  if(/^index-[\w-]{8}\.(?:js|css)$/.test(f)&&!existsSync(path.join('dist/assets',f)))unlinkSync(path.join(chunks,f));
}
cpSync('dist',web,{recursive:true,filter:file=>path.dirname(file)!==path.join('dist','assets') || !['rover.glb','launch_tower.glb'].includes(path.basename(file))});
copy('node_modules/three/LICENSE',path.join(app,'THREE-LICENSE.txt'));
copy('src/fonts/LICENSES.md',path.join(app,'FONT-LICENSES.md'));
console.log(exe);

