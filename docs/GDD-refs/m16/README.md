# m16 / 方向16 · 红队交付物索引

主报告：**[RISK-REGISTER-3A.md](RISK-REGISTER-3A.md)**（~900 行，可直接并入 `docs/GDD/` 附录与 `docs/GDD/00-decisions.md`）

| 文件 | 用途 |
|---|---|
| [RISK-REGISTER-3A.md](RISK-REGISTER-3A.md) | 红队主报告：§0 一页结论 → §1 1.4.0 基线 → §2 体量数学 → §3 风险登记册（30 条 + Top12 卡）→ §4 反方 → §5 P0/P1/P2/X 砍单 → §6 Gate G0–G4 → §7 回落方案 → §8 注水检测指标与 schema → §9 分阶段与人日（WP）→ §10 仓库 file:line 映射 → §11 合稿清单/冲突裁决 → §12 复现/来源/未验证 |
| [risk_register.csv](risk_register.csv) / [risk_register.json](risk_register.json) | 30 条风险的结构化版本（id, category, risk, P, I, E, tier, evidence, leading_indicator, trigger, mitigation, contingency） |
| [risk_heatmap.md](risk_heatmap.md) | P×I 热图 |
| [GATES.md](GATES.md) / [gates.csv](gates.csv) | G0–G4 共 35 条预注册 Gate 判据（34 hard / 1 soft）与不过 Gate 的处置 |
| [SLICE-GUARDRAILS.md](SLICE-GUARDRAILS.md) | 15 分钟切片红队护栏：能做什么、不许做什么、8 个盲测问题与阈值、停止规则 |
| [metrics_baseline.txt](metrics_baseline.txt) | 1.4.0 只读基线实测输出（行数/资产/内容计数/孤儿模块/git） |
| [metrics_collect.py](metrics_collect.py) | 复现上面基线的脚本（只读仓库；`python3 metrics_collect.py`） |
| [risk_data.py](risk_data.py) | 风险登记册唯一数据源；运行后重写 CSV/JSON/热图 |
| [gate_data.py](gate_data.py) | Gate 唯一数据源；运行后重写 gates.csv / GATES.md |

## 30 秒版

- 1.4.0 首通 ≈ 60–100 min（m5 最终 74.9 min），目标 20–30 h 是 **12–30×**；主线 8–10 h 是 **25–50×**。
- 公开 3A 预算 $200M–$700M；m5 说 3A 体量 100,000–300,000 人日、本作 963 pd = 0.5%；git 作者 = 1 人 + Qoder。
- 1.4.0 已把雷达/教程静默移出（4 个孤儿模块共 1,059 行 = src 4.5%）；10 根 GLB 从未加载（m14）；没有 CI（VERIFICATION:262）；没有真人盲测；最低配置未定。
- 建议：**“3A 方向 · 2AA 执行 · 切片先行”**。1.0 默认盘 = 3 城区 ≤1.5 km² / 3 幕×3 天 / 4–6 h 主线 / 10–15 h 总量 / 3 车 4 槽 / 3 量表 / 8 角色 / 12 手写任务 / 60–80 合同规则 / 1 个新机制。
- 先过 G0（2 周 15 分钟切片）→ G1（第 6 周 Act 1）→ G2（第 12 周内容引擎）→ 再决定 P3A / P2AA / P1.5。

## 复现

```bash
cd .ultramath/smy1hm2bk/m16
python3 metrics_collect.py > metrics_baseline.txt
python3 risk_data.py
python3 gate_data.py
```

注意：工作区无 `node_modules/`、`dist/`、`release/`，我**没有运行游戏或 CDP 测试**；运行时数字全部引自 `docs/Afterglow-release.md` 与 `docs/VERIFICATION.md`（逐条标行号）。外部来源见主报告 §12.2。
