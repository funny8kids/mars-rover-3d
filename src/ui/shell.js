import {hasLetters,letterMenu,letterCard} from './letters.js';
import {circuit,signalBest} from '../frontier.js';
import {shiftBest} from '../dispatch.js';
import {garageContent,mountGarage,isTruck} from './garage.js';
import {deliveries,stormRelay,freightBest} from '../deliveries.js';
import { tr,loadGame,read,write,bestLap,courses,medal } from '../expedition.js';
import { getLang, onChange } from '../i18n.js';
import { fmtTime } from '../ui.js';

const $=id=>document.getElementById(id);
const set=(id,val)=>$(id).textContent=val;
const el=(id,zh,en)=>`<button id="${id}">${tr(zh,en)}</button>`;
const row=(zh,en,val)=>`<div class="report-row"><span>${tr(zh,en)}</span><b>${val}</b></div>`;
const config=read('rsb.settings',{})||{};
const number=(n,def)=>Number.isFinite(n)?Math.max(0,Math.min(1,n)):def;
export const prefs={
  music:number(config.music,.75), effects:number(config.effects,.8),
  assist:config.assist!==false, motion:config.motion??!matchMedia('(prefers-reduced-motion:reduce)').matches,
  fps:!!config.fps, quality:['hi','std','ultra'].includes(config.quality)?config.quality:null
};
export function installShell({isFlight,audio,start,pause,resume,quit,quality,onQuality,retry,tow,leave,stats,canRace,onEquip,contracts}) {
  const sheet=$('sheet'), panel=$('sheet-content');
  let page='',returnTo='',result='',lastFocus,letterID=0;
  function refresh(){
    const save=loadGame();
    set('start-btn',save?(save.complete?tr('自由探索','Free drive'):tr('继续行动','Continue')):tr('开始行动','Start expedition'));
    set('patrol',tr('荒野救援','Lost signal'));
    set('dispatch',tr('夜班调度','Night shift'));
    set('contracts',tr('远征委托','Contracts'));
    set('flight',tr('星舰发射','Starship flight'));
    set('mode-race',tr('驾驶挑战','Challenges'));
    set('garage',tr('车库','Garage'));
    set('options',tr('系统设置','Settings'));
    set('manual',tr('驾驶手册','Field guide'));
    set('new-game',tr('重新开始','New expedition'));
    set('exit-game',tr('退出游戏','Quit'));
    set('strap',tr('赤 星 基 地　 /　 余 晖 行 动','MARS  /  OPERATION AFTERGLOW'));
    $('new-game').hidden=!save;
    $('exit-game').hidden=!window.desktop;
    set('prompt',tr('选择','Select'));
    set('enter-label',tr('确认','Confirm'));
    set('save-flag',tr('无法保存进度，请检查本地存储空间','Unable to save progress. Check local storage.'));
    document.body.classList.toggle('fps',prefs.fps);
    document.body.classList.toggle('still',!prefs.motion);
    if(page && page!=='result') render();
  }
  function close(){
    sheet.classList.add('hidden');panel.replaceChildren();page='';returnTo='';
    if(lastFocus?.offsetWidth) lastFocus.focus({preventScroll:true});
  }
  function back(){
    if(returnTo==='inbox'){open('inbox','pause');return;}
    if(returnTo==='drive'){close();resume();return;}
    if(returnTo==='home'){quit();return;}
    if(returnTo){const to=returnTo;returnTo='';open(to);return;}
    if(page==='result'){$('continue')?.click();return;}
    if(page==='pause'){close();resume();}else close();
  }
  function open(id,ret='',html=''){
    if(!page) lastFocus=document.activeElement;
    page=id;returnTo=ret;result=html;
    sheet.classList.remove('hidden');
    render();
  }
  function render(){
    let body='',title='',code='',foot=el('back','返回','Back');
    const shift=`<button class="course shift-entry" data-track="6"><b>T–8　${tr('夜班调度','Night shift')}</b><span>120 s · ${shiftBest()||'—'}</span><small>${tr('三选一接单，连续达标提高每单奖金。','Pick one of three orders. Chain bonuses for extra points.')}</small></button>`;
    const lost=`<button class="course shift-entry" data-track="7"><b>${tr('荒野救援','Lost signal')}</b><span>${signalBest()||'—'} PT</span><small>${tr('E 扫描定位，停车修复巡检机并护送返航。','E scans the dunes. Stop to repair drones and escort them home.')}</small></button>`;
    if(page==='pause'){
      title=tr('已暂停','Paused');code='STANDBY';
      body=stats()+el('resume','继续驾驶','Resume')+(canRace()?el('races','驾驶挑战','Challenges'):'')
        +(contracts?el('contracts','远征委托','Contracts'):'')
        +(retry.active()?el('retry','重新挑战','Retry')+el('cancel','退出挑战','Leave trial'):'')
        +(hasLetters()?el('inbox-open','余晖信箱','Inbox'):'')
        +(retry.active()?'':el('paint','车库','Garage'))+el('guide','驾驶手册','Field guide')+el('settings','系统设置','Settings')
        +(canRace()?el('tow','呼叫救援 · 返回中央广场','Recover at the plaza'):'');
      foot=retry.active()?el('home','返回标题','Return to title'):el('home','保存并返回标题','Save & return to title');
      if(isFlight()){
        body=el('resume','继续观看','Resume flight')+el('settings','系统设置','Settings')+
          row('切换精剪与原速','Edit / Real time','L')+row('跳转章节','Chapters','← →')+row('按住加速','Hold to speed up','Space')+row('隐藏仪表','Hide data','H');
        foot=el('home','返回标题','Return to title');
      }
    } else if(page==='guide'){
      title=tr('驾驶手册','Field guide');code='RD–06';
      body=`<p>${tr('星舰即将错过发射窗口。任选路线，重启六座反应桩，修复储罐，收集晶体，把样本送回观礼台。','Restore six reactors in any order, seal the leak and return four crystals to the viewing deck before launch.')}</p>`
        +`<p>${tr('夜班调度中按 1 至 3 接单，开进金圈后按住空格卸货。每次达标可延续奖金连击，前往新站点能赚更多分。','Night shift • Pick an order with 1–3. Hold Space inside the gold ring to unload. Meet bonus goals in a row for extra points and visit new depots for higher pay.')}</p>`
        +`<p>${tr('行动中在 A 至 D 的彩色车位停稳 1 秒即可快充、清洁与盖章。集齐四枚印章解锁极光涂装。','In the expedition, park in a striped bay at A–D for one second to recharge, clean up and collect a stamp. All four unlock Aurora paint.')}</p>`
        +`<p>${tr('按 M，Tab 切换外环。到达四站的地面编号处，停车解锁跃迁。荒野救援中按 E 扫描定位，在金圈内停稳修复巡检机，护送时穿过下一个站点即可。','M opens the map. Tab switches to the rim. Stop at each numbered apron to unlock travel. In Lost signal, press E to scan. Park inside the gold ring to repair the drone, then drive through the next station.')}</p>`
        +row('前进、转向、刹车或倒车','Throttle, steer, brake / reverse','W A S D')
        +row('手刹 · 转弯时按住漂移蓄能','Handbrake · drift to recharge','SPACE')
        +row('按住冲刺 · 松开回充','Boost · release to refill','SHIFT')
        +row('精准并网、锁定阀门、发射','Sync, lock valve, launch','E')
        +row('选定路线或跃迁至已亮光台','Route or jump to powered pads','M')
        +row('清除积尘和覆沙 · 消耗电力','Blow dust and sand · uses power','F')
        +row('观看发射时切换原速、选章节、隐藏仪表','Flight timing, chapters, hide data','L / ← → / H')
        +row('拍照、快门、无人机','Photo, shutter, drone','P / C / V')
        +row('天气、昼夜、计时挑战','Weather, day / night, trials','T / N / R')
        +`<p>${tr('驶进青色圈后刹停即可并网。指针进入亮区时按 E 可瞬间完成。停在通电的光台上补电。','Stop in the mint circle to link. Tap E on the bright band for instant sync. Park on a powered pad to recharge.')}</p>`
        +`<p>${tr('外环地标靠近后停车扫描。三处记录会保存，并补充电力和冲刺。','Stop near the outer landmarks and scan them. All three records persist and restore power and boost.')}</p>`;
    }else if(page==='inbox'){
      title=tr('余晖信箱','Afterglow mail');code='INBOX';body=letterMenu();
    }else if(page==='letter'){
      title=tr('余晖来信','From the crew');code='RD–06';
      body=letterCard(letterID)+(result?`<p>${result}</p>`:'');
      if(returnTo==='drive')foot=el('back','继续探索','Keep exploring');
    }else if(page==='garage'){
      title=tr('车库','Garage');code='MOTOR POOL';body=garageContent();
    }else if(page==='cargo'){
      title=tr('货运委托','Deliveries');code='DISPATCH';
      body=`<p>${tr('限时送达。避开碰撞，在每站刹停 1.4 秒。完好度和剩余时间决定最终得分。','Park at each stop for 1.4 s. Finish before the deadline. Integrity and time left determine your score.')}</p>`;
      deliveries.forEach((c,i)=>{
        body+=`<button class="course" data-track="${3+i}"><b>${tr(...c.name)}</b><span>${c.limit} s · ${freightBest(i)||'—'}</span><small>${tr(...c.story)}</small></button>`;
      });
      body+=`<button class="course shift-entry" data-track="9"><b>${tr(...stormRelay.name)}</b><span>${stormRelay.limit} s · ${freightBest(stormRelay.job)||'—'}</span><small>${tr(...stormRelay.story)}</small></button>`;
      body+=lost+shift+el('times','切换至计时赛','Switch to time trials');
    } else if(page==='races'){
      code='TIME TRIAL　/　'+(isTruck()?'T–8':'RD–06');title=tr('计时挑战','Time trials');
      body=`<p>${tr('依次穿越金色门架。刷新个人纪录，下次挑战自己的残影。行动进度独立保留。','Cross the gold gates in order. Set a personal best to race your ghost. Your campaign is kept separate.')}</p>`;
      [...courses,circuit].forEach((c,i)=>{
        const index=c===circuit?8:i,best=bestLap(index,isTruck());
        body+=`<button class="course" data-track="${index}"><b>0${i+1}　${tr(...c.name)}</b><span>${best?medal(c,best.time)+' '+fmtTime(best.time):'—'}</span><small>${tr('金 / 银 / 铜','Gold / Silver / Bronze')}　${c.par.join('  /  ')} s</small></button>`;
      });
      body+=lost+shift+el('jobs','切换至货运委托','Switch to deliveries');
    } else if(page==='contracts' && contracts){
      title=tr('远征委托','Expedition contracts');code='MISSION CONTROL';
      body=contracts.render();
    } else if(page==='new'){
      title=tr('重启行动？','Restart?');code='RESET';
      body=`<p>${tr('新行动将替换已有的行动存档。计时挑战纪录和系统设置会保留。','This replaces the campaign save. Your trials and settings will be kept.')}</p>`
        +el('back','保留进度','Keep progress');
      foot=el('confirm','开始新行动','Start over');
    } else if(page==='result'){
      title=tr('行动报告','Field report');code='DEBRIEF';
      body=result;foot=el('continue','继续探索','Keep exploring')+el('home','返回标题','Return to title');
    } else {
      title=tr('系统设置','Settings');code='SYSTEM';
      const range=(key,zh,en)=>`<label>${tr(zh,en)}<input type="range" min="0" max="100" step="5" data-setting="${key}" value="${Math.round(prefs[key]*100)}"><output>${Math.round(prefs[key]*100)}</output></label>`;
      body=range('music','音乐','Music')+range('effects','音效','Effects')
        +el('mute',audio.muted?'声音 · 关':'声音 · 开',audio.muted?'Sound · off':'Sound · on')
        +`<div class="qualities">${['std','hi','ultra'].map((k,i)=>`<button data-q="${k}" class="q-card ${quality()===k?'sel':''}">${tr(...[['流畅','Low'],['高质量','High'],['极致','Ultra']][i])}</button>`).join('')}</div>`
        +['assist','motion','fps'].map((key,i)=>`<button data-toggle="${key}">${tr(...[['地面导航','Route markers'],['镜头震动','Camera shake'],['帧率显示','Show FPS']][i])}<span>${prefs[key]?'ON':'OFF'}</span></button>`).join('')
        +el('screen','切换全屏','Toggle fullscreen');
    }
    panel.innerHTML=`<div class="section-id">SOL　 /　 ${code}</div><h2>${title}</h2>${body}<footer>${foot}</footer>`;
    panel.scrollTop=0;
    const bind=(id,fn)=>{const b=$(id);if(b)b.onclick=fn;};
    if(page==='garage')mountGarage(onEquip,prefs.motion);
    if(page==='contracts') contracts?.bind(panel);
    bind('inbox-open',()=>open('inbox','pause'));
    for(const b of panel.querySelectorAll('[data-letter]')) b.onclick=()=>{letterID=+b.dataset.letter;open('letter','inbox');};
    bind('paint',()=>open('garage','pause'));
    bind('jobs',()=>open('cargo',returnTo));bind('times',()=>open('races',returnTo));
    bind('back',back);bind('resume',back);bind('home',quit);
    bind('races',()=>open('races','pause'));bind('contracts',()=>open('contracts',returnTo||'pause'));bind('guide',()=>open('guide','pause'));
    bind('settings',()=>open('settings','pause'));
    bind('retry',()=>{close();retry.run();});bind('cancel',()=>{close();leave();});
    bind('continue',()=>{close();leave();});bind('tow',()=>{close();tow();});
    bind('confirm',()=>{close();start('new');});
    bind('mute',()=>{audio.setMuted(!audio.muted);render();$('mute').focus();});
    bind('screen',()=>window.desktop?window.desktop.fullscreen():(document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()).catch(()=>{}));
    for(const b of panel.querySelectorAll('[data-track]')) b.onclick=()=>{close();start(+b.dataset.track);};
    for(const b of panel.querySelectorAll('[data-q]')) b.onclick=()=>{
      prefs.quality=b.dataset.q;write('rsb.settings',prefs);onQuality(prefs.quality);
      panel.querySelectorAll('[data-q]').forEach(q=>q.classList.toggle('sel',q===b));
    };
    for(const b of panel.querySelectorAll('[data-toggle]')) b.onclick=()=>{
      const k=b.dataset.toggle;prefs[k]=!prefs[k];write('rsb.settings',prefs);
      refresh();panel.querySelector(`[data-toggle="${k}"]`).focus();
    };
    for(const i of panel.querySelectorAll('input')) i.oninput=()=>{
      prefs[i.dataset.setting]=+i.value/100;i.nextElementSibling.value=i.value;
      audio.setMix?.(prefs.music,prefs.effects);write('rsb.settings',prefs);
    };
    panel.querySelector('button,input')?.focus({preventScroll:true});
  }
  $('garage').onclick=()=>open('garage');
  $('manual').onclick=()=>open('guide');
  $('options').onclick=()=>open('settings');
  $('patrol').onclick=()=>start(7);
  $('dispatch').onclick=()=>start(6);
  $('flight').onclick=()=>start('flight');
  $('mode-race').onclick=()=>open('races');
  $('contracts').onclick=()=>open('contracts');
  $('new-game').onclick=()=>open('new');
  $('exit-game').onclick=()=>window.desktop?.quit();
  document.addEventListener('click',e=>{if(e.target.closest('button')) audio.cue('select');},true);
  document.addEventListener('keydown',e=>{
    if(e.target.id==='lang-btn'&&['Enter','Space'].includes(e.code))return;
    const parent=page?panel:!$('menu').classList.contains('hidden')?$('menu'):null;
    if(!parent) return;
    if(e.code==='Escape' && page){e.preventDefault();e.stopImmediatePropagation();back();return;}
    if(e.target.type==='range' && ['ArrowLeft','ArrowRight'].includes(e.code))return;
    const buttons=[...parent.querySelectorAll('button:not([disabled]),input')].filter(q=>q.offsetWidth);
    if(['ArrowDown','ArrowUp','ArrowLeft','ArrowRight','Tab'].includes(e.code)){
      e.preventDefault();e.stopImmediatePropagation();
      const delta=e.shiftKey||['ArrowUp','ArrowLeft'].includes(e.code)?-1:1;
      buttons[(buttons.indexOf(document.activeElement)+delta+buttons.length)%buttons.length]?.focus();
    }else if(['Space','Enter'].includes(e.code) && !e.repeat){
      e.preventDefault(); e.stopImmediatePropagation();
      (buttons.includes(document.activeElement)?document.activeElement:buttons[0])?.click();
    }
  },true);
  onChange(refresh);refresh();
  return {open,close,refresh,letter(id,award){pause();letterID=id;open('letter','drive',award);},get page(){return page;},pause(){pause();open('pause');},report(html){pause();open('result','',html);}};
}
export {row};
