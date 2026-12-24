# G0-a 精工资产（候选替换件）

> 第三轮蜂群 `smy1jjz8j` 实建的 3D 资产精选（GLB + 关键预览）。完整构建脚本、审计、全部 Cycles 预览、报告见 `docs/g0a-refs/<member>/`。
> **未写入 `public/assets/`**：这些是候选替换件；入库前请在仓库根按 `docs/GDD/G0-A-PACK.md` §5 复跑构建/审计，并走 W0 的验收与回归。

| 目录 | 内容 | 来源 | 关键数字 |
|---|---|---|---:|
| `hub/` | `hub_shell_v1.glb` + 12 个 prefab（floor/walls/ceiling/portal/window/wayfind/console/lounge/storage/planter/lights/duct）+ 4 张室内/街面预览 | m2 A1 | 18×12×4.2 m；18,052 tris；8 draw；8 材质；1,578 KB；13/13 PASS |
| `crane/` | `overhead_crane.glb`（LOD0）、`overhead_crane_lod1.glb` + 3 张预览 | m16 A5 | LOD0 22,780 tris / 2.16 MB / tex 5.50 MB；LOD1 5,444；0 开边界；基准差 ≤1.5 mm |
| `vehicles/` | `sol_mule.glb` / `_lod1.glb` / `_deployed.glb`、`sol_kestrel.glb` + 4 张预览 | m10 A8、m11 A7 | M-2 25,732 tris/1.14 MB/9 槽+7 硬点；KS-2 23,436 tris/448 KB/14 材质 |
| `modules/` | `cargo_pod.glb`、`winch_module.glb`、`a4_fit_t8.glb`（T-8 装机示意）+ 3 张预览 | m3 A4 | 2,440 / 2,354 tris；6 材质/1024 图集；T-8 零穿插（间隙 5.0/5.5 mm） |
| `npc/` | 16 个 `npc_<pose>_<outfit>_<lod>.glb`（站/招手/搬运/指向 × 工程白/矿工橙 × LOD0/LOD1）+ 2 张接触表 | m4 A2 | LOD0 7,128–7,652 tris；LOD1 1,664–1,852；3 材质；16/16 PASS |
| `signs/` | `sign_panel.glb`、`sign_panel_en.glb`、`storm_panel.glb`、`signs_kit.glb`、`signs_atlas_2048.png` + 3 张预览 | m6 A3 | 2048² 图集；1 材质/1 draw；中英仅差 UV 16 字节；207/207 tests，零豆腐块 |
| `budget-fixes/` | `astronaut.glb`、`sol_rover.glb`、`starship_stack.glb`、`drum_crate.glb` + 4 张 after 预览 | m9 A6 | astronaut 11,428 tris；sol_rover 31,816；starship_stack 41,700；drum_crate tex 5.73 MB；全库 23→27 PASS |

**约定提醒**
- 坐标/朝向：米制、Blender z-up，各成员报告里注明了 `+Y 面朝 → glTF −Z` 或 `−Y 车头 → glTF +Z` 的具体约定；装配前请看各自 `REPORT.md` §尺寸/原点/朝向。
- 贴图已打包进 GLB（或纯 PBR 因子材质，0 贴图），无外部引用。
- 运行环境未验证：本 VM 无 node/Chromium，未在 Three.js/Electron 里实测 draw call、LOD 切换与材质名重染（静态核对已做）。
