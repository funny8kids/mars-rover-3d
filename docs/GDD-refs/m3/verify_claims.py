#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RED STARBASE · GDD 第1章 声明复核器（只读）。

重跑 report.md 里引用的数字与源码锚点：
  python3 verify_claims.py [repo_root]
默认 repo_root = 本文件上溯 3 层（.ultramath/smy1hm2bk/m3 -> repo）。
不修改仓库任何文件；只读取与计数。
"""
import json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[3]

results = []  # (id, status, label, detail)

def rec(cid, ok, label, detail=""):
    results.append((cid, "PASS" if ok else "FAIL", label, detail))

def warn(cid, label, detail=""):
    results.append((cid, "WARN", label, detail))

def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="replace")

def lines(rel):
    return read(rel).splitlines()

def line_has(rel, lineno, substr):
    ls = lines(rel)
    ok = 1 <= lineno <= len(ls) and substr in ls[lineno - 1]
    detail = "" if ok else f"line {lineno}: {ls[lineno-1][:110] if 1 <= lineno <= len(ls) else '<out of range>'}"
    return ok, detail

def anchor(cid, rel, lineno, substr, label):
    ok, detail = line_has(rel, lineno, substr)
    rec(cid, ok, label, detail if not ok else f"{rel}:{lineno}")

# ---------- C01 package ----------
pkg = json.loads(read("package.json"))
rec("C01a", pkg.get("version") == "1.4.0", "package.json version == 1.4.0", pkg.get("version", ""))
rec("C01b", pkg.get("dependencies", {}).get("three") == "^0.169.0", "three == ^0.169.0", str(pkg.get("dependencies")))
rec("C01c", pkg.get("devDependencies", {}).get("electron") == "^45.2.1", "electron == ^45.2.1", str(pkg.get("devDependencies")))

# ---------- C02 config anchors ----------
anchor("C02a", "src/config.js", 33, "ISLAND = { radius: 246", "ISLAND.radius = 246 @ config.js:33")
anchor("C02b", "src/config.js", 45, "face: RIM_DISC_R - RIM_DISC", "RIM.face = 240.0 @ config.js:45")
anchor("C02c", "src/config.js", 77, "TERRAIN = { size: 570, seg: 364", "TERRAIN 570x570/364 @ config.js:77")
cfg = read("src/config.js")
qual = re.search(r"export const QUALITIES = \{(.*?)\n\};", cfg, re.S)
qkeys = re.findall(r"^\s{2}(\w+):\s*\{", qual.group(1), re.M) if qual else []
rec("C02d", qkeys == ["std", "hi", "ultra"], "QUALITIES has 3 current tiers std/hi/ultra", str(qkeys))
rec("C02e", "低" in read("README.md") and len(qkeys) == 3, "README 折叠旧段落仍写 4 档（仅提示，不进正文数字）", "README contains 折叠旧画质表")

# ---------- C03/C04 arithmetic ----------
area = math.pi * 240.0 ** 2
rec("C03a", abs(area - 180955.7) < 1.0, "pi*240^2 == 180,955.7 m^2", f"{area:.1f} m^2 = {area/1e6:.4f} km^2")
rec("C03b", abs(3.0 / (area / 1e6) - 16.58) < 0.05 and abs(5.0 / (area / 1e6) - 27.63) < 0.05,
    "3-5 km^2 is 16.6x-27.6x of 1.4 playable disc", f"{3/(area/1e6):.2f}x .. {5/(area/1e6):.2f}x")
ring = 2 * math.pi * 175.0
rec("C04", abs(ring - 1099.6) < 0.5, "2*pi*RING(175) == 1,099.6 m ~ 1.1 km", f"{ring:.1f} m")

# ---------- C05 zones / GRID_COUNT ----------
zones = re.findall(r"^\s{2}(\w+):\s*\{ name:", cfg, re.M)
rec("C05a", len(zones) == 12, "config.js ZONES entries == 12", str(len(zones)))
tele = cfg.count("teleport:true")
rec("C05b", tele == 7 and tele - 1 == 6, "teleport:true == 7 -> GRID_COUNT == 6", f"teleport={tele}, GRID_COUNT={tele-1}")
anchor("C05c", "src/main.js", 90, "const GRID_COUNT = Object.values(ZONES).filter(z => z.teleport).length - 1;", "GRID_COUNT derived in main.js:90")

# ---------- C06 missions ----------
main = lines("src/main.js")
mstart = next(i for i, l in enumerate(main) if l.startswith("const missions = ["))
mblock = "\n".join(main[mstart:mstart + 12])
mids = re.findall(r"id: '(\w+)'", mblock)
rec("C06a", mids == ["grid", "leak", "samples", "watch"], "missions[] has 4 steps grid/leak/samples/watch", str(mids))
anchor("C06b", "src/main.js", 331, "missions[2].total = 4", "four crystal samples @ main.js:331")
anchor("C06c", "src/main.js", 2222, "tune(dt,'valve',true)", "3 valves via tune(...,true) @ main.js:2222")

# ---------- C07 physics ----------
anchor("C07a", "src/vehicle/physics.js", 3, "const G = 3.71", "Mars gravity G = 3.71 @ physics.js:3")
anchor("C07b", "src/vehicle/physics.js", 4, "const MAX_SPEED = 32", "RD-06 top speed 32 m/s @ physics.js:4")
anchor("C07c", "src/vehicle/physics.js", 16, "const RHO = 0.020", "RHO 0.020 kg/m^3 @ physics.js:16")
anchor("C07d", "src/vehicle/physics.js", 17, "const CD_A = 1.9", "CD_A 1.9 m^2 @ physics.js:17")
anchor("C07e", "src/vehicle/physics.js", 18, "const MASS = 260", "MASS 260 kg @ physics.js:18")
anchor("C07f", "src/vehicle/physics.js", 112, "const topSpeed = this.truck ? 38 : MAX_SPEED;", "T-8 top speed 38 m/s @ physics.js:112")
anchor("C07g", "src/vehicle/physics.js", 119, "const drive = (this.truck ? 15.9 : 13.4)", "drive 15.9 vs 13.4 @ physics.js:119")
anchor("C07h", "src/vehicle/physics.js", 146, "(this.truck ? 1.25 : 1.56)", "yaw 1.25 vs 1.56 @ physics.js:146")
anchor("C07i", "src/vehicle/physics.js", 152, "(this.truck ? .86 : 1)", "grip .86 vs 1 @ physics.js:152")
anchor("C07j", "src/vehicle/physics.js", 70, "const h = 1 / 120;", "physics substep 1/120 s @ physics.js:70")
p = read("src/vehicle/physics.js")
t8_vs_06_top = (38 - 32) / 32
drive_diff = (15.9 - 13.4) / 13.4
rec("C07k", abs(t8_vs_06_top - 0.1875) < 1e-6 and abs(drive_diff - 0.1866) < 0.001,
    "T-8 vs RD-06: top speed +18.75%, drive +18.66%",
    f"top {t8_vs_06_top*100:.2f}% drive {drive_diff*100:.2f}%")

# ---------- C08 day length ----------
anchor("C08", "src/world/environment.js", 29, "this.dayLength = 300;", "day cycle 300 s @ environment.js:29")

# ---------- C09/C10 storm ----------
anchor("C09a", "src/world/storm.js", 23, "const HOLD = { calm: [140, 230], watch: 42, peak: 26, aftermath: 55 };", "HOLD constants @ storm.js:23")
anchor("C09b", "src/world/storm.js", 24, "const LEAD_SPEED = 21;", "LEAD_SPEED 21 m/s @ storm.js:24")
anchor("C09c", "src/world/storm.js", 25, "const TAIL_SPEED = 27;", "TAIL_SPEED 27 m/s @ storm.js:25")
anchor("C09d", "src/world/storm.js", 26, "const SPAWN = 320;", "SPAWN 320 m @ storm.js:26")
anchor("C09e", "src/world/storm.js", 28, "const BAND = 46;", "BAND 46 m @ storm.js:28")
anchor("C09e2", "src/world/storm.js", 36, "const FACE_AT_LAUNCH = 150;", "FACE_AT_LAUNCH 150 @ storm.js:36")
anchor("C09e3", "src/world/storm.js", 37, "const WATCH_CREEP =", "WATCH_CREEP 2.95 m/s @ storm.js:37")
anchor("C09f", "src/world/storm.js", 41, "export class StormField", "class StormField @ storm.js:41")
anchor("C09g", "src/world/storm.js", 185, "outlook(focus)", "outlook() @ storm.js:185")
anchor("C09h", "src/world/storm.js", 226, "advance(dt, roverPos)", "advance() @ storm.js:226")
anchor("C09i", "src/world/storm.js", 337, "local(x, z)", "local() @ storm.js:337")
anchor("C09j", "src/world/storm.js", 350, "eta(x, z)", "eta() @ storm.js:350")
anchor("C09k", "src/world/storm.js", 393, "export function createStormWall", "createStormWall @ storm.js:393")
anchor("C09l", "src/main.js", 1192, "function weatherLabel(st)", "weatherLabel @ main.js:1192")
storm_cycle = (140 + 42 + 26 + 55, 230 + 42 + 26 + 55)
rec("C09m", storm_cycle == (263, 353), "storm event cycle 263-353 s (calm140-230+watch42+peak26+aftermath55)", str(storm_cycle))

# ---------- C11 contracts ----------
anchor("C11a", "src/contracts.js", 9, "const SOL = 300;", "SOL 300 s @ contracts.js:9")
c = read("src/contracts.js")
tpl = re.findall(r"type: '(\w+)'", c)
rec("C11b", tpl == ["survey", "relay", "sample", "storm"], "4 contract templates", str(tpl))
rew = [int(x) for x in re.findall(r"reward: (\d+)", c)]
rec("C11c", rew == [420, 520, 600, 760], "rewards 420/520/600/760", str(rew))
rec("C11d", "order.slice(0, 3)" in c, "3 offers per Sol (order.slice(0,3))", "")
rec("C11e", "reward: t.reward + sol * 18" in c, "offer reward = base + sol*18", "")
anchor("C11f", "src/contracts.js", 107, "export function stepContract", "stepContract @ contracts.js:107")
anchor("C11g", "src/contracts.js", 137, "export function createContractBoard", "createContractBoard @ contracts.js:137")

# ---------- C12 expedition ----------
e = read("src/expedition.js")
ups = re.findall(r"^\s{2}(\w+):\s*\[", e[e.index("export const upgrades"):e.index("export const upgrade=")], re.M)
rec("C12a", len(ups) == 6, "6 district upgrades", str(ups))
courses = re.findall(r"name:\[", e[e.index("export const courses"):e.index("const lapKey")])
rec("C12b", len(courses) == 3, "3 time-trial courses", str(len(courses)))
anchor("C12c", "src/expedition.js", 39, "stats.boost=Math.min(1", "drift recharge in drive() @ expedition.js:39")

# ---------- C13 deliveries ----------
d = read("src/deliveries.js")
header = d[:d.index("export const mineHaul")]
dcount = len(re.findall(r"^\s{2}\{name:\[", header, re.M))
rec("C13a", dcount == 3, "3 authored deliveries", str(dcount))
rec("C13b", "export const mineHaul" in d and "export const stormRelay" in d, "mineHaul + stormRelay exist", "")
lims = [int(x) for x in re.findall(r"limit:(\d+)", d)]
rec("C13c", lims == [95, 108, 125, 112, 138], "delivery limits 95/108/125/112/138", str(lims))
anchor("C13d", "src/deliveries.js", 34, "race.integrity=Math.max(0,race.integrity-(phys.impact-2)", "impact damages cargo @ deliveries.js:34")

# ---------- C14 dispatch ----------
anchor("C14a", "src/dispatch.js", 14, "export const duration=120, dockRadius=6, unload=.85;", "night shift 120 s / dock 6 m / unload .85 s @ dispatch.js:14")
dep = re.findall(r"\{id:'([A-D])'", read("src/dispatch.js"))
rec("C14b", dep == ["A", "B", "C", "D"], "4 night-shift depots A-D", str(dep))
rec("C14c", "firstTour" in read("src/dispatch.js") and "+8 s" in read("src/dispatch.js"), "+8 s first full tour", "")

# ---------- C15 frontier ----------
f = read("src/frontier.js")
anchor("C15a", "src/frontier.js", 27, "export const circuit={", "circuit @ frontier.js:27")
rec("C15b", "length:32" in f, "circuit has 32 gates", "")
rec("C15c", "SAR　'+s.count+' / 4" in f or "s.count+' / 4" in f, "rescue count /4 @ frontier.js", "")
anchor("C15d", "src/frontier.js", 38, "export const patrolRadius=8.5;", "patrolRadius 8.5 @ frontier.js:38")
rec("C15e", "limit:150" in f, "rescue limit 150 s", "")

# ---------- C16 frontierPlan ----------
fp = read("src/world/frontierPlan.js")
rec("C16a", "RING=175" in fp, "RING = 175 @ frontierPlan.js:2", "")
sites = re.findall(r"\{id:'([NESW])'", fp)
rec("C16b", len(sites) == 4, "4 frontier SITES", str(sites))
pods = re.findall(r"\{x,z,id:i\+1\}", fp)
rec("C16c", "PODS=[[154,-154],[154,154],[-154,154],[-154,-154]]" in fp, "4 PODS", "")
lm = re.findall(r"\{id:'(WX|OR|CR)'", fp)
rec("C16d", len(lm) == 3, "3 LANDMARKS", str(lm))

# ---------- C17 letters ----------
ls = read("src/ui/letters.js")
a = ls.index("const letters=[")
b = ls.index("];", a)
ents = re.findall(r"^\s{2}\[\s*-?\d+,\s*-?\d+", ls[a:b], re.M)
rec("C17a", len(ents) == 6, "6 letters", str(len(ents)))
rec("C17b", all(k in ls[a:b] for k in ["乔", "莫", "米拉", "林", "安", "叶"]), "6 named writers 乔/莫/米拉/林/安/叶", "")
anchor("C17c", "src/ui/letters.js", 21, "const slot='rsb.mail';", "mail save key @ letters.js:21")

# ---------- C18 liveries ----------
lv = read("src/vehicle/livery.js")
rec("C18", len(re.findall(r"zh\s*:", lv)) == 8, "8 liveries", str(len(re.findall(r"zh\s*:", lv))))

# ---------- C19 launch ----------
la = read("src/fx/launch.js")
ev = re.findall(r"^\s*\[-?\d+,'", la, re.M)
chs = re.search(r"CHAPTERS=\[([^\]]+)\]", la).group(1).split(",")
rec("C19a", len(ev) == 22, "22 launch EVENTS", str(len(ev)))
rec("C19b", len(chs) == 15, "15 CHAPTERS", str(len(chs)))
rec("C19c", "export const RUN_TIME=TIME.at(-1)[0];" in la and "[176,3947]" in la, "RUN_TIME = 176 s = 2:56", "")
rec("C19d", 176 == 2 * 60 + 56, "176 s == 2:56", "")

# ---------- C20 docs figures ----------
rel = read("docs/Afterglow-release.md")
need = ["280、279 秒", "2 分 56 秒", "23 个镜位", "5,280 帧", "22 个事件", "128 秒内送达 22 单",
        "3799", "16%", "四座外环任务站", "32 道门", "六封来信", "三道阀门", "四处回收晶体", "65 分 57 秒"]
missing = [s for s in need if s not in rel]
rec("C20a", not missing, "Afterglow-release.md carries all cited release figures", f"missing={missing}")
rec("C20b", "130、151、75 fps" in rel and "165 fps" in rel, "RTX 5060 Laptop 1080p hi: 130/151/75/165 fps", "")
rec("C20c", "没有承诺手柄、Steam Deck" in rel, "release notes: no gamepad/Steam Deck promise", "")

# ---------- C21 soak ----------
ver = read("docs/VERIFICATION.md")
rec("C21a", "**859**" in ver and "SOAK VERDICT PASS" in ver, "soak: 859 samples, SOAK VERDICT PASS", "")
rec("C21b", "16.0 m/s" in ver and "0.00 / 0.00" in ver, "soak min pen 0.00, peak 16.0 m/s", "")

# ---------- C22/C23/C24 repo scale ----------
tools = [p for p in (ROOT / "tools").iterdir() if p.is_file()]
sol = list((ROOT / "tools/sol").iterdir()) if (ROOT / "tools/sol").exists() else []
rec("C22", len(tools) == 97 and len(sol) == 25, "tools/ 97 files + tools/sol 25 files", f"{len(tools)} + {len(sol)}")
js = list((ROOT / "src").rglob("*.js"))
loc = sum(len(p.read_text(encoding="utf-8", errors="ignore").splitlines()) for p in js)
rec("C23", len(js) == 65 and 23000 < loc < 24000, "src/**/*.js 65 files / ~23.5k lines", f"{len(js)} files {loc} lines")
glbs = list((ROOT / "public/assets").rglob("*.glb"))
allassets = [p for p in (ROOT / "public/assets").rglob("*") if p.is_file()]
mb = sum(p.stat().st_size for p in glbs) / 1e6
rec("C24", len(glbs) == 142 and 85 < mb < 90, "public/assets: 142 GLB ~87.8 MB", f"{len(glbs)} glb {mb:.1f} MB / {len(allassets)} files")

# ---------- C25 i18n ----------
i18 = read("src/i18n.js")
rec("C25", "export const getLang" in i18 and "setLang" in i18, "i18n zh/en switcher exists", "")

# ---------- C26 content math ----------
mins = 21 * 25
rec("C26a", mins == 525 and abs(mins / 60 - 8.75) < 1e-9, "21 shifts x 25 min = 525 min = 8.75 h", f"{mins} min = {mins/60:.2f} h")
lo, hi = 480 / 21, 600 / 21
rec("C26b", abs(lo - 22.857) < 0.01 and abs(hi - 28.571) < 0.01, "8-10 h over 21 shifts = 22.9-28.6 min/shift", f"{lo:.1f}-{hi:.1f} min")
rec("C26c", 20 - 8.75 > 10 and 30 - 8.75 < 22, "side content = 11.25-21.25 h for 20-30 h total", f"{20-8.75:.2f}-{30-8.75:.2f} h")

# ---------- C27 price comps ----------
comp_path = ROOT / ".ultramath/smy1hbekp/m6/comps.json"
if not comp_path.exists():
    comp_path = Path(__file__).resolve().parent / "comps.json"
if comp_path.exists():
    comps = json.loads(comp_path.read_text(encoding="utf-8"))
    by = {v.get("name"): v for v in comps.values()}
    picks = ["Outer Wilds", "Firewatch", "A Short Hike", "Pacific Drive", "Mars First Logistics", "Lake"]
    got = {n: (by.get(n, {}).get("price_usd"), by.get(n, {}).get("median_min"), by.get(n, {}).get("avg_min")) for n in picks}
    ok = got["Outer Wilds"] == (24.99, 244, 757) and got["Firewatch"] == (19.99, 243, 325) and got["A Short Hike"] == (7.99, 103, 186)
    rec("C27a", ok, "comps.json anchors: OW 24.99/244/757, Firewatch 19.99/243/325, ASH 7.99/103/186", str(got))
    rec("C27b", by.get("Pacific Drive", {}).get("avg_min") == 830, "Pacific Drive $29.99 avg 830 min", str(got.get("Pacific Drive")))
    # $/h average over the six picks
    rates = []
    for n in picks:
        pr, md, av = got[n]
        if pr and av:
            rates.append(pr / (av / 60))
    rec("C27c", 2.0 < sum(rates) / len(rates) < 3.6, "avg $/h of 6 comps (Steam avg_min) in $2.0-3.6/h", f"{sum(rates)/len(rates):.2f} $/h over {len(rates)} picks")
    rec("C27d", 8 * 2.5 >= 20 and 10 * 3.0 <= 30.0, "8-10h x $2.5-3.0/h -> $20-30 -> $29.99 anchor", "")
else:
    warn("C27", "comps.json not found (workspace-local previous-round scrape)", str(comp_path))

# ---------- C28 storage keys ----------
keys = set()
for f in js:
    t = f.read_text(encoding="utf-8", errors="ignore")
    keys |= set(re.findall(r"['\"](rsb\.[a-z0-9_.]+)['\"]", t))
rec("C28", len(keys) == 12, "12 rsb.* storage/save keys", str(len(keys)))

# ---------- C29 README stale note ----------
rd = read("README.md")
rec("C29", "13 个风格化资产" in rd and "550 kB" in rd, "README 折叠段落 stale: '13 个 / 550 kB' vs 142 GLB / 87.8 MB on disk", "documented as WARN for editors")

# ---------- C30 store copy / boundary ----------
sc = read("docs/Store-copy.md")
rec("C30", "单人短篇驾驶游戏" in sc and "没有内购" in rel, "Store-copy says 单人短篇驾驶游戏; release says 没有内购", "")

# ---------- C31 gamepad code vs promise ----------
inp = read("src/input.js")
rec("C31", "pollGamepad" in inp and "没有承诺手柄、Steam Deck" in rel, "gamepad code exists but no public promise (1.4)", "")

# ---------- C32 audio ----------
snd = read("tools/sound/README.md")
rec("C32a", "100 秒" in snd and "96 BPM" in snd and "48 秒" in snd and "120 BPM" in snd, "music: 100 s @96 BPM + 48 s @120 BPM", "")
rec("C32b", "176 秒的飞行混音" in snd, "flight mix 176 s", "")

# ---------- C33 README Radeon honest note ----------
rec("C33", "22–27 FPS" in rd, "README honest note: Radeon 610M iGPU high 22-27 fps", "")

# ---------- C34 flight full speed ----------
rec("C34", "65 分 57 秒" in rel, "1:1 flight 65:57", "")

# ---------- C24b/c top-level GLB vs recursive; tools scripts ----------
top = list((ROOT / "public/assets").glob("*.glb"))
top_mb = sum(x.stat().st_size for x in top) / 1e6
rec("C24b", len(top) == 51 and 86.0 < top_mb < 87.5, "top-level public/assets/*.glb: 51 / 86.79 MB (m5/m14口径)", f"{len(top)} / {top_mb:.2f} MB")
script_files = []
for ext in ("*.mjs", "*.js", "*.py"):
    script_files += list((ROOT / "tools").glob(ext))
rec("C24c", len(script_files) == 94, "tools top-level scripts == 94 (55 mjs+25 js+14 py, m15口径)", str(len(script_files)))

# ---------- C35 dead modules (m16 f3 / m10 f5 / m15 f10) ----------
dead = ["src/ui/radar.js", "src/ui/tutorial.js", "src/fx/plume.js", "src/fx/staging.js"]
dead_lines = sum(len(read(d).splitlines()) for d in dead)
alljs = {p: p.read_text(encoding="utf-8", errors="ignore") for p in js}
deadset = {(ROOT / d).resolve() for d in dead}
imported = any(re.search(r"from\s+['\"][^'\"]*(radar|tutorial|plume|staging)\.js['\"]", t) for f, t in alljs.items() if f.resolve() not in deadset)
rec("C35a", dead_lines == 1059, "4 dead modules total 1,059 lines (168+353+216+322)", str(dead_lines))
rec("C35b", not imported, "dead modules radar/tutorial/plume/staging are not imported anywhere in src", "")
anchor("C35c", "src/afterglow.css", 56, "#mission-panel,#info-card,#objective-arrow", "afterglow.css:56 hides legacy HUD (mission-panel/info-card/objective-arrow/grid-row/race-hud)")

# ---------- C36 map chart is live ----------
anchor("C36", "src/main.js", 37, "createMapChart", "chart.js imported live (createMapChart) @ main.js:37")

# ---------- C37 letters SOL header ----------
anchor("C37", "src/ui/letters.js", 52, "SOL 40${i+1}", "letters carry SOL 401-406 headers @ letters.js:52")

# ---------- C38 storage keys incl. prefs (14 total) ----------
pref = set()
for t in alljs.values():
    pref |= set(re.findall(r"['\"](rsb_[a-z]+)['\"]", t))
rec("C38", pref == {"rsb_lang", "rsb_muted"} and len(keys) + len(pref) == 14,
    "storage: 12 rsb.* + 2 rsb_* = 14 keys (m15口径)", f"{len(keys)}+{len(pref)} prefs={sorted(pref)}")

# ---------- output ----------
width = max(len(r[2]) for r in results) + 2
for cid, st, label, detail in results:
    print(f"{st:4s} {cid:5s} {label:<{width}} {detail}")
fails = [r for r in results if r[1] == "FAIL"]
warns = [r for r in results if r[1] == "WARN"]
print("-" * 100)
print(f"TOTAL {len(results)}  PASS {sum(1 for r in results if r[1]=='PASS')}  WARN {len(warns)}  FAIL {len(fails)}")
if fails:
    for r in fails:
        print("FAILED:", r[0], r[2], r[3])
    sys.exit(1)
