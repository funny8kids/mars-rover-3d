# RED STARBASE 3A · 世界地图总体规划（方向 7 / m12）

> 交付形态：可直接并入 `docs/GDD/` 的世界章节 + 切片/里程碑任务表。
> 配套文件：`worldPlan.draft.js`（`src/world/worldPlan.js` 草案，约 275 行，纯数据/纯函数、无 THREE）、`verify_plan.py` / `final_metrics.py`（本报告全部坐标/面积/长度/距离/时间矩阵的复算脚本，Python 3 可重跑）、`metrics.txt`（脚本输出）。
> 未修改仓库任何 `src/public/docs/tools` 文件；所有"现有值"均由仓库源码行号核对，"规划值"由脚本验算。

---

## 0. 结论速览（给主协调者的一页表）

**一句话**：不动旧核 246 m 圆盘里任何坐标与存档键，把赤星基地扩成**半径 1140 m、可驾驶 4.083 km²**的「**一核 · 六瓣 · 三荒**」赤星盆地：**三环（C1 175 / C2 380 / C3 960）+ 四轴 + 六瓣环**，**7 城区、6 室内 hub、3 外环地貌、20 地标、77 个 256 m 内容块**；全部新增几何由 `worldPlan` 一个纯函数数据层驱动，可与现有 `ZONES`、`frontierPlan`、`plan.js`、`height.js` 逐文件兼容迁移。

| 指标 | 1.4.0 实测/源码 | 3A 目标（本规划） | 验算/出处 |
|---|---:|---:|---|
| 可驾驶半径（车壳边界） | 238.4 m（`RIM.face 240 − BODY_R 1.6`） | **1138.4 m**（`WORLD.face 1140 − 1.6`） | `config.js:42-46`；`physics.js:13`；`README.md` "约 238 米" |
| 可驾驶面积 | 0.1786 km²（π·238.4²） | **4.083 km²**（π·1140²，×22.9） | Python 复算；目标区间 3–5 ✓ |
| 城区（含旧核） | 1（12 ZONES：7 主区 + 5 点状） | **7**：旧核 D0 + 六瓣（每瓣 r=220 m） | §2.2 |
| 室内 hub | 0（6 个街面建筑 `FRONTAGES`） | **6**（每瓣一个，到达式 2D 内景 536 m²） | `districts.js:7-14`；§2.4 |
| 外环地貌 | 1 条环形荒野（`badlands()` 四省混合） | **3** 个扇区地貌：赤峡 / 红沙丘海 / 盐壳双廊 | `outerTerrain.js:60-81`；§2.5 |
| 地标 | 3（`LANDMARKS`） | **20**（L01–L03 原坐标原样 + L04–L20 新增） | `frontierPlan.js:13-17`；§4 |
| 4 外环站 + 4 POD | 4 + 4 | 原坐标保留；20 地标 + 4 站 = 24 个 scan 锚点（对齐 m5 S5=24） | `frontierPlan.js:4-10` |
| 道路总长 | 2.48 km（4 街 720 m + C1 1 100 m + 8 连接道 659 m） | **21.12 km**（A 10.92 / B 4.08 / C 5.59 / D 0.54） | `plan.js:32-37`；`frontierPlan.js:2-3`；§3.2 |
| 环线 | 1（C1 r=175） | **3**（C1 175 / C2 380 / C3 960） | §3.1–3.2 |
| 内容块 | — | **77 × 256 m**（9×9=81，四角 4 块不在圆内） | §6 |
| 地形预算 | 133,225 顶点 / 228,802 三角（364 段 570 m 单张） | 对齐 m13：**~360k 顶点 / ~700k 三角、≤64 chunk、~35 draw** | m13 报告 §3.2；`terrain.js:838-856` |
| 晴日能见度（FogExp2 D50） | 146 m（ρ=0.00475） | **815 m**（ρ=0.00085）；沙暴 D50 仍 26 m | `environment.js:188,197`；§5.3 |
| 切片范围（2 周） | — | 北星门 → N 瓣静默台地（6+6 个 256 m 块） | §8.1 |
| 交付人日 | — | **Phase 0 17 人日 / Phase 1 43 人日 / Phase 2 45 人日**（合计 105） | §8.2 |

**核心取舍**：旧核坐标零改动、旧存档键零改名、旧 3 地标 bitmask 顺序不变（仍是 0–2 位）；新世界全部"外挂"在 `src/world/worldPlan.js`，`ZONES` 保持旧核专用（不往里塞 6 个瓣，避免 `props.js:1168-2517` 与 `contracts.js:22` 把新瓣误当旧核街区去生成建筑/合同）。

---

## 1. 坐标、尺度与总量

### 1.1 坐标约定（与仓库一致）

- `+X` 东，`+Z` 南，原点 = 旧核中央广场（`config.js:54` `hub [0,0]`）。单位：米；角度：度（deg）。
- 方位角 $\theta=\operatorname{atan2}(z,x)$：**东 0° · 南 90° · 西 180° · 北 −90°（=270°）**。下文所有"北瓣/南瓣/六瓣方位"按此约定。
- 高程基准 `DATUM = 0.55 m`（`outerTerrain.js:17`）；旧核 pads 0.4–0.6 m（`config.js:56-67`），所有新道路/瓣 pad 取 0.55，交汇全部平交（无立交），与现有 `frontierGrade` 相位一致。
- 现有语义保留：`ISLAND = { radius:246, rim:260 }` 与 `RIM = { discR:243.6, disc:3.6, face:240, arc:5.4, tall:8.5 }`（`config.js:33,43-52`）**继续只描述旧环坑**；新世界另加 `WORLD`。

### 1.2 新增世界参数 `WORLD`（写入 `src/config.js`，紧接 `RIM` 之后）

```js
// 3A world envelope. ISLAND/RIM above now describe the *inner basin* (D0);
// WORLD is the 3A playfield. Numbers chosen so physics.js:289-296 (SOFT_R/HARD_R)
// becomes the real outer boundary: face 1140 = SOFT_R, rim 1180 = HARD_R.
export const WORLD = {
  face: 1140,          // 车壳边界（尘幕画在这里，= physics SOFT_R）
  discR: 1143.6, disc: 3.6, // 若保留碰撞盘环：与 RIM 同构（face = discR - disc）
  radius: 1146,        // 地形外缘/围栏地脚
  rim: 1180,           // HARD_R / 地形裙边参考；地形片到 ±1152（2304 m）
  terrain: 2304,       // 9 × 256 内容块
  chunk: 256,
  datum: 0.55,         // 与 outerTerrain.js:17 DATUM 同值
  gateHalf: 28,        // 四星门开口半宽（m）
  veilTall: 14,        // 尘幕高度（旧 RIM.tall=8.5 在 1.1 km 处只剩 ~8 px）
};
```

**面积算术**：$\pi \times 1140^2 = 4{,}083{,}000\ \text{m}^2 = 4.083\ \text{km}^2$（5 m 网格复算 4.083）。相对 1.4.0 的 0.1786 km² 为 **22.9×**；线性半径 4.78×。

### 1.3 面积构成（4 m 网格采样，总 4.083 km²）

| 组成 | 数量 | 单个 km² | 小计 km² | 占比 | 备注 |
|---|---:|---:|---:|---:|---|
| 旧核 D0（r ≤ 260，含旧环坑沙垣） | 1 | 0.2122 | 0.212 | 5.2% | 其中 r≤246 原 ISLAND = 0.190 km²（`config.js:33`） |
| 六瓣（r = 220，圆心 r = 640） | 6 | 0.1521 | 0.912 | 22.3% | 互不重叠（校验 overlap=0；相邻间隙 200 m） |
| 外环三地貌（去瓣净面积） | 3 | 0.985–0.988 | 2.959 | 72.5% | rift 0.985 / dune 0.985 / playa 0.988 |
| 合计 | | | **4.083** | 100% | 已建城区 1.124 km²（27.5%），荒野 2.959 km²（72.5%） |

- 铺装/整平面：A 196,550 + B 48,944 + C 44,694 + D 3,240 ≈ **0.293 km²（7.2%）**（按 `hw×2×长度`，不含 shoulder/collar）。
- **内容锚点容量接口（给 m5）**：现有 37 个锚点（0.179 km²，204/km²）→ 新世界 4.083 km²。本规划自带 **6 hub + 6 瓣反应桩位（`PETALS[i].reactor`）+ 17 新地标 + 4 站 = 33 个新固定锚点**（+旧 37 = 70）；六瓣外带（r_local 140–220，约 99,000 m²/瓣）按 `plan.js` 规则（`frontageLimit`/`CORRIDOR`/`MOUTH`）可容 **每瓣 8–10 个临街 lot**（48–60 个），总锚点可达 **118–130**，对应 m5 的 131 锚点 M 档目标；密度 29–32 锚点/km²，落在 m5 的 M–H 档区间。

---

## 2. 城区总体规划：「一核 · 六瓣 · 三荒」

### 2.1 总览（上北 = −Z，右东 = +X）

```
                                   N (−90°)  ▲ −Z
                              ┌───────────────────┐
                     DUNE ·   │  P_N 静默台地 r220 │   · DUNE
              ┌───────────────┤   (0, −640) HN     ├───────────────┐
              │       C3 r=960 ──╭───────╮── C3 960              │
     [P_NW 花城]      ╭─────────╯  C2 380 ╰─────────╮        [P_NE 机修谷]
      (−554,−320) C2 ─┤   ╭───────────────────╮   ├─ C2 380   (554,−320)
   · DUNE          │  │   │   D0 旧核 r260     │   │  │         PLAYA ·
  W ───────────────┼──┼───┤   (0,0) 12 ZONES  ├───┼──┼──────────────── E
  L20 盐壳镜湖      │  │   │   6 街面/7 传送台   │   │  │         E 主轴 785m
  (−1085, 0)       │  │   ╰───────────────────╯   │  │
     [P_SW 霜谷]      ╰─────────╮  C2 380 ╭─────────╯        [P_SE 东港]
      (−554, 320)  PLAYA ·     ╰───────╯      · RIFT       (554, 320)
              │   C3 r=960 ──╭───────╮── C3 960              │
              └───────────────┤  P_S 深井 r220 │───────────────┘
                     RIFT  ·  │   (0, 640) HS  │  · RIFT
                              └───────────────────┘
                                   S (+90°)  ▼ +Z
```
（C2/C3 为整圆；六瓣每隔 60°；四星门切在旧环坑的正北/东/南/西；E/W 主轴从两瓣之间穿过，N/S 主轴穿过 N/S 瓣环。）

### 2.2 七城区表

| 区 | 名称 | 圆心 (x, z) | 方位 | 半径/面积 | 地貌 | 室内 hub | 瓣内地标 | 主轴/接入 | 主题与复用 |
|---|---|---:|---:|---|---|---|---|---|---|
| D0 | 旧核 · 余晖初城 | (0, 0) | — | r=260 / 0.212 km² | core（旧核） | 旧核 6 街面（不新增室内） | L01 WX / L02 OR / L03 CR | C1 175 环 + 4 街格 + 8 连接道 | 现有 12 ZONES 全保留：发射台、生活舱、工厂储罐、通讯阵列、晶体科研、整备场、观礼台、夜空丘、残骸场、彩蛋（`config.js:54-71`） |
| P_N | 静默台地 Silent Ridge | (0, −640) | −90° | r=220 / 0.152 km² | dune | HN 天文台访客中心 | L04 大静默阵 / L05 深空钟 | N 主轴（A）+ 瓣环 C | 科研/天文；复用 `telescope`/`comm_dish` 语言；`science` 区升级 |
| P_NE | 机修谷 Rig Hollow | (554.3, −320) | −30° | r=220 / 0.152 km² | playa | HNE 机修谷总装库 | L06 千轮冢 / L07 总装龙门 | NE 瓣轴 B + 瓣环 C | 载具/回收；Rig Lab；复用 `motor` 整备场 + `gantry_service` |
| P_SE | 东港 Eastport | (554.3, 320) | 30° | r=220 / 0.152 km² | rift | HSE 东港调度大厅 | L08 货柜山 / L09 风车列 | SE 瓣轴 B + 瓣环 C | 星港/物流；复用 `cargo` 物流港 + `overhead_crane` + `solar_array` |
| P_S | 深井 Deepwell | (0, 640) | 90° | r=220 / 0.152 km² | rift | HS 深井换班大厅 | L10 一号井架 / L11 尾矿坝 | S 主轴（A）+ 瓣环 C | 采矿/重工；复用 `industry` 储罐 + 现有 S 站深井矿场 |
| P_SW | 霜谷 Frostvale | (−554.3, 320) | 150° | r=220 / 0.152 km² | playa | HSW 霜谷温室中庭 | L12 霜谷冰塔 / L13 温室穹顶 | SW 瓣轴 B + 瓣环 C | 冰矿/农业；复用 `farm` + `ice` + `greenhouse` |
| P_NW | 花城 Garden Terrace | (−554.3, −320) | 210° | r=220 / 0.152 km² | dune | HNW 花城市集大堂 | L14 余晖钟楼 / L15 悬空花园 | NW 瓣轴 B + 瓣环 C | 居住/市集；复用 `hab` + `arcade` + `atrium` + `habitat_dome` |

（六瓣圆心 = $640(\cos\theta,\sin\theta)$；半径 220 → 内缘 r=420、外缘 r=860；相邻圆心弦长 = 640 → 净间隙 200 m。C2 r=380 环带 368–392、grade collar 至 403.4，距瓣内缘 420 尚有 16.6 m 余量；C3 r=960 collar 936.6–983.4，距瓣外缘 860 有 76.6 m 余量。全部由脚本验算。）

### 2.3 六瓣标准模板（每瓣同构，可直接批量生成）

```
        瓣边界 r_local = 220（global r = 420..860）
        ┌─────────────────────────────────────────────────────┐
        │ 外带 90 m（r_local 140–220）：临街 lot 4–5 个 + 远景   │
        │   · 两座剪影地标：切向 ±90°、r_local=170（已验净空）    │
        │        ┌──────── 瓣环 C 级 hw=4, r_local=130 ────────┐ │
        │        │ 内带 84 m（46–130）：civic lots / 停车带      │ │
        │        │       ┌──── hub pad r=46 ─────┐              │ │
        │        │       │  H 44×28 m 室内 hub     │              │ │
        │        │       └────────────────────────┘              │ │
        │        └───────────────────────────────────────────────┘ │
        │  瓣轴：C2(380) ──130/40 m──▶ ringIn(510) ──84 m 支路──▶ │
        │  entry(594) = hub 前庭触发点（r=18 m 到达圈）              │
        │  reactor 建议位：r_local=158、方位 θ+45°（不在任何路上）    │
        └─────────────────────────────────────────────────────┘
```

- **地块规则全部沿用 `plan.js`**：`frontageLimit(w,d)`（`plan.js:43-44`）推广为四参 `frontageLimit(w,d,edge,corridor)`；`CORRIDOR=3.2`、`MOUTH=1.2`、`BATTER=3`、`LOT_PAD=1.2` 不变（`plan.js:16,27`；`height.js:389-390`）。新瓣每栋建筑必须走 `claimLot` → `coverDiscs`/`discLayout` → `audit()`（`plan.js:325-350`），验收：`intrusions === 0`、`blocks === 0`、`tight ≤ 4`（旧核的既有残值，见 `plan.js:310-324` 的 7 pairs / 4 seams bar）。
- **地标位置**：切向 ±90°、local r=170，离瓣环中心线 40 m → 扣 hw4+肩1+r(6–9) 后最小净空 **26 m**（脚本逐座验算，§4 表）。
- **hub**：44×28 m 建筑（footprint 1,232 m²，内切半径 26.1 < pad 46）；瓣环 r=130 与 pad 间留 84 m 前庭。

### 2.4 六室内 hub（到达式内景，不做自由步行）

设计约束：现有引擎只有车辆控制器（无角色步行/骨骼动画）；所以"室内 hub"定义为**车上到达触发 → 0.6 s 过场 → 固定机位内景（2D 全景 + 可交互面板）→ 退出回车道**，与 m8「无 3D 角色动画低成本演出」、m13「interiors.js 按需加载」一致。每间内景 536 m² 逻辑面积（主厅 336 + 侧厅 120 + 门厅 80），美术用 2.5D 全景/固定机位；若走 m13 的独立小场景路线，预算 ≤150k tri / ≤40 draw / 加载 ≤1.5 s（m13 §4 表）。

| Hub | 瓣 | 名称 | 建筑坐标 / 到达点 entry | pad r | 室内 m² | 功能（系统接口） | 建议复用 kit（`tools/blender/sol_districts.py`） |
|---|---|---|---|---:|---:|---|---|
| HN | N | 天文台访客中心 | (0,−640) / **(0,−594)** | 46 | 536 | 风暴预报解说、星图任务板、科研线（Living Storm 教学） | `atrium()` + `telescope`/`comm_dish` |
| HNE | NE | 机修谷总装库 | (554.3,−320) / **(514.4,−297)** | 46 | 536 | **Rig Lab**：模块/涂装/维修/车库（`src/ui/garage.js`、`livery.js`、`physics.js`） | `cargo()` 外壳 + `high_bay.glb`/`gantry_service` |
| HSE | SE | 东港调度大厅 | (554.3,320) / **(514.4,297)** | 46 | 536 | 合同板 / 夜班调度 / 货运（`contracts.js`、`dispatch.js`、`deliveries.js`） | `cargo()` + `arcade()` |
| HS | S | 深井换班大厅 | (0,640) / **(0,594)** | 46 | 536 | 矿业合同、重载货运、矿石交付（`deliveries.js` mineHaul/stormRelay） | `ice()` 工业外壳 + `high_bay` |
| HSW | SW | 霜谷温室中庭 | (−554.3,320) / **(−514.4,297)** | 46 | 536 | 农业/冰矿/水循环、居民委托（信任线） | `farm()` + `ice()` + `greenhouse.glb` |
| HNW | NW | 花城市集大堂 | (−554.3,−320) / **(−514.4,−297)** | 46 | 536 | 居住线、来信/广播剧、印章与涂装（`ui/letters.js`、`bays.js`） | `hab()` + `arcade()` + `atrium()` |

- **到达触发**：`|pos − entry| < 18 m` 且 `speed < 1.8 m/s`（或 `E`），沿用 `main.js:2404` 的 pad 判定节奏；每瓣入口 `entry = 594·(cosθ,sinθ)`，落客支路（C 级 84 m）从瓣环内点 r=510 接到 entry。
- **传送网**：现有 7 个传送台（`props.js:1157` 起点、`main.js:199` 渲染）保持不变；6 个 hub entry 追加为传送点 #8–#13（顺序追加，不破坏现有索引）。快速旅行只在"已到访/已通电"后开放（由 m2 City Pulse 状态决定）。
- 旧核的 6 个街面建筑（`districts.js:7-14`：cargo/ice/farm/hab/arcade/atrium）**不进室内**，保留为旧核门面；避免与 1.4 的 `FRONTAGES` 冲突。

### 2.5 三外环地貌（与旧 `badlands()` 的连续过渡）

| 地貌 | 扇区（$\theta$ 从 +X 顺时针） | 径向 | 原始 / 去瓣净面积 | 起伏公式（替换 `badlands()` 的外环支） | 地表 | 瓣 | 地标 |
|---|---|---|---:|---|---|---|---|
| **赤峡裂谷带** Rift Escarpment | [15°, 135°) | 380–1140 | 1.289 / **0.985 km²** | 倾斜断崖 ±14 m（`ridge` 2–3 oct）+ 一条主裂谷沿 θ≈75°、r 700→1100、深 18 m、宽 40 m；`max slope ≤ 22°` | rock/dirt（grip 1.12 / drag 0.85） | SE, S | L16, L17 |
| **红沙丘海** Dune Sea | [195°, 315°) | 380–1140 | 1.289 / **0.985 km²** | 复用现有 `DUNES` 横向沙丘（`height.js:348-380` 的 duneTrain），外环 amp ×1.6 → 4–7 m，波长 90–140 m；cover>0.7 | sand（grip 0.78 / drag 1.35，`height.js:753-755`） | N, NW | L18, L19 |
| **盐壳双廊** Salt Playa | [135°,195°) ∪ [315°,375°) | 380–1140 | 1.293 / **0.988 km²** | 基准 0.55 + 0.2–0.8 m 低频起伏 + 风蚀浅沟；无大起伏；E/W 主轴贯穿两廊 | dirt/rock（grip 0.92 / drag 1.10） | NE, SW | L20 |

- **判定函数**：`biomeAt(x,z)`：r ≤ 260 → core；否则按扇区返回 `rift|dune|playa`（见 `worldPlan.draft.js` §7）。
- **瓣盖地貌**：六瓣 pad 把 r_local ≤ 220 的地貌高程 `lerp` 到 `DATUM 0.55`（`gradePad` 1:3 边坡，同 `height.js:389-410`），"绿洲压住地貌"；瓣外 40–60 m 过渡带用 `smoothstep(220, 280, r_local)` 混回地貌。
- **外环站/旧 POD 保留**：SITES 四站、PODS 四舱仍在旧核 r=175/217.8，不动；`stationDeck/frontierRoute/frontierGrade`（`outerTerrain.js:30-51`）继续服务旧核外圈（r<380 内仍由旧 `badlands` 与 `frontierGrade` 负责）。
- **旧 `badlands()` 的处理**：保留函数体（四省插值，`outerTerrain.js:60-81`），只在其上按 r>380 混入上表三个 biome 场；r∈[262,380] 的过渡环带由 `frontierGrade`（0.55）→ biome 场 smoothstep 混合，保证坡度 ≤ 10°。


---

## 3. 道路系统：三环 · 四轴 · 六瓣环

### 3.1 道路等级表（B 级 = 现有常量，零改动）

| 级 | 名称 | 车道 | 可行驶半宽 hw | 路肩 shoulder | 退线 setback | 走廊 hw+sh+sb | 设计速度 | 路面/力学 | 与现有常量关系 |
|---|---|---|---:|---:|---:|---:|---|---|---|
| **A** | 干道 Boulevard | 双向 4 车道 | 9.0 | 3.0 | 6.0 | 18.0 | 18–28 m/s（65–100 km/h） | paved，grip 1.0 / drag 1.0 | 新 |
| **B** | 街 Avenue | 双向 2 车道 | 6.0 | 1.5 | 4.0 | 11.5 | 12–20 m/s（43–72 km/h） | paved，1.0 / 1.0 | **= `STREET_HW 6` / `PAVEMENT 1.5` / `SETBACK 4`**（`plan.js:13-15`） |
| **C** | 支路 Lane | 双向窄 2 车道 | 4.0 | 1.0 | 3.0 | 8.0 | 8–14 m/s（29–50 km/h） | paved，1.0 / 1.0 | 新（瓣环、落客支路、绕行港湾） |
| **D** | 土路 Trail | 单道双辙 | 3.0 | 0.5 | 2.0 | 5.5 | 6–12 m/s（22–43 km/h） | **仅整平不铺装**：dirt grip 0.92 / drag 1.10（`height.js:753-755`） | 新（外环 5 条地标支路） |

- 与车辆匹配：RD-06 顶速 32 m/s、T-8 顶速 38 m/s（`physics.js:4,112`），A 级设计速度 28 留 12–26% 冲刺余量；C/D 级低于 `MAX_SPEED`，保证"离开干道就慢"是路线决策而非惩罚。
- `height.js` 现有路面掩码沿用：`deckRoad(hw,d)=1−smoothstep(0.90hw,1.14hw,d)`、`gradeRoad(hw,d)=1−smoothstep(0.80hw,2.60hw,d)`（`height.js:617-621`）。A 级 grade 半径 23.4 m，已在 §2.2 验过与瓣缘/地标/环线不冲突。

### 3.2 拓扑清单与长度（`final_metrics.py` 输出，逐项可与 `worldPlan.draft.js` 对照）

| 级 | 构成 | 条数/长度 | 小计 | 铺装/整平面 m² |
|---|---|---|---:|---:|
| B | 旧核 4 街（`STREETS`）×180 m | 720.0 m | | |
| B | C1 余晖内环 r=175 | 2π·175 = 1,099.6 m | | |
| B | 旧核 8 连接道（±30 巷 → C1，90→172.41） | 8×82.41 = 659.3 m | | |
| B | 四站 Y 形分叉（C1 方位 ±8° → 合流点 r=205） | 8×40.0 = 319.8 m | | |
| B | 四对角瓣轴（NE/SE/SW/NW：380→510、770→960） | 4×320 = 1,280.0 m | **4.08 km** | 48,944 |
| A | C2 环城路 r=380 | 2π·380 = 2,387.6 m | | |
| A | C3 风暴外环 r=960 | 2π·960 = 6,031.9 m | | |
| A | 东/西主轴（205→960，穿过两瓣之间的盐壳廊） | 2×755 = 1,510.0 m | | |
| A | 南/北主轴（205→510、770→960，穿 N/S 瓣环） | 2×495 = 990.0 m | **10.92 km** | 196,550 |
| C | 六瓣瓣环 r_local=130 | 6×817 = 4,900.9 m | | |
| C | 六条落客支路（510→594） | 6×84 = 504.0 m | | |
| C | 旧核 3 地标 C 级绕行港湾（r=193，±9°） | 3×60.6 = 181.9 m | **5.59 km** | 44,694 |
| D | 外环 5 条地标支路（C3 径向到地标） | 120+90+125+80+125 = 540.0 m | **0.54 km** | 3,240（整平） |
| | **合计** | | **21.12 km** | **0.293 km²** |

- 补充：A 级路总路面 196,550 m² ≈ 0.197 km²；21.12 km/(4.083 km²) = 5.17 km/km²（全域），建成区（1.124 km²）内 17.6 km/km²。
- 与 1.4.0 对比：旧路网 2.48 km（720 + 1,099.6 + 659.3）→ **×8.5**。

### 3.3 关键节点规则

1. **四星门（旧环坑切开）**：方位 −90°/0°/90°/180°，开口半宽 **28 m**（弦宽 56 m；`GATE_HALF_DEG = asin(28/246)=6.54°`）。`rimWall`（`height.js:281-345`）在门内乘 `gateMask(θ)→0`，门两侧 1:1.5 岩壁保留 ≥12 m 剪影；地形从坑内 0.55 正常延伸到门内再回外环地貌。旧 rimWall 的 `voidR/drop` 段（`height.js:341-344`，原意是掉进虚空）改为 55 m 外侧裙坡混回 `DATUM + outerRelief`。
2. **旧环坑碰撞**：`props.js:3044-3053` 的 284 枚 `rimDiscs(RIM.discR=243.6)` 保留但**跳过 4 个星门窗口**：每门剔除中心角在 ±6.54° 内的 11 枚（共 44），余 **240 枚**；门内几何净开口 57.4 m（首枚存活盘中心 7.61°→弧 32.3 m，减盘半径 3.6 → 2×28.7），扣 `BODY_R 1.6` 后车心净宽 ≥54 m，远大于 A 级路 18 m + 两侧肩 6 m + 缓冲。
3. **四站 Y 形分叉**：4 座 `SITES` 站台（r=175 正方位，`frontierPlan.js:4-9`）是旧环坑的"门户岛"，站台碰撞体占住 C1 正方位；新 A 级主轴从 C1 的 **θ±8°** 两个点（弧距 ±24.4 m）以 B 级 40 m 斜叉汇到 `r=205` 合流点，再直行（N/S 进瓣、E/W 穿瓣间隙）。**不移动 SITES 坐标**，不破坏现有 4 站交互/扫描/PODS 路线。
4. **瓣环 — 落客支路**：瓣轴到达瓣环内点（global r=510）后，由 84 m C 级直支路到 hub 前庭 `entry`（r=594）；瓣环 r_local=130 绕 hub 一整圈（817 m），承担"区内循环/集章/巡逻"；外点（r=770）接回 C3 方向。
5. **平交**：C2/C3 与主轴/瓣轴全部平面交叉（同一 datum 0.55，无立交、无环岛碰撞体）；交叉口由 `roadField` 取最近等级（A 级 9 m 覆盖支路），地形自动融合，避免旧版 43 对碰撞盘重叠问题（`plan.js:1-11` 的教训）。
6. **三处旧地标外绕港湾**：旧 `LANDMARKS` L01–L03 在 r=178.19、距 C1 中心线 **3.19 m**，`frontierRoute=1.0`（即位于 C1 路面内；见 §7.6 的实测事实），其碰撞盘 r=6–8 事实上是环上的"地标岛"。不移动坐标（`rsb.landmarks.v1` 位掩码按索引；`contracts.js`/`tools/sol/check_landmark.mjs` 按坐标），改为加 3 条 C 级外绕弧：r=193、±9°（每条 60.6 m，共 181.9 m），与 C1 在两端形成喇叭口；地标到港湾中心线 14.8 m → 扣 hw4+肩1+r(6–8) 净空 1.8–3.8 m。绕行从"下沙地"变成正式路面。
7. **外环 5 条 D 级支路**：从 C3 同方位点径向到地标（L16 75°/120 m、L17 45°/90 m、L18 240°/125 m、L19 300°/80 m、L20 180°/125 m），坡度 ≤8°；`roadField` 返回 `trail=1` 且不产生 `deck`（不铺装），`surfaceType` 走 dirt。
8. **旧轨交**：`transit.js:6-10` 的高架线在 x=30、z∈[−281,281]，北/南终点门正好在旧环坑沙垣上（r≈249–281）、距 N/S 星门（x=0）30 m。保留为"环坑轨交终点"，不与新路冲突；3A 二期可把南北终端改造成星门外的接驳站（不在一期范围）。

### 3.4 行驶时间矩阵（道路图最短路；按各级上限速度 A=22、B=16、C=10、D=8 m/s 计）

**旧核出生点 (−30,−30) → 各瓣 hub 前庭（entry）**：

| 瓣 | 路径长度 | 时间 | 途经 |
|---|---:|---:|---|
| N 静默台地 | **577 m** | **34.0 s** | 西大街→C1→北星门→N 主轴→瓣环→支路 |
| NE 机修谷 | 975 m | 54.3 s | 东大街→C1→东侧/北侧→C2→NE 瓣轴→瓣环 |
| SE 东港 | 1,035 m | 58.1 s | 南街→C1 东侧→C2→SE 瓣轴 |
| S 深井 | **637 m** | **37.8 s** | 南街→东侧连接道→南星门→S 主轴→瓣环 |
| SW 霜谷 | 991 m | 58.1 s | C1→C2→SW 瓣轴 |
| NW 花城 | 975 m | 54.3 s | 西大街→C1→C2→NW 瓣轴 |

**瓣 hub 之间（m / s）**（相邻 60° 一律 826 m / 49–51 s；隔一瓣 1,224 m / 67–69 s；对角 1,622 m / 87 s）：

| | N | NE | SE | S | SW | NW |
|---|---|---|---|---|---|---|
| N | — | 826/49 | 1224/67 | 1214/72 | 1224/67 | 826/49 |
| NE | 826/49 | — | 826/51 | 1224/67 | 1622/87 | 1224/69 |
| SE | 1224/67 | 826/51 | — | 826/49 | 1224/69 | 1622/87 |
| S | 1214/72 | 1224/67 | 826/49 | — | 826/49 | 1224/67 |
| SW | 1224/67 | 1622/87 | 1224/69 | 826/49 | — | 826/51 |
| NW | 826/49 | 1224/69 | 1622/87 | 1224/67 | 826/51 | — |

**环线一圈**：C1 1,099.6 m / **68.7 s** @16 m/s（地标纪念环）；C2 2,387.6 m / **108.5 s** @22 m/s（城区联络环）；C3 6,031.9 m / **274.2 s** @22 m/s（风暴外环，4.6 min——一圈就是一个班次的"长巡回"）。**旧核 → C3**：北 1,092 m/75.1 s；东 1,218 m/63.2 s；南 1,152 m/78.8 s；西 1,158 m/59.5 s。
**读法**：相邻城区 50 s 车程、对角 87 s，正好是"一次 2–4 分钟的 hub 交互 + 50–90 s 通勤"的班次单元（与 m5 每班 21 min 里的通勤项 T=2.5 min 相容）；C3 只在进入外环地貌/地标任务时使用，日常通勤不会误上 6 km 长环（最短路自动走 C2 + 瓣轴）。

---

## 4. 20 地标（L01–L20）坐标表与玩法接口

### 4.1 总表（坐标、半径、离地高度、净空均脚本验算）

| ID | code | 中文名 | English | 区/地貌 | x | z | 全球 r | 方位 | collider r | top m | 资产（复用/新建） | 最近路中心线距离 | 净空* | 玩法角色 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|
| L01 | WX | 风暴观测阵列 | Weather array | D0 | −126.0 | −126.0 | 178 | −135° | 6 | 16 | 既有 `comm_dish` | 3.2 (C1) | −10.3 → 港湾后 **+3.8** | scan（原机制） |
| L02 | OR | 轨道观测台 | Orbital observatory | D0 | 126.0 | −126.0 | 178 | −45° | 7 | 13 | 既有 `telescope` | 3.2 (C1) | −11.3 → 港湾后 **+2.8** | scan |
| L03 | CR | 货运吊装场 | Cargo gantry | D0 | 126.0 | 126.0 | 178 | 45° | 8 | 15 | 既有 `overhead_crane` | 3.2 (C1) | −12.3 → 港湾后 **+1.8** | scan |
| L04 | N-A | 大静默阵 | The Quiet Array | N | 170.0 | −640.0 | 662 | −75° | 8 | 22 | new dish_field | 40 (N-loop) | **27** | scan+信任 |
| L05 | N-B | 深空钟 | Deep Space Clock | N | −170.0 | −640.0 | 662 | −105° | 6 | 18 | new clock_pylon | 40 | **29** | scan+风暴预报校准 |
| L06 | NE-A | 千轮冢 | Wheel Graveyard | NE | 639.3 | −172.8 | 662 | −15° | 8 | 14 | new wheel_stack | 40 | **27** | resource+job（Rig Lab 件） |
| L07 | NE-B | 总装龙门 | Assembly Gantry | NE | 469.3 | −467.2 | 662 | −45° | 8 | 18 | reuse `gantry_service` | 40 | **27** | scan+job |
| L08 | SE-A | 货柜山 | Container Mountain | SE | 639.3 | 172.8 | 662 | 15° | 9 | 16 | new container_stack | 40 | **26** | job+scan（货运） |
| L09 | SE-B | 风车列 | Wind Row | SE | 469.3 | 467.2 | 662 | 45° | 8 | 26 | reuse solar/wind | 40 | **27** | scan+电力 |
| L10 | S-A | 一号井架 | Headframe No.1 | S | 170.0 | 640.0 | 662 | 75° | 8 | 30 | new headframe | 40 | **27** | job+photo |
| L11 | S-B | 尾矿坝 | Tailings Dam | S | −170.0 | 640.0 | 662 | 105° | 9 | 12 | terrain dam | 40 | **26** | scan+资源 |
| L12 | SW-A | 霜谷冰塔 | Frost Spire | SW | −639.3 | 172.8 | 662 | 165° | 7 | 24 | new ice_tower | 40 | **28** | scan+水 |
| L13 | SW-B | 温室穹顶 | Greenhouse Dome | SW | −469.3 | 467.2 | 662 | 135° | 9 | 16 | reuse `greenhouse` | 40 | **26** | photo+信任 |
| L14 | NW-A | 余晖钟楼 | Afterglow Bell Tower | NW | −639.3 | −172.8 | 662 | −165° | 6 | 28 | new bell_tower | 40 | **29** | photo+夜间事件 |
| L15 | NW-B | 悬空花园 | Hanging Garden | NW | −469.3 | −467.2 | 662 | −135° | 9 | 14 | new sky_garden | 40 | **26** | photo+信任 |
| L16 | RF-1 | 赤峡之眼 | Eye of the Rift | rift | 279.5 | 1043.2 | 1080 | 75° | 8 | 20 | new rift_arch | 120 (C3) | **100** | scan+风暴 |
| L17 | RF-2 | 风蚀拱门 | Wind Arch | rift | 742.5 | 742.5 | 1050 | 45° | 10 | 24 | terrain arch | 90 | **68** | photo |
| L18 | DS-1 | 沙海航标 | Dune Beacon | dune | −542.5 | −939.6 | 1085 | −120° | 6 | 26 | new beacon_mast | 125 | **107** | scan+导航 |
| L19 | DS-2 | 坠落的探针 | Fallen Probe | dune | 520.0 | −900.7 | 1040 | −60° | 9 | 10 | new probe_wreck | 80 | **59** | scan+回收 |
| L20 | PL-1 | 盐壳镜湖 | Salt Mirror | playa | −1085.0 | 0.0 | 1085 | 180° | 10 | 6 | terrain mirror | 125 | **103** | photo+水；W 主轴对景终点 |

\* 净空 = 最近路中心线距离 − (hw+shoulder) − collider r；负值只出现在旧 L01–L03（它们本来就在 C1 路面上），加 3 条 C 级港湾（§3.3-6）后为 +1.8..+3.8 m。全部 17 座新地标净空 ≥ **26 m**（外环 ≥ **59 m**）。

### 4.2 地标分带与玩法接口

- **数量与锚点**：20 地标（3 旧 + 12 瓣内 + 5 外环）+ 4 `SITES` 站 = **24 个可扫描点**，对齐 m5 内容模型 S5=24；`contracts.js` 的 `landmarkPoints` 池（`contracts.js:21`）从 3 自动涨到 20，`survey` 模板目标数 3 将自然有 20 选 3 的组合。
- **bitmask 兼容**：`frontier.js:16-21` `landmarkMask()` 用 `(1<<LANDMARKS.length)-1`，20 位在 32 位安全范围内；`rsb.landmarks.v1` 的旧 3 位顺序保持 L01–L03 → 旧存档直接可读；新增 17 位从未置位开始。`main.js:774` 的 `dist<12` 扫描窗口要改为 `dist < lm.r + 4`（L17/L20 r=10 → 车心最小 11.6 m，12 m 只留 0.4 m 缝隙，必须放宽；见 §7.3）。
- **扫描奖励**：沿用现有 `scanLandmark(i)`（`frontier.js:17-21`）→ 首次记录补电+冲刺；3A 扩展为每座地标给 1 条"城市记忆/资源"标签，供 m8 叙事与 m2 City Pulse 使用。
- **任务/decor 槽位**：每座地标 `role` 字段（scan/photo/job/resource）供 m7 合同模板当 `pool` 过滤标签（`contracts.js:26-63` 的模板结构直接可加 `pool: LANDMARKS.filter(l=>l.role.includes('scan'))`）。

### 4.3 间距与视线

- 最近邻间距（脚本）：旧 3 座两两 252 m；瓣内地标同瓣 340 m、跨瓣 500–792 m；外环 388–478 m；全 20 座最近邻中位数 ≈ 340 m。
- **C3 环每 30° 采样（503 m 弧）到最近地标距离最大值 364 m**（最小值 80 m，在 L19 方位 300°）→ 进入 C3 后"任何一点 400 m 内必有一座地标"，满足"孤独驾驶不空"的地标节拍。
- **四座巨型剪影**（≥26 m）：L10 井架 30 m、L14 钟楼 28 m、L09 风车列 26 m、L18 沙海航标 26 m；加上既有 121 m 星舰/发射塔（`README.md` "120 m 全箭"；`VERIFICATION.md` 记 121 m）作为全图唯一"北极星"——在 1.1 km 半径内从 4 个星门都应能看到。
- 瓣内两座地标位于瓣轴切向 ±90°（r_local=170），沿瓣轴驶向 hub 时构成左右"门柱"剪影（见 §5.2）。


---

## 5. 动线与视线节奏

### 5.1 节奏规则（可验收的设计律）

1. **60–90 s 一个"拐点"**：按各级速度，A 级 22 m/s 下 60 s = 1.32 km、B 级 16 m/s 下 60 s = 960 m、C 级 10 m/s 下 60 s = 600 m。本规划的最长"无拐点直线"是 E/W 主轴（755 m ≈ 34 s @22）与 C3 相邻节点间 60° 弧（1,005 m ≈ 46 s @22）；C2 相邻节点 60° 弧 398 m ≈ 18 s @22。**任何路线 90 s 内必有一次转向、地标或门**。
2. **三环三职**：C1 68.7 s = 旧核纪念环（低速、地标岛、服务）；C2 108.5 s = 城区联络环（接六瓣，日常通勤）；C3 274.2 s = 风暴外环（只有外环任务/地貌才上，承担"长时间孤驾驶 + 沙暴"体验，不要让它成为必经通勤）。
3. **进核四门各有一眼（四星门对景）**：见 §5.2。
4. **进瓣门柱**：六瓣的两座地标在瓣轴切向 ±90°、r_local=170；沿瓣轴驶向 hub 时，两座剪影左右夹住 44×28 m hub（接近角约 ±27°@entry 距离 180 m），构成每瓣的"门柱构图"。
5. **地标密度**：C3 任一点 400 m 内必有地标（采样最大 364 m）；C2 每 60° 节点外侧 398 m 有瓣内两座 22–30 m 剪影；旧核内 L01–L03 每 252 m 一座。
6. **快慢节奏**：A 级 18–28 m/s（65–100 km/h）给"赶路/竞速"，C 级 8–14 m/s 给"进瓣找路"，D 级 6–12 m/s 给"离开铺装的地标朝圣"；与地形 grip 联动（沙 0.78 / 岩 1.12）使"抄近路"是决策而非免费。

### 5.2 四星门对景表（门坐标取 r=260，视线按直线距离）

| 星门 | 门位置 | 开口 | 出门正前方目标（直线距离） | 侧前方剪影 | 说明 |
|---|---|---|---:|---|---|
| GN 北星门 | (0,−260) | 56 m | HN 静默台地 hub entry (0,−594) **334 m**；L04/L05 各 **416 m** | L04 22 m @−75°、L05 18 m @−105° | 左右门柱夹住 N 瓣 |
| GE 东星门 | (260,0) | 56 m | C3 东节点 (960,0) 700 m；NE/SE 瓣地标最近 **417 m**、最远 512 m | NE：L07 18m/L06 14m；SE：L09 26m/L08 16m | 两侧同时看到两瓣，路从中间穿过 |
| GS 南星门 | (0,260) | 56 m | HS 深井 hub entry (0,594) **334 m**；L10/L11 各 **416 m** | L10 30 m @75°、L11 12 m @105° | 一号井架 30 m 为主剪影 |
| GW 西星门 | (−260,0) | 56 m | **L20 盐壳镜湖 (−1085,0)：825 m 的轴向对景**（整条 W 主轴直指） | SW/NW 地标 417–512 m | 全图唯一"轴线终点地标"，需把晴日雾 D50 调到 ≥800 m（§5.3） |

- 旧核内部（r<260）：从中央广场 (0,0) 到四个星门各 260 m（16 s @16 m/s）；从出生点 (−22,−33.6) 左转上西大街 30 m 即接 C1 连接道。星舰/发射塔 121 m 在旧核西南 (−60,−60)，是四门内都能回望的"家的方向"。

### 5.3 能见度/雾：必须先改的尺度约束

现网 `FogExp2` 日间密度在 `environment.js:188`：`this.fog.density = 0.00475 + 0.0019*nightF + 0.00075*duskF`，沙暴再叠 `column*0.015 + stormMix*0.011`（`environment.js:197`）。用 $T(d)=e^{-\rho d}$、$D_{50}=\ln 2/\rho$ 换算：

| 情形 | ρ | D50 | T(500 m) | T(1100 m) | 结论 |
|---|---:|---:|---:|---:|---|
| 1.4 日间（现网） | 0.00475 | **146 m** | 0.09 | 0.01 | 500 m 外只剩 9% 透过；1.1 km 完全看不到 → **1.1 km 半径直接废掉** |
| 1.4 夜间（现网） | 0.00665 | 104 m | 0.04 | 0.00 | 同上 |
| **3A 日间（建议）** | **0.00085** | **815 m** | **0.65** | **0.39** | 1.1 km 地标剪影可读（39% 透过 + 大气透视） |
| **3A 夜间（建议）** | 0.00105（+0.0002） | 660 m | 0.59 | 0.31 | 夜间靠灯光/星空补偿 |
| **3A 沙暴（保留）** | ≈0.0268 | **26 m** | 0 | 0 | 沙暴依然是"能见度 26 m"的事件，与大地图对比更强 |

- 建议把 `environment.js:188` 改为 `0.00085 + 0.0002*nightF + 0.0001*duskF`，其余 `column` 项不动；`scene.fog` 初值（65 行 `0.00042`）同步。保留"永恒黄昏"的暖尘色与 god ray（`src/fx/post.js`）不变——变的是**距离**不是**色调**。
- 验收（可测）：从 N 星门外 (0,−380) 向北看，L04/L05 剪影 ROI 与天空亮度差 ≥ 8%；从 C3@270° 看 N 瓣地标（约 360 m）ROI 差 ≥ 15%；进入沙暴后 60 m 外目标对比 < 5%。用现成 `tools/cdp-probe-shot.mjs` 抓帧 + 64×64 ROI 亮度直方图即可。
- 反方：ρ 从 0.00475 降到 0.00085 会让旧核内的"尘雾包裹感"变淡（150 m 处 T 从 0.49 → 0.88）。缓解：保留近地尘幕（`rim_veil`）与粒子层，把近场雾交给 `fx` 粒子/屏幕尘（`post.js`）；旧核 266 m 内加一个随 r<300 提升至 0.0018 的局部项即可保留旧观感，不影响外环。

---

## 6. 流式加载与分块边界

### 6.1 地形分块：与 m13 的 `KERNEL`（128/256/512 m）完全对齐

不另起一套。**唯一地形分块实现 = m13 §3.2**：LOD0 128 m/1.0714 m 格（121² 顶点，≤192 m 常驻 9 块）；LOD1 256 m/2.1429 m 格（121²，192–448 m ≈12 块）；LOD2 512 m/8.5714 m 格（61²=3,721 顶点，448–1400 m ≈10–14 块）。合计 **~360k 顶点 / ~700k 三角 / ≤64 chunk / ~35 draw**，与 m13 完全一致，本规划不再重复计账。

| 项 | 旧核（现网 `terrain.js:838-856`） | 3A（m13 KERNEL） |
|---|---|---|
| 网格 | 570×570 m 单张，364 段，133,225 顶点 / 228,802 三角 | LOD0/LOD1/LOD2 三级 chunk，≤64 块常驻 |
| 首帧可玩 | 等整张 570 m 网格 | 只等 LOD0 3×3 = **131,769 顶点**（与今天 133,225 同量级，m13 实测结论） |
| 物理精度 | ±105 m 内 1.071 m，之外 2.143 m | LOD0 192 m 内 1.071 m（≥ 旧网），`surfaceAt` 未常驻回退 `heightAt` |
| 旧核 mesh | `createTerrain(scene)` | 切片阶段可保留为"预制 LOD0 旧核片"（覆盖 ±285 m）；G1 起由 KERNEL 接管，旧函数退役 |
| 接缝 | 单张无接缝 | 6 m 垂直裙边；`__RSB.ground(x,z)` 抽 8 个边界点，drawn vs surface ≤ 0.02 m（m13 验收） |

- **旧核之外的地形高度函数**（`height.js`）：`heightAt(x,z)` 保持唯一解析真值；`rawHeight` 分两段：
  - r ≤ 264：原旧核管线（`badlands` + `rimWall(gated)`）+ 4 星门切口；
  - r > 264：`DATUM + biomeRelief(biomeAt)` → 混入瓣 pad（`gradePad`，r_local≤220 压到 0.55）与 `roadField` 的 `grade` 面（A 23.4 m / B 15.6 m / C 10.4 m collar）。
- `surfaceAt`（`height.js:724-738`）：r ≤ 285 读旧核 `grid`；否则读当前常驻 chunk 的 `surface: Float32Array`（LOD0/1 = 121²，LOD2 = 61²），未常驻回退 `heightAt`。**轮子永远在 LOD0 的 3×3 内** → 物理精度 1.071 m 不降。

### 6.2 内容分块：9×9 × 256 m（逻辑块，`c{ix}{iz}`）

`CHUNK = 256`，原点 (−1152,−1152)，`cx,cz ∈ [0,8]`，`id='c'+cx+cz`。共 81 块，**四角 c00/c08/c80/c88 不生成**（chunk 近角 (896,896)→1267 m > `WORLD.face` 1140 m）→ **77 块有效**。一个 256 m 内容块 = 4 个 LOD0（128 m）或 1 个 LOD1（256 m）或 1/4 个 LOD2（512 m）。

| 类别 | 块 id | 说明 |
|---|---|---|
| 常驻核心（9） | c33 c34 c35 / c43 c44 c45 / c53 c54 c55 | 覆盖 x,z ∈ [−384,384]（旧核 r≤260 全含）；`alwaysLoaded=true`，不参与流式卸载 |
| N 瓣（6，切片用） | c31 c32 c41 c42 c51 c52 | 含 N 瓣 r=220（[−220,220]×[−860,−420] 包络） |
| S 瓣（6） | c36 c37 c46 c47 c56 c57 | 同构 |
| NE / SE / SW / NW 瓣（各 9，含与核心重叠的 c34/c54 等） | NE: c52–c54/c62–c64/c72–c74；SE: c54–c56/c64–c66/c74–c76；SW: c14–c16/c24–c26/c34–c36；NW: c12–c14/c22–c24/c32–c34 | 与常驻核心块重叠的块只算核心一次；实际新增外圈块 6–8 块/瓣 |
| 外环地标所在块 | L16→**c58**；L17→**c77**；L18→**c20**；L19→**c60**；L20→**c04** | 5 个外环地标都落在边缘块；可单独作为 LOD2 远景模块 |

- 以相机为中心的 256 m 块统计（脚本）：**≤330 m 最多 12 块，≤600 m 最多 26 块**（相机在瓣中心/边界时取到最大值 12/26）。
- **流式状态机（内容层，独立于 m13 地形层）**：
  - `active`：与 rover 所在块的切比雪夫距离 ≤ 2 → 最多 5×5 = 25 块（覆盖约 ±640–768 m）；生成/激活 prop manifest、碰撞盘、交互触发、点光源（烘焙进 `aLamp` 或贴花）、NPC 车位。
  - 卸载：切比雪夫距离 ≥ 3 才释放（滞回 1 块 = 256 m，防边界抖动）。
  - 优先级：`d² − k·dot(v, dir)`（与 m13 同式）；传送（`warpTo`/hub 快速旅行）清空队列，按新位置重排；若目标块未 ready → 0.8–1.5 s 过场黑屏（m13 规则）。
  - 地标剪影：20 座地标的**低模 LOD**（≤2k tri/座，合计 ≤40k tri）与 4 星门岩壁、C2/C3 路带（按 chunk 裁剪）在 LOD2 远景常驻；**完整模型/碰撞/扫描只在 active 块内**。这样"800 m 外看得见钟楼，靠近才可交互"。

### 6.3 碰撞与边界预算

1. **世界外边界不用 1,331 枚碰撞盘**：`physics.js:289-296` 已有 `SOFT_R=1140 / HARD_R=1180` 的径向守卫（原本是给越界调试坐标的兜底）。改为从 `WORLD` 推导：`pad = this.truck ? 1.24 : BODY_R`（`physics.js:252` 的车体半径），`SOFT_R = WORLD.face − pad − 6 = 1132.4`，`HARD_R = WORLD.face − pad = 1138.4`，位置 clamp 在 `HARD_R`，并把 `__RSB.state.outside` 的判定改为 `rr > WORLD.face`。**省掉 1,331 枚边界盘的每子步扫描**（120 Hz×3 pass）。
2. **旧环坑改 240 枚盘**（284 − 4×11，§3.3-2），只在星门切口外；`sealCheck` 验收：`holes === 4`、`widest_m ∈ [50, 65]`（4 个门的弧宽），其余封闭。
3. **碰撞体空间哈希**：新增 `src/world/kernel/spatial.js`（32 m 格，`Map<cell, disc[]>`）；`phys.update(dt, inp, nearColliders, wind)` 只传 rover 所在 3×3 格的盘（m13 §3.4：10–30 盘/查询；现网 `physics.js:249-268` 是扁平数组线性扫，3A 预计 1 万+ 盘不可接受）。旧核碰撞数组本身不变，只是查询层包一层。
4. **碰撞体预算**：25 个 active 内容块 × 平均 30 盘 = **≤750 盘常驻**（旧核 ~500 盘包含在 c33–c55）；240 枚 rim 障碍盘 + 每块 manifest 的 colliders；`sealCheck` 需按角度分桶（旧实现 `plan.js:360-403` 是 1011×28×284 ≈ 8M 距离查询；新盘数 240 反而更少，但 na 要按弧长比例重算，见 §7.3）。

### 6.4 预算汇总（世界层，与 m13 合并）

| 项 | 预算 | 来源/说明 |
|---|---|---|
| 地形常驻顶点/三角 | **~360k / ~700k**（≤64 chunk） | m13 §3.2（代替本规划的旧 256 网格估算） |
| 地形 draw | ~35（9 LOD0 + 12 LOD1 + 14 LOD2） | m13 |
| 内容常驻（5×5 块） | 25 × (3–5k tri 建筑/道具) ≤ **125k tri**；地标剪影 ≤ 40k tri | 新增；加上地形总可见 ≤ 1.6M（m13 硬上限 2.0M） |
| 常驻顶点 | ≤ **500k**（地形 360k + 道具/地标 ≤ 140k） | m13 Gate |
| 总 draw | ≤ 1,200 硬上限 / 600 设计点 | m13（含 shadow pass） |
| 碰撞查询 | 10–30 盘 / 3×3 格查询 | m13 §3.4 |
| 高度 `Float32Array` | LOD0/1 121² = 58.6 kB；LOD2 61² = 14.9 kB；64 块 ≈ **2.9 MB** | m13 数据结构 |
| 首帧可玩 | 只等 LOD0 3×3 = 131,769 顶点（与今天 133k 同量级） | m13；冷启不随面积增长 |
| 流式抖动 | 连续 60 s 驾驶 p99 ≤ **22 ms**、无单帧 > 50 ms（除传送） | m13 Gate；超线先降 LOD1 半径再降 LOD0 半径 |
| 存档/内容块 | 77 块元数据 < 10 kB；visited 位图 77 bit = 10 B | §7.4 |


---

## 7. 与仓库现有实现的映射与兼容迁移

### 7.1 现有基线：本规划依赖的源码事实（逐行核对）

| 事实 | 文件:行 | 现有值/行为 | 3A 处理 |
|---|---|---|---|
| 世界信封 | `src/config.js:33`；`42-52`；`77` | `ISLAND {radius:246,rim:260}`；`RIM {discR:243.6,disc:3.6,face:240,arc:5.4,tall:8.5}`；`TERRAIN {size:570,seg:364,core:98,step:15/14}` | 全部保留为旧核参数；新增 `WORLD`（§1.2）；`TERRAIN` 仅用于切片/旧核预制片，G1 起由 m13 KERNEL 取代 |
| 12 个 ZONES | `src/config.js:54-71` | hub/launch/habitat/industry/comms/science/motor/watch/night/storm/roadster/wild；7 个 `teleport:true` | **零改动**；`GRID_COUNT=7-1=6`（`main.js:90`）保持旧核主线；新瓣不入 ZONES |
| 3×3 街格 | `src/world/plan.js:13-15,32-37,39` | `STREET_HW 6`、`PAVEMENT 1.5`、`SETBACK 4`、`STREETS` 4 条（x=±30,z=±30，±90） | 即新 **B 级**标准；`STREETS` 原样保留，新路进 `worldPlan.ROAD_SEGMENTS` |
| 地块/碰撞工具 | `plan.js:16,27,43-44,70-101,136-267,288,291-295,325-350,360-403,405-409` | `CORRIDOR 3.2`、`MOUTH 1.2`、`frontageLimit`、`coverDiscs/discLayout/coverPointDiscs`、`streetEncroach`、`audit`、`sealCheck`、`distToSeg` | 全部复用；`frontageLimit/streetEncroach/audit` 加可选参数（默认值不变）；`sealCheck` 加角度分桶 |
| 旧外环 | `src/world/frontierPlan.js:2-17` | `RING 175`、`LANES ±30`、`SITES` 四站（r=175 正方位）、`PODS` 四舱（±154）、`LANDMARKS` 3 座（±126 对角） | 原样保留；`worldPlan.LANDMARKS` 以前 3 座 + 17 新座合并（L01–L03 顺序不变） |
| 旧外环地形 | `src/world/outerTerrain.js:7-17,22-55,60-85` | `groundCoord/groundIndex` 自适应格；`DATUM .55`；`frontierDistance/frontierRoute`（环+8 连接，半宽 ~5–6.24）；`stationDeck/frontierGrade`；`badlands()` 四省混合；`railPass` | 保留作为旧核外圈（r<380）；r>380 混入 biome 场（§2.5）；`groundCoord/groundIndex` 在 G1 后退役（KERNEL 用固定 `step=15/14`） |
| 旧核高度场 | `src/world/height.js:281-345,348-380,391-392,447,596-755` | `rimWall()`（脚 240.5–243，void/drop 27–34 m）；`rawHeight` 在 r≥128 用 `badlands`，r≥238 加 `rimWall*railPass`；`pads` 来自 `ZONES.padHeight`；`roads` 来自 `STREETS`；`deckAt/pavedAt/roadAt/gradedAt` 用 `140*140` 硬阈值；`surfaceAt` 读全局 `grid`；`surfaceType/SURFACE_GRIP/DRAG` | 见 §7.3：r≤264 旧管线 + `gateMask` 切四门 + 裙坡；r>264 `worldField`；硬阈值改 `WORLD` 判定 |
| 旧核地形网格 | `src/world/terrain.js:838-856,872-885,1032-1034,1404-1530` | `PlaneGeometry(570,570,364,364)`，裁 r>282 的三角；`survey/regrade` 只在 r≤140 重算；`SCATTER_R=ISLAND.rim+12`、`SAND_R=ISLAND.radius-8`；碎石 47 m 瓦片 + 45 m LOD | 切片保留为旧核片；G1 起替换为 m13 KERNEL；散射改按 biome 密度 + chunk manifest |
| 基地生成 | `src/world/props.js:106,677-685,1157,2501,2899,3044-3070` | `buildBase()`；`oldTownRadius=115.6` 仅规划用环；`rimDiscs(RIM.discR)` 284 盘（`sealCheck r0=232,r1=258,na=1011`）；`teleports[]`、`samples[]`、`gridRigs[]` | 284 盘滤成 240（跳 4 门）；世界边界改解析（§6.3-1）；新瓣走 `worldPlan` manifest，不经过 `buildBase` |
| 六街面建筑 | `src/world/districts.js:7-14` | `FRONTAGES` 6 栋（cargo/ice/farm/hab/arcade/atrium，均旧核内） | 保留；6 个新 hub 复用同 kit（`tools/blender/sol_districts.py:211,275,334,423,479,515`） |
| 4 站/3 旧地标 | `src/world/outposts.js:7-12,194`；`frontierLandmarks.js:9-39` | 4 站模型 + 站台碰撞盘；3 地标 `collider {r:6–8}` + `scanLandmark` 位掩码 | 不改坐标；地标扩展到 20 后 `main.js:774` 扫描半径改 `lm.r+4` |
| 传送 | `main.js:168,199,231,2404`；`props.js:1157` | 7 个传送台（`UI.gridInit(base.teleports)` 按索引渲染）；pad 判定 <3.9 m | 追加 6 个 hub entry 到数组末尾（#8–#13），旧索引不变 |
| 存档 | `src/expedition.js:14,26,29` | slot `rsb.sol.v2`、version 2；加载校验 `‖pose‖ ≤ RIM.face+1` | 升 v3；加载条件改 `WORLD.face+1`；v2 可读 |
| 车辆物理 | `src/vehicle/physics.js:4,12-15,112,249-278,289-296` | `MAX_SPEED 32`、`RIDE .46`、`BODY_R 1.6`、`ROOF 2.72`、T-8 38；碰撞 120 Hz×3 pass 线性扫 colliders；`SOFT_R=1140, HARD_R=1180` 径向守卫 | `SOFT_R/HARD_R` 改由 `WORLD` 推导并按车型 pad；碰撞改接空间哈希邻域数组 |
| 相机 | `main.js:55` | `PerspectiveCamera(60, aspect, 0.4, 9000)` | 不变（far 9000 足够 2.3 km 世界） |
| 天空/雾 | `src/world/environment.js:57-65,188,197` | 阴影正交视锥 ±60 m（near .5/far 450）；`FogExp2` 初值 .00042；日间密度 .00475+…；沙暴 +column·.015+storm·.011 | 阴影视锥不变（只覆盖 rover 周围，远楼靠烘焙/无动态影）；雾密度按 §5.3 改 |
| 沙暴 | `src/world/storm.js:23-28,36` | `HOLD{calm[140,230],watch42,peak26,aftermath55}`；`LEAD_SPEED 21`、`SPAWN 320`、`SLAB_TAIL 260`、`BAND 46`、`FACE_AT_LAUNCH 150` | SPAWN 至少 `WORLD.face+160=1300`、SLAB_TAIL 600（m6 定义方程；本规划只给世界尺度接口） |
| 尘幕 | `src/world/rim_veil.js:45,90` | `COLS=ceil(2π·RIM.face/2.75)=548` 列，13 行，`tall 8.5` | 移到 `WORLD.face=1140`：`COLS=2605`（×4.75，约 34k 顶点）`tall=14`；旧核 240 环不再画尘幕（改内环岩壁） |
| 地图 | `src/ui/chart.js:28-30,46,184,210,222,240-246,250-301` | `EXTENT=ISLAND.rim+4=264`，`GS=240`（1.17 m/格，57,600 次 `heightAt`），裁剪圆 260，只画 ZONES/STREETS/C1 | `EXTENT=WORLD.face+8=1148`，`GS=512`（4.5 m/格，262k 采样；改从常驻 `surface` 网格读或 Worker），重绘 3 环/6 瓣/3 地貌/20 地标/4 星门 |
| 雷达 | `src/ui/radar.js:8-12,48,130-165` | `RADAR_R=70`，`SIZE=150`，`bakePlate` 只烘 [−70,70]² 后整张平移 → **离开原点 >140 m 后底图出画（实测代码事实）** | 改本地向量雷达：每帧按 rover 邻域画 C1/C2/C3 弧 + 瓣环 + 地标 + 目标；或 64² 局部高度片 1 Hz 重烘 |
| 指引 | `src/ui/guidance.js:8-10,14-28,31-80` | 全局 1 m 栅格 `mid=ceil(RIM.face)+3=243`，`N=487`，`len=237,169`；每目标 Dijkstra 泛洪 | 改道路图导航（§7.3）；`len` 会变 2303²=5.30M（21 MB×3 数组）不可接受 |
| 地标位掩码 | `src/frontier.js:1,16-21` | 位掩码长度 = `LANDMARKS.length`（3） | 换 `worldPlan.LANDMARKS`（20），位掩码 20 bit 仍在 32 位内，旧 3 位不变 |
| 合同池 | `src/contracts.js:1,20-24,26-63` | `landmarkPoints` 来自 3 地标；4 模板 | 自动变 20 地标池；模板可加 `pool: role` 过滤（m7 扩 12 族） |
| 货运 | `src/deliveries.js:5-34` | 3 委托 + mineHaul + stormRelay（坐标全在旧核/外环站） | 坐标不动；新增外环五地标送货可作 3A 内容包 |

### 7.2 新增 `src/world/worldPlan.js`（草案见同目录 `worldPlan.draft.js`，270 行）

导出 API（纯数据 + 纯函数；`worldPlan.draft.js` 已含）：
```js
import { WORLD } from '../config.js';                     // §1.2 新增
import { RING, LANES, LANDMARKS as OLD_LANDMARKS } from './frontierPlan.js'; // 不改
import { STREETS } from './plan.js';                      // 不改
export const ROAD_CLASSES;   // A/B/C/D：hw, shoulder, setback, speed, block, grip, drag, paved
export const CORE;           // {id:'D0', radius:260, areaKm2:0.212}
export const PETALS;         // 6 个：id, name[zh,en], dir, bearing, x, z, r:220, biome, hub,
                             //       entry[2], ringIn[2], ringOut[2], reactor[2]
export const HUBS;           // 6 个：id, district, name, pos, entry, pad:46, foot:[44,28], interior_m2:536
export const BIOMES;         // 3 个：id, name, sectors, areaRawKm2, areaNetKm2, petals, relief, grip, drag, landmarks
export const GATES, GATE_HALF, GATE_HALF_DEG; // 4 门 + gateMask(deg) → 0（门内）/1（完整岩壁）
export const RINGS;          // C1 175/B, C2 380/A, C3 960/A
export const ROAD_SEGMENTS;  // 57 段 {id, cls, a[2], b[2], x0..z1 bbox（预筛）}
export const ROAD_LOOPS;     // 6 瓣环 {c:[x,z], r:130, cls:'C'}
export const TRAILS;         // 5 条 D 级地标支路
export function roadField(x, z, out?) // → {d, cls, hw, sh, deck, grade, trail}；热路径传 out 0 分配
export function roadDistance(x, z)    // 最近中心线距离
export function districtAt(x, z)      // 'D0' | 'N' | ... | null
export function biomeAt(x, z)         // 'core' | 'rift' | 'dune' | 'playa'
export const LANDMARKS;      // 20 个：旧 3 原坐标（L01–L03）+ 17 新（L04–L20）
export const CHUNK = 256, chunkIndex(x,z), CHUNKS; // 77 块 {id:'c45', cx,cz, x0,z0, size, core, biome, petals[]}
export const WORLD_SUMMARY;  // {face, areaKm2, districts:7, hubs:6, biomes:3, landmarks:20, chunks:77}
```
**为什么不是直接改 `ZONES`**：`config.js:54-71` 的 ZONES 被 `props.js:1168-2517`（按 ZONE 坐标建旧核道具）、`height.js:392`（pad 整平）、`contracts.js:22`（districtPoints：凡 `padHeight!==undefined` 即当合同目标）、`chart.js:240`、`radar.js:160`、`main.js:90`（GRID_COUNT）六处消费；往 ZONES 加 6 瓣会触发 6 处连锁误建。新瓣走独立 `PETALS/HUBS` 数据 + 新 `worldField`，旧系统零感知。

### 7.3 逐文件迁移补丁表（只读映射；行号以当前 HEAD 为准）

| 文件 | 行 | 现状 | 3A 改法（可直接排期） | 规模 |
|---|---|---|---|---:|
| `src/config.js` | `33` 后 | 无 WORLD | 加 `export const WORLD`（§1.2）；`ISLAND/RIM/ZONES/START/SHIP_POS/LEAK_POS/TERRAIN` 不动 | S |
| `src/world/worldPlan.js` | 新文件 | — | 落入 `worldPlan.draft.js`（约 275 行）；`node --check` + `tools/world-plan-probe.mjs` | M |
| `src/world/plan.js` | `43-44` | `frontageLimit(w,d)` 用常量 | 加默认参数 `(w,d,edge=CELL_EDGE,corridor=STREET_HW+PAVEMENT+SETBACK)`；`STREETS` 项加 `cls:'B'` | S |
| `src/world/plan.js` | `291-295` | `streetEncroach` 只测 4 条 STREETS | 加 `segments=STREETS, corridor=STREET_HW+PAVEMENT` 可选参；新瓣调用传 `RoadItems` | S |
| `src/world/plan.js` | `325-350` | `audit(items)` 只测 STREETS | 加 `opts={streets:STREETS,hw:STREET_HW,pav:PAVEMENT,corridor:CORRIDOR}`，内部 `clearOf=hw+pav`；默认行为逐字节不变 | M |
| `src/world/plan.js` | `360-403` | `sealCheck(discs,{r0,r1,body,na,nr})` 全量 `discs` 循环 | 先按角度分桶（每桶 16 盘）再 BFS；新增验收：旧环 `holes=4,widest 50–65 m`；世界边界不再用盘 | M |
| `src/world/height.js` | `281-345` | `rimWall(th,r)` 全环成墙 + void drop | 乘 `gateMask(th)`（§3.3-1）；`voidR/drop` 段改 55 m 裙坡混到 `DATUM+outerRelief`；其余（rise/run/wash/slump 的 `ringWave` 校准）保留 | L |
| `src/world/height.js` | `348-380` | `rawHeight` r≥128 → badlands，r≥238 → +rimWall | `if (r <= 264) 老管线 + rimWallWorld*railPass; else return worldOuterHeight(x,z)`（datum + biomeRelief + petalPad + roadField.grade） | L |
| `src/world/height.js` | `391-392,447` | `pads` 来自 ZONES；`roads` 来自 STREETS | 追加 `PETAL_PADS`（6×r220,h .55）与 `HUB_PADS`（6×r46,h .55）；`roadField` 作为新路的 deck/grade 场 | M |
| `src/world/height.js` | `596-600,632,643,648,670-717` | `x*x+z*z>140*140`、`>90*90` 硬阈值（5 处） | 统一 `const R2 = x*x+z*z; if (R2 > 265*265) return worldFields(x,z,kind)`；`265` 内保持原分支；`surfaceType` 按 `roadField.cls`/`trail` 判 paved/dirt | L |
| `src/world/height.js` | `721-738` | `surfaceAt` 只读全局 `grid` | r≤285 读旧 `grid`；否则 `chunkSurfaceAt(x,z)`（m13 ChunkMap；未常驻回退 `heightAt`） | M |
| `src/world/terrain.js` | `838-856` | 570 m 单张 mesh | 切片保留 `createTerrain(scene)`；新增 m13 `kernel/terrainChunks.js`；`boot` 两套并存到 G1 | L（m13） |
| `src/world/terrain.js` | `872-885,1032-1034,1404-1530` | regrade 只 r≤140；散射半径按 ISLAND | 旧核散射不变；外环按 chunk manifest/biome 密度表生成（复用 47 m 瓦片 + LOD 模式） | L |
| `src/world/props.js` | `677-685,3044-3053` | `rimDiscs(243.6)` 284 盘；`planningRing` 旧核 115.6 | `rimDiscs` 跳过 `gateMask(θ)<0.5` 的盘 → 240 盘；`planningRing` 不动；`sealCheck` 参数按 240/新 r0/r1 重算 | M |
| `src/world/props.js` | `3067-3068` | `sealCheck(ring,{r0:231.8,r1:258.4,na:ceil(480*243.6/115.6)})` | `na` 改 `ceil(2π·231.8/1.4)=1040` 或沿用 1011；期望 `holes:4, widest 50–65`；日志写 `rimGateReport` | S |
| `src/world/frontierPlan.js` | 全 | RING/SITES/PODS/3 LANDMARKS | **不改**；`worldPlan.LANDMARKS` 扩展；`contracts.js:1,21`、`main.js:3`、`ui/chart.js:19`、`frontier.js:1`、`patrol.js:3`、`guidance.js:4` 的 LANDMARKS 导入切到 `worldPlan`（旧 3 位不变） | S |
| `src/vehicle/physics.js` | `289-296` | `SOFT_R=1140, HARD_R=1180` 常量 | `const pad=this.truck?1.24:BODY_R; const SOFT=WORLD.face-pad-6, HARD=WORLD.face-pad;` 推到 HARD；导入 `WORLD` | S |
| `src/vehicle/physics.js` | `249-268` | 每 pass 扫全量 `colliders` | 调用方（main）传 3×3 cell 邻域数组；函数签名不变（数组语义） | M（m13 spatial） |
| `src/main.js` | `774` | 地标扫描半径 `<12`（注释说要比碰撞环宽） | `dist(phys,lm) < lm.r + 4`（r=10 时车心最小 11.6 m，12 m 仅 0.4 m 缝）；`SITES` 判定 `767` 保持 8 m | S |
| `src/main.js` | `1780` | `const PLAYFIELD_R = RIM.face` | `= WORLD.face`；引用处 `nearestLegalSurface` 等自动扩大 | S |
| `src/main.js` | `303-340` | `boot()`：terrain → buildBase → regrade → rocks… | 追加 `kernel.init()`、`worldContent.init()`（常驻 core + 邻域块）；`buildBase` 仍只建旧核；`campaign` 不变 | L |
| `src/main.js` | `90,528-533,1594` | `GRID_COUNT` 由 ZONES.teleport 推 6；`storeRun` pose；`warpTo` | `GRID_COUNT` 一期不动（旧核主线）；`storeRun` 写 `world` 字段；`warpTo` 支持 6 hub entry（走传送过场规则） | M |
| `src/expedition.js` | `1,26` | 校验 `‖pose‖ ≤ RIM.face+1` | 改 `WORLD.face+1`；`loadGame` 接 v2/v3 | S |
| `src/vehicle/drone.js` | `1,249` | 无人机夹到 `ISLAND.radius` | 改 `WORLD.face`（或 drone 航程上限单独参数） | S |
| `src/ui/chart.js` | `28-30,46` | `EXTENT 264, GS 240`，57.6k `heightAt` | `EXTENT = WORLD.face+8`、`GS=512`（4.5 m/格）；高度从常驻 `surface` 读；重绘 3 环/6 瓣/3 地貌/20 地标/4 星门；`clip` 改 `WORLD.face`；标签"旧环坑沙垣" | L |
| `src/ui/radar.js` | `8-12,48,130-165` | 固定 [−70,70]² 底图平移（>140 m 出画） | 换本地向量雷达（3 环弧 + 瓣环 + 地标 + 目标 + rover）；`RADAR_R=110 m`、`SIZE=150`；删 `bakePlate` 的 150² 固定贴图 | M |
| `src/ui/guidance.js` | `8-10,14-80` | `mid=243,N=487,len=237169` 全局 1 m 网格 Dijkstra | 新 `src/ui/roadNav.js`：道路图节点（交叉口 + 每 20 m 采点，~1,100 节点/2,200 边）Dijkstra；近目标 60 m 内用 121² 局部 1 m 网格；内存 < 2 MB | L |
| `src/world/environment.js` | `65,188,197` | 雾 .00042 初值；.00475 日间；沙暴叠加 | 日间 `.00085 + .0002*nightF + .0001*duskF`；沙暴项保留；阴影视锥（`57-62`）±60 m 不动 | S |
| `src/world/rim_veil.js` | `45,90` | `COLS=548, radius=RIM.face, tall=8.5` | 传参 `radius=WORLD.face, tall=WORLD.veilTall(14)`；`COLS` 自动 2605（约 34k 顶点） | S |
| `src/world/storm.js` | `23-28` | `SPAWN 320, SLAB_TAIL 260, LEAD_SPEED 21` | 交给 m6：`SPAWN ≥ WORLD.face+160=1300`、`SLAB_TAIL≈600`、`FACE_AT_LAUNCH` 按 2.3 km 重标定；本规划只要求"风暴墙在 1.1 km 外生成、全程穿越 ~90–120 s" | M（m6） |
| `tools/world-plan-probe.mjs` | 新 | — | Node 纯断言（§8.4） | M |
| `tools/cdp-world-audit.mjs` | 新 | — | 浏览器巡航/传送/性能/视觉验收（§8.4） | L |

### 7.4 兼容性矩阵（不许破坏的东西）

| 兼容对象 | 保证 | 验证 |
|---|---|---|
| 旧核 12 ZONES 坐标/半径/padHeight | 零改动 | `tools/world-plan-probe.mjs` 断言 `ZONES` 哈希；旧主线 `node tools/sol/drive.mjs` 回归 |
| 旧 3 地标坐标与顺序 | L01–L03 = 原 `frontierPlan.LANDMARKS` 原顺序原坐标 | `rsb.landmarks.v1` 旧 3 位直接可读；`contracts.js:21` 池前 3 项不变 |
| `RING/LANES/SITES/PODS` | 不改 | 旧 `patrol.js/frontier.js/outposts.js/guidance.js` 照常 |
| 旧存档 `rsb.sol.v2` | v3 读取器兼容 v2：无 `world` 字段按 `{discovered:['c44'],hubs:[],gates:0}` 缺省；pose 判定从 `RIM.face+1` 放宽到 `WORLD.face+1`（只放宽不收紧） | 加载 1.4 测试存档 → 位置/电量/主线状态逐项等值；再存 v3 |
| 旧 7 传送台索引 | 6 hub 追加到 `base.teleports` 末尾；`UI.gridInit` 旧索引不变 | 旧快速旅行点逐个点击可用 |
| `GRID_COUNT`（旧核主线 6 桩） | 一期仍由 `ZONES.teleport-1` 推导；3A 阶段二由 m2 City Pulse 另立 `PETALS[i].reactor` 注册表 | 旧主线 6 桩通关 280 s 脚本不变 |
| 旧 `TERRAIN`/`ISLAND`/`RIM` 导出 | 保留语义（旧核） | 旧 `chart`/`rim_veil` 换 `WORLD` 前先双跑 |
| 既有 CDP 测试 | `tools/sol/drive.mjs`、`orders.mjs`、`motor.mjs`、`pit.mjs`、`extras.mjs` 在 Phase 0/1 各跑一次 | 必须全绿；新世界不能改旧核物理/任务 |

**存档 v3 schema（只列世界层增量，其余字段原样）**：
```js
// slot 仍 rsb.sol.v2（key 不改名，version:3），或新 key rsb.sol.v3 并做一次性迁移
{
  version: 3,
  // …原 v2 字段不变：time, pose, power, day, rigs, stats, fieldPin, leak, complete,
  //   pinned, samples, film, dust, contracts, weather
  world: {
    discovered: ['c44','c43',…],   // 内容块 id 白名单（位图 77 bit 更省：10 B）
    hubs: ['HN', …],               // 已到访 hub（6）
    gates: 0b1111,                 // 已通过星门（4）
    reactor: 0b000000,             // 六瓣反应桩（City Pulse 接口，m2 定义数值）
    biomeSeen: 0b001,              // 已进入地貌（Rift/Dune/Playa）
  },
}
```
`rsb.landmarks.v1` 仍是 20 bit 整数（旧 3 位顺序不变，无需迁移）；`rsb.field.v1`（4 bit sites）/`rsb.nightshift.v1`/`rsb.passport`/`rsb.lap.*` 原样。

### 7.5 直接复用的既有函数/模块（不要重写）

- 地块—碰撞生成链：`claimLot`（`height.js:529`）→ `coverDiscs`/`discLayout`（`plan.js:70-101`）→ `audit`/`sealCheck`（`plan.js:325-403`）→ `coverPointDiscs`（`plan.js:136-267`，props 几何兜底）。新瓣每块 lot 走同一条链，**禁止手写碰撞盘**。
- 地表与物理同源：`heightAt`/`surfaceAt`（`height.js:646,724`），`platformAt`（`physics.js:23-34`），`__RSB.ground(x,z)`（`main.js:5088` 附近，文档与 m13 引用）。
- 地形配色/材质：`terrain.js` 的 `SAND_A/B/C/PAVE/TRACK/BASALT/ROCKFACE` 顶点 tint + `rsbSandUv` 世界空间沙纹（`terrain.js:27-52`），外环沿用同一套 shader，只换 biome 密度参数。
- 道路/站点语义：`frontierRoute`（`outerTerrain.js:30-32`）、`stationDeck`（36-41）、`frontierGrade`（42-51）——旧核外圈继续用；新外环 `roadField` 公式与其同构（`deckRoad/gradeRoad` 系数照抄 `height.js:617-621`）。
- 进度/存档：`read/write`（`expedition.js:15-22`）、`tr()`、`landmarkMask/scanLandmark`（`frontier.js:16-21`）。
- 美术/生成：`tools/blender/sol_districts.py` 的 6 个建筑函数 + `skywalk`；`sol_outposts.py` 的 4 站；`build_assets.py` 的 `comm_dish/telescope/overhead_crane`；`high_bay/greenhouse/habitat_dome/solar_array` 等 GLB 直接复用（m14 可批量改比例）。
- CI/验证：`tools/cdp-frame-cost.mjs`、`tools/cdp-tour-audit.mjs`、`tools/disc-audit-probe.js`、`tools/sol/*.mjs`——新世界验收脚本必须复用同一把尺。

### 7.6 读仓库发现的既有事实/坑（已核对，不是猜测）

1. **旧 3 地标在 C1 路面里**：L01–L03 坐标 r=178.19，距 `RING=175` 中心线 **3.19 m**；用 `frontierDistance`（`outerTerrain.js:22-28`）代入得 `frontierRoute=1.0`（即路面掩码=1）。同时 `frontierLandmarks.js:38` 的 collider r=6–8。本规划不改坐标，用 r=193 的 C 级港湾兜住（§3.3-6）。四站 SITES 也正好在 r=175 中心线上（`frontierRoute=1.0`），故新主轴用 ±8° Y 形分叉绕站。
2. **雷达只在原点 140 m 内有底图**：`radar.js:133-139` 烘的是 `x,z∈[-RADAR_R,RADAR_R]`（±70 m）的固定 plate，`radar.js:48` 再整张 `drawImage(plate, HALF-px*SCALE, HALF-pz*SCALE)`；rover 在 |x|>140 m 时 plate 完全出画（底图空白，只剩矢量标记）。这在 1.4 的旧核（半径 238）已临界，3A 必须先修。
3. **指引是 237k 格全局 Dijkstra**：`guidance.js:8-10` 的 `len=(2*243+1)²=237,169`；若直接改 `RIM.face→WORLD.face` 会变 2303²=5,303,809 格（Float32 cost+Int32 next+Float32 field ≈ 64 MB，且每次目标变化泛洪），必须换道路图。
4. **雾密度 0.00475 → D50 146 m**：`environment.js:188`；照搬到 1.14 km 地图上，C3 外环 1.1 km 直径两端互相不可见，地标/风暴墙/星门对景全失效（§5.3）。
5. **多处 140/90 m 硬阈值**：`height.js:597,632,643,648,671,701`；`terrain.js:878,885`；`outerTerrain.js` 的 `frontierDistance` 内 `along` 90/116 阈值。这些在旧核 246 m 内正确，3A 外环必须换 `WORLD`/`worldField`，否则 r>140 后 `deckAt/pavedAt/roadAt/gradedAt` 直接 `return stationDeck/frontier`（对 r>380 全返回 0）。
6. **旧环坑 284 枚盘 + sealCheck 的 na 依赖 `oldTownRadius=115.6`**：`props.js:676-685,3067-3068`；这不是 bug（那是旧核内规划环），但改世界边界时别把它一起删掉；`sealCheck` 的 `na` 按 `480*R/d` 算，盘数/半径变了要重算，且需角度分桶否则 1,331 盘 × 5,000 角度 × 28 环 = 1.9 亿次距离。
7. **注释/文档有陈旧数字**：`height.js:299-300,317` 注释写 "110..115"、"134 m"（来自旧 110 m 地图，实际代码用 `ISLAND.radius=246` → 脚 240.5..243、 crest 上限 262−foot）；`README.md` 写 "250×250 段" 而 `TERRAIN.seg=364`；`docs/VERIFICATION.md` 列的采样坐标 `[-293,216]` 等半径 364 m 已超出当前 246 m 岛（旧版地图残留）。**迁移以 `src` 常量与实跑为准，不要按注释/文档数字做验收**。
8. **`storm.js` 的 320 m 生成距离 / 260 m 拖尾是按 300 m 岛写的**：`storm.js:24-28`；1.14 km 半径下风暴墙会在地图内凭空出现/消失——m6 的移动风暴规格必须以 `WORLD` 为输入，不能沿用常量。
9. **`rim_veil` 列数随半径线性增长**：`rim_veil.js:45` 548 → 2605 列（顶点 ~34k，可接受），但 `tall 8.5 m` 在 1.1 km 处视角高仅 0.43°（~8 px），必须抬到 ~14 m 或按距离缩放；否则边界"看不见"。
10. **`main.js:774` 的 12 m 扫描半径对 r=10 的新地标只剩 0.4 m 缝**（车心必须 ≥ r+BODY_R=11.6 m）——扩展 20 地标时必须改为 `lm.r+4`。


---

## 8. 分阶段交付与验收标准

### 8.1 15 分钟垂直切片建议区块：「北星门 → 静默台地」（N 瓣）

**为什么是 N 瓣**：① 正对新星门（0,−247），是 4 个星门中离出生点最近（577 m / 34 s）的一条；② 复用既有北站深空天文台（0,−175）做"出核第一站"；③ 主题（天文/风暴预报）正是四个柱子里 Living Storm / City Pulse 的天然教学位；④ 6 个瓣同构模板，若 m1 的 beat sheet 选别的瓣，数据与流程不变，只需换 `PETALS[i]` 与对应地标。切片只做"重要系统子集"，不做全图：

| 切片项 | 规格 |
|---|---|
| 地理范围 | 旧核（不动，借用出生点→C1→北站）+ 新：北星门（0,−247）+ N 主轴 205→510 + N 瓣（中心 0,−640, r=220）+ HN 前庭（0,−594）；**新增 6 个 256 m 内容块**：c31 c32 c41 c42 c51 c52（约 0.39 km²），核心 9 块常驻 |
| 道路新增 | Y-fork 2×40 m（B）、N 主轴 205→510 305 m（A）、N 瓣环 817 m（C）、落客支路 84 m（C）——共 1,286 m |
| 地标 | L04 大静默阵 (170,−640)、L05 深空钟 (−170,−640)（净空 27/29 m）；远景可看 L18 沙海航标剪影（可选 billboard） |
| 室内 hub | HN 天文台访客中心（entry 0,−594；536 m² 2D 内景；1 条电台 VO；1 块风暴预报板） |
| 系统子集 | City Pulse 最小即时版（电/信任 2 量表可只读展示，m2 定义）；风暴预警一次（m6：或仅用现网 storm.arm 在 N 瓣触发）；合同 1 单（m7：L04→L05 扫描 2 点）；救援/送达 1 次（m1 beat） |
| 玩家路线 | 出生 → C1 北站 → Y 叉 → 北星门（剪影过门）→ N 主轴 → N 瓣环 → L04/L05 扫描 → HN 内景 → 回程（约 1.6 km / 5–6 min 驾驶 + 9 min 交互/事件 = 15 min） |
| 两周范围 | §8.2 Phase 0 的 W-01..W-08，17 人日（2 人 × 2 周 = 20 人日容量，留 3 人日缓冲） |

### 8.2 WBS 任务清单（S ≤1 人日 / M 2–3 人日 / L 4–6 人日；人日按主程+主设估算）

**Phase 0 · 2 周切片（17 人日）**

| ID | 任务 | 文件 | 大小 | 人日 | 依赖 | DoD / 测试 |
|---|---|---|---:|---:|---|---|
| W-01 | `WORLD` + `worldPlan.js` 切片子集（PETALS[0]/HUBS[0]/GATES[0]/L04-L05/roadField） | `config.js`、`world/worldPlan.js`（新） | L | 3.0 | — | `world-plan-probe` 切片断言 RC=0；`node --check` 通过 |
| W-02 | `height.js`：四门 `gateMask` 切口 + N 瓣 pad + N 主轴/瓣环/支路 grade + `surfaceType` 接 `roadField` | `world/height.js` | L | 3.0 | W-01 | 门口 ±22 m 纵断面坡度 ≤8°；N 瓣 pad 内高差 ≤0.02 m；`__RSB.ground` 误差 ≤0.02 |
| W-03 | 切片地形片：旧核 mesh 保留 + 6 块 256 m @2.14 m 网格（先不接 m13 kernel） | `world/terrain.js` 增 `createSliceTerrain` | M | 2.0 | W-02 | 6 块总顶点 ~6×14,641=87,846；接缝无可见裂缝（裙边）；首帧只等旧核+邻域 |
| W-04 | 旧环坑盘 284→240（跳 4 门）+ 世界边界接管 `physics.js:289-296`（WORLD.face） | `world/props.js`、`vehicle/physics.js`、`expedition.js` | M | 2.0 | W-01 | `sealCheck`：holes=4, widest 50–65 m；车全油门 38 m/s 撞边界不越界，停在 face−pad；旧 `drive.mjs` 仍绿 |
| W-05 | HN 到达触发 + 2D 内景 overlay + 传送点追加 + v3 存档字段 | `main.js`、`ui/*`、`expedition.js` | M | 2.0 | W-01 | 到达 (0,−594) r=18 触发；进出 ≤0.6 s；存档在 (0,−640) 保存/读取回原位；旧 v2 存档可读 |
| W-06 | 切片最小 UI：chart 扩到 WORLD（临时 GS=384）+ 本地向量 radar + `roadNav`（N 路线） | `ui/chart.js`、`ui/radar.js`、`ui/roadNav.js`（新） | M | 2.5 | W-01 | 地图显示 N 瓣/星门/L04-05/HN 可点击；在 (0,−640) 雷达不空白；N 路线指引长 577 m ±2%，生成 <2 ms |
| W-07 | 雾密度改 0.00085 + rim_veil 参数 + storm `SPAWN` 接口占位 | `world/environment.js`、`world/rim_veil.js`、`world/storm.js` | S | 0.5 | — | 整图抓帧：从 (0,−380) 看 L04/L05 ROI 亮度差 ≥8%；沙暴 D50 ≤60 m |
| W-08 | `tools/world-plan-probe.mjs` + `tools/cdp-world-audit.mjs` 切片路径 + 回归 | `tools/`（新 2） | M | 2.0 | W-01..W-07 | 探针 RC=0；CDP 切片路线 PASS：draw ≤1,400、Iris Xe std 帧距中位 ≤18 ms、异常 0；`sol/drive.mjs` 绿 |

**Phase 1 · 6 周（43 人日）—— 六瓣 + C2 + 6 hub + 20 地标 + 全图导航**

| ID | 任务 | 文件 | 大小 | 人日 | 依赖 | DoD / 测试 |
|---|---|---|---:|---:|---|---|
| W-09 | 六瓣地形/路面：6 pad、6 瓣环、6 支路、6 反应桩位 | `worldPlan`、`height.js` | L | 4.0 | W-02 | 每瓣 `audit`：intrusions 0 / blocks 0 / tight ≤4；`roadField` 在 6 瓣抽样与清单一致 |
| W-10 | C2 全环 + 4 Y-fork + 4 对角瓣轴 + E/W/N/S 主轴 | `worldPlan.ROAD_SEGMENTS`、`height.js` | L | 4.0 | W-09 | 路网总长 21.12 km ±1%；交点无碰撞盘；C2 一圈 2,387.6 m ±1% |
| W-11 | 接入 m13 `KERNEL`（ChunkManager/Worker/terrainChunks）；旧核单张 mesh 退役开关 | `world/kernel/*`（m13）、`main.js`、`terrain.js` | L | 4.0 | m13 kernel、W-03 | 常驻 ≤64 chunk、≤500k 顶点；`surfaceAt` 在 LOD0 192 m 内 = 1.071 m；边界 drawn/surface ≤0.02 m |
| W-12 | 内容层流式：77 块 manifest、切比雪夫 ≤2 激活、20 地标剪影 LOD | `world/content/*`、`worldPlan.CHUNKS` | L | 4.0 | W-11 | 25 块激活上限；连续驾驶 60 s p99 ≤22 ms、无帧 >50 ms；地标剪影在 800 m 可见 |
| W-13 | 6 hub 外观（复用 kit）+ 6 间 2D 内景 + 到达/传送 | `world/hubs.js`、`ui/hub/*`、`main.js` | L | 5.0 | W-09、m14 kit | 6 hub 逐个到达/退出/存档；每间内景 ≤0.6 s 打开；6 传送点 #8–#13 可用 |
| W-14 | 12 瓣内地标 + 3 港湾弧 + 5 外环地标 D 支路（几何/碰撞/扫描） | `world/landmarks.js`、`worldPlan.LANDMARKS` | M | 3.0 | W-09 | 20 地标逐个可达可扫（`dist<r+4`）；新地标净空 ≥26 m（外环 ≥59 m）；L01–L03 港湾净空 +1.8..+3.8 m |
| W-15 | chart 全图重建（GS 512 + 地貌/瓣/20 地标）+ radar 全量向量 + `roadNav` 全图 + 13 传送台 | `ui/chart.js`、`ui/radar.js`、`ui/roadNav.js` | L | 4.0 | W-10 | 点击 6 个 hub 可传送；chart 烘焙 ≤1.5 s（Worker/缓存）；路网 1,100 节点 Dijkstra <2 ms |
| W-16 | `height.js` 三地貌场 + 过渡 + 全域 `pavedAt/roadAt/gradedAt/deckAt` | `world/height.js`、`world/biomes.js` | L | 4.0 | W-10 | 外环 r>380 各点 `surfaceType` 与 biome 表一致；采样 10k 点坡度 ≤22°（可驾驶区） |
| W-17 | 碰撞空间哈希（32 m）+ 每瓣 `audit` + `sealCheck` 分桶 | `world/kernel/spatial.js`（m13）、`plan.js` | L | 4.0 | W-11 | 物理每次查询 10–30 盘；240 枚盘 seal 正确；6 瓣 audit 通过 |
| W-18 | 存档 v3 + v2 迁移 + `contracts` 20 地标池 + `main.js:774` 扫描半径 | `expedition.js`、`contracts.js`、`main.js`、`frontier.js` | M | 2.0 | W-14 | v2 存档逐字段等值读取；20 地标扫描全部触发；旧合同测试绿 |
| W-19 | 性能对账 + 回归：m13 预算、旧 5 条 sol 脚本、CDP tour 子集 | `tools/*`、`config.js` | L | 4.0 | W-11..W-18 | 总 draw ≤1,200、可见 tri ≤1.6M、p99 ≤22 ms；`sol/drive`、`orders`、`motor`、`pit`、`extras` 全绿 |
| W-20 | 文档与验收记录（GDD 世界章合并、探针基线入 `docs/VERIFICATION.md`） | `docs/*`（只由主协调者写） | M | 1.0 | Phase 1 | 所有数值与探针输出一致；无过期数字 |

**Phase 2 · 12 周（45 人日）—— C3、三地貌、外环地标、世界风暴、交通与 3A 底座**

| ID | 任务 | 文件 | 大小 | 人日 | 依赖 | DoD / 测试 |
|---|---|---|---:|---:|---|---|
| W-21 | C3 外环 + 4 星门岩壁美术/地形 + 三地貌调色/碎石/远景 | `worldPlan`、`terrain.js`、`biomes.js`、`tools/blender/*` | L | 6.0 | Phase 1 | C3 6,031.9 m ±1%；4 门壁高 ≥12 m 剪影；三地貌与旧核无缝过渡（边界高差 ≤0.1 m） |
| W-22 | 外环 5 地标完整模型 + 8° 坡 D 支路 + 20 剪影终稿 | `worldPlan`、`landmarks.js` | L | 5.0 | W-21 | 5 地标可达可扫、净空 ≥68 m；D 支路坡度 ≤8°；剪影 800 m 可见 |
| W-23 | 世界尺度风暴（接 m6：SPAWN≥1300、SLAB 600、预报/改道）+ 能见度验收 | `world/storm.js`（m6） | M | 3.0 | m6 规格 | 风暴墙在 1.1 km 外生成；穿越主城 ~90–120 s；沙暴内 D50 26 m；无图内凭空出现/消失 |
| W-24 | 交通/NPC 替身：24 车 + 40 行人（实例化，LOD0 9 块内激活） | `sim/traffic.js`（新，m13/m14） | L | 5.0 | W-11 | 车流在 C2/C3/主轴沿正确车道；单 draw 实例化；≤80k tri 行人；越界回收 |
| W-25 | 三地貌 LOD2 远景 + 地平线/天空远脊对齐（`sky.js` 20 km dome） | `world/terrain.js`、`world/sky.js` | L | 4.0 | W-21 | 从 C3 任意点看地平线无空洞；`__RSB.ground` 在 LOD2 边界误差 ≤0.02 |
| W-26 | 地图/雷达体验打磨（缩放层级、已探索迷雾、hub 标记、地标标签） | `ui/chart.js`、`ui/radar.js` | M | 3.0 | W-15 | 20 地标 + 6 hub + 4 门全标注；缩放 1/2/4× 可读；色弱对比抽查通过 |
| W-27 | 性能终调：chunk 合批、实例、阴影预算、LOD 半径（m13 §3.3/§3.5） | `world/kernel/*`、`shadow_budget.js` | L | 6.0 | W-11,W-24 | RTX 5060 hi 1920×1080 tour ≥90 fps、沙暴 ≥60 fps；Iris Xe std ≥55 fps；draw ≤1,200 |
| W-28 | 全量 CDP 世界审计：7 城区/3 环/20 地标/4 门/存档/回归 | `tools/cdp-world-audit.mjs` | M | 4.0 | W-21..W-27 | `WORLD TOUR VERDICT PASS`；stuck 0、穿模 0、异常 0；旧 sol 脚本全绿 |
| W-29 | 内容锚点扩展位（每瓣 8–10 个临街 lot）+ 标识/i18n 文案 | `world/content/lots.js`、`src/i18n.js` | M | 3.0 | W-09 | 每瓣 lot ≥8 个且 `audit` 通过；中英字符串 100% 覆盖（m15 门禁） |
| W-30 | 风险缓冲/修复（按 Gate 失败项） | — | L | 6.0 | — | 全部 Gate 绿；未用风险余量记录在 `docs/VERIFICATION.md` |

**合计**：Phase 0 17 + Phase 1 43 + Phase 2 45 = **105 人日**（不含 m13 内核、m14 美术、m2/m6/m7/m8 各自系统工时，只计"世界地图侧"）。

### 8.3 三阶段 Gate 验收阈值（全部可测）

| Gate | 指标 | 阈值 | 尺子 |
|---|---|---:|---|
| G0（切片） | 可驾驶新面积 | ≥ 0.39 km²（6 块） | 网格采样 |
| G0 | 出生→HN entry 路线 | 577 m ±3%，全程 ≤45 s 全油门无卡死 | `cdp-world-audit` 实驾 |
| G0 | 星门坡度/净宽 | 门口 ±22 m 纵断面 ≤8°；sealCheck holes=4, widest 50–65 m | `world-plan-probe` + `heightAt` 采样 |
| G0 | 能见度 | (0,−380)→L04/L05 ROI 对比 ≥8%；沙暴 D50 ≤60 m | 抓帧 ROI + 读 `fog.density` |
| G0 | 性能 | 最忙机位总 draw ≤1,400；Iris Xe std 帧距中位 ≤18 ms；异常 0 | m13 切片门 + `cdp-frame-cost` |
| G0 | 存档/回归 | v3 存读等值；v2 可读；`sol/drive.mjs` 绿 | 脚本断言 |
| G1（6 周） | 面积/块数 | 4.083 km² ±0.1%；77 内容块；7 城区；20 地标；6 hub | `world-plan-probe --check` |
| G1 | 地形/内存 | ≤64 chunk、≤500k 常驻顶点、p99 ≤22 ms、无帧 >50 ms（60 s 驾驶） | m13 KERNEL 遥测 |
| G1 | 路网/时间 | 21.12 km ±1%；6 条 hub 时间与 §3.4 表偏差 ≤15% | 图 Dijkstra + 实驾 |
| G1 | 地块质量 | 6 瓣 `audit`：intrusions 0、blocks 0、tight ≤4；`sealCheck` 4 门正确 | `plan.js audit/sealCheck` |
| G1 | 总预算 | 总 draw ≤1,200、可见 tri ≤1.6M（1920×1080 hi） | `cdp-frame-cost` / `cdp-tour-audit` |
| G2（12 周） | 全量世界巡游 | 7 城区 / 3 环 / 20 地标 / 4 星门全部覆盖；`WORLD TOUR VERDICT PASS` | `cdp-world-audit` |
| G2 | 帧率 | RTX 5060 hi 1920×1080 ≥90 fps（tour）、≥60 fps（沙暴）；Iris Xe std ≥55 fps | m13 Gate 同机同档 |
| G2 | 冷/热启动 | 冷启相对 1.4 基线 ≤+15%；热启 ≤3 s | `bootMs` |
| G2 | 风暴/能见度 | 墙在 ≥1.1 km 外生成；城内穿越 90–120 s；沙暴 D50 26 m | m6 探针 + 抓帧 |
| G2 | 回归 | `sol/drive`、`orders`、`motor`、`pit`、`extras` 全绿、旧存档可玩、旧 7 传送台索引不变 | 原脚本 |

### 8.4 探针与命令（新增 + 复用）

```bash
# 0) 纯数据断言（Node，无 THREE；合并前第一道闸）
node tools/world-plan-probe.mjs --check
#   断言：面积∈[3,5]；7 城区互不重叠；20 地标净空（新≥26m，旧经港湾>0）；4 门 mask；
#         roadField 在 20 地标处与表一致；道路总长 21.12 km ±1%；77 块；hub 时间矩阵；
#         ZONES/RING/SITES/PODS/LANDMARKS[0..2] 与 HEAD 逐值相等（防误改旧核）。

# 1) 切片/全图浏览器审计（复用现有 warp/shot/ground 钩子）
node tools/cdp-world-audit.mjs "http://127.0.0.1:5173/qa_boot.html?auto=hi" 9334 300
#   步骤：warp 6 hub entry → 触发内景；20 地标逐个 warp(scan)；4 星门穿越（含 38 m/s 撞界）；
#         读 __RSB.ground 8 个 chunk 边界点；读 fog.density / 抓 ROI 帧；读 draw/tris/verts。
#   末行必须 `WORLD TOUR VERDICT PASS`；异常 0；stuck 0；穿模 0。

# 2) 帧成本/预算（现成，参数按 m13）
node tools/cdp-frame-cost.mjs <url> 9334 shadow -94 -34 90
# 3) 旧核回归（现成）
node tools/sol/drive.mjs && node tools/sol/orders.mjs && node tools/sol/motor.mjs
# 4) 本报告的坐标/长度/时间复算（Python 3，无依赖）
python3 .ultramath/smy1hm2bk/m12/verify_plan.py
python3 .ultramath/smy1hm2bk/m12/final_metrics.py
```
新 `__RSB` 调试钩子（建议）：`__RSB.world()` → `{chunkId, biome, district, activeChunks, residentChunks, verts, nearColliders, gates}`；`__RSB.gateSlope()` 四门纵断面最大坡度；`__RSB.fogContrast(ax,az,bx,bz)` 两点 ROI 亮度差。

---

## 9. 风险登记与反方（世界地图侧）

| # | 风险/反方 | 证据（仓库/实测） | 缓解 | 缩/砍杠杆 |
|---|---|---|---|---|
| R1 | **4.08 km² 对内容体量过稀**：m5 算出 3 km² 已到 M 档上限，5 km² 掉到 26 锚点/km² | m5 `content_budget.md` §0b；本规划 72.5% 是荒野 | 只用建成区 1.124 km² 算密度（本规划每瓣预置 8–10 lot → 118–130 锚点）；荒野是"驾驶/风暴/地标"场景不是内容消耗区 | 参数化缩图：`R_PETAL 640→560`、`R_C3 960→820`、`WORLD.face 1140→980` → 3.02 km²，仍满足 3–5 下限；不改任何算法 |
| R2 | **雾不改 = 大地图白做**：现网 ρ=0.00475 → 500 m 只剩 9% 透过、1.1 km 全黑 | `environment.js:188`；§5.3 计算 | 改 0.00085（D50 815 m）；保留近场尘幕/粒子护住旧核观感 | 若内部试玩觉得"不够黄昏"，加 `r<300` 局部 ρ=0.0018 项，不动外环 |
| R3 | **地形/渲染撑不住**：均匀 1.07 m 的 4 km² 是 3.49M 顶点/279 MB（m13 算） | m13 §3.1 | 必须走 m13 KERNEL（128/256/512 LOD）；切片阶段先在 6 块上跑通 | 切片若 kernel 未 ready：先用固定 6 块 2.14 m（87.8k 顶点）；G1 必需 kernel，否则 Gate 不过 |
| R4 | **导航/雷达/地图在旧实现上崩**：guidance 若直改半径 = 5.3M 格/64 MB；radar 底图 >140 m 出画；chart 1024 需 1M 次 heightAt | `guidance.js:8-10`；`radar.js:48,133-139`；`chart.js:28-30,46` | roadNav 道路图（1,100 节点）+ radar 向量 + chart GS 512 从常驻 surface 读 | 切片只需 N 路线（导航图子集），但 radar/chart 的"局部/全图"渲染必须先换，否则 G0 就露馅 |
| R5 | **旧内容回归**：改 RIM/雾/边界可能弄坏 1.4 主线 6 桩 280 s、3 计时赛、旧存档 | `expedition.js:26`；`main.js:1780`；`tools/sol/drive.mjs` | 旧核零坐标改动；所有改法向后兼容（§7.4）；每 Phase 跑旧 5 条 sol 脚本 | 若回归失败：把 `WORLD` 做到 feature flag，切片期默认仍用 `RIM.face` 跑旧主线；但切片路径用新的 |
| R6 | **旧 3 地标在 C1 路面里**：r=178.19 距 C1 中心线 3.19 m，`frontierRoute=1.0`，碰撞盘 r=6–8 | `frontierPlan.js:13-17`；`outerTerrain.js:22-32`；§7.6-1 | 加 3 条 r=193 C 级港湾（181.9 m）；不移动坐标、不改 bitmask | 若美术/关卡不接受港湾：退路是 C1 限速 10 m/s 保留"绕地标岛"，但验收要写"允许绕岛" |
| R7 | **环线空驶**：C3 6.03 km 一圈 274 s，只有 5 座外环地标 + 4 瓣；可能"又长又空" | §3.4；§4.3 | C3 任意点 400 m 内必有地标（实测 max 364 m）；5 条 D 支路提供"下路点"；m7 在外环布 8–12 个程序化合同锚点；沙暴事件作为动态内容 | Gate G2 检查"连续 20 s 无地标/事件"为 0；不达标就在两处空弧补 2 座地标（L21/L22，预算已留） |
| R8 | **星门/坡道几何与物理不一致**：旧 `rimWall` 岩壁坡度 50–70°，车能爬（物理只按坡度投影减速）；门切不干净会"翻墙"或"卡门" | `height.js:281-345`；`physics.js:188-205`（坡度投影） | 门内 `gateMask=0` + 门侧盘过滤（240 盘）；门口 ±22 m 坡度 ≤8°；38 m/s 撞界与沿门边斜撞测试纳入 G0 | 若门边仍能爬：把门侧 2 枚盘外移 2 m，或加 `surfaceSlope>0.55` 推回（`main.js:1785` 已有 slope 判定） |
| R9 | **碰撞盘爆炸**：世界边界若照 RIM 做 1,331 枚盘，每子步 120 Hz×3 pass 全扫 | m13 §3.4；`physics.js:249-268` | 边界用解析守卫（复用 `physics.js:289-296`，0 盘）；旧环 240 盘；32 m 空间哈希 | 若临时未做哈希：先限制 `colliders` 只传 active 25 块 + rim 240，按数组过滤也比全量好 |
| R10 | **chunk 切换接缝/轮子掉 LOD**：`surfaceAt` 若读到 LOD1/2 网格，轮子会"浮/陷" | m13 §3.2 警戒（轮子永不在 LOD2）；`height.js:724` | 物理只读 LOD0 3×3 的 `surface`；未常驻回退 `heightAt`；接缝 6 m 裙边 + 8 点 `__RSB.ground` ≤0.02 m 验收 | 若 LOD0 3×3 覆盖 384 m 不够高速（38 m/s 时 10 s 跨 380 m）：预取提前 150 m（m13 规则）或临时 LOD0 改 2×2（256 m，三角 4×） |
| R11 | **风暴尺度错**：`SPAWN 320 / SLAB 260` 是按 300 m 岛写的；1.14 km 下墙会在地图内凭空出现 | `storm.js:23-28` | 交给 m6：SPAWN≥1300、SLAB≈600、穿城 90–120 s；本规划只给 WORLD 输入 | 切片不跑全图风暴：用现有 `storm.arm` 在 N 瓣局部触发（1.4 已验证机制） |
| R12 | **美术/资产速度跟不上**：新增 17 地标 + 6 hub + 3 地貌 kit，m14 估算 150–250 GLB 才够 3A 密度 | m14 报告；`public/assets` 现 51 GLB/86.8 MB | 本规划 12 座瓣内地标里 3 座直接复用现有 GLB（`gantry_service`/`solar_array`/`greenhouse`）+1 座地形体（尾矿坝），5 座外环地标 2 座是地形体（拱门/镜湖）；6 hub 复用 6 个既有建筑 kit | 切片只做 HN + L04/L05：L04 用 `comm_dish` 阵列拼、L05 用 `beacon_kit` 改；0 新 GLB 也能过 G0 |
| R13 | **存档/传送索引回归**：`GRID_COUNT`、`teleports`、`rsb.landmarks.v1`、pose 校验都是旧值 | `main.js:90,199`；`expedition.js:26`；`frontier.js:16` | 追加不插队；v3 读 v2；位掩码旧 3 位不动；`world-plan-probe` 断言旧常量值哈希 | 若 v3 迁移出问题：v3 只写新 key `rsb.sol.v3`，v2 原样保留只读 |
| R14 | **文档/注释误导**：`height.js:300` 注释 "110..115"、README "250×250 段"、VERIFICATION 的旧采样坐标 | §7.6-7 | 验收只读 `src` 常量与实跑；本报告每个数字带行号/脚本 | 主协调者合并时把相关注释一并修正或标注 "(legacy)" |
| R15 | **15 分钟切片被大地图拖死**：切片若先接全图流式/3 地貌/6 hub，2 周做不完 | m1 方向 14 要求 2 周切片；m13 同结论 | Phase 0 严格只做 N 瓣 6 块 + 1 hub + 2 地标；kernel/全图流式放 Phase 1；旧核 mesh 保留 | 若 2 周不够：砍 W-06 的 chart 全量重绘，只保留 teleport/地图指针（punt 到 Phase 1），只用 radar 向量 + 路标 |

---

## 10. 交接接口（给其他方向成员）

- **给 m1（方向 14 切片）**：切片区块 = N 瓣（§8.1）；可用数据：`PETALS[0]`（entry 0,−594；ringIn 0,−510；landmarks L04/L05）、`GATES[0]`（0,−247，开口 56 m）、`HUBS[0]`；路线 577 m/34 s；新增 6 块 c31 c32 c41 c42 c51 c52；推荐 beat：0:00 出生→0:45 C1 北站→1:30 北星门（过门剪影）→3:00 HN→4:30 风暴预警→6:00 L04 扫描→8:00 L05 深空钟→10:00 合同送达→12:00 回程→15:00 回 HN。
- **给 m2（City Pulse）**：每瓣 1 个 `PETALS[i].reactor` 坐标（r_local 158、θ+45°，已验不在路上）；6 hub entry 是"信任/交互"触发点；`WORLD` 的 3 地貌可做环境压力系数（dune→水/电耗，rift→热/尘，playa→氧/风）；world chunk `c{ix}{iz}` 可当"街区状态机"的空间单元（77 块，but 建议一级节点用 7 城区 + 6 hub，二级用 25 活动块）。
- **给 m5（内容体量）**：面积 4.083 km²、建成区 1.124 km²、道路 21.12 km、锚点容量 70 固定 + 48–60 lot = 118–130（配 131 目标）；hub→hub 50–87 s，core→hub 34–65 s，C3 一圈 274 s；每瓣 8–10 个合同锚点槽位。
- **给 m6（Living Storm）**：`WORLD.face=1140`；风暴 SPAWN ≥1300、SLAB_TAIL ≈600、穿城 90–120 s；`biomeAt` 给三地貌风暴强度系数接口（dune 0.9 / rift 0.7 / playa 1.15 可调）；C3 是"风暴外环"事件环（一圈 274 s）。
- **给 m7（合同生成）**：`LANDMARKS` 20 座带 `role`（scan/photo/job/resource）；`SITES` 4 + `PODS` 4 + `PETALS[i].reactor` 6 + `HUBS` 6 = 40 个非地标锚点；`contracts.js:26-63` 的模板池可直接换 `LANDMARKS.filter(...)`；每瓣 8–10 临街 lot 可作"取货点"。
- **给 m8（叙事）**：7 城区命名与主题（§2.2）、6 hub 名（§2.4）、20 地标名中英（§4.1）、四星门对景（§5.2）可直接当章节标题/广播场景；旧核 6 街面 `FRONTAGES` 名在 `districts.js:7-14`。
- **给 m13（技术架构）**：完全对齐 `KERNEL` 128/256/512、≤64 chunk/≤500k verts/~35 draw、首帧 9 块 LOD0、ChunkManager 状态机与 `surfaceAt` 规则；本规划只加：内容块 256 m 的 77 块表、5×5 内容激活、边界解析守卫（复用 `physics.js:289-296`）、240 枚旧环盘 + sealCheck 分桶、roadNav 道路图。
- **给 m14（美术）**：6 hub 复用 `sol_districts.py` 的 6 个 kit（列在 §2.4）；地标 17 新里 4 复用既有 GLB（`gantry_service`、`greenhouse`、`solar_array`、`comm_dish` 阵列），3 个地形体（拱门/镜湖/尾矿坝）；每瓣 44×28 m hub footprint、地标 collider r 6–10 / top 10–30 m 是碰撞与比例约束。
- **给 m15（工具/QA）**：`world-plan-probe.mjs` 的断言清单（§8.4 0）与 `cdp-world-audit.mjs` 的 `WORLD TOUR VERDICT PASS` 判据（§8.3 G2）可直接进 CI；`__RSB.world()` 新钩子 schema（§8.4）；`tools/sol/*` 旧回归必须保持全绿。

---

## 11. 验算证据（本报告数字如何来）

本机无 Node（`node --version` 不存在），故用 Python 3.12 + numpy 做全部数值验算；脚本与输出在：
- `verify_plan.py`：以 `src/config.js` 的 `ISLAND/RIM/ZONES` 与 `frontierPlan.js` 的常量镜像为基线，生成 4 级道路清单、20 地标、3 地貌、6 瓣；输出地标净空、最近邻距、旧地标 `frontierRoute` 实测、道路分级长度。
- `final_metrics.py`：加入 Y 形分叉/落瓣环/支路/港湾/D 支路后重算：**A 10.92 km、B 4.08 km、C 5.59 km、D 0.54 km、合计 21.12 km**；道路图 Dijkstra 得 §3.4 时间矩阵（core→N 577 m/34.0 s；N↔NE 826 m/49 s；C1 68.7 s/C2 108.5 s/C3 274.2 s）。
- 网格采样（4 m 步长）：总 4.083 km²；旧核 0.2122；六瓣 0.9124（单瓣 0.1516–0.1521，重叠 0）；三地貌原始各 1.289/1.289/1.293，去瓣净 0.985/0.985/0.988；合计 4.084（舍入误差 0.01%）。
- 分块：9×9=81；四角 chunk 近角 (896,896) 距原点 1267 m > 1140 → 排除 4 块；**77 块**；以相机为中心的 256 m 块：≤330 m 最多 12、≤600 m 最多 26（相机在瓣中心/边界取最大）。
- 星门：`rimDiscs` 284 枚（`ceil(2π·243.6/5.4)`）→ 每门窗口 ±6.54° 剔除 11 枚 → 240 枚；首枚存活盘中心 7.61° → 弧 32.3 m → 几何半开口 28.7 m（总 57.4 m）。
- 雾：`D50=ln2/ρ`：ρ=0.00475→146 m；0.00085→815 m；0.0268→26 m；T(500)、T(1100) 见 §5.3 表。

**未验证/待办（诚实记账）**：① `worldPlan.draft.js` 仅做括号/结构静态检查，未在 Node 下执行（本机无 Node）；合并前请 `node --check src/world/worldPlan.js` 并跑 `tools/world-plan-probe.mjs`。② 地形坡度/视线只做了平面几何与解析估算（`heightAt` 的 3 地貌公式尚未写代码），Gate G1 的"可驾驶区坡度 ≤22°"需实跑 `heightAt` 采样。③ 帧率/draw 数字引用 m13 的实测预算，尚未在新地图上跑 `cdp-frame-cost`。④ 旧 3 地标"在 C1 路面内"是源码+解析路面的推导（`frontierRoute=1.0`），未做浏览器实驾复现；若与实机不符（例如另有碰撞/地形修正），以实机为准但港湾弧仍成立。

