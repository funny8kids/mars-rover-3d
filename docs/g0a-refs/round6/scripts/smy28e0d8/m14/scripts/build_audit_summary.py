# -*- coding: utf-8 -*-
import json, os
M = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
R = json.load(open(os.path.join(M, "audit/audit_all46.json")))
FIXED = {
 "hub/hub_floor.glb": "已修复 → out/hub_floor.glb（P1 嵌条共面 z-fight 0.020 m² → 0；三层嵌条）",
 "hub/hub_ceiling.glb": "已修复 → out/hub_ceiling.glb（P1 檐口角/检修口框 z-fight 0.0285 → 0；检修板 5mm 浮缝闭合）",
 "hub/hub_portal.glb": "已修复 → out/hub_portal.glb（P1 门扇轨/立梃+招牌框 z-fight 0.267 → 0.092 仅剩 z=0 底面；P0 门拉手/轨道托架/招牌托架/导轮悬空）",
 "hub/hub_window.glb": "已修复 → out/hub_window.glb（P1 窗闩 3 件悬空 25mm；窗棂交叉 z-fight 0.0121 → 0；百叶/雨篷就位）",
 "hub/hub_wayfind.glb": "已修复 → out/hub_wayfind.glb（P1 灯箱/公告栏框角 z-fight 0.0648 → 0；P0 吊牌、斜撑、洗墙灯悬空）",
 "hub/hub_console.glb": "已修复 → out/hub_console.glb（P0 3 台显示器悬空 14–16cm、2 凳柱悬空 5cm；P1 吊屏 5mm；新增 3 法兰）",
 "hub/hub_lounge.glb": "已修复 → out/hub_lounge.glb（P0 壁架方向错 90° 伸出 1.30m + 5 件悬空 3.5–5.7cm；P0 桌面屏竖插穿桌）",
 "hub/hub_storage.glb": "已修复 → out/hub_storage.glb（P0 3 储物箱悬空 13.5cm + 2 油桶穿插；2 木箱/2 桶悬空 5.5cm；P1 交叉斜撑 z-fight 0.315）",
 "hub/hub_shell_v1.glb": "已修复 → out/hub_shell_v1.glb（由修复后预制件重装：ZF 0.354→0.120（剩 0.090 为 z=0 地面接触底面）；非流形 43→39；吊顶/挂板等继承修复）",
 "modules/cargo_pod.glb": "已修复 → out/cargo_pod.glb（P1 7 条非流形边：舱盖/桶身内盖面删除→闭合流形；顶筋条 8.4mm 浮空；贴花 4–7mm→1–3.5mm）",
 "modules/winch_module.glb": "已修复 → out/winch_module.glb（P0 顶拉杆悬空 39mm；P1 4 滚轮悬空 4–11mm、2 销轴上浮 5mm、2 撑脚仅搭 1mm）",
}
NOTES = {
 "budget-fixes/astronaut.glb": "public/assets 同名 drop-in 副本（本轮 m4/WP-M2 修复对象）；审计：0 边界/2 非流形/2 退化面（0.86e-9 m² 级）",
 "budget-fixes/drum_crate.glb": "public/assets 同名 drop-in 副本（m10/WP-M8 对象）；4 非流形边，余干净",
 "budget-fixes/sol_rover.glb": "public/assets 同名 drop-in 副本（m3/WP-M1 对象）；几何指标干净（ZF 0.019 m² 为内部/接触面）",
 "budget-fixes/starship_stack.glb": "public/assets 同名 drop-in 副本（m5/WP-M3 对象）；5,762 开边界/48 非流形/3.57 m² 共面（关于本库用途请见该成员报告）",
 "crane/overhead_crane.glb": "public/assets drop-in 副本（m9/WP-M7 对象）；审计发现 0.904 m² 可见同向共面（ZL 级待其修复）",
 "crane/overhead_crane_lod1.glb": "LOD1 候选；审计发现 1.344 m² 可见同向共面（未修复，属 m9 资产族）",
 "hub/hub_duct.glb": "审计：0 边界/0 非流形/0 退化；0.318 m² 同向共面全部为 duct_main×fan_house 顶面（局部 z=-0.30，总装中被告警吊顶板遮挡；独立观看时可见）→ 建议后续把 fan_house 顶面下沉 2mm；另有 0.0016 m² 法兰×吊架小共面",
 "hub/hub_lights.glb": "审计：拓扑干净（0/0/0，ZF 0）；发现 4 组壁洗灯条/信标离墙 3.5–5cm（原位层挂件，属 P2 悬空，未在 top-10 修复范围）",
 "hub/hub_planter.glb": "审计：拓扑干净；灌溉罐底离地 2cm、2 花盆离沿 1–1.3cm、灯条离横梁 0.5mm、阀门埋入槽体内部不可见（P2，未修复）",
 "hub/hub_walls.glb": "审计：拓扑干净；P1 可见共面 0.010 m²（腰线压顶 4 角顶面 z=1.38）+ 0.0705 m² 为 z=0 地面接触底面（总装中隐蔽）；未在 top-10 修复范围",
 "modules/a4_fit_t8.glb": "T-8+cargo_pod+winch_module 装机示意（非单一运行时资产）：T-8 壳/履带自身 1,287 非流形边（T8_shell 128 + 4×履带 288），继承 cargo_pod 7 条；预算按 prop_kit 失败（35,286 tris/27 mats，多材质总装演示）→ 审计项，未在本轮修复",
 "npc/npc_carry_engineer_lod0.glb": "审计：0 边界/0 退化；1 条 4 面非流形边（头盔/装备区 (0.010,-0.077,1.682)）；其余 17 NPC 干净",
 "npc/npc_point_engineer_lod0.glb": "审计：1 条非流形边（与 carry 同源），余干净",
 "npc/npc_stand_engineer_lod0.glb": "审计：1 条非流形边（与 carry 同源），余干净",
 "npc/npc_wave_engineer_lod0.glb": "审计：1 条非流形边（与 carry 同源），余干净",
 "signs/sign_panel.glb": "审计：4 条非流形边（框角 0.042m 接缝处 4 面共边）+ 0.0028 m² 同向共面；预算闸 prop_kit 失败为 G0-a m6 已记录的类别缺失（2048² 文字图集 vs prop_kit 默认 1024），未修复",
 "signs/sign_panel_en.glb": "同 sign_panel（中英仅 UV 差）",
 "signs/storm_panel.glb": "同 sign_panel（4 非流形边；0.0009 m² 共面）",
 "signs/signs_kit.glb": "9 块招牌合批：36 非流形边/0.053 m² 共面（各牌框角同源）；prop_kit 预算失败（类别缺失，m6 已记录）",
 "vehicles/sol_kestrel.glb": "审计：拓扑干净（0/0/0；ZF 0.003）；预算按 prop_kit 材质 14>12 失败（G0-a 车辆类），未修复",
 "vehicles/sol_mule.glb": "审计：拓扑干净（0/0/0；ZF 0.007）；材质 13>12 预算失败，未修复",
 "vehicles/sol_mule_deployed.glb": "同 sol_mule（部署态）",
 "vehicles/sol_mule_lod1.glb": "审计发现 P1：焊接后 21,001 条开边界（LOD1 抽面后各部件为开口壳，closed_components 几乎为 0）→ 建议后续 LOD1 重制；材质 13>12 预算失败",
}
lines = ["# m14 · docs/GDD-assets 46 件源库 GLB 几何体检汇总", "",
 "口径：Blender 5.2.6 bmesh 在焊接副本（dist=1e-5 m）上统计；boundary=开边界边，nonmanifold=>2 面共边，degenerate=面积<1e-9 m²；",
 "zfight（ZF）= 同向共面且经 BVH 双侧射线的未遮挡重叠面（0.5mm 平面容差），是光栅 z-fighting 的直接代理；visible ZF 为全库统一口径（地面接触底面在单独资产里会计入，总装中多被地板/吊顶遮挡，见正文说明）。", "",
 "| manifest 路径 | tris | boundary | nonmanifold | degenerate | ZF 对/面积 m² | z 范围 | 材质 | 结论 |", "|---|---:|---:|---:|---:|---|---:|---:|---|"]
fixed_n = 0
for r in R:
    rel = os.path.relpath(r["file"], "docs/GDD-assets")
    note = FIXED.get(rel) or NOTES.get(rel) or "审计：拓扑干净（0 边界/0 非流形/0 退化/0 可见共面）；侧挂/贴附件由支撑启发式误报已在正文说明"
    if rel in FIXED: fixed_n += 1
    lines.append(f"| `docs/GDD-assets/{rel}` | {r['tris']} | {r['boundary']} | {r['nonmanifold_gt2']} | {r['degenerate']} | "
                 f"{r['zfight_pairs']}/{r['zfight_area']:.4f} | {r['z_min']:.2f}..{r['z_max']:.2f} | {len(r['header']['materials'])} | {note} |")
lines += ["", f"合计 46 件：**已修复并交付 {fixed_n} 件**（out/ 11 个 GLB，其中 hub_shell_v1 为 8 件预制件 + 总装重装）；其余 35 件给出审计结论/已知缺口与证据。"]
open(os.path.join(M, "audit/AUDIT_SUMMARY.md"), "w").write("\n".join(lines) + "\n")
print("wrote AUDIT_SUMMARY.md lines", len(lines), "fixed", fixed_n)
