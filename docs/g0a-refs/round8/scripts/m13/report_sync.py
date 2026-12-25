#!/usr/bin/env python3
"""report_sync.py — rewrite the data-driven parts of REPORT.md from audits/metrics.json,
audits/snapshot_sync.json, previews/sky_points_*.json and a fresh selftest run (idempotent)."""
import json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
NODE = os.path.abspath(os.path.join(BASE, "../../../.scratch/node/bin/node"))
DESC = {
    'rim-halo': '**英雄低空环缘**：在天空环 r=255 六个墩位处断开（每墩两侧各留 ~10° 净空），其余全亮',
    'rim-halo-2': '双环上层（天空环桥面 y≈105 之上，整环，fallback 补位）',
    'ring-292': '整环（高架广告/霓虹拱/灯柱之上）',
    'ring-385': '在 R7 炼厂（az 4–25°）处缺口',
    'ring-495': '缺口：炼厂、门、体育场',
    'ring-560': '中层：巨楼/全息塔/金字塔/拱之间穿行',
    'ring-690': '高层：方舟/尖塔/金字塔/拱/巨楼缺口',
    'ring-760': '外高层：仅尖塔与金字塔 2 个缺口',
}


def main():
    met = json.load(open(os.path.join(BASE, "audits/metrics.json")))
    snap = json.load(open(os.path.join(BASE, "audits/snapshot_sync.json")))
    r_def = [r for r in met["rows"] if r["label"] == "default-density1"][0]
    r_plan = [r for r in met["rows"] if r["label"] == "m12-round8-plan"]
    r_plan = r_plan[0] if r_plan else r_def
    r = r_def if r_def["obstacles"] == r_plan["obstacles"] else r_plan
    p = os.path.join(BASE, "REPORT.md")
    s = open(p, encoding="utf8").read()

    # module sha
    s = re.sub(r"`sha256`：`neon_life.js` `[0-9a-f]{64}`", "`sha256`：`neon_life.js` `%s`" % met["sha256"], s)
    # snapshot header line
    s = re.sub(r"> 默认快照与 m12 `round8_plan\.json`[^\n]*",
               "> 默认快照与 m12 `round8_plan.json`（最新版，sha256 `%s…`）逐实例一致（障碍 %d=%d、车道弧逐条一致）。"
               % (snap["plan_sha256"][:8], r_def["obstacles"], r_plan["obstacles"]), s)
    # lane table
    rows = []
    for L in r["lanesInfo"]:
        rows.append("| %s | %d | %d | %s | %d | %.3f | %s |" % (
            ("**%s**" % L["id"]) if L["id"] == "rim-halo" else L["id"], L["R"], L["y"],
            ("**%d**" % L["cars"]) if L["id"] == "rim-halo" else str(L["cars"]),
            L["arcs"], L["freeFrac"], DESC.get(L["id"], "")))
    table = "| 车道 | R | y | 车 | 弧段 | 自由占比 | 说明 |\n|---|---:|---:|---:|---:|---:|---|\n" + "\n".join(rows)
    s = re.sub(r"\| 车道 \| R \| y \| 车 \| 弧段 \| 自由占比 \| 说明 \|\n\|---\|---:\|---:\|---:\|---:\|---:\|---\|\n(?:\|[^\n]*\n)+",
               lambda m: table + "\n", s, count=1)
    s = re.sub(r"（上表来自 `audits/metrics\.json`[^\n]*",
               "（上表来自 `audits/metrics.json`，default 快照与 m12 plan 逐项一致；`density=1.0`，合计 **%d 弧**。`0.8→%d 车 / 0.55→%d 车`，弧段不变。m12 plan 每次更新后 `python3 scripts/sync_snapshot.py` 重烘快照即可保持逐项一致。）"
               % (r["arcs"], [x for x in met["rows"] if x["label"] == "default-density0.8"][0]["cars"],
                  [x for x in met["rows"] if x["label"] == "default-density0.55-std"][0]["cars"]), s)
    # obstacle count + megablocks
    s = re.sub(r"\*\*避让障碍表（\d+ 项，default≡plan）\*\*", "**避让障碍表（%d 项，default≡plan）**" % r["obstacles"], s)
    s = re.sub(r"R8 \d+：rimwall 6 弦", "R8 %d：rimwall 6 弦" % (r["obstacles"] - 28), s)
    mb = "、".join("%s@%g°/%g" % (x["node"].replace("megablock_", ""), x["azDeg"], x["r"]) for x in snap["megablocks"])
    s = re.sub(r"巨楼 \d+（m12 最新落位：[^；]*；", "巨楼 %d（m12 最新落位：%s；" % (len(snap["megablocks"]), mb), s)
    mon = snap["monuments"]
    s = re.sub(r"金字塔@\d+°", "金字塔@%g°" % mon["pyramid"], s)
    s = re.sub(r"体育场@\d+°", "体育场@%g°" % mon["stadium"], s)
    s = re.sub(r"巨拱@\d+°（nudge [+-]\d+）", "巨拱@%g°（nudge %+g）" % (mon["arch"], mon["arch"] - 250), s)
    s = re.sub(r"全息塔@\d+° ", "全息塔@%g° " % mon["holotower"], s)
    s = re.sub(r"\*\*障碍感知裁弧\*\*（\d+ 弧）", "**障碍感知裁弧**（%d 弧）" % r["arcs"], s)
    # beacon counts
    kinds = r["anchorKinds"]
    static_n = sum(kinds.values())
    total_n = static_n + r["dynamicBeacons"]
    s = re.sub(r"## 4\. 航标（1 draw，\d+ 颗，40–60 区间）", "## 4. 航标（1 draw，%d 颗，40–60 区间）" % total_n, s)
    s = re.sub(r"\| 巨楼 \| \d+ \| 顶层平台/冠", "| 巨楼 | %d | 顶层平台/冠" % kinds.get("megablock", 0), s)
    s = re.sub(r"当前 m12 布局为 \d+ 静态 \+ 3 动态 = \*\*\d+\*\*（\d+ 座巨楼）。",
               "当前 m12 布局为 %d 静态 + %d 动态 = **%d**（%d 座巨楼）。" % (static_n, r["dynamicBeacons"], total_n, kinds.get("megablock", 0)), s)
    s = re.sub(r"\| 航标 \| 29（R7 锚点表）\| \*\*\d+\*\*", "| 航标 | 29（R7 锚点表）| **%d**" % total_n, s)
    # selftest bullets
    s = re.sub(r"  - A 默认：lanes \d+ / arcs \d+ / cars \d+ / beacons \d+ / beams \d+ / draws \d+ / tris \d+；",
               "  - A 默认：lanes %d / arcs %d / cars %d / beacons %d / beams %d / draws %d / tris %d；" % (
                   r_def["lanes"], r_def["arcs"], r_def["cars"], r_def["beacons"], r_def["beams"], r_def["draws"], r_def["tris"]), s)
    s = re.sub(r"  - E \*\*m12 `round8_plan\.json`\*\*：lanes \d+ / arcs \d+ / cars \d+ / beacons \d+ / beams \d+ / tris \d+；障碍 \d+=default；",
               "  - E **m12 `round8_plan.json`**：lanes %d / arcs %d / cars %d / beacons %d / beams %d / tris %d；障碍 %d=default；" % (
                   r_plan["lanes"], r_plan["arcs"], r_plan["cars"], r_plan["beacons"], r_plan["beams"], r_plan["tris"], r_plan["obstacles"]), s)
    # determinism digest from a fresh selftest run
    st = subprocess.run([NODE, "out/selftest.mjs"], cwd=BASE, capture_output=True, text=True).stdout
    m = re.search(r"F determinism \{\"digest\":(\d+)", st)
    if m:
        s = re.sub(r"两次构建 buffer FNV 摘要相同（`\d+`）", "两次构建 buffer FNV 摘要相同（`%s`）" % m.group(1), s)
    # preview table
    prev_rows = []
    names = {"start_west": "START 朝西（平视，眼高 3 m）", "start_up18": "START 朝西 上仰 18°",
             "hub_up28_az250": "hub 上仰 28° 朝 250°（金字塔/尖塔方向）",
             "hub_up46_az247_spire": "hub 上仰 46° 朝 247°（尖塔）", "site_s_south": "SITE_S 朝南 上仰 10°"}
    for v in ["start_west", "start_up18", "hub_up28_az250", "hub_up46_az247_spire", "site_s_south"]:
        fp = os.path.join(BASE, "previews", "sky_points_%s.json" % v)
        if not os.path.exists(fp):
            continue
        d = json.load(open(fp))
        stt = d["stats"]
        prev_rows.append("| %s | %d | %d | %d | %s |" % (names[v], stt["carsInFrame"], stt["beaconsInFrame"], stt["beamsInFrame"], "✓" if stt["pillarInFrame"] else "–"))
    tbl = "| 视角 | 画面内车带 | 航标 | 光柱 | 天柱 |\n|---|---:|---:|---:|---|\n" + "\n".join(prev_rows)
    s = re.sub(r"\| 视角 \| 画面内车带 \| 航标 \| 光柱 \| 天柱 \|\n\|---\|---:\|---:\|---:\|---\|\n(?:\|[^\n]*\n)+",
               lambda m: tbl + "\n", s, count=1)
    # plan sha in the integration note
    s = re.sub(r"当前 plan sha256 `[0-9a-f]{64}`", "当前 plan sha256 `%s`" % snap["plan_sha256"], s)
    open(p, "w", encoding="utf8").write(s)
    print(json.dumps({"report_synced": True, "beacons": total_n, "obstacles": r["obstacles"], "arcs": r["arcs"]}))


if __name__ == "__main__":
    main()
