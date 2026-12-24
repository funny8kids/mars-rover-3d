# m9 / 方向 d7 — 交付物索引

- `report.md` — **主报告：GDD §9《玩法创新深挖与新机制候选》**（约 1000 行；含 5 个新机制 M1–M5 + 3 个砍掉备选 X1–X3、机制×四支柱耦合矩阵、切片插入点、2/6/12 周排期、砍单决策树、验收测试表、12 条风险）。
- `slice-tasks.csv` — 23 条 backlog 任务（id, mechanism, scope, milestone, estimate_pd, level, depends, files, DoD_test）。人日与 `report.md` 一致：Slice 15（含可选 M4-lite 4；必做 11）、Launch 54、1.0 合计 69、2.0 28。
- `ref/verify.py` — 所有引用数值的复算入口（numpy；`python3 verify.py`）。
- `ref/RESULTS.md` / `ref/RESULTS.txt` — 复算结果摘要与完整输出。
- `ref/eye_check.py`、`ref/rdf_check.py`、`ref/tether_check*.py`、`ref/tow_check.py` — 各机制的详细校验脚本（verify.py 是精简整合版）。

约束：只读核查仓库 `fe0115e`（1.4.0）；未修改 `src/`、`public/`、`docs/`、`tools/`。
