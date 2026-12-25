# m3 — `thunder_lightning.js`（R9 天穹演出 · 程序化雷暴）

**WP**：`thunder_lightning.js`（新建，仅依赖 `three`）
**状态**：`STATUS: READY`

---

## 1. 交付物

| 路径 | 字节 | sha256 |
|---|---|---|
| `out/thunder_lightning.js` | 27,588 | `525f3d1d3100a1226a842704e229bb9f16cf3c620d11c31c7951d156627e18ff` |
| `out/selftest.mjs` | 29,094 | `9f70a63b5117ac84fa888893f1b7adea2a2a58cf044cde54f3fff7ac880ce1a6` |
| `scripts/glsl_validate.py` | 4,934 | `994e8bafb73b80cde71ced0ca0aa350d372b8af065ac7ea3b1ccf41334528489` |
| `scripts/probe.mjs` | 7,996 | `c69ab7c88ee8f6fb00cc695e5457f7d9ba2abbb184d3d0386cc21c93e93167e4` |
| `scripts/integration_probe.mjs` | 2,406 | `fd553da8b2ff7d851f7cc09987d70d6cb4a090f4edd820021da271f18f3ab455` |

审计/证据（`audits/`）：`selftest.txt`、`selftest_gc.txt`、`glsl_validate.txt`、`glsl_validate.json`、
`runtime_probe.json`（m15 探针）、`integration_probe.json`（× m6 sky v3）、`probe_summary.json`（几何/调度/包络实测）。

---

## 2. API 契约

```js
import { createThunder } from './fx/thunder_lightning.js';
const thunder = createThunder(scene, { pixelRatio, env, sky });
// → { group, update(dt, elapsed, camera, state), setPixelRatio(pr), resize(w,h),
//     dispose(), counts, flash, trigger(strength), materials, uniforms, config }
```

* 仅 `import * as THREE from 'three'`；`export function createThunder` + `export default createThunder`。
* `group.name = 'thunder-lightning'`，`userData.rsbNoMerge = true`；子节点 `thunder-bolt`（1 draw）+ `thunder-glow`（fallback，1 draw）。
* `update(dt, elapsed, camera, state)`：读 `state.nightF / stormF`（缺省/NaN 安全）；`camera / state / opts.env / opts.sky` 全部可选；`camera === null` 保持上一机位；`elapsed` 缺省时用 `dt` 累加。
* `flash`：普通数字字段，每帧写 `0..1`；同时写 `opts.env.flash = flash`（若 `opts.env` 存在）与 `opts.sky.mat.uniforms.uFlash.value = flash`（若存在；支持创建后延迟挂载）。
* `trigger(strength = 1)`：立即落雷（强度 clamp 0..1）并按当前节奏重排下一次；返回 boolean（dispose 后返回 false）。
* `opts`：`seed`（默认 `0x52A3D19E`）、`pixelRatio`、`widthScale`(0.25–2.5, 1)、`brightness`(0.25–2.5, 1，仅乘闪电亮度，不改 `flash` 上限)、`auto`(默认 true；false = 仅 `trigger`)、`glow`(默认 true；false 则不建 fallback 网格，预算 1 draw)、`env`、`sky`。
* `counts` **全部为有限数值**（便于 QA `Number.isFinite` 遍历）：
  `ribbons, maxRibbons=5, verts, maxVerts=330, boltTris, maxBoltTris=320, glowTris=64, tris, maxTris=384, draws=2, activeDraws, maxDraws=2, strikes, flash, nightF, stormF, schedule(0 晴/1 暴), nextIn, skyFlash(0/1), glow(0/1), lastRadius, lastTopY, lastBottomY, lastAzimuth`。
* `uniforms.bolt = {uFlash, uTime}`，`uniforms.glow = {uFlash, uAz}`；`materials.bolt / materials.glow`。

---

## 3. 视觉与算法

### 3.1 分叉电弧（1 draw，`thunder-bolt`）

* **单一合并网格**：固定容量 `5 ribbons × 33 pts × 2 列 = 330 verts`、`960 idx`（`DrawRange` 按实际段数收缩）；5 个 `BufferAttribute` 全部 `DynamicDrawUsage`，落雷时原地重写并 `needsUpdate`。
* **落雷重算**：`strikeRand = mulberry32(seed ^ 0x5A5A5A5A)`（与调度流 `schedRand = mulberry32(seed ^ 0xA5A5A5A5)` 独立，改节奏不会改电弧形状）。
* **拓扑**：主道 32 段 + 2–3 条分叉（16 段，从主道 12–54% 处按局部水平切向 ±(0.50–1.25) rad 分出）+ 0–1 条子分叉（8 段，从某条分叉 3–7/16 处再分出）→ **3–5 条 ribbon**。中点位移（Φ=2^5/2^4/2^3，振幅 0.052r / 0.07·len / 0.07·len，每层 ×0.56；水平垂直主弦 + 28% 竖向抖动）。
* **摆位**：以相机 xz 为圆心、方位在「相机水平视场中央 72%」内（由 `camera.projectionMatrix.elements[0]` 自适应 `atan((1/p0)·0.72)`，clamp 0.25–0.75 rad，默认 0.60 rad，即 16:9/55° 时 ±33.7°；相机缺失时用固定前向 −Z）；半径 **r 900–1500 m**；主道顶 **y 840–900 m**、底 **y 250–330 m**；分叉端点 clamp ≥ 250 m；水平漂移 ±0.085r。
* **线宽**（世界米，随距离等比 → 屏幕宽度稳定）：主道 `r·(0.011–0.016)`（≈10–24 m，1080p/55° 下约 11–25 px 四边带；亮芯 ≈7 px、光环 ≈19 px）、分叉 `r·(0.006–0.009)`、子分叉 `r·(0.0045–0.0065)`。VS 渐细 `0.62→1.12→0.42` + 10% 电颤 `sin(73t+41·along+7·kind)`。
* **camera-facing**：VS `side = normalize(cross(aTangent, cameraPosition - wp))`，两列顶点沿 `side·aSide·w` 展开；与相机位置实时一致（零 CPU 更新）。
* **配色（白青→紫）**：FS `core = exp(-30a²)`、`halo = exp(-4.5a²)`；`violet(0.46,0.22,1.0) → cyan(0.62,0.88,1.0) → white`（芯部白），`amp = (1.45·core + 0.42·halo)·vBright·ends·uFlash`；沿程首 3.5% / 末 10% 淡出；四边带边缘严格衰减到 0（无硬边）。additive、`depthWrite:false`、`depthTest:true`、`fog:false`、`DoubleSide`、`frustumCulled:false`、`renderOrder 20`。
* **实测（50 次落雷，`audits/probe_summary.json`）**：ribbon 数直方图 `{3:14, 4:23, 5:13}`；bolt tris **128–176**（≤320）；verts ≤186（≤330）；半径 900.3–1493.3 m；顶 841.4–900.0 m；底 250.4–328.7 m；顶点 y 范围 250.0–900.0 m。8 个 seed 投影抽检：NDC x ∈ [−0.72, 0.74]，**水平 100% 在画内**；水平 55° 相机下竖直在画比例 37–81%（上端因 250–900 m 高度要求常出画，见 §8）。

### 3.2 双闪包络（确定性、闭式）

```
0 ≤ t < 0.18 :  f = min(1, t/0.012) · exp(-t / 0.05)      // 主闪：0.12 s 剩 8.9%
t ≥ 0.18     :  f = 0.78 · exp(-(t-0.18) / 0.09)          // 次闪（t=0.18 瞬时回击），t=0.18+0.18 剩 ~10%
t > 0.72     :  active = false, f = 0
flash = clamp01(f · triggerStrength · smoothstep(0.25, 0.45, nightF))
```

* 主闪 0.12 s（`MAIN_TIME=0.12`，`τ=MAIN_TAU=0.05`）；次闪在 0.18 s 后（`T_SECOND=0.18`，`SEC_AMP=0.78`，`SEC_TAU=0.09`）；总时长 0.72 s；永不超过 1（selftest 全程断言）。
* **240 Hz 实测**：主峰 `0.7788`（t=0.0125）；`f(0.12)=0.0892`；`f(0.18)=0.0278` → 次闪峰 `0.7516`（t=0.1833）；`f(0.25)=0.3584`；`f(0.50)=0.0223`；最后非零 0.7167 s；全程 max 0.7788。60 fps 采样主峰 0.7165（selftest 4.6/4.10 断言 ≥0.6）。
* `flash` 同时写：`opts.env.flash`、`opts.sky.mat.uniforms.uFlash.value`、`api.uniforms.bolt.uFlash.value`、`api.flash`、`counts.flash`、fallback `uniforms.glow.uFlash.value`。

### 3.3 低空天幕辉光 fallback（≤1 draw，`thunder-glow`）

* 仅当 `opts.sky?.mat?.uniforms?.uFlash` **不存在**时启用；若之后才挂上 sky v3，update 惰性检测后自动让位（`skyFlash=1`，glow 隐藏）。
* 几何：`CylinderGeometry(1700, 1700, 900, 32, 1, true)` 平移 y+550（覆盖 y 100–1000 m），**64 tris**；`BackSide`、additive、`depthWrite:false`、`depthTest:true`、`fog:false`、`renderOrder 19`。激活时每帧把网格 xz 贴到相机。
* FS：`band = smoothstep(0,0.10,vH)·(1−smoothstep(0.22,0.92,vH))`（贴低空、向上淡出）、按落雷方位加权的 `azF = 0.30 + 0.70·smoothstep(−0.4, 0.95, dot(dir, uAz))`、冷白蓝渐变 `(0.32,0.36,0.85)→(0.74,0.88,1.0)`，幅度 `band·azF·uFlash·0.62`。
* 与 sky v3 同用时：只写 `uFlash`（m6 实测通道最大 +0.22、无过曝），glow 不画 → 落雷期间 `activeDraws = 1`。

### 3.4 确定性调度

| 条件 | 间隔 / 行为 |
|---|---|
| 晴夜（`stormF ≤ 0.4`） | 12–26 s（`12 + rand·14`） |
| 暴风（`stormF > 0.4`） | 4–9 s（`4 + rand·5`） |
| 夜间门限 | `nightF > 0.25` 才排程；输出再乘 `smoothstep(0.25,0.45,nightF)` → `nightF ≤ 0.25` 时 `flash ≡ 0` |
| 模式切换（open 状态下） | 立即按新节奏重抽下一次间隔 |
| `trigger()` | 立即落雷并把 nextAt 设为 `t + 当前节奏间隔` |
| 时钟回退 / 跳变 | 自动复位 active/gate（`elapsed` 归零安全） |

* 无 `Math.random` / `Date` / `performance.now`；PRNG 为 mulberry32；同 seed + 同状态序列 + 同 trigger 时刻 → `flash` 序列与顶点缓冲**逐位一致**（selftest 10.2/10.3）。
* **实测**（`probe_summary.json`）：
  * 晴夜 600 s：31 次，首次 21.73 s，间隔 **12.97–25.90 s**（均值 18.92 s）；
  * 暴风 300 s：45 次，首次 5.40 s，间隔 **4.37–8.97 s**（均值 6.55 s）；
  * 暮色+暴风（nightF=0）120 s：0 次 / maxFlash 0；nightF=0.3+暴风 120 s：18 次，maxFlash **0.0976 ≤ 0.15625**（= smoothstep(0.25,0.45,0.3)）。

---

## 4. 预算 / 性能（std / hi / ultra 相同，无画质档缩放）

| 项 | 数值 |
|---|---|
| draws（分配上限） | **2** = bolt 1 + fallback glow 1（sky v3 接入后落雷时实际 **1**；`glow:false` 时预算 1） |
| tris（上限） | **384** = bolt ≤320 + glow 64（实测 bolt 128–176） |
| verts | ≤330（实测 ≤186，固定缓冲 330） |
| 材质 | 2 个 `ShaderMaterial`（无贴图、0 texture、0 sampler） |
| 顶点缓冲 | position 990f(3,960 B) + aTangent 990f(3,960 B) + aSide 330f(1,320 B) + aParam 1320f(5,280 B) + index 960×u16(1,920 B) ≈ **16.4 KB** |
| glow 几何 | 32 段开口圆柱，64 tris（≈ 192 顶点以内，<10 KB） |
| CPU/帧 | `update()`：读 state/相机 + 若干标量 + uniform 赋值（O(1)）；落雷帧原地重写 ≤186 顶点（<0.1 ms 量级），无 GC |
| 分配 | update / startStrike / emitRibbon / genPolyline **零对象分配**（源码 static 扫描无 `new`/数组字面量/对象字面量；`--expose-gc` 探针 1800 帧 + 6 次落雷堆增量 **−0.8 KB**；引用稳定性断言 12.2 PASS） |
| 调度开销 | 每帧一次比较；`nextAt` 标量 |

---

## 5. 验证与审计（全部在本机可复跑）

```bash
# 语法
.scratch/node/bin/node --check .ultramath/smy2mscs2/m3/out/thunder_lightning.js
.scratch/node/bin/node --check .ultramath/smy2mscs2/m3/out/selftest.mjs
# 自测（110 项；加 --expose-gc 为 111 项）
.scratch/node/bin/node .ultramath/smy2mscs2/m3/out/selftest.mjs
.scratch/node/bin/node --expose-gc .ultramath/smy2mscs2/m3/out/selftest.mjs
# GLSL ESSL 1.00（4 个 shader）
python3 .ultramath/smy2mscs2/m3/scripts/glsl_validate.py
# 实测探针 / 集成探针 / m15 运行时契约探针
.scratch/node/bin/node .ultramath/smy2mscs2/m3/scripts/probe.mjs
.scratch/node/bin/node .ultramath/smy2mscs2/m3/scripts/integration_probe.mjs
.scratch/node/bin/node .ultramath/smy2mscs2/m15/out/runtime_probe.mjs .ultramath/smy2mscs2/m3/out/thunder_lightning.js
```

结果：

* `node --check`：两文件 **PASS**。
* **selftest：110/110 PASS**（`audits/selftest.txt`）；`--expose-gc`：**111/111 PASS**，堆增量 −0.8 KB（`audits/selftest_gc.txt`）。覆盖 13 组：
  1. API/默认构造/布局/材质标志；2. 120 帧无相机/无 sky/无 env 不崩、`flash∈[0,1]`、前 2 s 不落雷；3. 相机 stub/null 切换；4. `trigger` + 双闪包络形状（主峰≥0.6、f(0.12) 衰减、次峰≥0.45、单调衰减、≤0.72 s）+ `env.flash`/`sky.uFlash`/`bolt.uFlash` 三处同步 + sky 存在时只 1 draw；5. 无 sky 时 fallback glow（2 draws、tris=bolt+64、贴相机、退场）；`glow:false`；6. 几何边界/ribbon 3–5/缓冲不溢出/主道上下端点；7. 晴夜 150 s 间隔 12–26 s；8. 暴风 90 s 间隔 4–9 s；9. 夜间门限（nightF 0 / 0.2 / 0.3 的 sstep 门控）；10. 确定性（1350 帧 flash 逐位相等、顶点/切向/参数/索引逐位相等、异 seed 不同形状）；11. 晴↔暴模式切换重排；12. 240 帧 + 2 次 trigger 后统一对象/数组引用全部不变（零分配）；13. 惰性 sky 挂载、`setPixelRatio/resize` 容错、`dispose` 幂等与输出清零。
* **glslangValidator ESSL 1.00**：`BOLT_VS / BOLT_FS / GLOW_VS / GLOW_FS` **4/4 PASS**，无 GLSL3 `texture()` / in-out / 动态数组 / 非字面量循环（`audits/glsl_validate.txt`）。
* **m15 `runtime_probe.mjs`**：`ok: true`，`returnKeys = [config, counts, dispose, flash, group, materials, resize, setPixelRatio, trigger, uniforms, update]`，`flash0=0 flash5=0`，`counts.draws=2, maxTris=384`（`audits/runtime_probe.json`）。
* **× m6 `sky.js` v3 集成探针**：`sky.mat.uniforms` 含 `uFlash`；`skyFlashWired=true`；maxFlash 0.7516；`fallbackGlowVisibleWithSky=false`；`maxActiveDraws=1`；闪光结束与 `dispose` 后 `sky.uFlash=0, env.flash=0`；**ok: true**（`audits/integration_probe.json`）。
* **投影抽检**（8 seeds × 55° 16:9 水平相机）：NDC x ∈ [−0.72, 0.74] 全在画内；bolt 四边带屏幕宽度 ≈23–25 px（1080p）。

---

## 6. 集成注意点（给协调者）

1. **import / 创建**（`src/main.js`）：
   ```js
   import { createThunder } from './fx/thunder_lightning.js';
   let thunder = null;                       // 与 neonWeather/skyHolo 同列
   // env、sky 建好之后（sky = createSky(scene)，env = new Environment(...)）：
   thunder = createThunder(scene, { pixelRatio: renderer.getPixelRatio(), env, sky });
   ```
2. **每帧调用顺序**：`thunder` 需要 `st = env.state`。推荐二选一：
   * **同帧灯光耦合（推荐）**：把 `thunder?.update(dt, elapsed, camera, st);` 放在 `env.update(dt, rover.group.position, elapsed, renderer, _viewDir);` **之前** —— m7 env v3 在 update 内读 `this.flash`（不自行衰减），这样天空/电弧与 hemi/amb/fill/雾色同帧闪；`st` 是上一帧的 `nightF/stormF`（变化缓慢，无感）。
   * 或放在 `skyHolo?.update(...)` 之后：读取最新 `st`，`env.flash` 晚一帧生效（16 ms 滞后，可接受）。
   * 若放在 `env.update` 之后，m7 的 `this.flash` 不会自己清零 —— 但 thunder 每帧都把 `env.flash` 写成当前值（闪光结束写 0），所以不会残留。
3. **sky v3**：`thunder` 每帧写 `sky.mat.uniforms.uFlash.value = flash`（含 0），`setSun` 不碰 `uFlash`；检测到 `uFlash` 后 fallback `thunder-glow` 自动不渲染（落雷时 active draws = 1）。**不要**再把 `uFlash` 交给 m5 的 `uShow` 逻辑；两者独立。
4. **resize / 自动降采样**：在现有 `neonWeather/skyHolo` 的 `setPixelRatio`、`resize?.()` 两处旁追加：
   ```js
   thunder?.setPixelRatio(renderer.getPixelRatio()); thunder?.resize?.(innerWidth, innerHeight);
   ```
5. **dev-api（便于 m13/m16 QA 与实拍）**：
   * 上下文加 `get thunder() { return thunder; }`，并把 `thunder: thunder?.counts` 并入 `neon()` 返回的 `{life, weather, holo, thunder}`（counts 全数值有限）。
   * 拍照/验收要拍到闪电：`window.__RSB.thunder.trigger()` 后连调 `window.__RSB.shootFrame(1/30)` 2–3 次（photo 模式下 `tick()` 跳过主 update，只靠 `shootFrame` 推进；trigger 后 age 0.017 s 主峰 ~0.72，0.18 s 后次闪 ~0.75，0.72 s 归零）。
6. **m4 `night_audio`**：`createNightAudio({ getFlash: () => thunder?.flash ?? 0, ... })` —— 上升沿自动触发雷声；闪电节奏即音频雷声节奏（晴 12–26 s / 暴 4–9 s）。
7. **m5 `night_show`**：无需改动（不引用 thunder）；m6 `uShow`、m7 `tune/flash` 各自独立。
8. **dispose**：`thunder?.dispose()` 会移除 group、释放几何/材质，并把 `env.flash`、`sky.uFlash` 清零。

---

## 7. 旋钮速查

| 旋钮 | 默认 | 说明 |
|---|---|---|
| `opts.seed` | `0x52A3D19E` | 调度流与几何流均由其派生；确定性 |
| `opts.widthScale` | 1（0.25–2.5） | 所有 ribbon 宽度倍率 |
| `opts.brightness` | 1（0.25–2.5） | 仅电弧着色亮度（不改 `flash` 上限） |
| `opts.auto` | true | false = 只响应 `trigger()` |
| `opts.glow` | true | false = 不建 fallback 天幕辉光（预算 1 draw） |
| `opts.env / opts.sky` | 无 | 可选；sky 有 `mat.uniforms.uFlash` 即接管闪光 |
| `api.trigger(strength)` | 1 | 立即落雷，`strength∈[0,1]` |
| `api.uniforms.bolt.uFlash / uTime` | 0 | 只读调试 |
| `api.uniforms.glow.uFlash / uAz` | 0 / (0,1) | fallback 均匀量 |
| `api.config` | — | 间隔/时长/阈值只读快照（`clearInterval [12,26]`, `stormInterval [4,9]`, `mainTime 0.12`, `secondAt 0.18`, `secondAmp 0.78`, `strikeSeconds 0.72`） |

---

## 8. 遗留 / 未做

* **未做真机 WebGL 实拍**：m3 无 Chrome 权限（仅 m13/m14/m16）。观感验证 = 几何/投影数值 + glslang ESSL 1.00 静态编译 + Node 运行时契约 + × m6 sky v3 接线探针。建议 m16 集成后在 night/storm 各拍 1 张 `trigger()` 后 2–3 帧的夜景图，确认闪电亮度与 `uFlash` 天空提亮不过曝（m6 已测 uFlash 通道峰 +0.22、clip 0%）。
* **竖直构图**：WP 要求高度 250–900 m；水平 55° 相机下闪电上端常出画（可见 37–81% 下半段，像从画顶劈下）；若需要全身入画，需 photo 相机抬头或放宽 top 高度范围（不建议改，保持 WP 合规）。
* 无 GLB / 贴图 / 新资源；不修改任何 `src/` 文件（按铁律仅写本目录）。

`STATUS: READY`
