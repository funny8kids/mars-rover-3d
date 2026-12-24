# -*- coding: utf-8 -*-
import json

CHARS = [
 dict(id='ye', zh='叶', en='Ye', role=['船长','Captain'], age=46, home='launch 星舰发射台 / watch 观礼台',
      first='I-7 (Sol 393)', voice='V1 低沉稳', system=['Sol 407 发射授权与倒计时','Rig Lab 高阶模块放行','名单（K2）'],
      arc='从照章办事，到承认名单里需要一个“多出来的位置”。', fate={'A':'登船','B':'登船','C':'登船'}, budget=1900),
 dict(id='qiao', zh='乔', en='Qiao', role=['植物学家','Botanist'], age=34, home='farm 垂直农场 C / habitat 生活舱区',
      first='I-1 (Sol 387)', voice='V2 温暖', system=['水量表（与 City Pulse 对接）','deliveries.js『给温室的第一场雨』','K3 载荷：种子库 / 番茄'],
      arc='把告别做成一场雨，再留一箱番茄。', fate={'A':'登船','B':'留下（K2=rebalance 时与阿禾互换）','C':'登船'}, budget=1700),
 dict(id='mo', zh='莫', en='Mo', role=['地质学家','Geologist'], age=29, home='science 晶体科研区 / 样本带 A–D',
      first='I-2 (Sol 388)', voice='V3 安静', system=['4 晶体→载荷位（K3）','expedition.js 磁力探头升级','contracts.js sample 模板'],
      arc='把最重要的那块石头留下。', fate={'A':'登船','B':'登船','C':'登船'}, budget=1500),
 dict(id='mira', zh='米拉', en='Mira', role=['领航员','Navigator'], age=38, home='night 夜空观赏丘 / OR 轨道观测台',
      first='I-1 (Sol 387)', voice='V4 清亮', system=['传送网络 / 星图 / 赤峡环线','courses 计时赛旁白','发射轨道与 T+160 分离播报'],
      arc='把星星变成回家的路标。', fate={'A':'登船','B':'登船','C':'登船'}, budget=1500),
 dict(id='lin', zh='林', en='Lin', role=['通信员','Radio operator'], age=27, home='comms 通讯阵列 / WX 风暴观测阵列',
      first='I-2 (Sol 388)', voice='V5 俏皮', system=['全部电台分集与信件信标','光学导航升级','Sol 404 上行链路'],
      arc='留下一个不是自己加的短音。', fate={'A':'登船','B':'登船','C':'登船'}, budget=1800),
 dict(id='an', zh='安', en='An', role=['机械师','Mechanic'], age=52, home='motor 车辆整备场 / 车库',
      first='I-4 (Sol 390)', voice='V1 低沉稳（兼）', system=['Rig Lab 解锁与备件','06 号左后轮','K4 载荷：05 号记忆芯'],
      arc='把工具交出去，把“老地方”留下。', fate={'A':'登船','B':'登船','C':'登船'}, budget=1600),
 dict(id='zhou', zh='周伯', en='Zhou Bo', role=['储罐区值班长','Tank-farm foreman'], age=58, home='industry 工厂储罐区 / LEAK_POS (86,44)',
      first='I-3 (Sol 389)', voice='V6 沙哑', system=['居民线 R1','3 道阀门（main.js 112-113 泄漏任务）','City Pulse 热量表'],
      arc='修了一辈子，不肯走。', fate={'A':'留城','B':'留城','C':'留城'}, budget=1300),
 dict(id='ahe', zh='阿禾', en='Ahe', role=['深井矿场提升机手（火星出生）','Mine-lift operator · Mars-born'], age=19, home='S 深井矿场 (0,175)',
      first='I-6 (Sol 392)', voice='V7 少年', system=['居民线 R2','deliveries.js mineHaul 深井矿石回收','K2 / K4 的关键人物'],
      arc='“回地球”对他不是回家，是出门。', fate={'A':'留城','B':'登船（与乔互换）','C':'登船（K4=ahe）或留城'}, budget=1400),
 dict(id='lan', zh='岚', en='Lan', role=['风力发电站调度','Wind-farm dispatcher'], age=41, home='E 风力发电站 (175,0)',
      first='II-1 (Sol 394)', voice='V8 干脆', system=['居民线 R3','City Pulse 电表','积尘/吹扫（main.js film 机制）','风暴转运'],
      arc='用耳朵调度一座城的电。', fate={'A':'留城','B':'留城','C':'留城'}, budget=1200),
 dict(id='bai', zh='白', en='Bai', role=['深空气象学家','Storm forecaster'], age=36, home='N 深空天文台 (0,-175) / WX 风暴观测阵列',
      first='I-1 (Sol 387)', voice='V2 温暖（兼）', system=['居民线 R4','WX 气象档口播（全部 21 集）','Living Storm 预报'],
      arc='预报对了，也没人听。', fate={'A':'留城','B':'留城','C':'留城'}, budget=1300),
 dict(id='sun', zh='隼', en='Sun', role=['救援机库调度','SAR dispatcher'], age=30, home='W 救援机库 (-175,0) / PODS 四角',
      first='I-5 (Sol 391)', voice='V5 俏皮（兼）', system=['居民线 R5','frontier.js 荒野救援 / K–01..K–04','T+414 捕获播报'],
      arc='给每一架机器起名字。', fate={'A':'留城','B':'留城','C':'留城'}, budget=1200),
 dict(id='xiaoman', zh='小满', en='Xiaoman', role=['夜班调度 / 食堂','Night-shift dispatcher'], age=24, home='hub 中央公寓 D / atrium 中央广场圆厅',
      first='I-1 (Sol 387)', voice='V4 清亮（兼）', system=['居民线 R6','dispatch.js 夜班四站订单与 3 选 1','Sol 399 名单确认仪式'],
      arc='把每个人的最后愿望写成订单。', fate={'A':'留城','B':'留城','C':'留城'}, budget=1300),
 dict(id='cen', zh='岑（协调员）', en='Coordinator Cen', role=['地球轨道站发射协调','Earth-side launch coordinator'], age=None, home='CH-02 长回波（地球）',
      first='II-3 (Sol 394)', voice='V6 沙哑（兼）/ TTS 备选', system=['名单与窗口规则','K2 的体制压力','4–24 分钟延迟（comms 卡片 canon）'],
      arc='体制的声音，也是旧人。', fate={'A':'留在地球','B':'留在地球','C':'回信者'}, budget=900),
 dict(id='shen', zh='沈医生', en='Dr. Shen', role=['生活舱区医务','Habitat medic'], age=44, home='habitat 生活舱区 (-60,60)',
      first='II-2 (Sol 395)', voice='V3 安静（兼）', system=['City Pulse 氧表','体检放行','K2 的医学意见'],
      arc='谁“适合”回去，谁被留下。', fate={'A':'留城','B':'留城','C':'留城'}, budget=800),
 dict(id='oldk', zh='老K', en='Old K', role=['黎明号幸存机械师','Dawn-7 survivor'], age=61, home='storm 残骸场 (-60,0)',
      first='II-4 (Sol 397)', voice='V1 低沉稳（兼）', system=['R4/R5 交汇','Sol 388 风暴回旋情报','K4 第七个座位选项'],
      arc='在残骸里数了九个日出。', fate={'A':'留城','B':'留城','C':'登船（K4=oldk）或留城'}, budget=1000),
 dict(id='unit05', zh='05 号', en='Unit 05', role=['退役六轮工作车 · 城市记忆','Retired rover · city memory'], age='7 年', home='motor 车辆整备场 (0,-60)',
      first='I-4 (Sol 390)', voice='V8 干脆（兼）/ 合成', system=['12 张城市记忆卡','K4 记忆芯载荷','05 号旧日志'],
      arc='它替这座城记了七年。', fate={'A':'留在整备场','B':'留在整备场','C':'登船（K4=memory05）'}, budget=1100),
 dict(id='t8', zh='T–8', en='T–8', role=['电动皮卡 · 车载语音','Pickup onboard voice'], age=None, home='garage 车库 / night shift',
      first='I-1 (Sol 387)', voice='V7 少年（兼）', system=['dispatch.js 夜班旁白','快速合同与风暴转运'],
      arc='“我只负责跑得快。”', fate={'A':'留在车库','B':'留在车库','C':'留在车库'}, budget=500),
 dict(id='echo', zh='回声', en='ECHO', role=['基地自动播音','Base PA system'], age=None, home='CH-01 基地广播',
      first='I-1 (Sol 387)', voice='合成（TTS / 滤波）', system=['全部 PA 早晨档'],
      arc='无弧光；制度的口吻。', fate={'A':'—','B':'—','C':'—'}, budget=600),
]

LINES = [
 dict(id='r1', owner='zhou', zh='阀门与压力', en='Valves & Pressure', gauge=['热','Heat'], beats=[
   dict(sol=389, id='r1b1', zh='阀门还在', en='The Valves Are Still Here', type='story-task', mapped='infoZones 工厂储罐区 / LEAK_POS'),
   dict(sol=390, id='r1b2', zh='三号阀', en='Valve Three', type='story-task', mapped='main.js:112-113 泄漏任务（长按 E 3 秒）'),
   dict(sol=395, id='r1b3', zh='保温', en='Keep It Warm', type='city-pulse', mapped='City Pulse 热量表（方向2）'),
   dict(sol=400, id='r1b4', zh='长夜', en='The Long Night', type='story-task', mapped='storm.js 长夜风暴事件'),
   dict(sol=403, id='r1b5', zh='钥匙', en='The Key Ring', type='resolve', mapped='解锁储罐区维修权限 + trust +2')],
   reward='trust +6；解锁 LEAK_POS 热回路旁路；E2/E3 居民线计数 +1'),
 dict(id='r2', owner='ahe', zh='井底与地球', en='The Shaft & Earth', gauge=['水','Water'], beats=[
   dict(sol=392, id='r2b1', zh='井底有人', en='Someone Down the Shaft', type='story-task', mapped='frontierPlan S 深井矿场 (0,175)'),
   dict(sol=396, id='r2b2', zh='提升机卡住', en='The Lift Sticks', type='delivery', mapped='deliveries.js mineHaul 深井矿石回收'),
   dict(sol=399, id='r2b3', zh='回不回去', en='Go Back or Stay', type='radio', mapped='K2 前置对话'),
   dict(sol=402, id='r2b4', zh='地球的照片', en='A Photo of Earth', type='story-task', mapped='mira 星图 / night hill'),
   dict(sol=406, id='r2b5', zh='名单上的名字', en='A Name on the Manifest', type='resolve', mapped='K4 第七个座位（ahe）')],
   reward='trust +6；E2 K2 重排时阿禾登船、乔留下；K4 可把第七个座位给阿禾'),
 dict(id='r3', owner='lan', zh='风的班次', en='The Wind Shift', gauge=['电','Power'], beats=[
   dict(sol=389, id='r3b1', zh='风机听我的', en='The Turbines Listen to Me', type='radio', mapped='frontierPlan E 风力发电站 (175,0)'),
   dict(sol=395, id='r3b2', zh='积尘', en='Dust Load', type='story-task', mapped='main.js film / F 吹扫（阵列积尘机制）'),
   dict(sol=398, id='r3b3', zh='夜风', en='Night Wind', type='city-pulse', mapped='City Pulse 电表夜间峰谷'),
   dict(sol=400, id='r3b4', zh='停电三十秒', en='Thirty Dark Seconds', type='story-task', mapped='storm.js + 电网级联'),
   dict(sol=404, id='r3b5', zh='并网', en='Grid Tie', type='resolve', mapped='解锁赤峡环线金涂装条件 / trust +2')],
   reward='trust +6；解锁电网调度台（City Pulse HUD 电表可手动切峰谷）；E2/E3 计数 +1'),
 dict(id='r4', owner='bai', zh='风暴预报', en='The Forecast', gauge=['信任','Trust'], beats=[
   dict(sol=387, id='r4b1', zh='三天后有一场大的', en='A Big One in Three Days', type='radio', mapped='WX-101 气象档'),
   dict(sol=391, id='r4b2', zh='第二道风带', en='The Second Band', type='story-task', mapped='storm.js 多锋面'),
   dict(sol=394, id='r4b3', zh='预报不是许愿', en='A Forecast Is Not a Wish', type='radio', mapped='N 深空天文台'),
   dict(sol=397, id='r4b4', zh='它没有走', en='It Never Left', type='story-task', mapped='残骸场 + 老K（Sol 397）'),
   dict(sol=405, id='r4b5', zh='最后一次预报', en='The Last Forecast', type='resolve', mapped='Sol 406 窗口确认 / trust +2')],
   reward='trust +6；风暴预报在 HUD 提前 30 s 显示（Living Storm 接口）；E2/E3 计数 +1'),
 dict(id='r5', owner='sun', zh='四架巡检机', en='Four Kites', gauge=['信任','Trust'], beats=[
   dict(sol=391, id='r5b1', zh='K–03 怕黑', en='K–03 Is Afraid of the Dark', type='rescue', mapped='frontier.js 荒野救援 / patrolText'),
   dict(sol=394, id='r5b2', zh='K–02 的翅膀', en='K–02 Lost a Rotor', type='rescue', mapped='frontier.js stepPatrol 四段路线'),
   dict(sol=398, id='r5b3', zh='K–04 没有回来', en='K–04 Did Not Come Back', type='story-task', mapped='PODS 四角 (-154,-154)..'),
   dict(sol=401, id='r5b4', zh='找它', en='Find It', type='story-task', mapped='残骸场边缘搜索'),
   dict(sol=405, id='r5b5', zh='四个名字', en='Four Names', type='resolve', mapped='解锁搜救队涂装叙事化 / trust +2')],
   reward='trust +6；四架巡检机获得名字与终局亮相（发射日编队）；E2/E3 计数 +1'),
 dict(id='r6', owner='xiaoman', zh='夜班桌边', en='The Night-Shift Table', gauge=['水','Water'], beats=[
   dict(sol=387, id='r6b1', zh='今晚的订单', en="Tonight's Orders", type='radio', mapped='dispatch.js 夜班调度入口'),
   dict(sol=393, id='r6b2', zh='给要留下的人', en='For Those Staying', type='story-task', mapped='depots A–D 四站订单'),
   dict(sol=397, id='r6b3', zh='加班餐', en='Overtime Meal', type='delivery', mapped='deliveries.js 夜班来信'),
   dict(sol=399, id='r6b4', zh='最后一单', en='The Last Order', type='story-task', mapped='K2 名单确认当夜'),
   dict(sol=403, id='r6b5', zh='夜班表', en='The Roster', type='resolve', mapped='解锁夜间食堂场景（中央公寓 D）/ trust +2')],
   reward='trust +6；夜班订单卡加入居民留言一句；E2/E3 计数 +1'),
]

SHIFT_ROWS = [
 (387,1,'平常的一天','An Ordinary Day','最后一班夜勤照常开始；06 号照例绕城一圈，所有人都在频道里。','City Pulse 稳态教学；2 个轻合同；无风暴',
  '班次表','The Roster','东风','East Wind','多晒一刻钟','Fifteen More Minutes','echo','bai','qiao','log-01',None,'hub/motor/habitat；expedition.js upgrades'),
 (388,1,'风墙','The Wall','沙暴红线：六区断电、黎明号在残骸场迫降；你在能见度里第一次并网。','Living Storm 教学；6 个反应桩（现有并网）；氧/电报警',
  '风暴警报','Storm Warning','风墙','The Wall','多出来的短音','The Extra Chirp','echo','bai','lin','log-02',None,'storm.js；main.js:96-101 grid；wreck props.js:2473-2477'),
 (389,1,'六盏灯','Six Lamps','风暴过境，全城清点；六个区按你的顺序亮起来，每盏灯背后都有一个名字。','三选一复电优先级（K1 前置）；City Pulse 电表恢复',
  '清点','Headcount','过境之后','After It Passes','阀门还在','The Valves Are Still Here','echo','bai','zhou','log-03',None,'6 个反应桩 / expedition.js:5-13 升级=人物台词'),
 (390,1,'漏水','The Leak','储罐区泄漏；周伯把三道阀门的位置念给你听；安第一次听见你左后轮的响动。','3 阀（现有）；救援 K–01 首次呼叫；热表预警',
  '储罐区泄漏','Leak at the Tank Farm','能见度','Visibility','左后轮','Left Rear Wheel','echo','bai','an','log-04 + memory-01',None,'LEAK_POS (86,44)；props.js 2041-2137'),
 (391,1,'四架巡检机','Four Kites','风带里四架巡检机失联一架；隼按着名字一架一架点。','荒野救援（现有 4 段）+ 第二风带；信任开始记录',
  '四架巡检机','Four Kites','第二道风带','Second Band','怕黑的 K–03','K–03 Is Afraid of the Dark','echo','bai','sun','log-05',None,'frontier.js:27-37 rescueRoute；PODS'),
 (392,1,'井底有人','Someone Down the Shaft','深井矿场的提升机卡在 40 米；井底的对讲里是十九岁的阿禾。','深井矿石回收（现有）；水表首次告急；R2 开场',
  '水配额','Water Ration','晴窗','Clear Window','地球是什么样的','What Is Earth Like','echo','bai','ahe','log-06',None,'deliveries.js:17-20 mineHaul；S 站 (0,175)'),
 (393,1,'第一次表决','The First Vote','全基地开会：Sol 407 最后一班船，6 个座位；12 人先搭穿梭机离开，12 人留下过最后一周。','K1：第一度电给谁（生活舱供暖 / 温室补光 / 通讯阵列）；第一幕收束',
  '名单公告','The Manifest Notice','七天','Seven Days','每天少一个人','One Fewer Every Day','echo','bai','ye','log-07','K1','hub 广场/圆厅（districts.js:13 atrium）；shell.report 卡片'),
 (394,2,'换班','Shift Change','穿梭机在清晨起飞；城里剩下 12 个人，和一辆被算作乘员的车。','K1 兑现；City Pulse 五量表全面运行；居民微请求上线',
  '换班','Shift Change','尘','Dust','风机听我的','The Turbines Listen to Me','echo','bai','lan','log-08',None,'City Pulse（方向2）；contracts.js 委托板=居民请求'),
 (395,2,'风的班次','The Wind Shift','岚带你巡风机：太阳板积尘太厚，得开过去把沙吹掉。','电表压力事件（阵列积尘/吹扫）；R3 主节拍；电网巡回',
  '电网巡回','Grid Circuit','积尘','Dust Load','吹扫','Blow It Clean','echo','bai','lan','log-09',None,'main.js film/F 吹扫；contracts.js relay 模板'),
 (396,2,'井底','Down the Shaft','提升机再次卡死，这次阿禾不上来；他问你：回地球到底是谁的家？','R2 主节拍（深井救援）；水表危机；沈医生体检放行',
  '井底','Down the Shaft','低气压','Low Pressure','我为什么要回地球','Why Would I Go Back','echo','bai','ahe','log-10 + memory-02',None,'S 深井矿场；habitat 沈医生'),
 (397,2,'残骸里的人','The Man in the Wreck','残骸场里传来活人的敲击：老K，在黎明号里数了九个日出。','老K获救；风暴“回旋”情报解锁 WX/OR 地标扫描；R4 主节拍',
  '残骸里有信号','A Signal in the Wreck','回旋','It Turns Back','数了九个日出','Nine Sunrises','echo','bai','oldk','log-11',None,'frontierPlan.js:13-17 LANDMARKS；frontier.js scanLandmark'),
 (398,2,'第一场雨','Rain for the Greenhouse','乔要一场雨：把最后一罐冰芯送到温室，让番茄在出发前淋一次水培雾。','deliveries.js『给温室的第一场雨』手写版；水表峰值；R5 主节拍',
  '温室用水','Greenhouse Water','雨云','Rain Cloud','番茄','Tomatoes','echo','bai','qiao','log-12 + memory-03',None,'deliveries.js:6-8；farm C (13.7,44)'),
 (399,2,'名单','The Manifest','叶的六人名单贴出来；沈医生的体检单上，有人不适合飞，有人太适合留下。','K2：照叶的名单 / 重排；阿禾与乔的命运互换种子',
  '名单确认','Manifest Confirmed','窗口','The Window','我照例多报一位','I Count One Extra','echo','bai','ye','log-13','K2','hub 圆厅；contracts.js:137-154 卡片 UI 模板'),
 (400,2,'最长的一夜','The Longest Night','风暴绕着环线转回来，五量表同时报警；全城只靠十二个人和一排备用电池。','City Pulse 级联危机；6 条居民线中点；信任结算点（E2 阈值检查）',
  '全城静默','All-City Silence','最长的一夜','The Longest Night','最后一个短音','The Last Chirp','echo','bai','lin','log-14 + memory-04',None,'storm.js 持续风暴；City Pulse 五量表全部参与'),
 (401,3,'第一封信：番茄','Letter 1: Tomatoes','乔把第一封信压在你常停车的温室小路；她说等我们回来，番茄记得浇水。','信件信标 1（现有坐标 -37,57）；City Pulse 恢复；倒计时 6 天',
  '五天','Five Days','晴','Clear','第一封信：番茄','Letter 1: Tomatoes','echo','bai','qiao','log-15',None,'letters.js:9 乔（-37,57）；SOL 401'),
 (402,3,'第二封信：白线','Letter 2: The White Stripe','莫把有白线的石头留在原地；发射载荷清单打开：1 个晶体位 + 3 个自选位。','K3 载荷位（7 选 3）+ 现有 4 晶体采集；信标 2（3,84）',
  '载荷','Payload','风起','Wind Rising','第二封信：白线','Letter 2: The White Stripe','echo','bai','mo','log-16',None,'letters.js:10 莫（3,84）；sample 模板 contracts.js:46-52'),
 (403,3,'第三封信：地球是哪颗星','Letter 3: Which Star Is Earth','米拉在观星丘路口画下回家的轨道；她要你等地球升起时闪三次灯。','信标 3（30,7）；星图/传送网络；R1、R6 收束',
  '轨道','Orbit','夜朗','Clear Night','第三封信：地球是哪颗星','Letter 3: Which Star Is Earth','echo','bai','mira','log-17 + memory-05',None,'letters.js:12 米拉（30,7）；night hill / OR'),
 (404,3,'第四封信：门铃','Letter 4: The Doorbell','林要你在校准时再回一个短音；上行链路必须修好，才能发出最后一包电报。','信标 4（68,-33）；comms 上行链路任务；R3 收束',
  '上行链路','Uplink','静风','Still Air','第四封信：门铃','Letter 4: The Doorbell','echo','bai','lin','log-18',None,'letters.js:14 林（68,-33）；comms (60,-60)'),
 (405,3,'第五封信：老地方','Letter 5: The Usual Spot','安把备件留在老地方，顺手修好你左后轮那点响动。','信标 5（-5,-34）；Rig Lab 全部模块可解锁；R2/R4/R5 收束',
  '备件','Spares','尘带','Dust Band','第五封信：老地方','Letter 5: The Usual Spot','echo','bai','an','log-19 + memory-06',None,'letters.js:16 安（-5,-34）；garage / Rig Lab（方向4）'),
 (406,3,'第六封信：多出来的那一位','Letter 6: One Extra','叶把第六封信压在发射台岔路：清点乘员时，我照例多报了一位。','K4：第七个座位给谁；K5：城市日志是否上传；信标 6（-72,-34）',
  '发射前夜','Launch Eve','窗口确认','Window Confirmed','第六封信：多出来的那一位','Letter 6: One Extra','echo','bai','ye','log-20','K4 + K5','letters.js:18 叶（-72,-34）；launch fork'),
 (407,3,'发射日：余晖','Launch Day: Afterglow','1.4 主线原样上演：六区并网→三道阀→四晶体→观礼台→发射；结局按旗帜判定。','1.4 全主线（现有 drive.mjs 路径）；发射影片 2:56；结局解析；余晖来信尾声',
  '倒计时','Countdown','发射窗口开启','Window Open','六人联播','All Six','echo','bai','ye','log-21',None,'main.js:1570-1583 finishLaunch；fx/launch.js EVENTS；letters.js 6 封'),
]

RADIO = []
for (sol,act,szh,sen,beat,pressure,pzh,pen,wzh,wen,xzh,xen,pa,wx,six,artifact,choice,mapped) in SHIFT_ROWS:
    # ids PA-101..107, PA-201..207, PA-301..307
    d = sol - {1:386,2:393,3:400}[act]
    RADIO.append(dict(id=f'PA-{act}{d:02d}', sol=sol, slot='morning', ch='CH-01', who=[pa], dur=25, zh=pzh, en=pen, logline='基地广播 · 当日班次与主压力'))
    RADIO.append(dict(id=f'WX-{act}{d:02d}', sol=sol, slot='weather', ch='CH-02', who=[wx], dur=20, zh=wzh, en=wen, logline='白的风暴/天气口播 · 对接 Living Storm'))
    RADIO.append(dict(id=f'SIX-{act}{d:02d}', sol=sol, slot='evening', ch='CH-03', who=[six], dur=75, zh=xzh, en=xen, logline='晚间个人分集 · 本日手写主线'))

FIN = [
 dict(id='FIN-01', sol=407, slot='finale', ch='CH-03', who=['ye'], dur=25, zh='各就各位。今天不数人了，数轮子。', en="Positions, everyone. Today we don't count people. We count wheels.", logline='发射前 10 秒（对齐 launch.js t=-10 count）'),
 dict(id='FIN-02', sol=407, slot='finale', ch='CH-03', who=['qiao','an'], dur=30, zh='温室交给你了。……老地方，别撞路灯。', en='The greenhouse is yours. ...The usual spot. And stop clipping the lamps.', logline='点火 T-0（对齐 launch.js t=0 release）'),
 dict(id='FIN-03', sol=407, slot='finale', ch='CH-03', who=['mira'], dur=25, zh='轨道正确。地球在下面，蓝的那颗。', en='Trajectory nominal. Earth is below. The blue one.', logline='热分离 T+160（launch.js staging）'),
 dict(id='FIN-04', sol=407, slot='finale', ch='CH-03', who=['sun'], dur=25, zh='塔臂接住了——像接住一只飞回来的鸟。', en='The arms caught it — like catching a bird that flew back.', logline='捕获 T+414（launch.js catch）'),
 dict(id='FIN-05', sol=407, slot='finale', ch='CH-03', who=['lin'], dur=30, zh='06，信号很好。我们听见了。', en="Six, signal is loud and clear. We hear you.", logline='基地回收 T+3940 / 结束后'),
]
for e in FIN: RADIO.append(e)

ENDS = [
 dict(id='END-A', slot='ending', ch='CH-03', dur=80, zh='余晖 / Afterglow', en='Afterglow', logline='六人登船，六封信留下；你留在城里（1.4 canon 结局，尾声=现有寻信）'),
 dict(id='END-B', slot='ending', ch='CH-03', dur=90, zh='留灯 / The Keepers', en='The Keepers', logline='名单重排：一位船员留下、一位居民登船；十二个人把灯留到下一个窗口'),
 dict(id='END-C', slot='ending', ch='CH-03', dur=105, zh='回信 / The Reply', en='The Reply', logline='船带着城市日志离开；十二天后，通讯阵列收到一封迟到的回信（第 7 封信）'),
]
for e in ENDS: RADIO.append(e)

EPI = [(1,'qiao','温室外的小路','Greenhouse lane'),(2,'mo','科研区的尽头','Beyond the labs'),(3,'mira','观星丘的路口','Stargazer junction'),(4,'lin','通信碟旁的弯道','Dish array bend'),(5,'an','整备场外的直道','Garage straight'),(6,'ye','发射台的岔路','Launch pad fork')]
for (i,w,zh,en) in EPI:
    RADIO.append(dict(id=f'EPI-{i:02d}', sol=407, slot='epilogue', ch='CH-03', who=[w], dur=20, zh=zh, en=en, logline='尾声：现有 6 封信的朗读版（文本见 letters.js:9-19，不改）'))

assert len(CHARS)==18, len(CHARS)
assert len(RADIO)==63+5+3+6, len(RADIO)

CHOICES = [
 dict(id='K1', sol=393, title_zh='第一度电', title_en='The First Watt', place='hub 中央广场 · 圆厅（districts.js:13 atrium）',
   prompt_zh='复电后的第一度电先给谁？', prompt_en='Where does the first restored kilowatt go?',
   options=[
     dict(key='heat', zh='生活舱供暖', en='Heat the habitat', trust=2, gauge='热 +6', note='沈医生与周伯各 +1 好感；R1 提前一天开启', flag='k1=heat'),
     dict(key='greenhouse', zh='温室补光', en='Light the greenhouse', trust=1, gauge='水 +4', note='乔 +1；种子库载荷默认选中', flag='k1=greenhouse'),
     dict(key='comms', zh='通讯阵列', en='Power the comms array', trust=1, gauge='信任 +2', note='林 +1；立即解锁全图信标与赤峰环线显示', flag='k1=comms')]),
 dict(id='K2', sol=399, title_zh='名单', title_en='The Manifest', place='hub 圆厅 · 名单仪式（contracts card 模板）',
   prompt_zh='叶的六人名单，签不签？', prompt_en='Do you sign Captain Ye’s six-name manifest?',
   options=[
     dict(key='ye', zh='照叶的名单签', en='Sign Ye’s list', trust=1, gauge='—', note='1.4 canon：六位写信人登船，六位留灯人留下', flag='k2=ye'),
     dict(key='rebalance', zh='重排：让阿禾回去看地球', en='Rebalance: send Ahe to see Earth', trust=3, gauge='信任 +3', note='乔让出席位留下，阿禾登船；乔的第 1 封信改为当面交付；需 r2 进度 ≥3', flag='k2=rebalance')]),
 dict(id='K3', sol=402, title_zh='载荷位', title_en='Payload Slots', place='launch 发射台货舱终端 / 4 处晶体点',
   prompt_zh='四个载荷位：1 个留给晶体，另外 3 个装什么？', prompt_en='Four slots: one for the crystals. What goes in the other three?',
   options=[dict(key='pick3of7', zh='从 7 项中选 3（见 payloadItems）', en='Pick 3 of 7 (see payloadItems)', trust=0, gauge='—', note='每选中一项，其主人信任 +1；影响 E3 尾声与城市记忆', flag='k3=[...]')]),
 dict(id='K4', sol=406, title_zh='第七个座位', title_en='The Seventh Seat', place='launch 发射台岔路 · 叶的信旁',
   prompt_zh='清点乘员时，我照例多报了一位。这一位，这次算谁？', prompt_en='I always counted one extra crew member. This time, who is it?',
   options=[
     dict(key='ahe', zh='阿禾', en='Ahe', trust=2, gauge='信任 +2', note='火星出生的孩子去看地球；E3 条件之一', flag='k4=ahe'),
     dict(key='oldk', zh='老K', en='Old K', trust=2, gauge='信任 +2', note='把从残骸里爬回来的人送回地球；E3 条件之一', flag='k4=oldk'),
     dict(key='memory05', zh='05 号记忆芯', en='Unit 05’s memory core', trust=2, gauge='信任 +2', note='让城市记忆登船；E3 条件之一；解锁尾声“七年日志”', flag='k4=memory05'),
     dict(key='empty', zh='照旧空着', en='Leave it empty, as always', trust=0, gauge='—', note='1.4 canon：多出来的那一位是你；E1 默认', flag='k4=empty')]),
 dict(id='K5', sol=406, title_zh='城市日志', title_en='City Log', place='launch 发射台上行终端（comms 链路）',
   prompt_zh='把城市的日志传上船吗？', prompt_en='Upload the city’s log to the ship?',
   options=[
     dict(key='yes', zh='上传（约 40 GB：七年日志 + 全部来信）', en='Upload (≈40 GB: seven years + every letter)', trust=2, gauge='信任 +2', note='E3 必要条件；尾声有回信', flag='k5=true'),
     dict(key='no', zh='不上传，留在城里', en='Keep it in the city', trust=0, gauge='—', note='城市记忆留在 05 号与档案馆', flag='k5=false')]),
]

PAYLOAD = [
 dict(id='crystal', zh='火星晶体样本', en='Martian crystal samples', fixed=True, owner='mo', effect='1.4 canon 必选；发射载荷的官方名义'),
 dict(id='seed', zh='种子库', en='Seed vault', fixed=False, owner='qiao', effect='信任 +1；温室线收束台词；E3 加分项'),
 dict(id='water', zh='水循环芯', en='Water recycler core', fixed=False, owner='lan', effect='信任 +1；E3 要求 avg≥60 时的“城市余量”注脚'),
 dict(id='med', zh='医疗舱', en='Med pod', fixed=False, owner='shen', effect='信任 +1；E2/E3 尾声沈医生出场'),
 dict(id='memory05', zh='05 号记忆芯', en='Unit 05 memory core', fixed=False, owner='unit05', effect='信任 +1；与 K4 记忆芯叠加触发隐藏尾声段落'),
 dict(id='cells', zh='备用耐候电池', en='Spare weather cells', fixed=False, owner='zhou', effect='信任 +1；风暴转运线收束'),
 dict(id='tomato', zh='一箱番茄', en='A crate of tomatoes', fixed=False, owner='qiao', effect='信任 +1；尾声彩蛋：地球上的第一颗火星番茄'),
 dict(id='log', zh='06 号的日志', en='Six’s log', fixed=False, owner='ye', effect='信任 +1；与 K5 叠加触发 E3 尾声最后一句'),
]

TRUST = dict(base=40, clamp=[0,100],
 formula='trust = clamp(40 + Σ choiceΔk + 1·lineBeats(≤24) + 2·lineResolves(≤6) + 1·replies(≤6) + min(12, microDone) − 2·failedResidentRequest − 3·abandonedLine, 0, 100)',
 weights=dict(choiceMax=12, lineBeat=1, lineBeatsMax=24, lineResolve=2, lineResolvesMax=12, reply=1, repliesMax=6, microRequest=1, microCap=12, failedResidentRequest=-2, abandonedLine=-3),
 thresholds=dict(E2=60, E3=75))

ENDINGS = [
 dict(id='A', zh='余晖', en='Afterglow', condition='default (fallback)',
   epilogue='沿用电 1.4 尾声：发射后寻 6 封信（letters.js 原坐标/原文本/原 rsb.mail 位掩码），加回信选项；时长 ~8 min',
   letters='6 封全部为无线电金信封（现有坐标不变）', extra=None, tone='克制、温暖、原教旨 canon'),
 dict(id='B', zh='留灯', en='The Keepers', condition='k2==="rebalance" && trust>=60 && linesDone>=5',
   epilogue='尾声卡片：十二人留城、灯还亮着；5 封无线电金信封 + 1 封当面交付（乔在温室交信）；时长 ~9 min',
   letters='若 k2=rebalance：乔的第 1 封信当面交付（温室外），其余 5 封按原坐标', extra=None, tone='城市被留下的人接下'),
 dict(id='C', zh='回信', en='The Reply', condition='k5===true && k4!=="empty" && trust>=75 && linesDone===6 && avg(power,water,oxygen,heat)>=60',
   epilogue='尾声卡片 + 12 天后通讯阵列收到地球回信（第 7 封信 L07，新邮戳 #6）；6 封信照常；时长 ~11 min',
   letters='6 封照常；额外第 7 封 L07 由 comms 阵列触发', extra='L07 回信（~200 CJK）', tone='余晖有了回音'),
]

LETTERS_V2 = [
 dict(id='L01', sol=401, writer='qiao', x=-37, z=57, title=['温室外的小路','Greenhouse lane'], stamp=0, epilogue='beacon'),
 dict(id='L02', sol=402, writer='mo', x=3, z=84, title=['科研区的尽头','Beyond the labs'], stamp=1, epilogue='beacon'),
 dict(id='L03', sol=403, writer='mira', x=30, z=7, title=['观星丘的路口','Stargazer junction'], stamp=2, epilogue='beacon'),
 dict(id='L04', sol=404, writer='lin', x=68, z=-33, title=['通信碟旁的弯道','Dish array bend'], stamp=3, epilogue='beacon'),
 dict(id='L05', sol=405, writer='an', x=-5, z=-34, title=['整备场外的直道','Garage straight'], stamp=4, epilogue='beacon'),
 dict(id='L06', sol=406, writer='ye', x=-72, z=-34, title=['发射台的岔路','Launch pad fork'], stamp=5, epilogue='beacon'),
]

LOGS = [
 (1,387,'例行巡检','Routine Round'),(2,388,'风墙','The Wall'),(3,389,'六盏灯','Six Lamps'),
 (4,390,'三号阀','Valve Three'),(5,391,'四架巡检机','Four Kites'),(6,392,'井底有人','Someone Down the Shaft'),
 (7,393,'第一度电','The First Watt'),(8,394,'换班','Shift Change'),(9,395,'积尘','Dust Load'),
 (10,396,'井底','Down the Shaft'),(11,397,'九个日出','Nine Sunrises'),(12,398,'第一场雨','First Rain'),
 (13,399,'名单','The Manifest'),(14,400,'最长的一夜','The Longest Night'),(15,401,'番茄','Tomatoes'),
 (16,402,'白线','The White Stripe'),(17,403,'地球是哪颗星','Which Star Is Earth'),(18,404,'门铃','The Doorbell'),
 (19,405,'老地方','The Usual Spot'),(20,406,'多出来的那一位','One Extra'),(21,407,'余晖','Afterglow'),
]

MEMORY = [
 (1,390,'第一辆开进环形山的车','The First Wheels in the Crater','motor 整备场 · 05 号'),
 (2,396,'旧反应桩的名字','The Old Taps Had Names','industry 储罐区'),
 (3,398,'温室第一次通电','The Greenhouse’s First Light','farm 垂直农场 C'),
 (4,400,'Sol 388 那天','The Day of Sol 388','storm 残骸场'),
 (5,403,'米拉画的第一张星图','Mira’s First Star Chart','night 夜空观赏丘'),
 (6,405,'安的第一把扳手','An’s First Spanner','motor 整备场'),
 (7,407,'风暴观测阵列·旧信号','Weather Array · Old Signal','WX 风暴观测阵列'),
 (8,407,'轨道观测台·第一批照片','Observatory · First Plates','OR 轨道观测台'),
 (9,407,'货运吊装场·未寄出的货单','Cargo Gantry · Unshipped Manifest','CR 货运吊装场'),
 (10,407,'深空天文台·值班表','Observatory · Duty Roster','N 深空天文台'),
 (11,407,'风力发电站·第一台风机','Wind Farm · Turbine One','E 风力发电站'),
 (12,407,'深井矿场·井下的名字','Mine Lift · Names Below','S 深井矿场'),
]

SLICE = dict(
  sol=388, day=2, act=1, title=['风墙','The Wall'], window='0:00–15:00',
  textCjk=1400, voSeconds=150,
  episodes=['PA-102','WX-102','SIX-102','INT-102a','INT-102b','INT-102c'],
  beats=[
   dict(t='0:00–1:30', zh='冷启动进入 06 号；整车电检（复用加载/仪表）；PA-102 早晨简报在车库响起。', mapped='main.js:2777-2804 startGame；audio.js radio'),
   dict(t='1:30–4:00', zh='驶出整备场；WX-102 白报风墙；第一道风墙在西北压来（storm.js）；第一区断电→反应桩并网（main.js grid）。', mapped='storm.js；main.js:96-101；LINK_RADIUS 11 / LINK_TIME 3.4'),
   dict(t='4:00–8:00', zh='并网第 2–3 区；INT-102a 隼呼叫：K–01 失联——第一次荒野救援（frontier.js）在风里完成；SIX-102 林讲“多出来的短音”。', mapped='frontier.js:49-83 stepPatrol；PODS'),
   dict(t='8:00–11:00', zh='残骸场方向传来求救（INT-102b 黎明号）；抵达残骸场读值班日志 02；白补一句 INT-102c「它没有走，它在绕圈」。', mapped='props.js:2473-2477 残骸场；infoZones'),
   dict(t='11:00–14:00', zh='回到中央广场：K1 预演卡「第一度电给谁」（3 选 1，只展示不锁结局）；City Pulse 迷你五量表首次亮相。', mapped='districts.js:13 atrium；contracts.js:137-154 卡片样式'),
   dict(t='14:00–15:00', zh='过场卡「SOL 388 · 风墙」→「下一班 Sol 389 六盏灯」；SIX-103 周伯预告。', mapped='shell.report (shell.js:132-134)'),
  ],
  scripts={
   'PA-102': dict(who=['echo'], dur=18, zh=['全体注意：气象台将今日沙暴等级上调为红色。所有户外班次暂停。','06 号，请留在整备场待命。重复：这不是演习。'],
     en=['All hands: the weather desk has raised today’s storm to red. All outdoor shifts suspended.','Unit 06, remain at the motor pool on standby. Repeat: this is not a drill.']),
   'WX-102': dict(who=['bai'], dur=20, zh=['风墙在西北四十公里，速度比昨天快一倍。它会在二十分钟内到。','……我不是在请示，我是在通知。'],
     en=['The wall is forty klicks north-west, twice as fast as yesterday. It arrives in twenty minutes.','...I’m not asking permission. I’m telling you.']),
   'SIX-102': dict(who=['lin'], dur=75, zh=['06，听得到吗？刚才校准时，你多回了一个短音。很短，像是没忍住。','我把它录下来了。如果今天风真的把天线吹歪……你要记得，那个短音是你自己的。不是我加的。'],
     en=['Six, can you hear me? During the calibration you sent one extra chirp. Very short. Like you couldn’t help it.','I kept it. If the wind really knocks the dish over today — remember that chirp was yours. I didn’t add it.']),
   'INT-102a': dict(who=['sun'], dur=20, zh=['K–01 失联了。风把它的信号吹成了雪花。','06，帮我去低洼地找找它——它怕黑，但更怕一个人。'],
     en=['K–01 is off the air. The wind turned its signal to snow.','Six, go find it in the low ground — it’s afraid of the dark, but it’s more afraid of being alone.']),
   'INT-102b': dict(who=['oldk'], dur=20, zh=['……这里是货运船黎明号。还有人听得到吗？','……燃料舱起火，我们迫降在三号残骸带。……还有人在听吗？'],
     en=['...This is the freighter Dawn-7. Is anyone listening?','... Fuel bay on fire. We went down in Wreck Band Three. ... Is anyone out there?']),
   'INT-102c': dict(who=['bai'], dur=15, zh=['它没有走。它绕着环线走了一圈，又回来了。','……把这句话记下来，06。'],
     en=['It didn’t leave. It went around the rim once, and it’s coming back.','...Write that down, Six.']),
  },
  blindQuestions=[
   '不看字幕，你能说出“06 号”是谁、它在为谁做事吗？',
   '风墙到来时你知道要做什么吗（去光台并网 / 找 K–01）？',
   '“多出来的短音”是谁的？——你记得林这句话吗？',
   '残骸场的求救信号让你想继续玩吗（0–5）？',
   'K1 选择时你犹豫了吗？你选了谁，为什么？',
   'City Pulse 五个量表里，你能叫出几个名字、知道哪个最危险吗？',
   '如果现在结束，你会想再开一班（Sol 389）吗？',
   '以上任何一段文本/字幕，有没有你觉得“太长、跳过”的？是哪一段？'
  ],
  passThreshold='Q1/Q2 ≥ 80% 正确；Q4 均分 ≥ 3.5；Q5 犹豫率 ≥ 50%；Q7 ≥ 70% 想继续；Q8 被点名“想跳过”的段落 ≤ 1 段且 ≤ 20% 玩家'
)

OUT = dict(
 meta=dict(title='RED STARBASE 3A · 叙事数据模型草案 v0.1', status='draft for GDD merge; 位于 m8 ultramath 目录，不改仓库',
   solStart=387, solEnd=407, solCount=21, acts=3, solSeconds=1200, contractSolSeconds=300,
   mainlineMinutes=519.5, mainlineHours=8.66, handWrittenMinutes=99.5, handWrittenShare=0.192,
   newCjk=43918, existingCjk=4942, totalCjk=48860, enWordsPerCjk=0.64, enWords=31270, voMinutes=53.5),
 acts=[
  dict(id=1, zh='熄灯', en='Lights Out', sols=[387,393], question_zh='你能让这座城活过这场风暴吗？', question_en='Can you keep the city alive through the storm?'),
  dict(id=2, zh='留灯的人', en='The Ones Who Keep the Lights', sols=[394,400], question_zh='这座城值得为谁留下？', question_en='Who is this city for?'),
  dict(id=3, zh='余晖', en='Afterglow', sols=[401,407], question_zh='什么该上船，什么该留下？', question_en='What goes on the ship, and what stays?'),
 ],
 characters=CHARS,
 residentLines=LINES,
 shifts=[dict(sol=r[0], act=r[1], title=[r[2],r[3]], beat=r[4], pressure=r[5],
              radio=[f"PA-{r[1]}{r[0]-{1:386,2:393,3:400}[r[1]]:02d}", f"WX-{r[1]}{r[0]-{1:386,2:393,3:400}[r[1]]:02d}", f"SIX-{r[1]}{r[0]-{1:386,2:393,3:400}[r[1]]:02d}"],
              radioTitles=[[r[6],r[7]],[r[8],r[9]],[r[10],r[11]]], artifact=r[15], choice=r[16], mapped=r[17]) for r in SHIFT_ROWS],
 radio=RADIO,
 choices=CHOICES,
 payloadItems=PAYLOAD,
 trust=TRUST,
 endings=ENDINGS,
 lettersV2=LETTERS_V2,
 extraLetter=dict(id='L07', sender=['地表发射中心 · 岑','Surface Launch Centre · Cen'], sol='419', stamp=6,
   body_zh='致 06 号：信收到了。你们留下的日志我们读了一夜。名单上有十二个名字，多出来的那一栏，填的是一座城。下次窗口见。',
   body_en='To Six: received. We read the log you left all night. Twelve names on the manifest, and the extra line says: a city. See you at the next window.'),
 logs=[dict(id=f'log-{i:02d}', sol=s, zh=z, en=e) for (i,s,z,e) in LOGS],
 memory=[dict(id=f'mem-{i:02d}', sol=s, zh=z, en=e, at=a) for (i,s,z,e,a) in MEMORY],
 slice=SLICE,
 styleRules=[
  '1. 大词禁用名单：命运、家园、永恒、救赎、史诗、传奇（可写但每幕 ≤ 1 次，且必须由角色自嘲式说出）。',
  '2. 情感必须落在一个可运输/可修/可触碰的具体物件上：番茄、白线石、门铃短音、左后轮、阀门钥匙、一把扳手。',
  '3. 每段电台 ≤ 90 秒；SIX 频道单集 ≤ 320 个汉字（约 75 秒 @3.6 字/秒）。',
  '4. 每个早晨 PA 档必须包含一条可执行事实（班次/天气/配额/期限），不说教。',
  '5. 每个角色每幕至少一次“说到一半停下”——留白比解释贵。',
  '6. 机器（06/05/T–8/巡检机）不卖萌、不拟人化过度：它们只描述动作与数字。',
  '7. 地球/协调员不是反派：体制的语言要礼貌、准确、有时间戳。',
  '8. 每封信独立成篇：不问问题，只交还一件私人的记忆；结尾一句永远指向下一次见面。',
  '9. 幽默来自具体：天线撞路灯、对讲机延迟、番茄晒多一刻钟。',
  '10. 双语同构：中英逐句对齐（tr(zh,en) 成对数组），英文不做文学化改写，只保证同义同长度。'
 ],
 formatRules=dict(
  subtitleMaxCjkPerLine=18, subtitleMaxLines=2, subtitleMinSeconds=1.6,
  fallbackDuration='dur = 1.2 + cjk/3.6 + 0.35*lines',
  radioPriority='slot:{interrupt:100,choice:95,weather:80,morning:70,finale:90,evening:60,ending:85,epilogue:75} + (ch==="CH-03"?5:0)',
  radioConcurrency='单队列：同一时刻仅 1 集；interrupt 抢占非 finale；race.active / launchDeckOn / photo.on 时挂起（对齐 main.js:2405 的守卫写法）',
  archive='暂停菜单 → 余晖电台（按幕/日分组；已听/可重听/可跳过；跳过记入 story.skipped，不影响信任）'
 )
)

with open('narrative-data.json','w',encoding='utf-8') as f:
    json.dump(OUT,f,ensure_ascii=False,indent=1)
print('radio',len(RADIO),'shifts',len(OUT['shifts']),'chars',len(CHARS),'lines',len(LINES))
