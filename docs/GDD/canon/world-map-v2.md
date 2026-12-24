# 世界地图 v2 权威页（WP-03 · W0 裁决 D11 / D12 落地）

> 状态：**权威**。本页取代 `docs/GDD/06-world-map.md:221-246`（§3.4 行驶时间表）与 `:669`（§9 R1 的 980 m 朴素缩尺），并给出 D11（2AA face≤691.0 m 与 980 m 修复版）的最终口径。
> 依据：`docs/GDD/G0-A-PACK.md:80`（D11）、`:81`（D12）；B7 复核 `docs/g0a-refs/m15/REPORT.md:17-19`（F01/F02/F14）、`:125-150`（§2.6 修正表）、`:155-181`（§3 2AA 裁决）、`:248-258`（§5.1 F14 根因）；m16 `docs/GDD/15-risk-gates-redteam.md:6,29,197,446,471,495,599`、`docs/GDD/README.md:14,76,110`。
> 复算脚本：`docs/GDD/canon/final_metrics_fixed.py`（基线 `docs/GDD-refs/m12/final_metrics.py`，**原文件一字未改**：sha256 `1f777b26ec793e50e7d987095f61712f1c4ece320f01180fce1a1a9b75ca5d30`；`verify_plan.py` sha256 `76d4519f2d271399a8164573bdb066ba3686e33563b99df899a215705420e0ed`）；机读结果 `docs/GDD/canon/world-map-v2.json`（确定性、`sort_keys`、无时间戳）。
> 本页所有数字均可由脚本复跑；脚本内置自检：**legacy 图逐格等于 m12 旧表、修复图逐格等于 B7 `golden.json travel`**（容差 0.11，来自 m12 节点名 `.2f` 舍入 vs m15 `.3f`）。

---

## 0. 结论先行

### 0.1 D12：§3.4 行驶时间表 v2（已修 `c1_angles` 漏 4 个 E/W 连接角）

`docs/GDD-refs/m12/final_metrics.py:50-54` 只把 4 个**纵向**连接角（80.13/99.87/260.13/279.87）加进 C1 环，漏了 4 个**横向（E/W）**连接角 `9.87 / 170.13 / 189.87 / 350.13`；而 `docs/GDD-refs/m12/worldPlan.draft.js:102-105` 的 8 条连接道（`connN` 4 + `connE` 4）本来就把 `grid(±90,±30)` 接到这些 C1 节点 → 它们在旧图里是度为 1 的孤点，环线走不到 E/W 连接道。补 4 角后全表重算如下（全部 `core spawn` = 旧核格点 `(−30,−30)`，速度 A=22 / B=16 / C=10 / D=8 m/s）：

**① 旧核格点 → 各瓣 hub 前庭（entry）**（**权威值**；旧表 6 格中 4 格作废）

| 瓣 | 旧表 m/s（`docs/GDD/06-world-map.md:225-232`） | **v2 权威 m/s** | Δ（v2−旧表） | 旧表高估 |
|---|---:|---:|---:|---:|
| N 静默台地 | 577 / 34.0 | **577.1 / 34.0** | +0.1 / 0.0 | 0.0% |
| NE 机修谷 | 975 / 54.3 | **836.1 / 49.0** | −138.9 / −5.3 | **16.6%** |
| SE 东港 | 1,035 / 58.1 | **836.1 / 49.0** | −198.9 / −9.1 | **23.8%** |
| S 深井 | 637 / 37.8 | **637.1 / 37.8** | +0.1 / 0.0 | 0.0% |
| SW 霜谷 | 991 / 58.1 | **776.1 / 45.3** | −214.9 / −12.8 | **27.7%** |
| NW 花城 | 975 / 54.3 | **776.1 / 45.3** | −198.9 / −9.0 | **25.6%** |

**② 瓣 hub 之间（m / s，v2 权威）**（旧表 15 格中仅 NE↔SW、SE↔NW 两格作废）

| | N | NE | SE | S | SW | NW |
|---|---|---|---|---|---|---|
| N | — | 825.9/48.9 | 1223.9/67.0 | 1214.2/71.8 | 1223.9/67.0 | 825.9/48.9 |
| NE | 825.9/48.9 | — | 825.9/51.1 | 1223.9/67.0 | **1612.1/87.3** | 1223.9/69.2 |
| SE | 1223.9/67.0 | 825.9/51.1 | — | 825.9/48.9 | 1223.9/69.2 | **1612.1/87.3** |
| S | 1214.2/71.8 | 1223.9/67.0 | 825.9/48.9 | — | 825.9/48.9 | 1223.9/67.0 |
| SW | 1223.9/67.0 | **1612.1/87.3** | 1223.9/69.2 | 825.9/48.9 | — | 825.9/51.1 |
| NW | 825.9/48.9 | 1223.9/69.2 | **1612.1/87.3** | 1223.9/67.0 | 825.9/51.1 | — |

- 旧表 NE↔SW / SE↔NW 写 **1,622 m / 87 s** → v2 **1,612.1 m / 87.3 s**：旧表高估 **9.9 m（0.6%）**（旧表整数值 − v2 = 9.9；m12 脚本 `.2f` 旧图机读 1621.8，差 9.7 m 仅为角度格式化舍入；以 v2 为准）。其余 13 格与旧表差 ≤0.3 m / ≤0.2 s。

**③ 旧核 → C3 四方位（m / s）**（东/西两格作废）

| 方位 | 旧表 | **v2 权威** | Δ | 旧表高估 |
|---|---:|---:|---:|---:|
| N (0,−960) | 1,092 / 75.1 | **1091.5 / 75.1** | −0.5 / 0.0 | 0.0% |
| E (960,0) | 1,218 / 63.2 | **1003.1 / 49.8** | −214.9 / −13.4 | **21.4%** |
| S (0,960) | 1,152 / 78.8 | **1151.5 / 78.8** | −0.5 / 0.0 | 0.0% |
| W (−960,0) | 1,158 / 59.5 | **943.1 / 46.1** | −214.9 / −13.4 | **22.8%** |

**④ 环线一圈（与旧表一致，未受 F14 影响）**：C1 1,099.6 m / **68.7 s** @16；C2 2,387.6 m / **108.5 s** @22；C3 6,031.9 m / **274.2 s** @22；瓣环 816.8 m / **81.7 s** @10。

**⑤ 高估范围与门禁**：6 格高估 **139–215 m = 16.6–27.7%**（`overestimate_pct_range = [16.6, 27.7]`）；旧表下真实最短路线比表短 16.6–27.7%，超 G1「≤15% 偏差」门 → **不修表 G1 会误判失败**（`docs/g0a-refs/m15/REPORT.md:19`）。
**⑥ 真实出生点**：`src/config.js:73` `START.pos = [−22, −33.6, 0.6]`（平面 x,z = −22,−33.6），距代理格点 (−30,−30) 11.6 m（8.0 沿街 + 3.6 横移）；N 路线 **588.7 m / 34.7 s**，仍在 G0-a 577 m ±3% 门（≤594.3 m）内（`m15 REPORT:144` F10）。

### 0.2 D11：1.0 默认盘 P2AA — face ≤ 691.0 m + 3 城区坐标建议

- 边界推导：$\pi r^2 \le 1.5\ \mathrm{km}^2 \Rightarrow r \le \sqrt{1.5\times10^6/\pi} = \mathbf{690.988\ m}$（裁定四舍五入写作 **691.0 m**；严格用 690.988 m，691.0 m 对应 1.50005 km²，+0.0034%）。→ **face ≤ 691.0 m**。
- 对照：m12 `face=1140` → **4.0828 km² = 2.72× cap**（归 P3A/G2 后）；m12 R1 缩尺 `face=980` → **3.0172 km² = 2.01× cap**（仍不是 1.0）；旧核 face 240 = **0.1810 km²**（r=260 为 0.2124 km²）。
- **3 城区坐标建议（几何自洽，脚本校验 4/4 True）**：

| 区 | 圆心 (x,z) | 半径 | 内缘 r | 外缘 r | 面积 km² | 校验 |
|---|---|---:|---:|---:|---:|---|
| D0 旧核（1.4 原样） | (0, 0) | face 240 / rim 260 | — | 260 | 0.180956 | 不移动任何 1.4 坐标/存档键 |
| D1 新城区 A（东 / 0°） | **(465, 0)** | 200 | 265 | 665 | 0.125664 | 内缘离旧 rim 260 余 **5 m**；外缘距 face 余 **25.99 m** |
| D2 新城区 B（西 / 180°） | **(−465, 0)** | 200 | 265 | 665 | 0.125664 | 与 D1 镜像；中心距 930 m，净间隙 530 m |

  建成区合计 = 0.180956 + 2×0.125664 = **0.4323 km²**（cap 的 28.8%），其余 ≈1.07 km² 为连接荒野/缓冲。若用 r260 口径计 D0：0.4637 km²。
- **为什么不是 m12 的 r=220 瓣**：圆 (c, rp) 需同时满足 `c−rp ≥ 260` 且 `c+rp ≤ 690.988` → `rp ≤ min(c−260, 690.988−c)`，最优 `c=475.49, rp≤215.49`；**r=220 无解**（需 c≥480 且 c≤470.99）。B7 的 0.5165 km² 是 r260 核 0.2124 + 2×r220 瓣 0.3041（face 240 核口径则 0.4851），均 ≤1.5。备选贴近 220：`c=470, r=210` → 内缘 260、外缘 680、余 10.99 m、合计 0.4580 km²。
- **边界声明**：这是 **3 城区包络坐标建议**，不是可直接落地的完整世界图；道路/内容/流式须按 WP-09 重排。`4.083 km²` 与 `3.02 km²` 都不属 1.0 默认盘。

### 0.3 D11：980 m 修复版完整参数（B7 F02，仅作 WP-09 3 km² spike 起点）

| 项 | 值 | 说明 |
|---|---:|---|
| `WORLD.face` | **980** | 面积 **3.0172 km²**（仍为 1.5 的 2.01× → 不是 1.0 盘） |
| `R_PETAL` / 瓣半径 / `R_PETAL_LOOP` | **560** / 220 / 130 | 瓣内缘 340、外缘 780、瓣间隙 120 |
| `R_C2` | **310** | C2 环→瓣内缘净空 30；A 级 collar（+23.4）后 **+6.6 m**；collar 内缘 286.6 离旧核 260 余 26.6 m |
| `R_C3` | **820** | 离瓣外缘 40；collar 后 16.6；C3→face 带 160 |
| blade-in / blade-out | **120** / 130 | (560−130)−310=120；820−(560+130)=130 |
| hub entry r | 514 | 560−46 |
| 外环 5 地标 r | **940 / 910 / 945 / 900 / 945** | L16/L17/L18/L19/L20；D 支路 120/90/125/80/125 自 C3 起算；最大 945，距 face **余 35 m** |

外环地标坐标（同一方位角、半径改为上表 r）：

| 地标 | 方位 | r | (x, z) | D 支路 m | face 余量 m（含 collider r） |
|---|---:|---:|---|---:|---:|
| L16 RF-1 | 75° | 940 | (243.3, 908.0) | 120 | 40（32） |
| L17 RF-2 | 45° | 910 | (643.5, 643.5) | 90 | 70（60） |
| L18 DS-1 | 240° | 945 | (−472.5, −818.4) | 125 | 35（29） |
| L19 DS-2 | 300° | 900 | (450.0, −779.4) | 80 | 80（71） |
| L20 PL-1 | 180° | 945 | (−945.0, 0.0) | 125 | 35（25） |

- 980 修复版路网长度（同公式重算）：A 9,040.0 m / B 3,798.7 m / C 5,586.8 m / D 540.0 m，合计 **18.97 km**（仅供 WP-09 参考，未重排内容/锚点）。
- **朴素缩尺为什么不行**（`m15 REPORT:18`、`golden.scale_2aa.scaled`）：只把 `R_PETAL 560 / R_C3 820 / face 980` 改掉 → C2=380 穿入六瓣 40 m（A 级 collar 侵入 16.6 m）、blade-in 只剩 50 m、5 座外环地标 r=1040–1085 全部越出 face 980（越界 60–105 m）。**不得直接使用 m12 R1 的三个常量**（`docs/GDD/06-world-map.md:669` 为历史文本）。
- **诚实边界**：修复版只是算术自洽（`m15 REPORT:282`），不是完整排布；地貌、内容块、锚点、路网需重新生成后再验收。

---

## 1. 依据、影响文件与未改动声明

| 事项 | file:line | 作用 |
|---|---|---|
| W0 裁决 D11 | `docs/GDD/G0-A-PACK.md:80` | 1.0 按 m16：face≤691 m；4.083 km² 归 P3A/G2 后；980 m 用 B7 修复版 |
| W0 裁决 D12 | `docs/GDD/G0-A-PACK.md:81` | 修 `docs/GDD-refs/m12/final_metrics.py:50-54` 补 4 角并重发 §3.4 表 |
| B7 F01/F02/F14 | `docs/g0a-refs/m15/REPORT.md:17-19` | 冲突结论 + 修复建议（golden 机器可读） |
| B7 §2.6 修正表 | `docs/g0a-refs/m15/REPORT.md:125-150` | 独立图 Dijkstra 结果（本页 v2 逐格对齐） |
| B7 §3 2AA 裁决 | `docs/g0a-refs/m15/REPORT.md:155-181` | face 690.99 推导 + 修复版参数 |
| B7 §5.1 F14 根因 | `docs/g0a-refs/m15/REPORT.md:248-258` | 4 个漏角 + core→NW 示例路径 |
| B7 golden | `docs/g0a-refs/m15/golden.json` `travel` / `scale_2aa` / `findings` | 自检基准 |
| m12 旧脚本（未改） | `docs/GDD-refs/m12/final_metrics.py:50-54`（bug）、`verify_plan.py` | 基线 |
| m12 旧 §3.4（历史） | `docs/GDD/06-world-map.md:221-246` | 被本页取代（不改原行，保锚点） |
| m12 面积表 | `docs/GDD/06-world-map.md:64-76` | 4.083 km² / 旧核 0.2122 / 六瓣 0.9124 |
| m12 R1 缩尺（历史） | `docs/GDD/06-world-map.md:669` | 朴素 980 缩尺无效，见本页 §0.3 |
| 8 条连接道 | `docs/GDD-refs/m12/worldPlan.draft.js:102-105` | `connN`×4 + `connE`×4（F14 的图依据） |
| 真实出生点 | `src/config.js:73` | `START = [-22, -33.6]` |
| m16 P2AA 约束 | `docs/GDD/15-risk-gates-redteam.md:6,29,197,446,471,495,599`；`docs/GDD/README.md:14,76,110` | 3 城区 ≤1.5 km² |
| m16 对照 | `docs/GDD-refs/m16/RISK-REGISTER-3A.md:446` | 1.4 老城 0.181 km² 作中央区 + 2 区 |

**不改动声明**：`docs/GDD-refs/m12/final_metrics.py`、`verify_plan.py`、`worldPlan.draft.js` 与 `docs/GDD/06-world-map.md` 均**保持原样**（历史章节与黄金快照锚点不动）。本页 + `final_metrics_fixed.py` + `world-map-v2.json` 是本轮新增的权威落点。m12 旧表若要读，请视为历史；引用 §3.4 数值时一律引本页。

---

## 2. `c1_angles` 修复（D12 / B7 F14）精确说明

原 `docs/GDD-refs/m12/final_metrics.py:50-54`：

```python
c1_angles=set([270,0,90,180])
for s in (-1,1):
    for sy in (-1,1): c1_angles.add(math.degrees(math.atan2(sy*INTERCHANGE,s*30))%360)
for a in (-90,0,90,180):
    for d in (-8,8): c1_angles.add((a+d)%360)
```

- 已含：`0/90/180/270`（四站）、`80.13/99.87/260.13/279.87`（4 纵向连接：`atan2(±172.409, ±30)`）、`8/82/98/172/188/262/278/352`（4 门 ±8° 分叉）。
- **漏掉**：4 个 E/W（横向）连接端点 `atan2(±30, ±172.409) % 360 =` **`9.87 / 170.13 / 189.87 / 350.13`**。图里 `ae(f'grid({sx*90},{sy*30})', c1(atan2(sy*30, sx*INTERCHANGE)), INTERCHANGE-90, 'B')` 早已建边，但这 4 个节点不在 `c1_angles` 里 → 不在 C1 环弧上，从环线到不了它们（度为 1）。
- 修复（`final_metrics_fixed.py` 的 `build_graph`，`fix_connectors=True`）：

```python
if fix_connectors:
    for sx in (-1, 1):
        for sy in (-1, 1):
            c1_angles.add(math.degrees(math.atan2(sy * 30, sx * INTERCHANGE)) % 360)
```

- 效果（例，B7 §5.1）：core→NW 走 `grid(−30,−30)→grid(−90,−30) 60 B → C1@189.87 82.4 B → C1@188 5.7 B → G180 40.0 B → C2@180 175 A → C2@210 199.0 A → NW-in 130 B → hub 84 C = 776.07 m / 45.3 s`，不再绕 C2 60° 弧（旧表 975 m / 54.3 s）。
- 为何 N/S 与多数 hub↔hub 不变：它们走 N/S 门方向或瓣轴/瓣环，最短路上不需要 E/W 横向连接道（与 B7 结论一致）。
- 节点角命名沿用 m12 的 `.2f` 格式（`C1@a:.2f`）；与 m15 独立脚本 `.3f` 的差异 ≤0.1 m，已在自检容差内。

---

## 3. §3.4 全表重算结果（v2 权威，含 JSON 字段）

`world-map-v2.json` 结构（节选）：
- `travel.legacy_bug`：按原 m12 图（漏 4 角）重算，逐格等于 `docs/GDD-refs/m12/metrics.txt:76-98` 的旧表。
- `travel.fixed`：修 4 角后的全表（core_to_hub 6 格、hub_pairs 15 格、core_to_c3 4 格、ring_laps 4 条）。
- `travel.annotated`：每格 `reported_m/s`（旧表）、`delta_m/s`（v2−旧表）、`legacy_dist_m`、`overestimate_pct`；`changed_cells` 8 条（6 格 16.6–27.7% + 2 格 0.6%）；`overestimate_pct_range=[16.6,27.7]`（scope 仅 core→hub + core→C3 6 格）；`hub_pair_overestimate_pct=[0.6,0.6]`。
- `travel.spawn_proxy`：`table_proxy=[-30,-30]`、`config_START=[-22,-33.6]`、`off_road_extra_m=11.6`、`n_dist_m=588.7`、`n_time_s=34.7`、`gate_577_pct3_upper_m=594.3`、`within_gate=true`。
- `road_inventory`：A 10,919.5 m / B 4,078.7 m / C 5,586.8 m / D 540.0 m，总 **21,124.9 m（21.12 km）**；铺装 196,550 / 48,944 / 44,694 / 3,240 m²（合计 293,429 m²）——与 m12 §3.2 逐项一致（`docs/GDD/06-world-map.md:188-208`）。

> 注：B7 `docs/g0a-refs/m15/REPORT.md:135` 表内 SW 写 776.0，而 `golden.json travel.core_to_hub.SW.dist_m = 776.1`，本脚本复算 **776.1**（差 0.1 m 为打印舍入）；以 776.1 为准。

---

## 4. 2AA 1.0 默认盘推导（D11 / F01）

- 约束：m16 P2AA = **3 城区 ≤1.5 km²**（`docs/GDD/15-risk-gates-redteam.md:6,197,446,599`）。
- 圆盘 face：$A=\pi r^2$，$r_{\max}=\sqrt{1.5\times10^6/\pi}=690.9883\ \mathrm{m}$（即 **690.9883 m**）。裁定口径 **face ≤ 691.0 m**（`docs/GDD/G0-A-PACK.md:80`、`m15 REPORT:179`）；691.0 m 圆盘 = 1.500051 km²（较 1.5 多 50.8 m² = +0.0034%，可忽略；严格验收用 690.988 m）。
- 对照表（`scale_2aa.reference_areas_km2`）：

| 方案 | face | 面积 km² | 相对 1.5 km² |
|---|---:|---:|---:|
| m12 3A 目标 | 1140 | 4.0828 | 2.72×（P3A/G2 后） |
| m12 R1 朴素缩尺（作废） | 980 | 3.0172 | 2.01×（仍超 1.0） |
| **1.0 P2AA 上限** | **≤690.988（裁定 691.0）** | **≤1.5** | 1.00× |
| 旧核 face 240（m16 口径 0.181） | 240 | 0.1810 | — |
| 旧核 r260（含环坑沙垣） | 260 | 0.2124 | — |
| 单瓣 r=220（m12 模板） | — | 0.1521 | — |
| B7 0.5165（r260 核 + 2×r220 瓣） | — | 0.5165 | 34.4% of cap |

- **3 城区拟合约束**（`scale_2aa.petal_fit_feasibility`）：新城区 (c, rp) 要 `c−rp ≥ 260`（不压旧环坑）且 `c+rp ≤ 690.988`（不出 face）→ `rp ≤ min(c−260, 690.988−c)`。最优 `c = 475.49`、`rp ≤ 215.49`；**m12 的 r=220 瓣在 face 691 内无解**（需 c≥480 且 c≤470.99）。故给出上表 §0.2 的 `c=465 / rp=200` 推荐（5 m 旧 rim 余量 + 25.99 m face 余量），备选 `c=470 / rp=210`（0 m / 10.99 m 余量，0.4580 km²）。
- 验收自检（脚本 `three_district_suggestion.checks`）：`fits_face=true`、`no_core_rim_overlap=true`、`districts_disjoint=true`、`built_le_cap=true`。

---

## 5. 980 m 修复版参数（D11 / F02，仅 WP-09 3 km² spike）

见 §0.3 表与 `world-map-v2.json` 的 `repaired_980`（含 `changed_constants` / `unchanged_constants` / `derived` / `outer_landmarks` / `road_inventory`）。

**要点复核（必须全部为真才能当 spike 起点）**：
- `blade_in_m = 120`（旧朴素缩尺 50）
- `c2_collar_clear_m = +6.6`（`(560−220)−(310+23.4)`；旧 C2=380 时 −16.6 穿瓣）
- `c2_petal_clear_m = 30.0`、`c2_collar_core_clear_m = 26.6`
- `c3_margin_to_petal_outer_m = 40.0`、`c3_collar_clear_m = 16.6`、`c3_to_face_band_m = 160.0`
- `max_outer_landmark_r = 945`、`outer_margin_to_face_m = 35.0`、`outer_landmarks_all_inside = true`（含 collider r 最小余量 25 m @L20）
- 面积 `3.0172 km²`、相对 cap `2.01×` → **不是 1.0 默认盘**，仅 `4.083 km²` 的 3 km² 剪裁版/流式 spike（WP-09），先过 m13 Kernel 与预算再谈。

**不变常量**：RING 175、瓣半径 220、瓣环 130、hub 支路 84、CHUNK 256、星门合流 r=205（POD/SITES/ZONES 全不改）。
**需重排**：内容块（9×9 网格按 980 重算，块数待 WP-09 重新生成）、地貌、锚点、hub/地标布点——本页只给几何参数，不给完整排布。

---

## 6. 作废 / 替代清单（引用时照此执行）

| 旧引用 | 旧值 | 替代（本页 v2） |
|---|---|---|
| `docs/GDD/06-world-map.md:225-232` core→hub NE | 975 m / 54.3 s | **836.1 m / 49.0 s** |
| 同上 SE | 1,035 m / 58.1 s | **836.1 m / 49.0 s** |
| 同上 SW | 991 m / 58.1 s | **776.1 m / 45.3 s** |
| 同上 NW | 975 m / 54.3 s | **776.1 m / 45.3 s** |
| 同上 N / S | 577/34.0、637/37.8 | 577.1/34.0、637.1/37.8（仅 0.1 m 舍入，数值不变） |
| `docs/GDD/06-world-map.md:236-243` hub↔hub NE↔SW / SE↔NW | 1,622 m / 87 s | **1,612.1 m / 87.3 s** |
| `docs/GDD/06-world-map.md:245` core→C3 E / W | 1,218/63.2、1,158/59.5 | **1003.1/49.8、943.1/46.1** |
| `docs/GDD/06-world-map.md:245` core→C3 N / S | 1,092/75.1、1,152/78.8 | 1091.5/75.1、1151.5/78.8（0.5 m 舍入） |
| `docs/GDD/06-world-map.md:669` 980 m 缩尺三常量 | R_PETAL 560 / C3 820 / face 980 | **不可直接用**；用 §0.3 修复版（C2=310、地标 940/910/945/900/945 等） |
| 4.083 km² 当 1.0 盘 | — | **P3A / G2 后**；1.0 用 §0.2 face≤691.0 m |

其余 m12 数字（路网 21.12 km、面积 4.083 km²、雾、分块、星门、地标净空等）不在 D11/D12 范围内，仍以 `docs/GDD/06-world-map.md` 与 `docs/g0a-refs/m15/REPORT.md` 为准（B7 的 F03–F16 中低危项由后续 W1 处理，本页未改）。

---

## 7. 复跑验证

```bash
# cwd = 仓库根（或任意目录，脚本按自身位置写 JSON）
python3 docs/GDD/canon/final_metrics_fixed.py
# 末行应为：SELFTEST PASS: legacy == m12 table, fixed == B7 golden, 6 cells 16.6-27.7%
# 输出 JSON：docs/GDD/canon/world-map-v2.json

# 只校验不写文件（dry run）
python3 docs/GDD/canon/final_metrics_fixed.py --no-write

# 确定性：两次运行 JSON 字节相同（临时文件放 .scratch/，不提交）
mkdir -p .scratch
python3 docs/GDD/canon/final_metrics_fixed.py --out .scratch/wmv2-a.json
python3 docs/GDD/canon/final_metrics_fixed.py --out .scratch/wmv2-b.json
cmp .scratch/wmv2-a.json .scratch/wmv2-b.json && echo DETERMINISTIC
```

脚本自检覆盖：
1. `legacy`（不补 4 角）逐格等于 m12 旧表（`REPORTED_CORE_HUB/HUB_PAIRS/C3/RING_LAPS`）；
2. `fixed`（补 4 角）逐格等于 B7 `golden.json travel`（容差 0.11 m / 0.11 s）；
3. 变化格恰为 4 core→hub + 2 core→C3 + 2 hub↔hub；6 格高估范围落在 `[16.6, 27.7]`。

依赖：仅标准库（`math/heapq/json/argparse/pathlib`），无 numpy、无 node、无网络。

---

## 8. 未验证项 / 诚实记账

1. **无 node / Chromium**：`worldPlan.draft.js` 与任何 JS 未在本轮执行；本页全部为 Python 几何/图算术（与 m12/m15 同一口径）。
2. **691 与 980 均为几何/算术结果**：3 城区坐标建议未做道路网、地形、碰撞、内容块/锚点排布；980 修复版仅算术自洽（`m15 REPORT:282`），需 WP-09 流式 spike + 完整重排后再验收。
3. **真实出生点**：588.7 m / 34.7 s 按沿街 8.0 m + 横移 3.6 m 的代理估计（`m15 REPORT:144`）；未在 `heightAt`/实驾上验证（无 node）。
4. **B7 其余中低危项**（F03–F13/F15/F16，如 F04 `roadField` PAD_PRE、F05 chunk 表、F06 相机块 14/32、F07 D 支路净空等）不在 D11/D12 范围，本页未修、未重算；请勿把本页当作对 06-world-map.md 全章的替代。
5. **691.0 m 取整**：π·691² = 1.500051 km²，比 1.5 km² 多 50.8 m²（+0.0034%）。若验收严格要求 ≤1.500000 km²，请用 **690.988 m** 而非 691.0。
6. 脚本对 `C1` 节点名沿用 m12 `.2f` 舍入；与 B7 `.3f` 独立图的单元格差 ≤0.1 m（自检容差覆盖），不改变任何结论。

---

*生成：WP-03（swarm smy1pw9gt / member m3）。本页与 `final_metrics_fixed.py` / `world-map-v2.json` 同目录；如需引用请给出完整相对路径 `docs/GDD/canon/world-map-v2.md`。*
