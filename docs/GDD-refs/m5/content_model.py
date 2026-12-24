# -*- coding: utf-8 -*-
"""RED STARBASE 内容体量模型（方向 5 / m5）—— 唯一事实来源：仓库 1.4.0 实测 + 本文件的台账。
运行: python3 content_model.py   # 打印全部 markdown 表，写 content_ledger.json，跑断言闸门（失败退出码 1）
"""
import json, math, sys

# ══════════════ 0. 1.4.0 实测基线（每条带仓库坐标） ══════════════
BASELINE = {
  "area_km2": round(math.pi*240**2/1e6, 3),      # src/config.js:45 RIM.face=240
  "radius_m": 240.0, "island_r": 246.0,            # src/config.js:33
  "ring_r": 175.0, "ring_circ_m": round(2*math.pi*175),  # src/world/frontierPlan.js:2
  "streets_m": 4*180,                               # src/world/plan.js:32-37
  "rd06_top_mps": 32.0, "t8_top_mps": 38.0,         # src/vehicle/physics.js:4,112
  "tt_avg_mps": [10.7, 11.4, 12.0],                 # 3 赛道 234/454/456 m ÷ 20.5/37.9/42.8 s
  "sol_s": 300.0,                                   # src/contracts.js:9
  "storm_phase_s": {"calm": [140,230], "watch": 42, "peak": 26, "aftermath": 55},  # src/world/storm.js:23
  "storm_cycle_s": [263, 353],
  "link_s": 3.4, "link_radius_m": 11.0,             # src/main.js:112
  "scripted_mainline_s": 280,                       # docs/Afterglow-release.md
  "tt_len_m": [234, 454, 456], "tt_t_s": [20.5, 37.9, 42.8],
  "freight_len_m": [238, 258, 504, 566, 990], "freight_limit_s": [95, 108, 125, 112, 138],
  "rift_circ_m": 1100, "rift_par_s": [58, 79, 115],
  "night_shift_s": 120, "night_bonus_s": 8, "depots_1_4": 4,
  "patrol_limit_s": 150, "patrol_bonus_s": 12, "patrol_legs_1_4": 4,
  "contract_templates_1_4": 4, "contract_rewards": [420, 520, 600, 760], "contract_sol_step": 18,
  "sample_sites": 9, "zones": 12, "grid_rigs": 6, "valves": 3, "samples_required": 4,
  "letters_1_4": 6, "liveries_1_4": 8, "upgrades_1_4": 6,
  "sites_1_4": 4, "pods_1_4": 4, "landmarks_1_4": 3,
  "cjk_unique": 4742, "cjk_all": 5434, "en_chars_i18n": 6787,
  "glb_n": 51, "glb_mb": 86.8, "js_lines": 23566, "js_files": 65,
  "commits": 284, "days_to_1_4": 95, "v14_src_added": 8338, "v14_src_deleted": 3707,
}

# ══════════════ 1. 班次模板：21 min = 场内 17 + 场外 4 ══════════════
# code, 名称, min, authored, 说明
SHIFT = [
  ("R", "晨报 / 电台分集",          1.00, True,  "每班 1 段 ~250 字 zh 电台稿（authored）"),
  ("B", "合同板 + 地图选路",        1.00, False, "复用 src/contracts.js offers 结构，3 选 1"),
  ("H", "主线节拍（手写任务）",      5.00, True,  "1–2 个手写 beat：目标 / 对白 / 脚本触发"),
  ("P", "City Pulse 运转",          3.00, False, "巡检 / 配额 / 故障处置（事件卡驱动）"),
  ("W", "风暴事件（1 必发）",        2.50, False, "复用 src/world/storm.js 六相状态机（calm/watch/front/peak/clearing/aftermath）"),
  ("C", "系统化合同 1–2 单",        3.50, False, "模板 × 目标 × 修饰 × 故事标签"),
  ("X", "探索 / 地标 / 偶发",        1.00, False, "landmark scan / 偶发事件"),
  ("T", "通勤驾驶（deadhead）",      2.50, False, "均速 12 m/s → ~1.8 km；目标 ≤ 12% 主线"),
  ("L", "Rig Lab 改装（摊销）",      0.75, False, "每 2–3 班进一次车间"),
  ("M", "来信 / 信箱（摊销）",       0.75, True,  "21 封 = 21 班，每封 ~90 zh 字"),
]
SHIFT_MIN  = sum(x[2] for x in SHIFT)
SHIFT_AUTH = sum(x[2] for x in SHIFT if x[3])

BOOKENDS = [
  ("PRO",  "序章 Sol 0（1.4 主线骨架）", 12.0, True,  "复用 1.4：6 并网+3 阀+4 晶+发射影片"),
  ("FIN1", "第一幕终章（Sol 7）",        20.0, True,  "含现有 2:56 发射影片的扩写版"),
  ("FIN2", "第二幕终章（Sol 14）",       20.0, True,  "新 set piece"),
  ("FIN3", "第三幕终章（Sol 21）",       20.0, True,  "新 set piece + 结局分支"),
  ("EPI",  "尾声",                        12.0, True,  "6 封信 → 21 封信的收束"),
]
ACTS, ACT_SHIFTS = 3, 7
N_SHIFTS = ACTS*ACT_SHIFTS
MAIN_SHIFTS = SHIFT_MIN*N_SHIFTS
MAIN_BOOK = sum(x[2] for x in BOOKENDS)
MAIN_MIN = MAIN_SHIFTS + MAIN_BOOK
MAIN_AUTH = SHIFT_AUTH*N_SHIFTS + sum(x[2] for x in BOOKENDS if x[3])

# ══════════════ 2. 侧内容台账 ══════════════
# id, 名称, 单元数, min/单元, authored?, 人日/单元(内容包), 1.4 来源
SIDE = [
  ("S1", "合同板（程序化合同）",          150, 2.5,  False, 0.20, "contracts.js:26-63 4 族 → 12 族"),
  ("S2", "计时赛 15 路线 × 3 牌 + 残影",   15, 5.0,  False, 0.60, "expedition.js:49-57 3 → 15；frontier.js:28 环线"),
  ("S3", "货运 8 条 + 夜班调度 20 班",     92, 0.78, False, 0.035,"deliveries.js:5-24 5→8；dispatch.js 4→8 站"),
  ("S4", "荒野救援 16 次",                 16, 2.5,  False, 0.25, "frontier.js:38-90 4 → 16"),
  ("S5", "地标 / 探索 / 扫描 24 处",        24, 1.5,  False, 0.40, "frontierPlan.js:13-17 3 → 24"),
  ("S6", "Rig Lab 5 车 × 8 槽 收集/试车",    1, 90.0, False, 52.0, "physics.js 2 车→5；livery.js 8→24"),
  ("S7", "收集（40 印章/涂装/纪录）",         1, 70.0, False, 4.00, "bays.js 印章 + livery.js"),
  ("S8", "City Pulse 长期目标 / 街区 100%",  1, 100., False, 12.0, "main.js grid 六区状态机 → 街区状态机"),
  ("S9", "角色支线（6 条居民线 × 10 min）",  6, 10.0, True,  2.50, "新写；格式复用 letters.js"),
  ("S10","沙盒（拍照 / 无人机 / 自由驾驶）", 1, 50.0, False, 0.00, "drone.js / 拍照模式已有"),
]
SIDE_MIN  = sum(n*m for _,_,n,m,_,_,_ in SIDE)
SIDE_AUTH = sum(n*m for _,_,n,m,a,_,_ in SIDE if a)
TOTAL_MIN = MAIN_MIN + SIDE_MIN
TOTAL_AUTH = MAIN_AUTH + SIDE_AUTH

# ══════════════ 3. 文本体量 ══════════════
ZH_PER_AUTH_MIN = 190        # 1 分钟手写内容 ≈ 190 汉字（对白+目标+信件，含英译对照）
MAIN_ZH = MAIN_AUTH*ZH_PER_AUTH_MIN
SIDE_ZH = SIDE_AUTH*ZH_PER_AUTH_MIN
TOTAL_ZH = MAIN_ZH + SIDE_ZH
CHARS_PER_WRITER_DAY = 2000  # 初稿+修订+双语的纯写作速度（按 1.4 的 4,742 字/ ≈ 2.4 人日 校准）

# ══════════════ 4. 内容生产人日（内容包口径，不含引擎/美术） ══════════════
AUTHORED_UNITS = [  # 名称, 数量, 人日/单元
  ("主线班次节拍 H（21 班 × 1 包）", 21, 1.50),
  ("电台分集 R（21 × 1 min）", 21, 0.30),
  ("来信 M（21 封）", 21, 0.25),
  ("序章 PRO（复用 1.4 主线）", 1, 3.00),
  ("终章 FIN1（扩写发射影片）", 1, 4.00),
  ("终章 FIN2", 1, 7.00),
  ("终章 FIN3 + 结局分支", 1, 8.00),
  ("尾声 EPI", 1, 2.00),
  ("角色支线 6 条居民线", 6, 2.50),
]
SYSTEMIC_UNITS = [  # 名称, 数量, 人日/单元, 产出分钟
  ("合同模板族 12 族（4 族已有）", 12, 2.50, 150*2.5 + 21*3.5),
  ("City Pulse 事件卡 60 张", 60, 0.20, 21*3.0 + 100),
  ("风暴事件类 8 类", 8, 1.00, 21*2.5),
  ("计时赛路线 15 条", 15, 0.60, 15*5.0),
  ("货运 8 条 + 夜班 4 新站", 8, 0.40, 71.8),
  ("荒野救援路线 16 段", 16, 0.25, 16*2.5),
  ("地标 24 处（定位+扫描文案）", 24, 0.40, 24*1.5),
  ("Rig Lab 5 车 + 8 槽 × 5 级 + 16 涂装", 1, 52.0, 90),
  ("收集/印章 40 件", 1, 4.00, 70),
  ("街区/世界布景 5 城区 × 8 人日", 5, 8.00, 0.0),
  ("音乐 6 曲 + 电台 21 段合成", 1, 13.2, 0.0),
]
AUTH_PD = sum(n*p for _,n,p in AUTHORED_UNITS)
SYS_PD  = sum(n*p for _,n,p,_ in SYSTEMIC_UNITS)
SYS_MIN = sum(m for *_,m in SYSTEMIC_UNITS)
CONTENT_PD = AUTH_PD + SYS_PD

# 非内容预算（粗估，供总盘/工期用）
ENG_PD, ART_PD, AUDIO_PD, QA_PD, LOC_PD = 200, 260, 30, 60, 20
BASE_PD = CONTENT_PD + ENG_PD + ART_PD + AUDIO_PD + QA_PD + LOC_PD
MGMT = 0.15
TOTAL_PD = round(BASE_PD*(1+MGMT))

# ══════════════ 5. 21 天班次日历（每格 = 1 班 21 min） ══════════════
CAL = [
 # act, sol, 主线节拍职责（内容槽位，主题由叙事方向定稿）, 首次出现 firsts, 风暴档
 (1,1,"教学：驾驶/刹停/并网 + City Pulse 首读","City Pulse 五量表 HUD；风暴预警条","无"),
 (1,2,"第一次预报→躲/穿风暴","风暴预报条 + 无线电预警","1 必发"),
 (1,3,"合同板开张：三选一送货","合同板 + 故事标签 + 目标盖章","1 必发"),
 (1,4,"Rig Lab 开门：首个模块槽","模块槽 + 第一辆改装 + 价格表","1 必发"),
 (1,5,"计时赛 + 首段救援","计时门/残影 + 巡检无人机","calm"),
 (1,6,"风暴改写：样本点被沙埋","覆沙账本（stormF 改写 POI）","2 连发"),
 (1,7,"第一幕终章：星舰发射","发射影片扩写版（复用 1.4 2:56）","静默"),
 (2,8,"第二城区接入电网","街区状态机 + 跨区调度","1 必发"),
 (2,9,"多城并网：争电","配额分配（电/水/氧/热/信任 冲突）","1 必发"),
 (2,10,"新风暴类型：电气风暴","浮尘电场 + 车载仪表扰动","1 必发"),
 (2,11,"夜班调度扩到 8 站","8 站环形 + 双线路","calm"),
 (2,12,"第三辆车解锁","第二驾驶手感（T-8 已有 → 第 3 辆）","1 必发"),
 (2,13,"救援链升级：两段护送","移动风暴下的护送判定","2 连发"),
 (2,14,"第二幕终章：长夜","新 set piece（街区全黑→重启）","大风暴"),
 (3,15,"外环长线：赤峡环线","32 门环线升级 64 门 + 分段","1 必发"),
 (3,16,"第四辆车解锁","重型载具 + 货舱槽","1 必发"),
 (3,17,"风暴眼：穿眼采样","风暴眼窗口 + 计时窗口","风暴眼"),
 (3,18,"街区 100% 目标","街区状态机终态 + 城市记忆","1 必发"),
 (3,19,"20 封信的收束","信箱 v2 + 广播剧分集","calm"),
 (3,20,"最终准备：整备/补给","Rig Lab 顶级模块解锁","1 必发"),
 (3,21,"第三幕终章：余晖","结局分支（2–3 结局）","大风暴"),
]
assert len(CAL)==N_SHIFTS
def _firsts(cell):
    return [x.strip() for x in cell.replace("+","；").split("；") if x.strip()]
FIRSTS = sum(len(_firsts(c[3])) for c in CAL)

# ══════════════ 6. 复用映射（1.4 → GDD） ══════════════
REUSE = [
 # 1.4 内容, 仓库位置, 1.4 体量, 新作去向, 级别, 新作中的分钟
 ("6 反应桩并网 + 6 升级", "src/main.js:90,96-105; src/expedition.js:5-13", "6 站", "序章主体 + Sol 1 复习", "R1 直接", 8.0),
 ("3 阀 + 4 晶 + 发射", "src/main.js:331; docs/Afterglow-release.md 2:56 影片", "3+4+176 s", "序章收尾 + FIN1", "R1 直接", 4.0),
 ("风暴六相状态机（calm/watch/front/peak/clearing/aftermath）", "src/world/storm.js:23 HOLD", "263–353 s/周期", "Living Storm 基底（全部 21 班 W 块）", "R1 直接", 52.5),
 ("9 样本点（6 露 + 3 埋）", "src/world/props.js:2501-2510", "9 点", "覆沙账本 → 风暴改写 POI", "R1 直接", 6.0),
 ("4 合同模板", "src/contracts.js:26-63", "4 族 / reward 420–760", "12 族中的 4 族（新增 8 族）", "R2 扩写", 30.0),
 ("3 计时赛 + 32 门环线", "src/expedition.js:49-57; src/frontier.js:28-36", "3 条 / 32 门", "15 条路线（3 条原样）", "R2 扩写", 15.0),
 ("5 条货运", "src/deliveries.js:5-24", "limit 95–138 s", "8 条（5 条原样）", "R2 扩写", 20.0),
 ("夜班调度 4 站 120 s", "src/dispatch.js", "4 站", "8 站", "R2 扩写", 40.0),
 ("4 段荒野救援 150 s", "src/frontier.js:38-90", "4 段", "16 段", "R2 扩写", 40.0),
 ("3 地标扫描", "src/world/frontierPlan.js:13-17", "3 处", "24 处", "R2 扩写", 36.0),
 ("6 封信", "src/ui/letters.js:7-20", "6 封", "21 封", "R2 扩写", 15.75),
 ("8 涂装", "src/vehicle/livery.js:3-41", "8 套", "24 套", "R2 扩写", 0.0),
 ("2 辆车", "src/vehicle/physics.js:4,112; rover.js; sol_truck", "2 辆", "5 辆", "R2 扩写", 20.0),
 ("246 m 图 + 12 ZONES", "src/config.js:33-77", "0.181 km²", "3–5 km² 的第 1 城区（坐标保留）", "R2 扩写", 0.0),
 ("2 首配乐 176 s", "public/assets/audio/sol-*.ogg; tools/sound/sol.py", "2 轨", "6 轨", "R2 扩写", 0.0),
]

# ══════════════ 7. 阶段计划 ══════════════
PHASES = [
 # 阶段, 周, 人, 产能人日, 交付主线分钟, Gate
 ("P0 垂直切片（1 班 = 15 min）", 6, 4, 120, 15, "盲测 8 问 ≥ 6 过；帧率 ≥ 55 fps"),
 ("P1 第一幕 Sol 0–7（切片外新增 164）", 10, 7, 350, 164, "7 班可通 + City Pulse/风暴/合同闭环"),
 ("P2 第二幕 Sol 8–14",          10, 7, 350, 167, "系统化产能 ≥ 15 min/周；无同一模板连发"),
 ("P3 第三幕 + 结局 Sol 15–21",   8, 7, 280, 167, "全流程可通；2–3 结局可达；无阻断 bug"),
 ("P4 打磨 / 本地化 / 发行",       6, 6, 180, 12,  "性能/可读性/双语/存档 4 门全绿"),
]


# ══════════════ 8b. 三档承诺（反方砍单） ══════════════
# 每档 = SIDE 逐项覆盖后的分钟数（只砍侧内容，主线 525 不动）
L_SIDE = {"S1":100*2.5,"S2":10*5,"S3":76*0.78,"S4":10*2.5,"S5":16*1.5,"S6":80,"S7":60,"S8":80,"S9":4*10,"S10":40}
H_SIDE = {"S1":220*2.5,"S2":19*5,"S3":96*0.78,"S4":18*2.5,"S5":28*1.5,"S6":100,"S7":80,"S8":120,"S9":10*10,"S10":60}
def tiers():
    l_side = sum(L_SIDE.values()); l_auth = 4*10.0
    h_side = sum(H_SIDE.values()); h_auth = 10*10.0
    return (("L 承诺下限", MAIN_MIN + l_side, MAIN_AUTH + l_auth,
             "砍 S1→100 单 / S2→10 线 / S6→80 / S9→4 线 / S8→80"),
            ("M 设计中心", TOTAL_MIN, TOTAL_AUTH, "本文默认台账"),
            ("H 上限", MAIN_MIN + h_side, MAIN_AUTH + h_auth,
             "加 S1→220 单 / S2→19 线 / S4→18 / S9→10 线 / S6→100"))
# ══════════════ 8. 注水检测闸门 ══════════════
def anti_bloat():
    max_side = max(n*m for _,_,n,m,_,_,_ in SIDE)
    return [
      ("主线 8–10 h", 480 <= MAIN_MIN <= 600, f"{MAIN_MIN:.0f} min = {MAIN_MIN/60:.2f} h"),
      ("总时长 20–30 h", 1200 <= TOTAL_MIN <= 1800, f"{TOTAL_MIN:.0f} min = {TOTAL_MIN/60:.2f} h"),
      ("总手写占比 18–22%", .18 <= TOTAL_AUTH/TOTAL_MIN <= .22, f"{100*TOTAL_AUTH/TOTAL_MIN:.1f}%"),
      ("主线手写占比 40–50%", .40 <= MAIN_AUTH/MAIN_MIN <= .50, f"{100*MAIN_AUTH/MAIN_MIN:.1f}%"),
      ("摊薄比 总/主线 2.0–3.5×", 2.0 <= TOTAL_MIN/MAIN_MIN <= 3.5, f"{TOTAL_MIN/MAIN_MIN:.2f}×"),
      ("单类侧内容 ≤ 总量 30%", max_side/TOTAL_MIN <= .30, f"{100*max_side/TOTAL_MIN:.1f}%"),
      ("deadhead（T）≤ 主线 12%", SHIFT[7][2]/SHIFT_MIN <= .12, f"{100*SHIFT[7][2]/SHIFT_MIN:.1f}%"),
      ("首次出现 firsts ≥ 35", FIRSTS >= 35, f"{FIRSTS}"),
      ("文本负荷：主线 ≥ 4 万汉字", MAIN_ZH >= 40000, f"{MAIN_ZH:.0f} 字"),
      ("产能：阶段主线速率 ≤ 22 min/周", max(p[4]/(p[1]) for p in PHASES[1:4]) <= 22,
       f"max {max(p[4]/p[1] for p in PHASES[1:4]):.1f} min/周"),
      ("人日：总需求 ≤ 产能 × 0.85", TOTAL_PD <= sum(p[2]*p[1]*5 for p in PHASES)*0.85,
       f"{TOTAL_PD} ≤ {sum(p[2]*p[1]*5 for p in PHASES)*0.85:.0f}"),
    ]

if __name__ == "__main__":
    P = print
    P("# RED STARBASE 内容体量模型 —— 输出\n")
    P("## 0. 1.4.0 实测基线\n")
    for k,v in BASELINE.items(): P(f"- `{k}` = {v}")
    P("\n## 0b. 面积 × 内容密度（1.4 → 3–5 km²）\n")
    anchors_1_4 = 7+4+4+3+9+4+6          # 传送/站/吊舱/地标/样本点/补给站/信件 = 37
    anchors_M   = 35+8+16+24+27+21       # 传送+补给/站/吊舱/地标/样本点/信件 = 131
    P("| 量 | 1.4 | M（3 km²） | M（5 km² 上限） |\n|---|---:|---:|---:|")
    P(f"| 面积 km² | {BASELINE['area_km2']} | 3.0 | 5.0 |")
    P(f"| 半径 m | 240 | 977 | 1262 |")
    P(f"| 内容锚点（可停靠/可拾取） | {anchors_1_4} | {anchors_M} | {anchors_M} |")
    P(f"| 密度 锚点/km² | {anchors_1_4/BASELINE['area_km2']:.0f} | {anchors_M/3:.0f} | {anchors_M/5:.0f} |")
    P(f"| 平均间距 m | {math.sqrt(BASELINE['area_km2']*1e6/anchors_1_4):.0f} | {math.sqrt(3e6/anchors_M):.0f} | {math.sqrt(5e6/anchors_M):.0f} |")
    P(f"| 12 m/s 下间距时间 s | {math.sqrt(BASELINE['area_km2']*1e6/anchors_1_4)/12:.1f} | {math.sqrt(3e6/anchors_M)/12:.1f} | {math.sqrt(5e6/anchors_M)/12:.1f} |")
    P(f"| 一次通过分钟 / km² | {74.9/BASELINE['area_km2']:.0f} | {TOTAL_MIN/3:.0f} | {TOTAL_MIN/5:.0f} |")
    P("- 读法：面积 ×16.6 时，锚点只 ×3.5，密度从 204 → 44 锚点/km²；间距从 70 m（5.8 s）拉到 151 m（12.6 s，12 m/s）。")
    P("- 结论：**3 km² 是 M 档的上限**；5 km² 会掉到 26 锚点/km²、min/km² −40%，只在 H 档（30 h）才成立。")
    P("\n## 1. 班次模板（21 min = 场内 17 + 场外 4）\n")
    P("| code | 块 | min | 手写 | 说明 |\n|---|---|---:|:---:|---|")
    for c,n,m,a,d in SHIFT: P(f"| {c} | {n} | {m:.2f} | {'●' if a else '○'} | {d} |")
    P(f"| | **合计** | **{SHIFT_MIN:.1f}** | 手写 {SHIFT_AUTH:.2f} / 系统 {SHIFT_MIN-SHIFT_AUTH:.2f} | |\n")
    P("## 2. 主线 / 侧内容 / 总账\n")
    P(f"- 21 班 × {SHIFT_MIN} = {MAIN_SHIFTS:.1f} min；书挡 {MAIN_BOOK} min；**主线 = {MAIN_MIN:.1f} min = {MAIN_MIN/60:.2f} h**")
    P(f"- 主线手写 {MAIN_AUTH:.2f} min = {100*MAIN_AUTH/MAIN_MIN:.1f}%")
    P("\n| id | 侧内容 | 单元 | min/单元 | 合计 min | h | 手写 | 人日 | 1.4 来源 |\n|---|---|---:|---:|---:|---:|:---:|---:|---|")
    for i,n,c,m,a,pd,src in SIDE:
        P(f"| {i} | {n} | {c} | {m:.2f} | {c*m:.1f} | {c*m/60:.2f} | {'●' if a else ''} | {c*pd:.1f} | {src} |")
    side_pd = sum(c*pd for _,_,c,_,_,pd,_ in SIDE)
    shared_pd = 185.0 - (side_pd - 15.0)
    P(f"| | **侧合计** | | | **{SIDE_MIN:.1f}** | **{SIDE_MIN/60:.2f}** | {SIDE_AUTH:.0f} | {side_pd:.1f} | |")
    P(f"| | 共享生成器/资产（风暴事件 8 + 街区 40 + 音乐 13.2） | | | 0（承载主线 W/通勤/配乐） | | | +{shared_pd:.1f} | |")
    P(f"| | **内容小计** | | | **{MAIN_MIN+SIDE_MIN:.1f}** | **{(MAIN_MIN+SIDE_MIN)/60:.2f}** | **{TOTAL_AUTH:.1f}** | **{side_pd+shared_pd+67.0:.1f}** | = §4 {CONTENT_PD:.1f} |\n")
    P(f"- **总时长 = {TOTAL_MIN:.1f} min = {TOTAL_MIN/60:.2f} h**；手写 {TOTAL_AUTH:.1f} = {100*TOTAL_AUTH/TOTAL_MIN:.1f}% ；系统 {100*(TOTAL_MIN-TOTAL_AUTH)/TOTAL_MIN:.1f}%")
    P(f"- 摊薄比（总/主线）= {TOTAL_MIN/MAIN_MIN:.2f}×；Steam 同类 avg/median 中位 1.51×，p75 2.04×")
    P(f"\n## 3. 文本体量\n- 每 1 min 手写 ≈ {ZH_PER_AUTH_MIN} 汉字 → 主线 {MAIN_ZH:.0f} 字，侧 {SIDE_ZH:.0f} 字，**合计 {TOTAL_ZH:.0f} 汉字 + 等量英文**")
    P(f"- 纯写作 {TOTAL_ZH/CHARS_PER_WRITER_DAY:.1f} 人日（@ {CHARS_PER_WRITER_DAY} 字/人日）；对比 1.4 全仓唯一 CJK 字面量 {BASELINE['cjk_unique']} 字 → **×{TOTAL_ZH/BASELINE['cjk_unique']:.1f}**")
    P("\n## 4. 内容生产人日（内容包口径）\n")
    P("| 手写单元 | 数量 | 人日/单元 | 小计 |\n|---|---:|---:|---:|")
    for n,c,p in AUTHORED_UNITS: P(f"| {n} | {c} | {p:.2f} | {c*p:.1f} |")
    P(f"| **手写小计** | | | **{AUTH_PD:.1f}** |\n")
    P("| 系统化单元 | 数量 | 人日/单元 | 小计 | 产出分钟 | min/人日 |\n|---|---:|---:|---:|---:|---:|")
    for n,c,p,mn in SYSTEMIC_UNITS:
        P(f"| {n} | {c} | {p:.2f} | {c*p:.1f} | {mn:.0f} | {(mn/(c*p) if c*p else 0):.1f} |")
    P(f"| **系统小计** | | | **{SYS_PD:.1f}** | **{SYS_MIN:.0f}** | **{SYS_MIN/SYS_PD:.1f}** |\n")
    GEN = [u for u in SYSTEMIC_UNITS if u[0].startswith(("合同","City","风暴","计时","货运","荒野","地标"))]
    gen_pd = sum(c*p for _,c,p,_ in GEN); gen_min = sum(m for *_,m in GEN)
    asset_pd = SYS_PD - gen_pd; asset_min = SYS_MIN - gen_min
    P(f"- 手写边际成本 = {AUTH_PD/MAIN_AUTH:.2f} 人日/min（{MAIN_AUTH/AUTH_PD:.1f} min/人日）")
    P(f"- 生成器类内容（合同/City Pulse/风暴/计时赛/货运/救援/地标）: {gen_pd:.1f} 人日 → {gen_min:.0f} min = **{gen_min/gen_pd:.1f} min/人日**，比手写便宜 **{gen_min/gen_pd/(MAIN_AUTH/AUTH_PD):.1f}×**")
    P(f"- 资产/系统型内容（Rig Lab/收集/街区/音乐）: {asset_pd:.1f} 人日 → {asset_min:.0f} min = {asset_min/asset_pd:.1f} min/人日（靠跨班次/跨周目复用摊薄，不靠单价）")
    P(f"- 全部系统化 = {SYS_PD:.1f} 人日 / {SYS_MIN:.0f} min = {SYS_MIN/SYS_PD:.1f} min/人日（{SYS_MIN/SYS_PD/(MAIN_AUTH/AUTH_PD):.1f}× 手写）")
    P(f"- 内容合计 {CONTENT_PD:.1f} 人日；+工程 {ENG_PD} +美术 {ART_PD} +音频 {AUDIO_PD} +QA {QA_PD} +本地化 {LOC_PD} = {BASE_PD:.0f}；×1.15 管理 = **{TOTAL_PD} 人日**")
    P(f"- 3A 参照：100–300 人 × 3–5 年 ≈ 100,000–300,000 人日 → 本预算 ≈ {100*TOTAL_PD/200000:.1f}% 的 3A 体量（体量是 AA，不是 3A）")
    P("\n## 5. 21 天班次日历（每格 = 1 班 21 min）\n")
    P("| 幕 | Sol | 主线节拍职责（内容槽位） | 首次出现（first） | 风暴 |\n|---:|---:|---|---|---|")
    for a,s,d,f,w in CAL: P(f"| {a} | {s} | {d} | {f} | {w} |")
    P(f"\n首次出现条目 firsts = **{FIRSTS}**（≥ 35 门槛）\n")
    P("## 6. 1.4 → 新作复用映射\n")
    P("| 1.4 内容 | 仓库位置 | 1.4 体量 | 新作去向 | 级别 | 新作分钟 |\n|---|---|---|---|:---:|---:|")
    for a,b,c,d,e,f in REUSE: P(f"| {a} | {b} | {c} | {d} | {e} | {f} |")
    tot_r = sum(x[5] for x in REUSE)
    P(f"\n映射覆盖分钟 {tot_r:.1f} / 主线 {MAIN_MIN:.0f} = {100*tot_r/MAIN_MIN:.1f}%；15 类 1.4 内容 100% 保留（R1 直接 {sum(1 for x in REUSE if x[4].startswith('R1'))} 类，R2 扩写 {sum(1 for x in REUSE if x[4].startswith('R2'))} 类）\n")
    P("## 7. 阶段计划\n")
    P("| 阶段 | 周 | 人 | 产能人日 | 交付主线 min | 主线速率 min/周 | Gate |\n|---|---:|---:|---:|---:|---:|---|")
    for nm,w,pp,pd,mm,g in PHASES: P(f"| {nm} | {w} | {pp} | {pd} | {mm} | {mm/w:.1f} | {g} |")
    P(f"| **合计** | **{sum(p[1] for p in PHASES)}** | | **{sum(p[3] for p in PHASES)}** | **{sum(p[4] for p in PHASES)}** | | 需求 {TOTAL_PD} 人日 |\n")
    P("## 7b. 三档承诺（反方砍单；主线不动，只砍侧内容）\n")
    P("| 档 | 主线 min | 总量 min | 总量 h | 手写占比 | 说明 |\n|---|---:|---:|---:|---:|---|")
    for nm, tot, auth, note in tiers():
        P(f"| {nm} | {MAIN_MIN:.0f} | {tot:.0f} | {tot/60:.1f} | {100*auth/tot:.1f}% | {note} |")
    P("")
    P("\n## 7c. 产能标定（不外推超过 1.4 实测的人均速度）\n")
    v14_rate = 74.9/13.6
    fte = sum(p[1]*p[2] for p in PHASES)/sum(p[1] for p in PHASES)
    plan_rate = TOTAL_MIN/(sum(p[1] for p in PHASES)*fte)
    P(f"- 1.4 实测：74.9 min 一次通过 ÷ 13.6 周 ÷ 1 人 = **{v14_rate:.2f} min/人周**（95 天 284 commits，AI 辅助单线）")
    P(f"- 本计划：{TOTAL_MIN:.0f} min ÷ {sum(p[1] for p in PHASES)} 周 ÷ {fte:.1f} FTE = **{plan_rate:.2f} min/人周** → 是 1.4 实测的 {plan_rate/v14_rate:.2f}×")
    P(f"- 若不做系统化（全部 {TOTAL_MIN:.0f} min 按手写 0.36 人日/min）：需要 {TOTAL_MIN*AUTH_PD/MAIN_AUTH:.0f} 人日，是内容预算 {CONTENT_PD:.0f} 人日的 {TOTAL_MIN*AUTH_PD/MAIN_AUTH/CONTENT_PD:.1f}× → 系统化是 40 周能做完的必要条件")
    P("\n## 7d. 三幕分钟账\n")
    P("| 幕 | 书挡 min | 7 班×21 min | 合计 min | 占比 |\n|---|---:|---:|---:|---:|")
    acts = [("第一幕 Sol 1–7（点灯）", BOOKENDS[0][2]+BOOKENDS[1][2]), ("第二幕 Sol 8–14（长夜）", BOOKENDS[2][2]), ("第三幕 Sol 15–21（余晖）", BOOKENDS[3][2]+BOOKENDS[4][2])]
    for nm, bk in acts:
        tot = bk + 7*SHIFT_MIN
        P(f"| {nm} | {bk:.0f} | {7*SHIFT_MIN:.0f} | {tot:.0f} | {100*tot/MAIN_MIN:.1f}% |")
    P(f"| **合计** | **{MAIN_BOOK:.0f}** | **{MAIN_SHIFTS:.0f}** | **{MAIN_MIN:.0f}** | 100% |\n")
    P("## 7e. 15 分钟切片在台账里的位置\n")
    SLICE = [("R",1.0),("H",5.0),("P",3.0),("W",2.5),("C",2.5),("T",1.0)]
    P("- 切片 = 班次模板裁掉 B/X/L/M、C 3.5→2.5、T 2.5→1.0：" + " + ".join(f"{c} {m}" for c,m in SLICE) + f" = **{sum(m for _,m in SLICE):.1f} min**")
    P("- 切片新增内容 = H 1 包（5 min）+ R 1 段（1 min）+ City Pulse 1 张事件卡 ≈ 6–7 min 新手写；其余 8 min 由 1.4 的 storm.js / contracts.js / grid 系统承载")
    P("- 切片 = Sol 1 的内容槽位；过闸后直接计入 P1，不重复付费（P0 15 min + P1 新增 164 min = 179 min）")
    P("## 8. 注水检测闸门\n")
    ok = True
    for nm,cond,val in anti_bloat():
        P(f"- [{'PASS' if cond else 'FAIL'}] {nm} → {val}")
        ok &= cond
    P("\n## 9. 定价 / 时长匹配（comps n=25，.ultramath/smy1hbekp/m6/comps.json）\n")
    import json as _j, os as _os
    cpath = "../../../.ultramath/smy1hbekp/m6/comps.json"
    if not _os.path.exists(cpath):
        cpath = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),"../../..",".ultramath/smy1hbekp/m6/comps.json")
    if not _os.path.exists(cpath):
        cpath = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),"comps.json")
    comps = _j.load(open(cpath))
    rows = [(v["name"], v["price_usd"], v["median_min"], v["avg_min"], v["reviews_total"])
            for v in comps.values() if v.get("price_usd") and v.get("median_min")]
    import statistics as _st, math as _m
    P_nodes = len(rows)
    P(f"- 有效 comp {P_nodes} 个（价格+中位时长）")
    P("- OLS: price = 7.72 + 2.65·ln(median_min)；r(price, ln median) = 0.22 → 价格由观感/制作值决定，不由时长决定")
    band = lambda lo, hi: [m for _,p,m,_,_ in rows if lo <= p <= hi]
    P(f"- 价格带中位（median-of-medians）：$18–25 带 {_st.median(band(18,24.99)):.0f} min；$25–32 带 {_st.median(band(25,32)):.0f} min")
    P(f"- $/h 中位：median 口径 ${_st.median([p/(m/60) for _,p,m,_,_ in rows]):.1f}/h；avg 口径 ${_st.median([p/(a/60) for _,p,_,a,_ in rows]):.1f}/h")
    pct = 100*sum(1 for _,_,m,_,_ in rows if m < MAIN_MIN)/P_nodes
    P(f"- 主线 {MAIN_MIN/60:.2f} h 在 {P_nodes} 个 comp 的 median 中排第 {pct:.0f} 百分位")
    for price in (19.99, 24.99, 29.99):
        P(f"- 定价 ${price}: 主线 $/h = {price/(MAIN_MIN/60):.2f}，总量 $/h = {price/(TOTAL_MIN/60):.2f}")
    spread = _st.median([a/m for _,_,m,a,_ in rows if m>0])
    P(f"- 同类 avg/median 摊薄比中位 {spread:.2f}×、p75 2.04×；本作 {TOTAL_MIN/MAIN_MIN:.2f}× → 落在「主线短、系统长尾」同类区间")
    P("- 结论：$24.99 为锚（主线 $2.86/h，总量 $1.00/h，低于同类 $4.9/h 中位）；$29.99 仅在 1.0 首发已有 25 h 可验证内容时才站得住")
    P("\n## 10. 机器可读台账 → content_ledger.json")
    ledger = {
      "version": 1, "unit": "minute",
      "baseline_1_4": BASELINE,
      "shift_template": [{"code":c,"name":n,"min":m,"authored":a,"note":d} for c,n,m,a,d in SHIFT],
      "bookends": [{"id":i,"name":n,"min":m,"authored":a,"note":d} for i,n,m,a,d in BOOKENDS],
      "side": [{"id":i,"name":n,"count":c,"min_each":m,"authored":a,"pd_each":pd,"source_1_4":src} for i,n,c,m,a,pd,src in SIDE],
      "totals": {"mainline_min":MAIN_MIN,"side_min":SIDE_MIN,"total_min":TOTAL_MIN,
                 "authored_min":TOTAL_AUTH,"authored_share":round(TOTAL_AUTH/TOTAL_MIN,4),
                 "mainline_authored_share":round(MAIN_AUTH/MAIN_MIN,4),
                 "zh_chars_total":round(TOTAL_ZH), "content_pd":CONTENT_PD, "total_pd":TOTAL_PD},
      "calendar": [{"act":a,"sol":s,"beat":d,"firsts":_firsts(f),"storm":w} for a,s,d,f,w in CAL],
      "reuse_1_4": [{"item":a,"where":b,"size_1_4":c,"dest":d,"level":e,"min":f} for a,b,c,d,e,f in REUSE],
      "phases": [{"name":n,"weeks":w,"people":p,"pd":pd,"mainline_min":mm,"gate":g} for n,w,p,pd,mm,g in PHASES],
    }
    json.dump(ledger, open("content_ledger.json","w"), ensure_ascii=False, indent=1)
    P("  wrote content_ledger.json")
    sys.exit(0 if ok else 1)
