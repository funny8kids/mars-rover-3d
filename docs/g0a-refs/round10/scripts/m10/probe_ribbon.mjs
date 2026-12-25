import * as THREE from 'three';
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const ROOT = path.resolve('.');
const TMP = path.join(ROOT, '.ultramath/smy30sq63/m10/.scratch/glb_tmp');
if (!fs.existsSync(TMP)) { fs.mkdirSync(TMP, { recursive: true }); fs.writeFileSync(path.join(TMP,'assets.js'), 'export { loadModel } from ' + JSON.stringify(path.relative(TMP, path.join(ROOT,'src','world','assets.js')).split(path.sep).join('/')) + ';\n'); fs.writeFileSync(path.join(TMP,'package.json'), '{\"type\":\"module\"}\n'); }
globalThis.self = globalThis; globalThis.createImageBitmap = async () => ({width:1,height:1,close(){}});
if (!globalThis.ProgressEvent) globalThis.ProgressEvent = class { constructor(t,i={}){this.type=t;Object.assign(this,i);} };
const OR = globalThis.Request; globalThis.Request = class extends OR { constructor(i,n){ if (typeof i==='string' && i.startsWith('./assets/')) i='http://local/assets/'+i.slice(9); super(i,n);} };
const of = globalThis.fetch; globalThis.fetch = async (url,...r)=>{ const u=typeof url==='string'?url:(url&&url.url)||String(url); const mm=/^http:\/\/local\/assets\/(.+)$/.exec(u); if(mm){ let p=path.join(ROOT,'public','assets',mm[1]); if(!fs.existsSync(p)) p=path.join(ROOT,'.ultramath/smy30sq63/m12/out',mm[1]); if(!fs.existsSync(p)) return new Response('nf',{status:404}); return new Response(fs.readFileSync(p),{status:200}); } return of(url,...r); };
const { loadModel } = await import(pathToFileURL(path.join(TMP,'assets.js')).href);
const root = await loadModel('mega_sky_crown'); root.updateMatrixWorld(true);
const node = root.getObjectByName('holo_ribbon');
// histogram: vertices by |x| band and y band
const bands = {};
node.traverse(o => { if (!o.isMesh) return; const p = o.geometry.getAttribute('position'); for (let i=0;i<p.count;i++){ const x=p.getX(i), y=p.getY(i); const bx = Math.abs(x)<15 ? 'mid' : Math.abs(x)<40 ? 'mid2' : 'end'; const by = y<5?'low':y<20?'midY':'hiY'; bands[bx+'/'+by]=(bands[bx+'/'+by]||0)+1; } });
console.log(JSON.stringify(bands));
