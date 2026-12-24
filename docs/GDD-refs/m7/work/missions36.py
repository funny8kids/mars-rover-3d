# -*- coding: utf-8 -*-
"""36 handwritten story missions (12 per act) for RED STARBASE GDD ch.06.
Every coordinate is copied from repo data (config.js ZONES, frontierPlan.js, props.js samples,
deliveries.js stops, dispatch.js depots, letters.js coords). Reward formula mirrors tce_ref.py."""
import math

# (key, x, z, short label zh)
MISSIONS = [
 # ---------------- ACT I : 熄灯之后 (Days 1-7 / Sols 1-28) ----------------
 dict(id='A1-01', act=1, day=1, slot=1, giver='an', title=['第一次夜巡','First Night Round'],
      brief=['熄灯后的第一圈。低速停稳三座光台，把路线记进导航，别碰倒指示灯。','First round after lights-out. Ease onto three pads at walking pace and log them.'],
      verb='dock', tc='D', mods=['QUIET'], reward=460, trust=1,
      targets=[(0,-60,'车辆整备场'),(60,-60,'通讯阵列'),(-60,-60,'星舰发射台')],
      note='tutorial for LINK_RADIUS=11 dock; QUIET enforces speed<2.2 m/s (unify 8 km/h brief with physics threshold).'),
 dict(id='A1-02', act=1, day=2, slot=1, giver='qiao', title=['温室的最后一罐水','Last Can for the Greenhouse'],
      brief=['水培舱只剩最后一罐水。把冰芯送到温室，踩停一秒半再卸货，别颠破。','Hydroponics is down to its last can. Run the ice cores to the greenhouse without cracking them.'],
      verb='haul', tc='P', mods=['INTACT'], reward=620, trust=1, limit=95,
      targets=[(8,79,'科研区'),(50,85,'提纯站'),(-54,64,'温室')],
      note='exact lift of deliveries.js deliveries[0] (rain, limit 95, start[-67,30], hold 1.4s, radius 11).'),
 dict(id='A1-03', act=1, day=2, slot=3, giver='mo', title=['会移动的样本','The Drifting Sample'],
      brief=['沙暴把矿样埋了又吐出来。趁它们露头，把两块晶体收回来。','The storm buries and unearths the samples. Recover two crystals while they are exposed.'],
      verb='collect', tc='S', mods=['N'], reward=600, trust=1,
      targets=[(86,60,'样本带 A'),(-80,66,'样本带 B')],
      note='contracts.js sample template mode collect; 9 sites in props.js with buried flag; sand ledger.'),
 dict(id='A1-04', act=1, day=3, slot=2, giver='lin', title=['失聪的阵列','The Deaf Array'],
      brief=['通讯阵列的两座反应桩在抖。指针扫进亮区时按 E，一次接准。','Two relays at the array are chattering. Tap E as the needle crosses the bright band.'],
      verb='dock', tc='D', mods=['PRECISE'], reward=460, trust=1,
      targets=[(60,-60,'通讯阵列'),(0,60,'晶体科研区')],
      note='main.js tune(dt,key): mid .58 half .155 rate .94; PRECISE reuses the Quick Sync band.'),
 dict(id='A1-05', act=1, day=4, slot=1, giver='an', title=['三道阀门','Three Valves'],
      brief=['储罐还在漏。靠近白雾，等指针进亮区按 E，把三道阀依次锁死。','The tank is still leaking. Tap E on the bright band three times to seat all three valves.'],
      verb='repair', tc='B', mods=['PRECISE'], reward=520, trust=1, pulse='power+0.05',
      targets=[(86,44,'储罐区泄漏点')],
      note='main.js tune(dt,"valve",true) stats.fixes 0..2; half .155-n*.018; capture 3 valves at LEAK_POS.'),
 dict(id='A1-06', act=1, day=4, slot=4, giver='ye', title=['发射台的走一圈','Pad Walkaround'],
      brief=['入夜后巡查三个观测点，停车按 E 留下记录。风来之前要有人看过。','After dark, log three lookout points. Somebody has to look before the wind arrives.'],
      verb='scan', tc='B', mods=['NIGHT'], reward=460, trust=1,
      targets=[(-16,-17,'发射观礼台'),(-60,0,'残骸场'),(60,0,'夜空观赏丘')],
      note='contracts.js scan mode (near && speed<1.8 && tap); landmark radius 12 / other 16.'),
 dict(id='A1-07', act=1, day=5, slot=3, giver='mira', title=['星图校准','Star Chart Calibration'],
      brief=['在观星丘外的空地甩尾 8 米，让惯性导航重新对齐今晚的星图。','Kick the tail out for 8 metres on the flats to realign the inertial chart.'],
      verb='drift', tc='R', mods=['STYLE'], reward=550, trust=1,
      targets=[(-33,-27,'环站短道入口'),(-80,30,'暮色折返入口')],
      note='dispatch.js qualifies(kind 2): slide>=8; stats.drift accumulates only when drifting && speed>4 (expedition.js).'),
 dict(id='A1-08', act=1, day=6, slot=1, giver='city', title=['低电警报','Brownout'],
      brief=['两座没并网的区在拖垮主母线。去把它们接上，顺手稳住电池。','Two unlinked districts are dragging the bus down. Link them and steady the cells.'],
      verb='dock', tc='D', mods=['OFFLINE'], reward=500, trust=1, pulse='power+0.08',
      targets=[(0,60,'待并网区 A'),(60,-60,'待并网区 B')], dynamic='first two offline reactors',
      note='targets chosen at runtime from districtRigs().filter(!online); OFFLINE modifier gated by ctx.grid.offline>0.'),
 dict(id='A1-09', act=1, day=6, slot=4, giver='qiao', title=['水培夜灯','Hydroponic Night Lamps'],
      brief=['夜班餐要趁热送到农场和公寓。三次踩停卸货，别让汤洒在坡上。','Night meals for the farm and quarters. Three rolling stops, keep the soup on board.'],
      verb='shift', tc='P', mods=['NIGHT'], reward=880, trust=1, limit=70,
      targets=[(16,-34,'自动物流港'),(14,34,'垂直农场'),(-26,0,'中央公寓')],
      note='dispatch.js advanceShift: hold .85s, dockRadius 6, speed<1.55; reward approximate to payout+bonus.'),
 dict(id='A1-10', act=1, day=7, slot=1, giver='lin', title=['风暴前的最后一格电','Last Cell Before the Front'],
      brief=['风墙正在外环生成。去风站和天文台把储能接满，风暴来时才有余量。','The wall is building on the rim. Top up the wind farm and the observatory before it lands.'],
      verb='dock', tc='O', mods=['N'], reward=400, trust=1, pulse='power+0.06',
      targets=[(175,0,'风力发电站'),(0,-175,'深空天文台')],
      note='first outer-ring contract; also unlocks visitSite fast travel (frontier.js visitSite).'),
 dict(id='A1-11', act=1, day=7, slot=3, giver='mo', title=['沙暴改写样本点','Storm Rewrites the Map'],
      brief=['风墙过后，三处被埋的样本露出晶尖。趁沙没回填，把三块都收回来。','The front uncovered three buried crystals. Recover all three before the sand returns.'],
      verb='collect', tc='S', mods=['STORM'], reward=1000, trust=2, pulse='power+0.05',
      targets=[(-46,-86,'覆沙带 G'),(-100,14,'覆沙带 H'),(44,92,'覆沙带 I')],
      note='props.js samples 6-8 start buried=.75 (seen=false); main.js sand ledger unearths them after a front; stormF gate.'),
 dict(id='A1-12', act=1, day=7, slot=4, giver='ye', title=['七盏灯','Seven Lamps'],
      brief=['一周的班次到头了。绕基地一圈，把七座光台逐一点亮，连成一条线。','End of the first week. Light all seven pads in one run and tie the city together.'],
      verb='dock', tc='D', mods=['CHAIN'], reward=1200, trust=3, pulse='power+0.10', limit=180,
      targets=[(0,0,'中央广场'),(0,-60,'车辆整备场'),(-60,-60,'星舰发射台'),(-60,60,'生活舱区'),(60,60,'工厂储罐区'),(60,-60,'通讯阵列'),(0,60,'晶体科研区')],
      note='act I gate: 7 targets, CHAIN 45s per leg; on complete set storyFlag act1_done and offer Act II board.'),
 # ---------------- ACT II : 风墙之内 (Days 8-14 / Sols 29-56) ----------------
 dict(id='A2-01', act=2, day=8, slot=1, giver='lin', title=['第一次穿墙','First Crossing'],
      brief=['风墙来了。趁它盖住外环，穿过天文台和机库，把中继记录带回来。','The wall is here. Cross the observatory and the hangar while the dust holds and bring back the relay log.'],
      verb='storm', tc='O', mods=['STORM'], reward=1030, trust=1,
      targets=[(0,-175,'深空天文台'),(-175,0,'救援机库')],
      note='contracts.js storm mode requires st.stormF>.42; REMOVE the ctx.tap bypass for this mode.'),
 dict(id='A2-02', act=2, day=9, slot=1, giver='an', title=['失联的 K-02','Lost Unit K-02'],
      brief=['K-02 信号断了。按 E 脉冲定位，停稳修复，护送到下一座站。','K-02 has gone quiet. Pulse with E, stop to repair, then escort it to the next station.'],
      verb='escort', tc='U', mods=['N'], reward=790, trust=1,
      targets=[(154,154,'巡检机坞 2'),(0,175,'深井矿场')],
      note='frontier.js stepPatrol: ping 4s, hold 1.2s inside patrolRadius 8.5, pass ring at speed, health 100, limit +12s.'),
 dict(id='A2-03', act=2, day=9, slot=4, giver='mira', title=['被沙抹掉的航迹','The Erased Track'],
      brief=['沙尘打盲了导航。别信箭头，跟信号强度找两处信标，停稳按 E。','Dust has blinded the nav. Follow signal strength to two beacons and read them at a stop.'],
      verb='df', tc='M', mods=['BLIND'], reward=550, trust=1,
      targets=[(68,-33,'通信碟旁的弯道'),(30,7,'观星丘的路口')],
      note='letters.js radioMail.hud: strength=100/(1+(d/52)^1.65); nav.blind=nav.lock<.34; new verb df reads same signal.'),
 dict(id='A2-04', act=2, day=10, slot=2, giver='ye', title=['风眼里的货','Cargo in the Eye'],
      brief=['沙暴里跑完四座外环站。贴路肩、别撞，货舱里的电池就是救援补给。','Run all four rim stations inside the storm. Keep the cells intact; they are the relief supply.'],
      verb='haul', tc='O', mods=['STORM'], reward=1080, trust=2, limit=138, pulse='power+0.10',
      targets=[(175,0,'风力发电站'),(0,175,'深井矿场'),(-175,0,'救援机库'),(0,-175,'深空天文台')],
      note='lifts deliveries.js stormRelay (job 4, limit 138) and main.js index 9 -> stormField.force("front").'),
 dict(id='A2-05', act=2, day=11, slot=1, giver='an', title=['风墙里跳闸','Tripped Inside the Wall'],
      brief=['两座边站的储能塔在风里跳闸。摸黑过去，长按 E 把继电器压回去。','Two rim storage towers tripped in the wind. Hold E on the relay until it seats.'],
      verb='repair', tc='O', mods=['STORM'], reward=610, trust=1,
      targets=[(175,0,'风力发电站'),(0,-175,'深空天文台')],
      note='repair on station = hold E; reuse main.js tune hold + frontier site guide; can be shortened by winch module later.'),
 dict(id='A2-06', act=2, day=11, slot=4, giver='mo', title=['风暴眼的距离','Eye of the Storm'],
      brief=['风眼经过时观测阵列有 40 秒静默窗口。测向两台地标，把读数带回。','The eye gives a 40-second quiet window. Take bearings on two landmarks and bring the numbers back.'],
      verb='df', tc='L', mods=['STORM'], reward=570, trust=1,
      targets=[(-126,-126,'风暴观测阵列'),(126,-126,'轨道观测台')],
      note='storm.js peak phase 26s + clearing; eta/outlook; optional storm-eye mechanic (direction 9).'),
 dict(id='A2-07', act=2, day=12, slot=3, giver='mira', title=['观星丘的甩尾','Stargazer Drift'],
      brief=['极夜路线新铺了碎石弯。两个入口各甩尾 8 米，把轮胎磨出抓地。','Fresh gravel on the midnight line. Drift 8 metres at each entrance to scrub the tyres in.'],
      verb='drift', tc='R', mods=['STYLE'], reward=550, trust=1,
      targets=[(-80,30,'暮色折返入口'),(28,82,'极夜穿越入口')],
      note='expedition.js courses[1]/[2] start coords; STYLE check = slide>=8.'),
 dict(id='A2-08', act=2, day=13, slot=1, giver='qiao', title=['易碎的营养液','Fragile Nutrient'],
      brief=['一箱温室营养液经不起磕。物流港到农场再到公寓，碰撞损伤加倍。','A crate of greenhouse nutrient. Port to farm to quarters; impacts hit twice as hard.'],
      verb='haul', tc='P', mods=['FRAGILE'], reward=730, trust=1, limit=60,
      targets=[(16,-34,'自动物流港'),(14,34,'垂直农场'),(-26,0,'中央公寓')],
      note='deliveries.js packageStep: (impact-2)*(job===2?4:2); FRAGILE maps to same ×2 rule.'),
 dict(id='A2-09', act=2, day=13, slot=4, giver='lin', title=['会听话的碟','The Dish That Listened'],
      brief=['旧信标还留着船员留言。停稳按 E 依次读出三处，别让风掐断。','Three old beacons still hold the crew voices. Stop, press E, read them before the wind cuts them.'],
      verb='scan', tc='M', mods=['CHAIN'], reward=500, trust=2,
      targets=[(68,-33,'通信碟旁的弯道'),(-37,57,'温室外的小路'),(3,84,'科研区的尽头')],
      note='letters.js coordinates 0,3,1; original six letters remain epilogue; these are pre-launch memory beacons (shared coords, separate objects).'),
 dict(id='A2-10', act=2, day=14, slot=1, giver='ye', title=['沙墙里的 K-03','K-03 in the Wall'],
      brief=['K-03 失联在沙墙里。脉冲找到它、修好，护送到机库，别掉血。','K-03 is lost in the wall. Pulse, repair, and bring it to the hangar with its health intact.'],
      verb='escort', tc='U', mods=['BLIND'], reward=1030, trust=1,
      targets=[(-154,154,'巡检机坞 3'),(-175,0,'救援机库')],
      note='frontier.js rescueRoute pods->stations order; BLIND hides arrow/map route in storm (main.js nav.blind).'),
 dict(id='A2-11', act=2, day=14, slot=3, giver='city', title=['外环三站体检','Outer Triad Checkup'],
      brief=['三座边站储能见底。80 秒内逐站刹停确认，城市撑不住下一道墙。','Three rim stations are on fumes. Stop at each within 80 seconds; the city cannot take another wall.'],
      verb='dock', tc='O', mods=['RUSH'], reward=600, trust=1, limit=80, pulse='power+0.08',
      targets=[(175,0,'风力发电站'),(0,-175,'深空天文台'),(-175,0,'救援机库')],
      note='RUSH limits to 80s; docked check is padHere && speed<1.4.'),
 dict(id='A2-12', act=2, day=14, slot=4, giver='lin', title=['风墙折返','The Wall Turns Back'],
      brief=['第二道风墙在环线上折返。四座边站同时报错——趁风暴正盛，逐间确认。','A second wall folds back over the ring. All four stations fault; confirm each one while it blows.'],
      verb='storm', tc='O', mods=['STORM'], reward=1500, trust=3, pulse='power+0.12',
      targets=[(0,-175,'深空天文台'),(175,0,'风力发电站'),(0,175,'深井矿场'),(-175,0,'救援机库')],
      note='act II gate: 4-target storm (authored); force front through stormField.force("front").'),
 # ---------------- ACT III : 最后的窗口 (Days 15-21 / Sols 57-84) ----------------
 dict(id='A3-01', act=3, day=15, slot=1, giver='city', title=['三区连锁故障','Three-District Cascade'],
      brief=['三座区同时跳闸。75 秒内逐区停车压住继电器，否则生活舱断电。','Three districts trip at once. Stop at each relay within 75 seconds or the habitat follows.'],
      verb='repair', tc='D', mods=['RUSH'], reward=700, trust=1, limit=75, pulse='heat-0.10',
      targets=[(60,-60,'通讯阵列'),(0,60,'晶体科研区'),(60,60,'工厂储罐区')],
      note='first City Pulse emergency chain; repair x D maps to a district relay reset (new, mirrors tune hold).'),
 dict(id='A3-02', act=3, day=16, slot=1, giver='lin', title=['最后的六封信','Six Letters Left'],
      brief=['船员走前在基地留下六个信号。用测向依次找出来，读给这座城听。','Six signals left behind. Find them in order by signal strength and read them to the city.'],
      verb='df', tc='M', mods=['CHAIN'], reward=1100, trust=3,
      targets=[(68,-33,'通信碟旁的弯道'),(-37,57,'温室外的小路'),(3,84,'科研区的尽头'),(30,7,'观星丘的路口'),(-5,-34,'整备场外的直道'),(-72,-34,'发射台的岔路')],
      note='uses six letters.js coords as memory beacons; epilogue letters remain untouched (coordinator decision).'),
 dict(id='A3-03', act=3, day=16, slot=4, giver='qiao', title=['水与滤芯','Water and Filters'],
      brief=['三区滤芯要换。从生活舱送到科研区和工厂，完好度低于八成白跑。','Swap the life-support filters in three districts. Keep integrity above 80% or the run is void.'],
      verb='haul', tc='D', mods=['INTACT'], reward=730, trust=1, limit=75, pulse='water+0.08',
      targets=[(-60,60,'生活舱区'),(0,60,'晶体科研区'),(60,60,'工厂储罐区')],
      note='INTACT check integrity>=80 at completion (deliveries.js race.integrity).'),
 dict(id='A3-04', act=3, day=17, slot=2, giver='mira', title=['极夜的最后一圈','Last Lap Before Midnight'],
      brief=['极夜前再跑一趟砂石弯。两个入口各甩尾 8 米，抖掉太阳能板上的尘。','One more gravel run before midnight. Drift 8 metres at both gates to shake the dust off.'],
      verb='drift', tc='R', mods=['STYLE'], reward=550, trust=1,
      targets=[(28,82,'极夜穿越入口'),(-80,30,'暮色折返入口')],
      note='same STYLE rule; night modifier optional narrative; course[2] day .02 matches midnight.'),
 dict(id='A3-05', act=3, day=18, slot=1, giver='mo', title=['风带来的矿','Ore the Wind Brought'],
      brief=['三块新露头的晶体在三个方向同时发光。连续取样，别断连击，沙会先到。','Three fresh crystals glow in three directions. Chain the samples before the sand returns.'],
      verb='collect', tc='S', mods=['CHAIN'], reward=960, trust=1,
      targets=[(35,-92,'样本带 E'),(-90,-35,'样本带 F'),(86,60,'样本带 A')],
      note='CHAIN 45s window; stats.combo decays; sample set 0,4,5 from props.js.'),
 dict(id='A3-06', act=3, day=18, slot=4, giver='an', title=['拖车钩上的夜晚','Night on the Tow Hook'],
      brief=['K-04 卡死在西南角。摸黑找到、修好，护送到机库，夜风更冷。','K-04 is stuck in the south-west corner. Find, fix and escort it to the hangar; the night wind is colder.'],
      verb='escort', tc='U', mods=['NIGHT'], reward=870, trust=1,
      targets=[(-154,-154,'巡检机坞 4'),(-175,0,'救援机库')],
      note='NIGHT = env.state.nightF>0.5 (dayT>0.7556); Rig Lab winch optional (+20% reward if equipped).'),
 dict(id='A3-07', act=3, day=19, slot=3, giver='city', title=['无水可送的一天','The Day the Water Ran Out'],
      brief=['沙暴打盲了导航。沿环线路肩送三箱滤芯到三座边站，认路标别认箭头。','The dust blinded the nav. Carry three filter crates around the ring by road signs, not arrows.'],
      verb='haul', tc='O', mods=['BLIND'], reward=840, trust=1, limit=100, pulse='water+0.10',
      targets=[(175,0,'风力发电站'),(0,175,'深井矿场'),(-175,0,'救援机库')],
      note='BLIND requires nav.blind (nav.lock<.34) during completion; route pins hidden (main.js drawTeleMap).'),
 dict(id='A3-08', act=3, day=20, slot=1, giver='ye', title=['发射前 48 小时','T-48 Hours'],
      brief=['发射前最后一次校准地标。风沙里只剩几十米视线，停车按 E 记三处。','Final landmark calibration before launch. Visibility is tens of metres; stop and log three readings.'],
      verb='scan', tc='L', mods=['BLIND'], reward=550, trust=1,
      targets=[(-126,-126,'风暴观测阵列'),(126,-126,'轨道观测台'),(126,126,'货运吊装场')],
      note='frontierPlan.js LANDMARKS; scanLandmark writes rsb.landmarks.v1; BLIND hides map pins.'),
 dict(id='A3-09', act=3, day=20, slot=4, giver='lin', title=['全城同频','City on One Frequency'],
      brief=['把四座主反应桩调到同一频率。60 秒一站接一站，别让表针掉下去。','Tune four main relays to one frequency. 60 seconds per leg, do not let the needle drop.'],
      verb='dock', tc='D', mods=['CHAIN'], reward=770, trust=2,
      targets=[(0,-60,'车辆整备场'),(60,-60,'通讯阵列'),(0,60,'晶体科研区'),(-60,60,'生活舱区')],
      note='PRECISE tap not required here; CHAIN window 60s; uses gridRigs online state.'),
 dict(id='A3-10', act=3, day=21, slot=1, giver='city', title=['城市之心','Heart of the City'],
      brief=['储罐、观礼台、观星丘备用阀要锁死。指针进亮区按 E，三次都别偏。','Seat the standby valves at tanks, deck and hill. Tap E on the bright band; no misses.'],
      verb='repair', tc='B', mods=['PRECISE'], reward=700, trust=1, pulse='power+0.08',
      targets=[(86,44,'储罐泄漏点'),(-16,-17,'发射观礼台'),(60,0,'夜空观赏丘')],
      note='3 targets at B pool; repair hold; PRECISE uses tune band half .155-n*.018 per target.'),
 dict(id='A3-11', act=3, day=21, slot=3, giver='qiao', title=['留给留下的那封信','Letter to Whoever Stays'],
      brief=['最后一次补给：信封和口粮送到公寓和农场。别磕，别迟，也别多问。','Last supply run: sealed letters and rations to the quarters and the farm. Do not crack, do not be late.'],
      verb='haul', tc='P', mods=['INTACT','NIGHT'], reward=800, trust=2, limit=70,
      targets=[(16,-34,'自动物流港'),(-26,0,'中央公寓'),(14,34,'垂直农场')],
      note='two-modifier twist authored; INTACT+NIGHT additive multiplier 1+0.20+0.10=1.30.'),
 dict(id='A3-12', act=3, day=21, slot=4, giver='ye', title=['最后的窗口','The Last Window'],
      brief=['窗口只剩最后一圈。点亮七座光台替他们照路，然后去观礼台。','One lap left in the window. Light all seven pads so the city can show them the way, then get to the deck.'],
      verb='dock', tc='D', mods=['CHAIN'], reward=1800, trust=3, pulse='power+0.15', limit=150,
      targets=[(0,0,'中央广场'),(0,-60,'车辆整备场'),(-60,-60,'星舰发射台'),(-60,60,'生活舱区'),(60,60,'工厂储罐区'),(60,-60,'通讯阵列'),(0,60,'晶体科研区')],
      note='act III gate; on complete set launchArmed / storyFlag act3_done and arm launch (main.js mainline missions[3]).'),
]

def pathlen(pts):
    return sum(math.dist((pts[i][0],pts[i][1]),(pts[i+1][0],pts[i+1][1])) for i in range(len(pts)-1))

def auto_limit(m):
    P=90.0+pathlen([(t[0],t[1]) for t in m['targets']])
    return math.ceil(P/10.0 + len(m['targets'])*1.4 + 15.0)

def gen_reward(m, streak=0):
    BASE={'scan':(120,100),'dock':(160,120),'collect':(200,200),'storm':(380,190),'repair':(150,150),
          'drift':(200,120),'df':(180,120),'escort':(300,220),'shift':(120,220),'haul':(200,130)}
    DIST={'haul':.10,'shift':.10,'escort':.10}
    MOD={'N':1.0,'RUSH':1.15,'FRAGILE':1.20,'STYLE':1.25,'STORM':1.35,'QUIET':1.10,'CHAIN':1.20,
         'NIGHT':1.10,'OFFLINE':1.25,'INTACT':1.20,'BLIND':1.30,'PRECISE':1.15}
    b,p=BASE[m['verb']]; n=len(m['targets'])
    P=90.0+pathlen([(t[0],t[1]) for t in m['targets']])
    r=b+p*n+DIST.get(m['verb'],0)*P
    mm=min(1.9,1+sum(MOD[x]-1 for x in m['mods']))
    r*=mm*{1:1.0,2:1.15,3:1.30}[m['act']]
    r*=1+0.04*min(streak,5)
    return int(round(r))

def reward_final(m):
    if m['id']=='A1-05': return 520          # three valve taps at one point
    r=gen_reward(m)
    if m['day'] in (7,14,21) and m['slot']==4: r*=1.15   # act finale +15%
    return int(round(r/5.0)*5)

def finalize():
    for m in MISSIONS:
        m['reward']=reward_final(m)
        if 'limit' not in m: m['limit']=auto_limit(m)
    return MISSIONS

def as_dicts():
    finalize()
    out=[]
    for m in MISSIONS:
        d=dict(m)
        d['targets']=[{'x':t[0],'z':t[1],'name':t[2]} for t in m['targets']]
        d['modifierLabel']='+'.join(m['mods'])
        out.append(d)
    return out

if __name__=='__main__':
    from collections import Counter
    finalize()
    assert len(MISSIONS)==36
    for a in (1,2,3):
        ms=[m for m in MISSIONS if m['act']==a]
        assert len(ms)==12,(a,len(ms))
        print('act',a,'days',dict(Counter(m['day'] for m in ms)),
              'reward_sum',sum(m['reward'] for m in ms))
    print('verbs',dict(Counter(m['verb'] for m in MISSIONS)))
    print('mods',dict(Counter(x for m in MISSIONS for x in m['mods'])))
    print('givers',dict(Counter(m['giver'] for m in MISSIONS)))
    print('total reward',sum(m['reward'] for m in MISSIONS))
    print('rewards:',[(m['id'],m['reward'],m['limit']) for m in MISSIONS])
    print('zh brief maxlen',max(len(m['brief'][0]) for m in MISSIONS),
          'en brief max words',max(len(m['brief'][1].split()) for m in MISSIONS))
    print('target count range',min(len(m['targets']) for m in MISSIONS),max(len(m['targets']) for m in MISSIONS))
    import json
    json.dump(as_dicts(),open('work/missions36.json','w'),ensure_ascii=False,indent=1)
