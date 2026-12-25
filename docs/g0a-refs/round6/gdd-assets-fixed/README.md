# Round 6 · docs/GDD-assets 源库预制件修复件（11 件）

From `.ultramath/smy28e0d8/m14/out/`（WP-M12 · GDD-assets 源库预制件抽查修复）。
这些是 `docs/GDD-assets/` 源库对应预制件的**修复替换候选**（未覆盖源库，`MANIFEST.json` 仍记录原始入库件）：

| 文件 | 对应源库路径 | 主要修复 |
|---|---|---|
| hub_storage.glb | docs/GDD-assets/hub/hub_storage.glb | 储物箱悬空 13.5 cm / 油桶穿模 / 斜撑 z-fight 0.315 m²；bbox z_max −0.055（顶层桶落回层板） |
| hub_lounge.glb | docs/GDD-assets/hub/hub_lounge.glb | 壁架方向错 90° 横伸 1.30 m / 5 件悬空 / 屏幕竖插穿桌；bbox x_max −0.34 |
| hub_console.glb | docs/GDD-assets/hub/hub_console.glb | 3 台显示器整组悬空 14–16 cm、凳柱悬空 5 cm（新增 3 穿线法兰） |
| hub_window.glb | docs/GDD-assets/hub/hub_window.glb | 窗闩悬空 25 mm、窗棂 24 对共面 |
| hub_wayfind.glb | docs/GDD-assets/hub/hub_wayfind.glb | 框角 63 对共面、吊牌/斜撑/洗墙灯悬空 |
| hub_ceiling.glb | docs/GDD-assets/hub/hub_ceiling.glb | 檐口/检修口框共面、检修板 5 mm 缝 |
| hub_floor.glb | docs/GDD-assets/hub/hub_floor.glb | 琥珀导引嵌条 14 对共面（改三层嵌条） |
| hub_portal.glb | docs/GDD-assets/hub/hub_portal.glb | 门扇/招牌框 118 对共面、托架/拉手悬空 |
| cargo_pod.glb | docs/GDD-assets/modules/cargo_pod.glb | 7 条非流形边→闭合流形、顶筋 8.4 mm 悬空、贴花内收 |
| winch_module.glb | docs/GDD-assets/modules/winch_module.glb | 顶拉杆悬空 39 mm、滚轮/销轴浮缝、撑脚搭接 |
| hub_shell_v1.glb | docs/GDD-assets/hub/hub_shell_v1.glb | 12 模块套同一修复重装；可见共面 236 对/0.354 m²→48 对/0.120 m²，bbox/材质/节点 0 差 |

验证：m14 预算闸 11/11 PASS、three GLTFLoader 11/11 PASS、`verify_repairs.py` 97/97 PASS、
两次重建 sha256 一致；m16 质量闸 9/11 PASS + `hub_lounge`/`hub_storage` 两件 bbox 豁免（修缺陷必然）。
完整报告与审计在 `.ultramath/smy28e0d8/m14/`（未入库）。
