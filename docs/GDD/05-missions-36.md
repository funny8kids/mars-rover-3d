# 附录 A · 36 个手写故事任务全文（GDD 第 6 章配套）

> 与 `GDD-06-task-contract-engine.md` 配套。坐标全部取自仓库（见 note 的源锚点）。字段与 `work/missions36.py` / `work/missions36.json` 一致，可直接转成 `src/contracts/story/*.js` 数据。


## 第一幕 · 熄灯之后 / After the Lights（Days 1–7，Sols 1–28）

| ID | 班次 | 委托人 | 标题（中 / EN） | 规则 | 目标点（名 / x,z） | 时限 s | 奖励 PT | 信任 | 简报（中） | Brief (EN) |
|---|---|---|---|---|---|---|---|---|---|---|
| A1-01 | D1·S1 | 安 / 机械师 | 第一次夜巡 / First Night Round | dock × D × QUIET | 车辆整备场 (0,-60)<br>通讯阵列 (60,-60)<br>星舰发射台 (-60,-60) | 47 | 570 | 1 | 熄灯后的第一圈。低速停稳三座光台，把路线记进导航，别碰倒指示灯。 | First round after lights-out. Ease onto three pads at walking pace and log them. |
| A1-02 | D2·S1 | 乔 / 植物学家 | 温室的最后一罐水 / Last Can for the Greenhouse | haul × P × INTACT | 科研区 (8,79)<br>提纯站 (50,85)<br>温室 (-54,64) | 95 | 735 | 1 | 水培舱只剩最后一罐水。把冰芯送到温室，踩停一秒半再卸货，别颠破。 | Hydroponics is down to its last can. Run the ice cores to the greenhouse without cracking them. |
| A1-03 | D2·S3 | 莫 / 地质学家 | 会移动的样本 / The Drifting Sample | collect × S × N | 样本带 A (86,60)<br>样本带 B (-80,66) | 44 | 600 | 1 | 沙暴把矿样埋了又吐出来。趁它们露头，把两块晶体收回来。 | The storm buries and unearths the samples. Recover two crystals while they are exposed. |
| A1-04 | D3·S2 | 林 / 通信员 | 失聪的阵列 / The Deaf Array | dock × D × PRECISE | 通讯阵列 (60,-60)<br>晶体科研区 (0,60) | 41 | 460 | 1 | 通讯阵列的两座反应桩在抖。指针扫进亮区时按 E，一次接准。 | Two relays at the array are chattering. Tap E as the needle crosses the bright band. |
| A1-05 | D4·S1 | 安 / 机械师 | 三道阀门 / Three Valves | repair × B × PRECISE | 储罐区泄漏点 (86,44) | 26 | 520 | 1 | 储罐还在漏。靠近白雾，等指针进亮区按 E，把三道阀依次锁死。 | The tank is still leaking. Tap E on the bright band three times to seat all three valves. |
| A1-06 | D4·S4 | 叶 / 船长 | 发射台的走一圈 / Pad Walkaround | scan × B × NIGHT | 发射观礼台 (-16,-17)<br>残骸场 (-60,0)<br>夜空观赏丘 (60,0) | 45 | 460 | 1 | 入夜后巡查三个观测点，停车按 E 留下记录。风来之前要有人看过。 | After dark, log three lookout points. Somebody has to look before the wind arrives. |
| A1-07 | D5·S3 | 米拉 / 领航员 | 星图校准 / Star Chart Calibration | drift × R × STYLE | 环站短道入口 (-33,-27)<br>暮色折返入口 (-80,30) | 35 | 550 | 1 | 在观星丘外的空地甩尾 8 米，让惯性导航重新对齐今晚的星图。 | Kick the tail out for 8 metres on the flats to realign the inertial chart. |
| A1-08 | D6·S1 | 城市调度中枢 City Pulse | 低电警报 / Brownout | dock × D × OFFLINE | 待并网区 A (0,60)<br>待并网区 B (60,-60) | 41 | 500 | 1 | 两座没并网的区在拖垮主母线。去把它们接上，顺手稳住电池。 | Two unlinked districts are dragging the bus down. Link them and steady the cells. |
| A1-09 | D6·S4 | 乔 / 植物学家 | 水培夜灯 / Hydroponic Night Lamps | shift × P × NIGHT | 自动物流港 (16,-34)<br>垂直农场 (14,34)<br>中央公寓 (-26,0) | 70 | 880 | 1 | 夜班餐要趁热送到农场和公寓。三次踩停卸货，别让汤洒在坡上。 | Night meals for the farm and quarters. Three rolling stops, keep the soup on board. |
| A1-10 | D7·S1 | 林 / 通信员 | 风暴前的最后一格电 / Last Cell Before the Front | dock × O × N | 风力发电站 (175,0)<br>深空天文台 (0,-175) | 52 | 400 | 1 | 风墙正在外环生成。去风站和天文台把储能接满，风暴来时才有余量。 | The wall is building on the rim. Top up the wind farm and the observatory before it lands. |
| A1-11 | D7·S3 | 莫 / 地质学家 | 沙暴改写样本点 / Storm Rewrites the Map | collect × S × STORM | 覆沙带 G (-46,-86)<br>覆沙带 H (-100,14)<br>覆沙带 I (44,92) | 56 | 1080 | 2 | 风墙过后，三处被埋的样本露出晶尖。趁沙没回填，把三块都收回来。 | The front uncovered three buried crystals. Recover all three before the sand returns. |
| A1-12 | D7·S4 | 叶 / 船长 | 七盏灯 / Seven Lamps | dock × D × CHAIN | 中央广场 (0,0)<br>车辆整备场 (0,-60)<br>星舰发射台 (-60,-60)<br>生活舱区 (-60,60)<br>工厂储罐区 (60,60)<br>通讯阵列 (60,-60)<br>晶体科研区 (0,60) | 180 | 1380 | 3 | 一周的班次到头了。绕基地一圈，把七座光台逐一点亮，连成一条线。 | End of the first week. Light all seven pads in one run and tie the city together. |

**系统挂钩（仓库锚点）**

- **A1-01 第一次夜巡**：tutorial for LINK_RADIUS=11 dock; QUIET enforces speed<2.2 m/s (unify 8 km/h brief with physics threshold).
- **A1-02 温室的最后一罐水**：exact lift of deliveries.js deliveries[0] (rain, limit 95, start[-67,30], hold 1.4s, radius 11).
- **A1-03 会移动的样本**：contracts.js sample template mode collect; 9 sites in props.js with buried flag; sand ledger.
- **A1-04 失聪的阵列**：main.js tune(dt,key): mid .58 half .155 rate .94; PRECISE reuses the Quick Sync band.
- **A1-05 三道阀门**：main.js tune(dt,"valve",true) stats.fixes 0..2; half .155-n*.018; capture 3 valves at LEAK_POS.；pulse: power+0.05
- **A1-06 发射台的走一圈**：contracts.js scan mode (near && speed<1.8 && tap); landmark radius 12 / other 16.
- **A1-07 星图校准**：dispatch.js qualifies(kind 2): slide>=8; stats.drift accumulates only when drifting && speed>4 (expedition.js).
- **A1-08 低电警报**：targets chosen at runtime from districtRigs().filter(!online); OFFLINE modifier gated by ctx.grid.offline>0.；pulse: power+0.08；dynamic: first two offline reactors
- **A1-09 水培夜灯**：dispatch.js advanceShift: hold .85s, dockRadius 6, speed<1.55; reward approximate to payout+bonus.
- **A1-10 风暴前的最后一格电**：first outer-ring contract; also unlocks visitSite fast travel (frontier.js visitSite).；pulse: power+0.06
- **A1-11 沙暴改写样本点**：props.js samples 6-8 start buried=.75 (seen=false); main.js sand ledger unearths them after a front; stormF gate.；pulse: power+0.05
- **A1-12 七盏灯**：act I gate: 7 targets, CHAIN 45s per leg; on complete set storyFlag act1_done and offer Act II board.；pulse: power+0.10

## 第二幕 · 风墙之内 / Inside the Wall（Days 8–14，Sols 29–56）

| ID | 班次 | 委托人 | 标题（中 / EN） | 规则 | 目标点（名 / x,z） | 时限 s | 奖励 PT | 信任 | 简报（中） | Brief (EN) |
|---|---|---|---|---|---|---|---|---|---|---|
| A2-01 | D8·S1 | 林 / 通信员 | 第一次穿墙 / First Crossing | storm × O × STORM | 深空天文台 (0,-175)<br>救援机库 (-175,0) | 52 | 1180 | 1 | 风墙来了。趁它盖住外环，穿过天文台和机库，把中继记录带回来。 | The wall is here. Cross the observatory and the hangar while the dust holds and bring back the relay log. |
| A2-02 | D9·S1 | 安 / 机械师 | 失联的 K-02 / Lost Unit K-02 | escort × U × N | 巡检机坞 2 (154,154)<br>深井矿场 (0,175) | 43 | 880 | 1 | K-02 信号断了。按 E 脉冲定位，停稳修复，护送到下一座站。 | K-02 has gone quiet. Pulse with E, stop to repair, then escort it to the next station. |
| A2-03 | D9·S4 | 米拉 / 领航员 | 被沙抹掉的航迹 / The Erased Track | df × M × BLIND | 通信碟旁的弯道 (68,-33)<br>观星丘的路口 (30,7) | 33 | 630 | 1 | 沙尘打盲了导航。别信箭头，跟信号强度找两处信标，停稳按 E。 | Dust has blinded the nav. Follow signal strength to two beacons and read them at a stop. |
| A2-04 | D10·S2 | 叶 / 船长 | 风眼里的货 / Cargo in the Eye | haul × O × STORM | 风力发电站 (175,0)<br>深井矿场 (0,175)<br>救援机库 (-175,0)<br>深空天文台 (0,-175) | 138 | 1245 | 2 | 沙暴里跑完四座外环站。贴路肩、别撞，货舱里的电池就是救援补给。 | Run all four rim stations inside the storm. Keep the cells intact; they are the relief supply. |
| A2-05 | D11·S1 | 安 / 机械师 | 风墙里跳闸 / Tripped Inside the Wall | repair × O × STORM | 风力发电站 (175,0)<br>深空天文台 (0,-175) | 52 | 700 | 1 | 两座边站的储能塔在风里跳闸。摸黑过去，长按 E 把继电器压回去。 | Two rim storage towers tripped in the wind. Hold E on the relay until it seats. |
| A2-06 | D11·S4 | 莫 / 地质学家 | 风暴眼的距离 / Eye of the Storm | df × L × STORM | 风暴观测阵列 (-126,-126)<br>轨道观测台 (126,-126) | 52 | 650 | 1 | 风眼经过时观测阵列有 40 秒静默窗口。测向两台地标，把读数带回。 | The eye gives a 40-second quiet window. Take bearings on two landmarks and bring the numbers back. |
| A2-07 | D12·S3 | 米拉 / 领航员 | 观星丘的甩尾 / Stargazer Drift | drift × R × STYLE | 暮色折返入口 (-80,30)<br>极夜穿越入口 (28,82) | 39 | 630 | 1 | 极夜路线新铺了碎石弯。两个入口各甩尾 8 米，把轮胎磨出抓地。 | Fresh gravel on the midnight line. Drift 8 metres at each entrance to scrub the tyres in. |
| A2-08 | D13·S1 | 乔 / 植物学家 | 易碎的营养液 / Fragile Nutrient | haul × P × FRAGILE | 自动物流港 (16,-34)<br>垂直农场 (14,34)<br>中央公寓 (-26,0) | 60 | 845 | 1 | 一箱温室营养液经不起磕。物流港到农场再到公寓，碰撞损伤加倍。 | A crate of greenhouse nutrient. Port to farm to quarters; impacts hit twice as hard. |
| A2-09 | D13·S4 | 林 / 通信员 | 会听话的碟 / The Dish That Listened | scan × M × CHAIN | 通信碟旁的弯道 (68,-33)<br>温室外的小路 (-37,57)<br>科研区的尽头 (3,84) | 47 | 580 | 2 | 旧信标还留着船员留言。停稳按 E 依次读出三处，别让风掐断。 | Three old beacons still hold the crew voices. Stop, press E, read them before the wind cuts them. |
| A2-10 | D14·S1 | 叶 / 船长 | 沙墙里的 K-03 / K-03 in the Wall | escort × U × BLIND | 巡检机坞 3 (-154,154)<br>救援机库 (-175,0) | 43 | 1145 | 1 | K-03 失联在沙墙里。脉冲找到它、修好，护送到机库，别掉血。 | K-03 is lost in the wall. Pulse, repair, and bring it to the hangar with its health intact. |
| A2-11 | D14·S3 | 城市调度中枢 City Pulse | 外环三站体检 / Outer Triad Checkup | dock × O × RUSH | 风力发电站 (175,0)<br>深空天文台 (0,-175)<br>救援机库 (-175,0) | 80 | 690 | 1 | 三座边站储能见底。80 秒内逐站刹停确认，城市撑不住下一道墙。 | Three rim stations are on fumes. Stop at each within 80 seconds; the city cannot take another wall. |
| A2-12 | D14·S4 | 林 / 通信员 | 风墙折返 / The Wall Turns Back | storm × O × STORM | 深空天文台 (0,-175)<br>风力发电站 (175,0)<br>深井矿场 (0,175)<br>救援机库 (-175,0) | 104 | 2035 | 3 | 第二道风墙在环线上折返。四座边站同时报错——趁风暴正盛，逐间确认。 | A second wall folds back over the ring. All four stations fault; confirm each one while it blows. |

**系统挂钩（仓库锚点）**

- **A2-01 第一次穿墙**：contracts.js storm mode requires st.stormF>.42; REMOVE the ctx.tap bypass for this mode.
- **A2-02 失联的 K-02**：frontier.js stepPatrol: ping 4s, hold 1.2s inside patrolRadius 8.5, pass ring at speed, health 100, limit +12s.
- **A2-03 被沙抹掉的航迹**：letters.js radioMail.hud: strength=100/(1+(d/52)^1.65); nav.blind=nav.lock<.34; new verb df reads same signal.
- **A2-04 风眼里的货**：lifts deliveries.js stormRelay (job 4, limit 138) and main.js index 9 -> stormField.force("front").；pulse: power+0.10
- **A2-05 风墙里跳闸**：repair on station = hold E; reuse main.js tune hold + frontier site guide; can be shortened by winch module later.
- **A2-06 风暴眼的距离**：storm.js peak phase 26s + clearing; eta/outlook; optional storm-eye mechanic (direction 9).
- **A2-07 观星丘的甩尾**：expedition.js courses[1]/[2] start coords; STYLE check = slide>=8.
- **A2-08 易碎的营养液**：deliveries.js packageStep: (impact-2)*(job===2?4:2); FRAGILE maps to same ×2 rule.
- **A2-09 会听话的碟**：letters.js coordinates 0,3,1; original six letters remain epilogue; these are pre-launch memory beacons (shared coords, separate objects).
- **A2-10 沙墙里的 K-03**：frontier.js rescueRoute pods->stations order; BLIND hides arrow/map route in storm (main.js nav.blind).
- **A2-11 外环三站体检**：RUSH limits to 80s; docked check is padHere && speed<1.4.；pulse: power+0.08
- **A2-12 风墙折返**：act II gate: 4-target storm (authored); force front through stormField.force("front").；pulse: power+0.12

## 第三幕 · 最后的窗口 / The Last Window（Days 15–21，Sols 57–84）

| ID | 班次 | 委托人 | 标题（中 / EN） | 规则 | 目标点（名 / x,z） | 时限 s | 奖励 PT | 信任 | 简报（中） | Brief (EN) |
|---|---|---|---|---|---|---|---|---|---|---|
| A3-01 | D15·S1 | 城市调度中枢 City Pulse | 三区连锁故障 / Three-District Cascade | repair × D × RUSH | 通讯阵列 (60,-60)<br>晶体科研区 (0,60)<br>工厂储罐区 (60,60) | 75 | 895 | 1 | 三座区同时跳闸。75 秒内逐区停车压住继电器，否则生活舱断电。 | Three districts trip at once. Stop at each relay within 75 seconds or the habitat follows. |
| A3-02 | D16·S1 | 林 / 通信员 | 最后的六封信 / Six Letters Left | df × M × CHAIN | 通信碟旁的弯道 (68,-33)<br>温室外的小路 (-37,57)<br>科研区的尽头 (3,84)<br>观星丘的路口 (30,7)<br>整备场外的直道 (-5,-34)<br>发射台的岔路 (-72,-34) | 72 | 1405 | 3 | 船员走前在基地留下六个信号。用测向依次找出来，读给这座城听。 | Six signals left behind. Find them in order by signal strength and read them to the city. |
| A3-03 | D16·S4 | 乔 / 植物学家 | 水与滤芯 / Water and Filters | haul × D × INTACT | 生活舱区 (-60,60)<br>晶体科研区 (0,60)<br>工厂储罐区 (60,60) | 75 | 955 | 1 | 三区滤芯要换。从生活舱送到科研区和工厂，完好度低于八成白跑。 | Swap the life-support filters in three districts. Keep integrity above 80% or the run is void. |
| A3-04 | D17·S2 | 米拉 / 领航员 | 极夜的最后一圈 / Last Lap Before Midnight | drift × R × STYLE | 极夜穿越入口 (28,82)<br>暮色折返入口 (-80,30) | 39 | 715 | 1 | 极夜前再跑一趟砂石弯。两个入口各甩尾 8 米，抖掉太阳能板上的尘。 | One more gravel run before midnight. Drift 8 metres at both gates to shake the dust off. |
| A3-05 | D18·S1 | 莫 / 地质学家 | 风带来的矿 / Ore the Wind Brought | collect × S × CHAIN | 样本带 E (35,-92)<br>样本带 F (-90,-35)<br>样本带 A (86,60) | 62 | 1250 | 1 | 三块新露头的晶体在三个方向同时发光。连续取样，别断连击，沙会先到。 | Three fresh crystals glow in three directions. Chain the samples before the sand returns. |
| A3-06 | D18·S4 | 安 / 机械师 | 拖车钩上的夜晚 / Night on the Tow Hook | escort × U × NIGHT | 巡检机坞 4 (-154,-154)<br>救援机库 (-175,0) | 43 | 1095 | 1 | K-04 卡死在西南角。摸黑找到、修好，护送到机库，夜风更冷。 | K-04 is stuck in the south-west corner. Find, fix and escort it to the hangar; the night wind is colder. |
| A3-07 | D19·S3 | 城市调度中枢 City Pulse | 无水可送的一天 / The Day the Water Ran Out | haul × O × BLIND | 风力发电站 (175,0)<br>深井矿场 (0,175)<br>救援机库 (-175,0) | 100 | 1095 | 1 | 沙暴打盲了导航。沿环线路肩送三箱滤芯到三座边站，认路标别认箭头。 | The dust blinded the nav. Carry three filter crates around the ring by road signs, not arrows. |
| A3-08 | D20·S1 | 叶 / 船长 | 发射前 48 小时 / T-48 Hours | scan × L × BLIND | 风暴观测阵列 (-126,-126)<br>轨道观测台 (126,-126)<br>货运吊装场 (126,126) | 79 | 710 | 1 | 发射前最后一次校准地标。风沙里只剩几十米视线，停车按 E 记三处。 | Final landmark calibration before launch. Visibility is tens of metres; stop and log three readings. |
| A3-09 | D20·S4 | 林 / 通信员 | 全城同频 / City on One Frequency | dock × D × CHAIN | 车辆整备场 (0,-60)<br>通讯阵列 (60,-60)<br>晶体科研区 (0,60)<br>生活舱区 (-60,60) | 56 | 1000 | 2 | 把四座主反应桩调到同一频率。60 秒一站接一站，别让表针掉下去。 | Tune four main relays to one frequency. 60 seconds per leg, do not let the needle drop. |
| A3-10 | D21·S1 | 城市调度中枢 City Pulse | 城市之心 / Heart of the City | repair × B × PRECISE | 储罐泄漏点 (86,44)<br>发射观礼台 (-16,-17)<br>夜空观赏丘 (60,0) | 48 | 895 | 1 | 储罐、观礼台、观星丘备用阀要锁死。指针进亮区按 E，三次都别偏。 | Seat the standby valves at tanks, deck and hill. Tap E on the bright band; no misses. |
| A3-11 | D21·S3 | 乔 / 植物学家 | 留给留下的那封信 / Letter to Whoever Stays | haul × P × INTACT+NIGHT | 自动物流港 (16,-34)<br>中央公寓 (-26,0)<br>垂直农场 (14,34) | 70 | 1030 | 2 | 最后一次补给：信封和口粮送到公寓和农场。别磕，别迟，也别多问。 | Last supply run: sealed letters and rations to the quarters and the farm. Do not crack, do not be late. |
| A3-12 | D21·S4 | 叶 / 船长 | 最后的窗口 / The Last Window | dock × D × CHAIN | 中央广场 (0,0)<br>车辆整备场 (0,-60)<br>星舰发射台 (-60,-60)<br>生活舱区 (-60,60)<br>工厂储罐区 (60,60)<br>通讯阵列 (60,-60)<br>晶体科研区 (0,60) | 150 | 1795 | 3 | 窗口只剩最后一圈。点亮七座光台替他们照路，然后去观礼台。 | One lap left in the window. Light all seven pads so the city can show them the way, then get to the deck. |

**系统挂钩（仓库锚点）**

- **A3-01 三区连锁故障**：first City Pulse emergency chain; repair x D maps to a district relay reset (new, mirrors tune hold).；pulse: heat-0.10
- **A3-02 最后的六封信**：uses six letters.js coords as memory beacons; epilogue letters remain untouched (coordinator decision).
- **A3-03 水与滤芯**：INTACT check integrity>=80 at completion (deliveries.js race.integrity).；pulse: water+0.08
- **A3-04 极夜的最后一圈**：same STYLE rule; night modifier optional narrative; course[2] day .02 matches midnight.
- **A3-05 风带来的矿**：CHAIN 45s window; stats.combo decays; sample set 0,4,5 from props.js.
- **A3-06 拖车钩上的夜晚**：NIGHT = env.state.nightF>0.5 (dayT>0.7556); Rig Lab winch optional (+20% reward if equipped).
- **A3-07 无水可送的一天**：BLIND requires nav.blind (nav.lock<.34) during completion; route pins hidden (main.js drawTeleMap).；pulse: water+0.10
- **A3-08 发射前 48 小时**：frontierPlan.js LANDMARKS; scanLandmark writes rsb.landmarks.v1; BLIND hides map pins.
- **A3-09 全城同频**：PRECISE tap not required here; CHAIN window 60s; uses gridRigs online state.
- **A3-10 城市之心**：3 targets at B pool; repair hold; PRECISE uses tune band half .155-n*.018 per target.；pulse: power+0.08
- **A3-11 留给留下的那封信**：two-modifier twist authored; INTACT+NIGHT additive multiplier 1+0.20+0.10=1.30.
- **A3-12 最后的窗口**：act III gate; on complete set launchArmed / storyFlag act3_done and arm launch (main.js mainline missions[3]).；pulse: power+0.15

## 附录 A.1 · 任务排程矩阵（每幕 7 天 × 4 Sol；单元格 = 任务 ID 或 —）

| 幕 | Day | Sol 1 | Sol 2 | Sol 3 | Sol 4 |
|---|---|---|---|---|---|
| 1 | 1 | A1-01 | — | — | — |
| 1 | 2 | A1-02 | — | A1-03 | — |
| 1 | 3 | — | A1-04 | — | — |
| 1 | 4 | A1-05 | — | — | A1-06 |
| 1 | 5 | — | — | A1-07 | — |
| 1 | 6 | A1-08 | — | — | A1-09 |
| 1 | 7 | A1-10 | — | A1-11 | A1-12 |
| 2 | 8 | A2-01 | — | — | — |
| 2 | 9 | A2-02 | — | — | A2-03 |
| 2 | 10 | — | A2-04 | — | — |
| 2 | 11 | A2-05 | — | — | A2-06 |
| 2 | 12 | — | — | A2-07 | — |
| 2 | 13 | A2-08 | — | — | A2-09 |
| 2 | 14 | A2-10 | — | A2-11 | A2-12 |
| 3 | 15 | A3-01 | — | — | — |
| 3 | 16 | A3-02 | — | — | A3-03 |
| 3 | 17 | — | A3-04 | — | — |
| 3 | 18 | A3-05 | — | — | A3-06 |
| 3 | 19 | — | — | A3-07 | — |
| 3 | 20 | A3-08 | — | — | A3-09 |
| 3 | 21 | A3-10 | — | A3-11 | A3-12 |
