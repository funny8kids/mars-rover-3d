import { tr, read, write } from './expedition.js';
import { dist } from './ui/guidance.js';
import { fmtTime } from './ui.js';

export const deliveries=[
  {name:['给温室的第一场雨','Rain for the greenhouse'],day:.318,limit:95,
    story:['水培舱只剩最后一罐水。运送冰芯，停车卸货。','Get the ice cores to hydroponics. Stop to unload.'],
    start:[-67,30],stops:[[8,79,'科研区','Labs'],[50,85,'提纯站','Refinery'],[-54,64,'温室','Greenhouse']]},
  {name:['夜班来信','Night mail'],day:.91,limit:108,
    story:['地球的回信到了。在夜班结束前，把它送到每一座灯塔。','Bring messages from Earth to the four beacons before dawn.'],
    start:[28,-82],stops:[[53,-76,'通讯阵列','Relay'],[-2,-44,'整备场','Motor pool'],[-64,-42,'发射台','Pad'],[-54,64,'生活舱','Habitat']]},
  {name:['最后一枚陀螺仪','The last gyroscope'],day:.695,limit:125,
    story:['带着精密陀螺仪穿过风墙。碰撞损伤加倍。','Cross the dust front with a fragile gyro. Impacts do double damage.'],
    start:[-75,30],stops:[[-64,-42,'发射台','Pad'],[53,-76,'通讯阵列','Relay'],[86,44,'工厂','Plant'],[8,79,'科研区','Labs'],[-16,-17,'观礼台','Deck']]},
];

export const mineHaul={name:['深井矿石回收','Mine ore recovery'],day:.664,limit:112,
  story:['深井吊笼已经升到地面。把矿石送去风站、冰矿提炼厂和物流港。','The mine lift is up. Deliver the ore to the wind farm, ice refinery and cargo port.'],
  start:[0,-175],job:3,stops:[[0,175,'风力发电站','Wind farm'],[34,10,'冰矿提炼厂','Ice refinery'],[16,-34,'自动物流港','Cargo port']]};
mineHaul.path=mineHaul.stops.map(([x,z])=>[x,z]);
export const stormRelay={name:['风暴转运','Storm relay'],day:.048,limit:138,job:4,
  story:['沙暴将在外环闭合。沿四座边站转运耐候电池，货物完整度决定救援补给。','The storm is closing over the rim. Carry weather cells between all four frontier stations before the relief window shuts.'],
  start:[0,-175],stops:[[175,0,'风力发电站','Wind farm'],[0,175,'深井矿场','Mine lift'],[-175,0,'救援机库','Rescue hangar'],[0,-175,'深空天文台','Observatory']]};
stormRelay.path=stormRelay.stops.map(([x,z])=>[x,z]);
export const freightBest=i=>read('rsb.cargo.'+i,0);
export function freight(index){
  const d=deliveries[index];
  return {...d,job:index,path:d.stops.map(([x,z])=>[x,z])};
}
export function packageStep(race,phys,dt,audio){
  const c=race.cargo,p=race.gates[race.idx];
  race.hitDelay=Math.max(0,race.hitDelay-dt);
  if(phys.impact>3 && !race.hitDelay){
    race.integrity=Math.max(0,race.integrity-(phys.impact-2)*(c.job===2?4:2));
    race.hitDelay=.55;audio.cue('miss');
  }
  const near=dist(phys,p)<(p.x===-16?19:11);
  if(near && phys.speed<1.55){
    race.hold+=dt;
    if(race.hold>=1.4){race.hold=0;race.idx++;audio.cue('checkpoint');}
  }else race.hold=0;
  const failure=race.integrity<=0||race.t>=c.limit;
  if(!failure&&race.idx<c.stops.length)return null;
  const score=failure?0:Math.ceil((c.limit-race.t)*10+race.integrity*12);
  if(score>freightBest(c.job))write('rsb.cargo.'+c.job,score);
  return {score,failure};
}
export function freightText(race,player){
  const c=race.cargo, s=c.stops[race.idx];
  if(!s)return {};
  const near=dist(player,race.gates[race.idx])<(s[0]===-16?19:11);
  const clock=fmtTime(c.limit-race.t);
  const mine=c.name?.[0]==='深井矿石回收';
  const storm=c.name?.[0]==='风暴转运';
  return {
    tag:tr(mine?'深井运输':storm?'风暴转运':'货运',mine?'MINE HAUL':storm?'STORM RELAY':'CARGO')+'  '+(race.idx+1)+' / '+c.stops.length+'   ·   '+clock,
    goal:tr(s[2],s[3]),
    task:tr(mine?'矿石完整度  ':'货物完好度  ','Ore integrity  ')+Math.ceil(race.integrity)+'%',
    progress:race.integrity*.01,
    context:race.hitDelay?tr(mine?'颠簸 · 矿石受损':storm?'沙暴冲击 · 电池受损':'撞击 · 货物受损',mine?'Rough ground · ore damaged':storm?'Storm impact · cells damaged':'Impact · cargo damaged'):near?tr('刹停卸货  ','Park to unload  ')+Math.floor(race.hold/1.4*100)+'%':'',
    help:tr(mine?'避开坑洼　空格 刹停卸矿':storm?'贴路肩前进　空格 刹停卸货':'避开碰撞　空格 刹停卸货',mine?'Avoid rough ground · Space to unload ore':storm?'Use the shoulder · Space to stop & deliver':'Avoid impacts · Space to stop & deliver')
  };
}
