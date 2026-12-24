# RED STARBASE · 赤星基地　/　余晖行动

## 游戏目标

在一个可以一眼看见地标、几秒钟抵达路口的环形山内，让玩家从两种车型中选择一辆，赶在星舰离开前重启城区。主线有明确终点，通关后继续保留驾驶、寻信、拍照和计时挑战。

第一眼要能识别自己的车、可以驾驶的车道、距离和停车地点。用接电路线改变升级次序，用漂移给冲刺回充，用货物完好度限制直冲抄近路。未命中精准并网的玩家可以保持停车自动接入。抢修允许重试，成功的阀门逐道保存。

## 夜班调度与停车区

主菜单或驾驶挑战进入 120 秒夜班，自动借用 T–8。每次停车出现三份不同目的地的委托，急送、易碎、漂移三种条件轮换。选单时暂停计时，进入金色区域并低速停留 0.85 秒完成交付。基础分随直线距离、新站点和折返变化，连续达标每次提高 25 分奖金，最多加 125 分。每班第一次跑遍四站奖励 8 秒。外环新增四座任务站、荒野救援和 32 道赤峡环线。中途退出不覆盖行动位置和车型。

行动中在四色条纹车位停稳一秒，获得 16% 电量、冲刺回充、车身清洁和本站印章。夜班卸货也会登记站点。车库保留旧涂装，6 号极光由四站印章解锁，完成四次救援获得搜救队涂装。旧计时赛纪录仍归 RD–06，T–8 另存时间与残影。夜班成绩和印章分别保存在 rsb.nightshift.v1 和 rsb.passport。

## 美术和声音

暖陶土、金色夕照、墨蓝阴影，车辆为象牙白和安全橙。青色为导航和电力，琥珀色为赛门和信号。06 号的双目、轮毂和天线在模型、主视觉、程序图标和邮票上呼应。暮色、夜间与白天保持同一组地标。通过低饱和远山、坡面层次和天空建立距离，减少辉光对车道的遮蔽。

探索和挑战分别使用 96 和 120 BPM 的合成音乐。倒计时、点火、分离、回收、充能、风沙、车轮和车身撞击使用不同反馈。主菜单插画仅作封面。宣传片取自游戏场景和实际驾驶，游戏内机位与宣传片摄影机位分别检查。

## 星舰试飞

主菜单的“星舰发射”直接播放单独的地球海岸试飞。剧情发射从火星基地起飞，交替展示基地和地球试飞档案。两种入口共用同一套星舰、助推器、塔架、分离环和镜头。23 个镜位以同一任务时钟控制。按 L 切换精剪与一比一时间，左右方向键跳转，空格按住加速，H 隐藏仪表。独立观赏不会写主线存档。

活动顺序参考 [SpaceX 第五次试飞](https://www.spacex.com/launches/starship-flight-5/) 和[公开时间表](https://en.wikipedia.org/wiki/Starship_flight_test_5)。时间轴从 T−10 秒起，T+6 分 54 秒捕获助推器，T+65 分 40 秒基地回收，保留 7 秒落位余波。仪表、高度与姿态曲线由游戏计算。模型、场址、声场和镜头均为艺术化重建，不能作为真实遥测使用。

## 工程复现

使用 Node.js 22 或更新版本、npm 和 Windows x64。下列命令在项目根目录执行。构建包和运行测试需要 Playwright 可用的 Chromium，可通过 CHROME 环境变量指定本机路径。Blender、音轨合成和字形转换只在重建对应资源时用到。依赖已安装时可跳过 npm ci。

```powershell
npm ci
npx playwright-core install chromium
npm run dev -- --port 5178 --strictPort
```

另开终端可运行以下目标。浏览器测试使用一次性配置文件。drive.mjs 无参数时从主线开局驾车至结算，参数 0 至 2 为计时赛，3 至 5 为货运，6 为夜班。extras.mjs 使用完成状态的测试存档检查尾声。

```powershell
New-Item -ItemType Directory -Path shots -Force
node tools/sol/drive.mjs
0..6 | ForEach-Object { node tools/sol/drive.mjs $_ }
node tools/sol/orders.mjs
node tools/sol/motor.mjs
node tools/sol/pit.mjs
node tools/sol/flight.mjs
node tools/sol/extras.mjs
npm run win
node tools/sol/windows.mjs
python tools/sol/pack.py RedStarbase-Win64
```

重建新增模型时使用安装的 Blender 依次执行 tools/blender/sol_rover.py、sol_truck.py、sol_districts.py、build_starship.py 和 sol_tower.py。此处的命令覆盖对应 GLB。原版批量生成脚本不负责新车和新塔。

```powershell
& 'G:/Common-Tools/Blender/blender.exe' -b -P tools/blender/sol_rover.py
& 'G:/Common-Tools/Blender/blender.exe' -b -P tools/blender/sol_truck.py
& 'G:/Common-Tools/Blender/blender.exe' -b -P tools/blender/sol_districts.py
& 'G:/Common-Tools/Blender/blender.exe' -b -P tools/blender/build_starship.py
& 'G:/Common-Tools/Blender/blender.exe' -b -P tools/blender/sol_tower.py
```

标题与仪表选用 [Oxanium](https://fonts.google.com/specimen/Oxanium) 和 [站酷庆科黄油体](https://fonts.google.com/specimen/ZCOOL+QingKe+HuangYou)。用 python tools/sol/type.py 生成本地 WOFF2 字体和各字体的完整许可。首次生成需要下载字体源文件，游戏运行时均为本地加载。

## 宣传片与商店素材

安装 Python 库 numpy、scipy、imageio-ffmpeg、fonttools、brotli。录制专用构建含镜头和固定时间步接口，只在本机使用。正常 npm run win 构建排除了这些入口。此版本的商店截图与封面从本地游戏和主菜单布局生成，字幕语言为简体中文。

```powershell
node node_modules/vite/bin/vite.js build --mode film --outDir .film
node node_modules/vite/bin/vite.js preview --outDir .film --host 127.0.0.1 --port 5189 --strictPort
```

在第二个终端运行。分镜预览可省去 --master。单独补拍可将 RETAKE 环境变量设为逗号分隔的镜头序号，例如 1,5，重新拍全片前清除它。

```powershell
New-Item -ItemType Directory -Path shots -Force
$env:RSB_URL='http://127.0.0.1:5189/'
python tools/sol/logo.py
python tools/sound/sol.py trailer
python tools/sound/flight.py
node tools/sol/replay.mjs
node tools/sol/film.mjs
python tools/sol/flight_export.py
node tools/sol/capture.mjs --master
python tools/sol/export.py
python tools/sol/check_trailer.py
$env:PRESS='1'
node tools/sol/drive.mjs
node tools/sol/stills.mjs
node tools/sol/pit.mjs
node tools/sol/store.mjs
Copy-Item -LiteralPath docs/Store-copy.md -Destination release/Steam/Store-copy.md
python tools/sol/check_store.py
python tools/sol/pack.py Steam
```

发行包和素材默认在 release/，分镜帧、音频母带与测试资料在 shots/。两者和 .film/ 均仅保存在本地。实际交付状态和测试边界见 [发行说明](Afterglow-release.md)。
