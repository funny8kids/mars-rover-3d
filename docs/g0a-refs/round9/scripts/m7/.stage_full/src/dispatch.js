// The shift runs on driving time. The contract board is a safe pause between runs.
import {read,write,tr} from './expedition.js';

export const bayColors=['#ffb140','#65d8ff','#a2e760','#ff8159'];
export const depots=[
  {id:'A',x:16,z:-34,name:['自动物流港','Cargo port'],load:['返航样本','Samples']},
  {id:'B',x:34,z:10,name:['冰矿提炼厂','Ice refinery'],load:['冷却泵','Coolant pumps']},
  {id:'C',x:14,z:34,name:['垂直农场','Vertical farm'],load:['胚芽舱','Seed pods']},
  {id:'D',x:-26,z:0,name:['中央公寓','Quarters'],load:['夜班餐','Crew meals']},
];
const perks=[['急送','Rush'],['易碎','Fragile'],['特技','Style']];
const saveKey='rsb.nightshift.v1';
export const shiftBest=()=>Number(read(saveKey,0))||0;
export const duration=120, dockRadius=6, unload=.85;
export const nightShift={name:['夜班调度','Night shift'],day:.762,start:[depots[0].x,depots[0].z],path:[]};
export function openShift(){
  const s={at:0,extra:0,count:0,score:0,chain:0,bestChain:0,visited:1,previous:-1,job:null,last:null,best:shiftBest()};
  offers(s);
  return s;
}
// Pay levers: a fresh leg adds 85 over the raw distance, a first visit 40 more, while doubling straight
// back costs 30. Rush orders must finish unloading inside ceil(4 + d/9) s, so the three kinds all bite.
const freshPay=85,backPay=-30,firstPay=40;
function offers(s){
  // Rotate the challenge attached to each destination. Going somewhere new beats doubling straight back,
  // so covering all four stations out-earns shuttling between the closest pair.
  s.offers=[];
  for(let k=1;k<=3;k++){
    const to=(s.at+k)%4,src=depots[s.at],p=depots[to];
    const distance=Math.round(Math.hypot(p.x-src.x,p.z-src.z)),kind=(s.count+k-1)%3;
    const back=to===s.previous,first=!(s.visited&(1<<to));
    const base=distance+(back?backPay:freshPay)+(first?firstPay:0);
    s.offers.push({to,distance,kind,base,back,first,bonus:[85,60,110][kind]+Math.min(5,s.chain)*25,limit:Math.ceil(4+distance/9)});
  }
}
export function takeOrder(s,index,drift){
  if(s.job||!s.offers[index])return;
  s.job={...s.offers[index],time:0,hit:false,driftStart:drift,slide:0,hold:0};
  return depots[s.job.to];
}
export function challenge(job,status=false){
  const {kind,limit,time,hit,slide}=job;
  const prefix=tr(...perks[kind])+' · ';
  if(!kind)return prefix+(status?Math.max(0,limit-time).toFixed(1):limit)+' s';
  if(kind===1)return prefix+(hit?tr('已碰撞','Hit'):tr('无碰撞','No impacts'));
  return prefix+tr('漂移 ','Drift ')+(status?Math.min(8,Math.floor(slide))+'/':'')+'8 m';
}
const qualifies=j=>j.kind===0?j.time<=j.limit:j.kind===1?!j.hit:j.slide>=8;
export function advanceShift(s,car,drift,dt){
  const j=s.job;
  if(!j)return;
  j.time+=dt;
  j.slide=drift-j.driftStart;
  j.hit ||= car.impact>3;
  const to=depots[j.to];
  const near=Math.hypot(car.x-to.x,car.z-to.z)<dockRadius;
  j.hold=near&&car.speed<1.55?j.hold+dt:0;
  if(j.hold<unload)return;
  const earned=qualifies(j);
  s.chain=earned?s.chain+1:0;
  s.bestChain=Math.max(s.chain,s.bestChain);
  const payout=j.base+(earned?j.bonus:0);
  s.score+=payout;s.count++;
  const firstTour=(s.visited!==15&&(s.visited|1<<j.to)===15);
  s.visited|=1<<j.to;
  s.previous=s.at;s.at=j.to;
  s.last={earned,payout,firstTour};
  s.job=null;
  offers(s);
  return s.last;
}
export function finishShift(s){
  return s.score>s.best&&write(saveKey,s.score);
}
export function shiftText(race,car){
  const s=race.dispatch,j=s.job;
  const left=Math.max(0,duration+s.extra-race.t);
  const clock=Math.floor(left/60)+':'+String(Math.floor(left%60)).padStart(2,'0');
  const dest=depots[j?j.to:s.at];
  const tag=clock+'　/　'+s.score+' PT'+(s.chain?'　'+tr('连击 ','STREAK ')+s.chain:'');
  const goal=dest.id+'　'+tr(...dest.name);
  if(!j)return {tag,goal,task:s.last?tr('本单 +','Delivered +')+s.last.payout+(s.last.firstTour?'　+8 s':s.last.earned?tr('　达标','　Bonus'):tr('　基础分','　Base pay')):tr('首轮跑遍四站 +8 秒　·　回头单低酬','Visit all four for +8 s　·　Backtracking pays little'),progress:left/(duration+s.extra),context:'',help:''};
  const near=Math.hypot(car.x-dest.x,car.z-dest.z)<dockRadius;
  const task=challenge(j,true)+(qualifies(j)||j.kind===2?'   +'+j.bonus+' PT':'  —');
  const context=near?tr('刹停卸货  ','Stop to unload  ')+Math.floor(100*j.hold/unload)+'%':'';
  const help=tr('Shift 冲刺　空格 漂移 / 刹停','Shift boost　Space drift / stop');
  return {tag,goal,task,progress:left/(duration+s.extra),context,help};
}
export function board(s,accept){
  const host=document.getElementById('orders');
  host.hidden=!s||!!s.job;
  host.replaceChildren();
  if(host.hidden)return;
  host.innerHTML=`<header><b>T–8　/　${tr('夜班调度','NIGHT SHIFT')}</b><span>${tr('1 – 3 选单　·　选单时暂停计时','1 – 3 to accept　·　Clock paused')}</span><strong>${tr('纪录','BEST')}　${s.best}</strong></header>`;
  s.offers.forEach((offer,i)=>{
    const p=depots[offer.to];
    const button=document.createElement('button');
    button.style.setProperty('--bay',bayColors[offer.to]);
    button.innerHTML=`<div><kbd>${i+1}</kbd><b>${p.id} ${tr(...p.name)}</b><em>${offer.distance} m</em></div>
      <div><span>${tr(...p.load)}${offer.back?tr('　回头',' · Back'):offer.first?tr('　首访',' · New'):''}</span><strong>${offer.base} PT</strong></div>
      <div><span>${challenge(offer)}</span><strong>+${offer.bonus}</strong></div>`;
    button.onclick=()=>accept(i);host.append(button);
  });
}
