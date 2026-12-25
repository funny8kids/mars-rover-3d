import {tr} from '../expedition.js';
import {CHAPTERS,screenTime,RUN_TIME} from '../fx/launch.js';

function engineFace(rings){
  let html='';
  for(const [count,radius,size] of rings)for(let i=0;i<count;i++){
    const a=2*Math.PI*i/count;
    html+=`<circle cx="${(32+Math.sin(a)*radius).toFixed(2)}" cy="${(32-Math.cos(a)*radius).toFixed(2)}" r="${size}"/>`;
  }
  return `<svg viewBox="0 0 64 64" width="64" height="64">${html}</svg>`;
}
function clock(t){
  const n=t<0?Math.ceil(-t):Math.floor(t+.0001),p=k=>String(k).padStart(2,'0');
  return 'T'+(t<0?'−':'+')+' '+[p(Math.floor(n/3600)),p(Math.floor(n/60)%60),p(n%60)].join(':');
}
export function mountTelemetry(){
  const node=document.createElement('div');node.id='broadcast';node.hidden=true;
  document.getElementById('hud').append(node);
  const engines=(title,data)=>`<div class="cluster">${engineFace(data)}<div>${title}<strong></strong></div></div>`;
  node.innerHTML=`<section id="film-tools"></section><aside>
    <div id="mission-stamp"><div><span id="ft-clock"></span> <span id="ft-badge"></span></div><b id="ft-title"></b></div>
    <section class="flight-metric"><span id="ft-craft"></span><strong id="ft-vel"></strong> km/h</section>
    <section class="flight-metric"><span id="ft-height"></span><strong id="ft-alt"></strong> <i id="ft-unit"></i></section>
    ${engines('B12',[[3,6.6,3.24],[10,15.9,3.22],[20,25.8,3.05]])}
    ${engines('S30',[[3,7,4.4],[3,-21.2,8.5]])}
    </aside><footer><div></div>${CHAPTERS.map(t=>`<i style="left:${100*screenTime(t)/RUN_TIME}%"></i>`).join('')}</footer>`;
  const fields=Object.fromEntries([...node.querySelectorAll('[id]')].map(el=>[el.id,el]));
  const set=(k,v)=>{if(fields[k].textContent!==v)fields[k].textContent=v;};
  const clusters=[...node.querySelectorAll('.cluster')].map(el=>({lamps:[...el.querySelectorAll('circle')],value:el.querySelector('strong')}));
  const elapsed=node.querySelector('footer div');
  return {hide(){node.hidden=true;},update(f){
    node.hidden=false;
    const booster=f.met<422,alt=Math.max(0,booster?f.bAlt:f.alt);
    set('ft-title',tr(f.event[2],f.event[3]));
    set('ft-clock',clock(f.met));
    const source=f.earth?tr('地球试飞重现','EARTH REPLAY'):f.mode==='pad'?tr('火星基地','MARS BASE'):tr('地球试飞档案','EARTH ARCHIVE');
    set('ft-badge','IFT 05   /   '+source);
    set('ft-craft',!f.separated?tr('组合体速度','STACK SPEED'):booster?tr('助推器速度','BOOSTER SPEED'):tr('星舰速度','SHIP SPEED'));
    set('ft-vel',Math.round(3.6*(booster?f.bSpeed:f.vel)).toLocaleString('en-US'));
    set('ft-height',tr('高度','ALTITUDE'));
    set('ft-alt',alt>=1000?(alt/1000).toFixed(2):Math.round(alt).toString());
    set('ft-unit',alt>=1000?'km':'m');
    const level=f.fast?' ×4':'';
    set('film-tools',(f.realtime?tr('原速','Real time'):tr('精剪','Edit'))+level+'   ／   '+tr('L 切换时长　 ← → 章节　 空格 加速　 H 隐藏','L Timing    ← → Chapter    Space Fast    H Hide'));
    clusters.forEach(({lamps,value},i)=>{
      const n=i?f.litUpper:f.litBooster;
      if(value.textContent===String(n))return;
      value.textContent=n;lamps.forEach((l,j)=>l.classList.toggle('firing',j<n));
    });
    elapsed.style.transform=`scaleX(${f.s/RUN_TIME})`;
  }};
}
