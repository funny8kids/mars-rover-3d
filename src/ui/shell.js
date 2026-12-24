import {hasLetters,letterMenu,letterCard} from './letters.js';
import {circuit,signalBest} from '../frontier.js';
import {shiftBest} from '../dispatch.js';
import {garageContent,mountGarage,isTruck} from './garage.js';
import {deliveries,stormRelay,freightBest} from '../deliveries.js';
import { tr,loadGame,saveGame,read,write,bestLap,courses,medal,goalsFor } from '../expedition.js';
import { onChange } from '../i18n.js';
import { fmtTime } from '../ui.js';

const $=id=>document.getElementById(id);
const set=(id,val)=>{const n=$(id);if(n)n.textContent=val;};
const el=(id,zh,en)=>`<button id="${id}">${tr(zh,en)}</button>`;
const row=(zh,en,val)=>`<div class="report-row"><span>${tr(zh,en)}</span><b>${val}</b></div>`;
const config=read('rsb.settings',{})||{};
const number=(n,def)=>Number.isFinite(n)?Math.max(0,Math.min(1,n)):def;
export const prefs={
  music:number(config.music,.75), effects:number(config.effects,.8),
  assist:config.assist!==false, motion:config.motion??!matchMedia('(prefers-reduced-motion:reduce)').matches,
  fps:!!config.fps, quality:['hi','std','ultra'].includes(config.quality)?config.quality:null
};

// The title screen used to carry eleven equal buttons. Four of them are not ways to play — the
// field guide, settings, a fresh campaign and quitting — so they fold behind one "More…" sheet.
// Their original DOM nodes and ids stay in the document inside #menu-more-group, which keeps
// getElementById reachability (and every browser QA script that clicks #flight/#garage/#mode-race
// directly) intact. Everything that starts a drive stays one click from the title.
export const MENU_PRIMARY=['start-btn','patrol','dispatch','contracts','mode-race','flight','garage'];
export const MENU_MORE=['manual','options','new-game','exit-game'];
export const MORE_BTN='more-btn';

// Copy for the four folded entries: [zh, en, hint zh, hint en]. The hint renders right-aligned
// in the sheet's existing cyan mono span, so the "More…" page explains itself without new CSS files.
const MORE_COPY={
  manual:['驾驶手册','Field guide','驾驶手册与 1.4 模式说明','Controls and 1.4 modes'],
  options:['系统设置','Settings','音量 · 画质 · 镜头','Audio · quality · camera'],
  'new-game':['重新开始','New expedition','替换当前行动存档','Replace the campaign save'],
  'exit-game':['退出游戏','Quit','关闭游戏窗口','Close the game window'],
};

// One-line title-screen descriptions. Focus or hover a menu button and #menu-hint says what the
// mode asks of the player; the four 1.4 additions are spelled out where a new player looks first.
const HINTS={
  'start-btn':['开始或继续行动 · 先开上中央广场的光台并保持 4 秒','Start or continue · park on the Central Plaza pad and hold 4 s'],
  patrol:['荒野救援 · 按 E 扫描定位，停稳修复巡检机，护送返航','Lost signal · scan with E, stop to repair, escort the drone home'],
  dispatch:['夜班调度 · 120 秒内三选一接单，连续达标提高奖金','Night shift · pick one of three orders in 120 s, chain bonuses pay more'],
  contracts:['远征委托 · 每个 Sol 更新三个委托，完成后获得积分','Contracts · three offers rotate every Sol, credits on completion'],
  'mode-race':['驾驶挑战 · 计时赛、赤峡环线、货运与风暴转运','Challenges · time trials, Rift circuit, deliveries and storm relay'],
  flight:['星舰发射 · 重看 2 分 56 秒发射影片，可选章节与原速','Starship flight · replay the launch film with chapters and real time'],
  garage:['车库 · 换车、涂装与升级','Garage · vehicles, liveries and upgrades'],
  'more-btn':['更多… · 驾驶手册、系统设置与存档','More… · field guide, settings and save'],
};

// A small stylesheet owned by this module: the four CSS files belong to other workstreams, and the
// menu needs its status/hint lines to sit under the nav without editing them. Only layout/colour
// for the nodes created here.
const SHELL_CSS=`
#menu-more-group{display:none!important}
#menu-status{max-width:min(30vw,46vh);min-height:1.35em;margin:.75em 0 .35em;font:600 clamp(12px,1.5vh,15px)/1.45 var(--sans);letter-spacing:.04em;color:#ffd9a8}
#menu-hint{max-width:min(30vw,46vh);min-height:2.8em;margin-top:.4em;font:500 clamp(12px,1.45vh,15px)/1.45 var(--sans);letter-spacing:.02em;color:#c1d4d9}
#menu-hint b{color:var(--amber);font-weight:700}
#menu #more-btn{color:#91f5e4}
#sheet .more-note{margin:.2em 0 .5em;font-size:.9em;color:#9fb6bd}
#sheet .more-tips{margin:.4em 0 1em;padding:0;list-style:none}
#sheet .more-tips li{padding:.5em 0;border-bottom:1px solid var(--line);font-size:.9em;line-height:1.6;color:#c1d4d9}
#sheet .more-tips b{display:block;color:var(--amber);font:700 .82em var(--mono);letter-spacing:.1em}
#sheet .more-list{margin-top:.8em}
`.trim();

export function installShell({isFlight,audio,start,pause,resume,quit,quality,onQuality,retry,tow,leave,stats,canRace,onEquip,contracts}) {
  const sheet=$('sheet'), panel=$('sheet-content'), menu=$('menu'), nav=menu?.querySelector?.('nav');
  let page='',returnTo='',result='',lastFocus,letterID=0,hintKey='';
  const started=()=>document.body.classList.contains('live');

  function ensureStyle(){
    if($('shell-style')) return;
    const style=document.createElement('style');
    style.id='shell-style';style.textContent=SHELL_CSS;
    (document.head||document.body).appendChild(style);
  }
  function ensureMenu(){
    ensureStyle();
    if(!nav||$('menu-more-group')) return;
    const holder=document.createElement('div');
    holder.id='menu-more-group';holder.hidden=true;
    nav.appendChild(holder);
    for(const id of MENU_MORE){const b=$(id);if(b)holder.appendChild(b);}
    const more=document.createElement('button');
    more.id=MORE_BTN;more.type='button';more.setAttribute('aria-haspopup','dialog');
    more.onclick=()=>open('more');
    nav.appendChild(more);
    const status=document.createElement('div');
    status.id='menu-status';
    nav.parentNode?.appendChild(status);
    const hint=document.createElement('div');
    hint.id='menu-hint';hint.setAttribute('role','status');hint.setAttribute('aria-live','polite');
    nav.parentNode?.appendChild(hint);
    const pick=e=>{const b=e.target?.closest?.('button');if(b&&HINTS[b.id])paintHint(b.id);};
    nav.addEventListener('focusin',pick);
    nav.addEventListener('pointerover',pick);
  }
  function paintMore(id){
    const b=$(id), copy=MORE_COPY[id];
    if(!b||!copy) return;
    b.innerHTML=`${tr(copy[0],copy[1])}<span>${tr(copy[2],copy[3])}</span>`;
  }
  function paintHint(id){
    const h=$('menu-hint');
    if(!h) return;
    if(HINTS[id]) hintKey=id;
    const copy=HINTS[id]||HINTS['start-btn'];
    const text=tr(copy[0],copy[1]);
    const cut=text.indexOf(' · ');
    h.innerHTML=cut<0?`<b>${text}</b>`:`<b>${text.slice(0,cut)}</b>${text.slice(cut)}`;
  }
  function restoreMore(){
    const holder=$('menu-more-group');
    if(!holder) return;
    for(const id of MENU_MORE){const b=$(id);if(b&&b.parentNode!==holder)holder.appendChild(b);}
  }
  function refresh(){
    const save=loadGame();
    const state=!save?'new':save.complete?'complete':'continue';
    const rigs=Math.min(6,Array.isArray(save?.rigs)?save.rigs.length:0);
    const samples=Math.min(4,Array.isArray(save?.samples)?save.samples.filter(s=>Array.isArray(s)&&s[0]).length:0);
    const time=Number.isFinite(save?.time)?fmtTime(save.time):'00:00.0';
    const label=state==='new'?tr('开始行动','Start expedition'):state==='complete'?tr('自由探索','Free drive'):tr('继续行动','Continue');
    const startBtn=$('start-btn');
    if(startBtn){
      startBtn.textContent=label;
      startBtn.dataset.state=state;
      startBtn.setAttribute('aria-label',state==='new'?label+' — '+tr('重启基地电网','Restore the base grid')
        :state==='complete'?label+' — '+tr('行动已完成','Campaign complete')
        :label+' — '+tr('反应桩','Reactors')+' '+rigs+'/6 · '+tr('样本','Samples')+' '+samples+'/4 · '+tr('用时','Time')+' '+time);
    }
    set('menu-status',state==='new'
      ?tr('第一分钟 · 开上中央广场的光台并保持 4 秒，重启第一座反应桩','First minute · park on the Central Plaza pad and hold 4 s to restart the first reactor')
      :state==='complete'
        ?tr('行动已完成 · 自由探索、计时挑战与远征委托继续开放','Campaign complete · free drive, time trials and contracts stay open')
        :tr('继续行动','Continue')+' · '+tr('反应桩','Reactors')+' '+rigs+'/6 · '+tr('样本','Samples')+' '+samples+'/4'
          +(save.leak?' · '+tr('泄漏已封堵','Leak sealed'):'')+' · '+tr('用时','Time')+' '+time);
    set('patrol',tr('荒野救援','Lost signal'));
    set('dispatch',tr('夜班调度','Night shift'));
    set('contracts',tr('远征委托','Contracts'));
    set('flight',tr('星舰发射','Starship flight'));
    set('mode-race',tr('驾驶挑战','Challenges'));
    set('garage',tr('车库','Garage'));
    for(const id of MENU_MORE) paintMore(id);
    set(MORE_BTN,tr('更多…','More…'));
    set('strap',tr('赤 星 基 地　 /　 余 晖 行 动','MARS  /  OPERATION AFTERGLOW'));
    const newGame=$('new-game'); if(newGame) newGame.hidden=!save;
    const exitGame=$('exit-game'); if(exitGame) exitGame.hidden=!window.desktop;
    set('prompt',tr('选择','Select'));
    set('enter-label',tr('确认','Confirm'));
    set('save-flag',tr('无法保存进度，请检查本地存储空间','Unable to save progress. Check local storage.'));
    document.body.classList.toggle('fps',prefs.fps);
    document.body.classList.toggle('still',!prefs.motion);
    paintHint(hintKey||'start-btn');
    if(page && page!=='result') render();
  }
  function close(){
    restoreMore();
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
    restoreMore();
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
        +`<p>${tr('行动中在 A 至 D 的彩色车位停稳 1 秒即可快充、清洁与盖章。三条计时赛全银、集齐四枚印章并完成主线，解锁极光涂装。','In the expedition, park in a striped bay at A–D for one second to recharge, clean up and collect a stamp. Silver on all three time trials, all four stamps and the campaign unlock Aurora paint.')}</p>`
        +`<p>${tr('按 M，Tab 切换外环。到达四站的地面编号处，停车解锁跃迁。荒野救援中按 E 扫描定位，在金圈内停稳修复巡检机，护送时穿过下一个站点即可。','M opens the map. Tab switches to the rim. Stop at each numbered apron to unlock travel. In Lost signal, press E to scan. Park inside the gold ring to repair the drone, then drive through the next station.')}</p>`
        +`<p><b>${tr('荒野救援','Lost signal')}</b>　${tr('按 E 扫描定位，在金色圆圈内停稳修复巡检机；护送时穿过下一站的金圈。完好度越高奖励越多，每次送达延长 12 秒。','Press E to scan, stop inside the gold circle to repair the drone, then drive through the next ring. Higher integrity pays more; each delivery adds 12 s.')}</p>`
        +`<p><b>${tr('赤峡环线','Rift circuit')}</b>　${tr('在驾驶挑战中选择赤峡环线：沿外环依次穿过 32 道金色门架，一圈用时会计入个人纪录。','Pick the Rift circuit in Challenges: thread 32 gold gates around the outer ring. Your lap time is saved as a personal best.')}</p>`
        +`<p><b>${tr('远征委托','Expedition contracts')}</b>　${tr('每个 Sol 轮换三个委托；接取后地图会标出目标顺序，完成后获得远征积分。行动中可在暂停菜单打开委托板。','Three contracts rotate every Sol; accepting one marks its target order on the map and pays credits on completion. Open the board from the pause menu while driving.')}</p>`
        +`<p><b>${tr('货运委托','Deliveries')}</b>　${tr('在每站刹停 1.4 秒卸货；碰撞与剩余时间决定得分。风暴转运要在沙暴中跑完四座边站，完整度决定补给。','Stop for 1.4 s at each depot to unload; impacts and time left decide the score. Storm relay crosses all four rim stations in a dust storm, and cargo integrity decides the relief.')}</p>`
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
        body+=`<button class="course" data-track="${index}"><b>0${i+1}　${tr(...c.name)}</b><span>${best?medal(c,best.time)+' '+fmtTime(best.time):'—'}</span><small>${tr('白金 / 金 / 银 / 铜','Platinum / Gold / Silver / Bronze')}　${goalsFor(c).map(g=>g.time).join('  /  ')} s</small></button>`;
      });
      body+=lost+shift+el('jobs','切换至货运委托','Switch to deliveries');
    } else if(page==='contracts' && contracts){
      title=tr('远征委托','Expedition contracts');code='MISSION CONTROL';
      body=contracts.render();
    } else if(page==='more'){
      title=tr('更多','More');code='INDEX';
      body=`<p class="more-note">${tr('1.4 新增：荒野救援、夜班调度、赤峡环线、远征委托。','New in 1.4: Lost signal, Night shift, Rift circuit and Expedition contracts.')}</p>`
        +`<ul class="more-tips">`
        +`<li><b>${tr('荒野救援','Lost signal')}</b>${tr('按 E 扫描，停稳修复巡检机并护送返航','Scan with E, stop to repair the drone, then escort it home')}</li>`
        +`<li><b>${tr('夜班调度','Night shift')}</b>${tr('120 秒内三选一接单，连续达标提高奖金','Pick one of three orders in 120 s; a clean chain raises the bonus')}</li>`
        +`<li><b>${tr('赤峡环线','Rift circuit')}</b>${tr('绕外环穿过 32 道金色门架，刷新个人纪录','Thread 32 gold gates around the outer ring for a personal best')}</li>`
        +`<li><b>${tr('远征委托','Expedition contracts')}</b>${tr('每个 Sol 更新三个委托，完成后获得积分','Three offers rotate every Sol; complete one to earn credits')}</li>`
        +`</ul><div id="more-list" class="more-list"></div>`;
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
    if(page==='more'){
      const list=$('more-list');
      if(list) for(const id of MENU_MORE){const b=$(id);if(b)list.appendChild(b);}
    }
    panel.scrollTop=0;
    const bind=(id,fn)=>{const b=$(id);if(b)b.onclick=fn;};
    panel.onclick=null;
    if(page==='garage')mountGarage(onEquip,prefs.motion);
    if(page==='contracts' && contracts){
      contracts.bind(panel);
      if(!started()){
        // main.js's onAccept closes the sheet when it accepts a contract; opened from the title
        // (started === false) that close used to be the only visible result. Once the board has
        // closed the sheet, start the expedition so the accepted contract is actually played.
        // save.contracts is a 4-second snapshot while rsb.contracts.v2 is written on accept, so
        // sync it first or restoreRun's spread would clobber the fresh contract.
        panel.onclick=e=>{
          const b=e.target?.closest?.('[data-contract]');
          if(!b||b.disabled||!sheet.classList.contains('hidden')||started()) return;
          const save=loadGame(), board=read('rsb.contracts.v2',null);
          if(save&&board) saveGame({...save,contracts:board});
          start('play');
        };
      }
    }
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
  ensureMenu();
  const on=(id,fn)=>{const b=$(id);if(b)b.onclick=fn;};
  on('garage',()=>open('garage'));
  on('manual',()=>open('guide'));
  on('options',()=>open('settings'));
  on('patrol',()=>start(7));
  on('dispatch',()=>start(6));
  on('flight',()=>start('flight'));
  on('mode-race',()=>open('races'));
  on('contracts',()=>open('contracts'));
  on('new-game',()=>open('new'));
  on('exit-game',()=>window.desktop?.quit());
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
