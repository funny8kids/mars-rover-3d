#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RED STARBASE · G0-a/W0 收工一致性扫描器（WP-13 / m13）。

只读扫描（不修改任何被扫描文件）：
  * docs/GDD/**/*.md（含 canon/*.md）
  * docs/GDD-assets/*.md（顶层 README / INTEGRATION）
  * docs/g0a-refs/*/*.md（各成员顶层 REPORT.md / interface-table.md）

检查四项：
  A. 旧值残留：D1 旧风暴时间线（131.41、8:08–8:34、9:56、7:54.5、8:48.5 等）
     与 R08 旧黄金轨迹（t=60 49.4、t=600 56.3、t=690）只能出现在
     已登记的历史章节 / 勘误上下文 / 新旧对照 / 第三轮证据归档白名单中；
  B. 链接：Markdown 相对链接必须可达（历史章节既有死链登记基线白名单并核验归档实体）；
  C. W0 必需文件、D1–D13 覆盖与关键值断言、JSON 可解析、5 件入库资产 sha256 一致；
  D. 路径残留：docs/GDD-refs/smy1jjz8j（已迁 docs/g0a-refs）不得出现。

用法：
    python3 docs/GDD/check-consistency.py
    python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md
    python3 docs/GDD/check-consistency.py --json docs/GDD/consistency-result.json

退出码：全部 PASS -> 0；任一 FAIL -> 1。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parents[2]
GDD = REPO / "docs" / "GDD"
ASSETS = REPO / "docs" / "GDD-assets"
G0A = REPO / "docs" / "g0a-refs"
GDD_REFS = REPO / "docs" / "GDD-refs"
SELF_REPORT = GDD / "CONSISTENCY-REPORT.md"

TEXT_EXT = {".md", ".json", ".py", ".sh", ".txt", ".yml", ".yaml", ".csv"}
FENCE_RE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
LINK_RE = re.compile(
    r"!?\[[^\]]*\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\s*\)"
)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(REPO).as_posix()
    except Exception:
        return p.as_posix()


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO), capture_output=True, text=True, timeout=10,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return "(unknown)"


def escape_pipes(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def clip(s: str, n: int = 110) -> str:
    s = s.strip()
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------------------
# 扫描范围
# ---------------------------------------------------------------------------

def scope_markdown_files() -> list[Path]:
    files: list[Path] = []
    if GDD.exists():
        files += sorted(p for p in GDD.rglob("*.md") if p.is_file())
    if ASSETS.exists():
        files += sorted(p for p in ASSETS.glob("*.md") if p.is_file())
    if G0A.exists():
        files += sorted(p for p in G0A.glob("*/*.md") if p.is_file())
    seen: set[Path] = set()
    out: list[Path] = []
    for p in files:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            out.append(p)
    return sorted(out, key=rel)


def scope_text_files() -> list[Path]:
    """(d) 路径残留扫描：三个目录内的文本文件（g0a-refs 只取顶层成员文件）。"""
    files: list[Path] = []
    if GDD.exists():
        files += sorted(p for p in GDD.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_EXT)
    if ASSETS.exists():
        files += sorted(p for p in ASSETS.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_EXT)
    if G0A.exists():
        for p in sorted(G0A.glob("*/*")):
            if p.is_file() and p.suffix.lower() in TEXT_EXT:
                files.append(p)
        for p in sorted(G0A.glob("*")):
            if p.is_file() and p.suffix.lower() in TEXT_EXT:
                files.append(p)
    seen: set[Path] = set()
    out: list[Path] = []
    for p in files:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            out.append(p)
    return sorted(out, key=rel)


def global_docs_text_files() -> list[Path]:
    """(d) 兜底：docs/ 全目录 + 根 README.md 的文本文件。"""
    files: list[Path] = []
    docs = REPO / "docs"
    if docs.exists():
        files += sorted(p for p in docs.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_EXT)
    root_readme = REPO / "README.md"
    if root_readme.is_file():
        files.append(root_readme)
    return files


# ---------------------------------------------------------------------------
# A. 旧值残留规则与白名单
# ---------------------------------------------------------------------------

OLD_VALUE_RULES = [
    ("OLD-01", r"131\.41(?:3)?", "旧风暴 front→calm 131.41/131.413 s（权威 125.567 s）"),
    ("OLD-02", r"(?<!\d)8[:：]08(?!\d)", "旧 peak 8:08（权威 8:02.0）"),
    ("OLD-03", r"(?<!\d)8[:：]34(?!\d)", "旧 clearing 8:34（权威 8:28.0）"),
    ("OLD-04", r"(?<!\d)9[:：]01(?!\d)", "旧 aftermath 9:01（权威 8:56.0）"),
    ("OLD-05", r"(?<!\d)9[:：]56(?!\d)", "旧 calm 9:56（权威 9:51.0）"),
    ("OLD-06", r"8[:：]08\s*[–—~～\-]\s*8[:：]34", "旧峰值区间 8:08–8:34（权威 8:02.0–8:28.0）"),
    ("OLD-07", r"(?<!\d)7[:：]54\.5(?!\d)", "旧生活舱起尘 7:54.5（权威 7:49.2）"),
    ("OLD-08", r"(?<!\d)8[:：]48\.5(?!\d)", "旧生活舱清尘 8:48.5（权威 8:42.6）"),
    ("OLD-09", r"t\s*=\s*60(?!\d)[^\n]{0,40}?49\.4", "旧黄金轨迹 t=60 pulse 49.4（权威 52.0；49.4 实际在 t=90）"),
    ("OLD-10", r"t\s*=\s*600(?!\d)[^\n]{0,40}?56\.3", "旧黄金轨迹 t=600 pulse 56.3（权威 86.7）"),
    ("OLD-11", r"t\s*=\s*690(?!\d)", "旧黄金轨迹 t=690（有效采样止于 670；权威 t=660=89.0）"),
]
OLD_VALUE_RULES_COMPILED = [(rid, re.compile(rx), desc) for rid, rx, desc in OLD_VALUE_RULES]

# 勘误/修正/对照上下文关键词：非白名单文件里，旧值只能出现在这些语境中
ERRATA_CONTEXT_RE = re.compile(
    r"旧|作废|过时|勘误|修正|更正|已改|改为|不是|而非|替代|弃用|废弃|已废|"
    r"原值|旧值|误算|漏算|错误|不成立|被修正|已被|已过时|历史|对比|基线|废止|"
    r"superseded|deprecated|obsolete|errata|corrigendum|\bold\b",
    re.IGNORECASE,
)

# 同一行同时给出权威新值 -> 视为「新旧对照/勘误表」
NEW_VALUE_TOKEN_RE = re.compile(
    r"125\.567|(?<!\d)8[:：]02(?:\.0)?(?!\d)|(?<!\d)8[:：]28(?:\.0)?(?!\d)|"
    r"(?<!\d)8[:：]56(?:\.0)?(?!\d)|(?<!\d)9[:：]51(?:\.0)?(?!\d)|"
    r"(?<!\d)7[:：]49\.2(?!\d)|(?<!\d)8[:：]42\.6(?!\d)|"
    r"(?<!\d)7[:：]54\.8(?!\d)|(?<!\d)8[:：]46\.8(?!\d)|"
    r"(?<!\d)52\.0(?!\d)|(?<!\d)89\.0(?!\d)"
)

# 历史章节 / 第三轮证据归档 / 自产审计报告的白名单登记。
# 每条必须能被 anchor 正则自证（勘误注记/权威新值/关键结论仍在文件里），否则白名单失效。
HISTORICAL_WHITELIST = [
    {
        "path": "docs/GDD/16-slice-15min.md",
        "label": "历史章节（m1 验收版原文）",
        "reason": "m1 验收版章节正文保留不改行；文件末尾 line 1112 已追加第三轮 B3 勘误注记（权威值见 G0-A-PACK §3）",
        "anchors": [r"第三轮 B3 修正", r"125\.57"],
    },
    {
        "path": "docs/GDD/SLICE-PLAN.md",
        "label": "历史正文 + 末尾修正",
        "reason": "协调者合并计划正文（line 10/83）保留不改行；line 231 有 B3 权威修正、line 232 有 B2 R08 黄金轨迹修正",
        "anchors": [r"风暴时间线（B3，权威）", r"R08"],
    },
    {
        "path": "docs/g0a-refs/m14/REPORT.md",
        "label": "第三轮 B3 报告（证据归档）",
        "reason": "B3 报告把 m1 旧时间线作为对比基线（误差表 / TestM1Model 回归），属第三轮证据归档而非当前权威规格",
        "anchors": [r"WATCH_CREEP", r"125\.567"],
    },
    {
        "path": "docs/g0a-refs/m7/REPORT.md",
        "label": "第三轮 B2 报告（证据归档）",
        "reason": "B2 黄金模型是按 m1 旧风暴口径复算的历史证据，并在 R08 指出 SLICE-PLAN 黄金轨迹串位；以 W0-DECISIONS D1/D2 与 B3 为准",
        "anchors": [r"453", r"R08"],
    },
    {
        "path": "docs/g0a-refs/m8/REPORT.md",
        "label": "第三轮 B6 报告（证据归档）",
        "reason": "B6 接口合同报告引用旧风暴相位表与旧切片行作为冲突输入证据（32 条冲突台账），非当前权威规格",
        "anchors": [r"32 条", r"arm\(375"],
    },
    {
        "path": "docs/g0a-refs/m8/interface-table.md",
        "label": "第三轮 B6 接口表（证据归档）",
        "reason": "B6 生成物 interface-table.md 记录旧相位输入下的接口快照；当前权威为 B3 时间线（W0-DECISIONS D1）",
        "anchors": [r"B9_aftermath", r"8:08"],
    },
    {
        "path": "docs/g0a-refs/m12/REPORT.md",
        "label": "第三轮 B8 报告（证据归档）",
        "reason": "B8 报告 X-07 引用 SLICE-PLAN:94 旧黄金轨迹并给出新值对照；另含旧风暴总长 131.413 的复核记录",
        "anchors": [r"X-07", r"SLICE-PLAN:94"],
    },
]
# 自产报告按设计在规则表/白名单/明细中引用旧值字符串，不计入旧值命中统计
OLD_VALUE_SELF_EXCLUDE = {"docs/GDD/CONSISTENCY-REPORT.md"}


def classify_old_line(relpath: str, line: str, wl_valid: dict[str, bool]) -> tuple[str, str]:
    if relpath in wl_valid:
        if wl_valid[relpath]:
            return "ALLOWED-HISTORICAL", "已登记历史/证据白名单"
        return "VIOLATION", "白名单锚点失效（详见 2.2 白名单校验）"
    if ERRATA_CONTEXT_RE.search(line):
        return "ALLOWED-ERRATA", "勘误/修正/作废上下文"
    if NEW_VALUE_TOKEN_RE.search(line):
        return "ALLOWED-MAPPING", "同行给出权威新值（新旧对照）"
    return "VIOLATION", "未登记旧值残留"


def scan_old_values(md_files: list[Path]) -> dict:
    wl_checks = []
    wl_valid: dict[str, bool] = {}
    for entry in HISTORICAL_WHITELIST:
        p = REPO / entry["path"]
        present = p.is_file()
        missing_anchors: list[str] = []
        if present:
            text = read_text(p)
            for a in entry["anchors"]:
                if not re.search(a, text):
                    missing_anchors.append(a)
            valid = len(missing_anchors) == 0
        else:
            valid = False
        wl_valid[entry["path"]] = valid
        wl_checks.append({
            "path": entry["path"],
            "label": entry["label"],
            "reason": entry["reason"],
            "anchors": entry["anchors"],
            "present": present,
            "missing_anchors": missing_anchors,
            "valid": valid,
        })

    findings = []
    per_file: dict[str, dict[str, int]] = {}
    for p in md_files:
        rp = rel(p)
        if rp in OLD_VALUE_SELF_EXCLUDE:
            continue
        text = read_text(p)
        for i, line in enumerate(text.splitlines(), 1):
            rules = [rid for rid, rx, _ in OLD_VALUE_RULES_COMPILED if rx.search(line)]
            if not rules:
                continue
            status, why = classify_old_line(rp, line, wl_valid)
            findings.append({
                "path": rp,
                "line": i,
                "rules": rules,
                "status": status,
                "reason": why,
                "snippet": clip(line, 160),
            })
            st = per_file.setdefault(rp, {"total": 0, "allowed": 0, "violations": 0})
            st["total"] += 1
            if status == "VIOLATION":
                st["violations"] += 1
            else:
                st["allowed"] += 1

    violations = [f for f in findings if f["status"] == "VIOLATION"]
    invalid_wl = [w for w in wl_checks if not w["valid"]]
    passed = (len(violations) == 0) and (len(invalid_wl) == 0)
    allowed_pre = len([f for f in findings if f["status"] != "VIOLATION"])
    return {
        "passed": passed,
        "findings": findings,
        "violations": violations,
        "whitelist": wl_checks,
        "invalid_whitelist": invalid_wl,
        "per_file": per_file,
        "scanned_files": len(md_files),
        "summary": (
            f"扫描 {len(md_files)} 篇 Markdown；旧值命中 {len(findings)} 行"
            f"（白名单/勘误/对照 {allowed_pre}，未登记 {len(violations)}）；"
            f"白名单 {len(wl_checks)} 条，锚点校验失败 {len(invalid_wl)}"
        ),
    }


# ---------------------------------------------------------------------------
# B. 链接死链
# ---------------------------------------------------------------------------

# 历史章节既有死链（配套文件归档在 docs/GDD-refs/<m>/，历史章节正文不改行）。
DEAD_LINK_WHITELIST = [
    {
        "file": "docs/GDD/07-narrative.md", "target": "narrative-data.json",
        "actual": "docs/GDD-refs/m8/narrative-data.json",
        "reason": "m8 配套数据已归档 docs/GDD-refs/m8/；README §1 已说明历史章节路径归档规则",
    },
    {
        "file": "docs/GDD/08-rig-lab.md", "target": "slice-riglab.md",
        "actual": "docs/GDD-refs/m4/slice-riglab.md",
        "reason": "m4 切片规格已归档 docs/GDD-refs/m4/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "risk_register.csv",
        "actual": "docs/GDD-refs/m16/risk_register.csv",
        "reason": "m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "risk_register.json",
        "actual": "docs/GDD-refs/m16/risk_register.json",
        "reason": "m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "risk_heatmap.md",
        "actual": "docs/GDD-refs/m16/risk_heatmap.md",
        "reason": "m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "gates.csv",
        "actual": "docs/GDD-refs/m16/gates.csv",
        "reason": "m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "metrics_baseline.txt",
        "actual": "docs/GDD-refs/m16/metrics_baseline.txt",
        "reason": "m16 配套数据已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "metrics_collect.py",
        "actual": "docs/GDD-refs/m16/metrics_collect.py",
        "reason": "m16 配套脚本已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "risk_data.py",
        "actual": "docs/GDD-refs/m16/risk_data.py",
        "reason": "m16 配套脚本已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
    {
        "file": "docs/GDD/15-risk-gates-redteam.md", "target": "gate_data.py",
        "actual": "docs/GDD-refs/m16/gate_data.py",
        "reason": "m16 配套脚本已归档 docs/GDD-refs/m16/；历史章节正文不改行",
    },
]
DEAD_LINK_WL_MAP = {(e["file"], e["target"]): e for e in DEAD_LINK_WHITELIST}


def iter_markdown_links(text: str):
    """Yield (lineno, target) for inline Markdown links outside code fences/inline code."""
    in_fence = False
    for i, raw in enumerate(text.splitlines(), 1):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = INLINE_CODE_RE.sub("", raw)
        for m in LINK_RE.finditer(line):
            yield i, m.group(1)


def scan_links(md_files: list[Path]) -> dict:
    wl_checks = []
    for e in DEAD_LINK_WHITELIST:
        actual = REPO / e["actual"]
        wl_checks.append({**e, "actual_ok": actual.is_file()})

    checked = 0
    external = 0
    dead = []
    for p in md_files:
        rp = rel(p)
        text = read_text(p)
        for lineno, target in iter_markdown_links(text):
            t = target.strip()
            if t.startswith("<") and t.endswith(">"):
                t = t[1:-1].strip()
            if not t:
                continue
            if SCHEME_RE.match(t) or t.startswith("//"):
                external += 1
                continue
            if t.startswith("#"):
                continue  # 同页锚点，不在本检查范围
            if re.fullmatch(r"[.…]+", t):
                continue  # 引用原文时的省略号占位 (…)，不是可验证链接
            checked += 1
            t_dec = unquote(t)
            path_part = t_dec.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                continue
            if path_part.startswith("/"):
                dest = REPO / path_part.lstrip("/")
            else:
                dest = p.parent / path_part
            ok = dest.exists() or (REPO / path_part).exists()
            if ok:
                continue
            key = (rp, target)
            wl = DEAD_LINK_WL_MAP.get(key) or DEAD_LINK_WL_MAP.get((rp, t))
            if wl and (REPO / wl["actual"]).is_file():
                dead.append({
                    "path": rp, "line": lineno, "target": target,
                    "status": "KNOWN-BASELINE", "actual": wl["actual"],
                    "reason": wl["reason"],
                })
            else:
                dead.append({
                    "path": rp, "line": lineno, "target": target,
                    "status": "VIOLATION", "actual": None,
                    "reason": "目标不存在" + ("（白名单归档实体亦缺失）" if wl else ""),
                })

    violations = [d for d in dead if d["status"] == "VIOLATION"]
    baseline = [d for d in dead if d["status"] == "KNOWN-BASELINE"]
    bad_wl = [w for w in wl_checks if not w["actual_ok"]]
    passed = len(violations) == 0 and len(bad_wl) == 0
    return {
        "passed": passed,
        "checked": checked,
        "external_skipped": external,
        "dead": dead,
        "violations": violations,
        "baseline": baseline,
        "whitelist": wl_checks,
        "bad_whitelist": bad_wl,
        "scanned_files": len(md_files),
        "summary": (
            f"扫描 {len(md_files)} 篇 Markdown；相对链接 {checked} 条（外链跳过 {external}）；"
            f"未登记死链 {len(violations)}；历史基线死链（已登记并核验归档实体）{len(baseline)}；"
            f"白名单归档实体缺失 {len(bad_wl)}"
        ),
    }


# ---------------------------------------------------------------------------
# C. W0 必需文件与关键值
# ---------------------------------------------------------------------------

REQUIRED_FILES = [
    ("docs/GDD/W0-DECISIONS.md", "WP-01", "W0 决策登记册（D1–D13）"),
    ("docs/GDD/canon/w0-decisions.json", "WP-01", "W0 决策机读册"),
    ("docs/GDD/canon/slice-spec-v2.md", "WP-02", "切片规格 v2 权威合并"),
    ("docs/GDD/canon/slice-spec-v2.json", "WP-02", "切片规格 v2 JSON"),
    ("docs/GDD/canon/world-map-v2.md", "WP-03", "世界地图 v2 权威页"),
    ("docs/GDD/canon/final_metrics_fixed.py", "WP-03", "修复版 final_metrics（补 c1_angles）"),
    ("docs/GDD/canon/world-map-v2.json", "WP-03", "世界地图 v2 输出 JSON"),
    ("docs/GDD/canon/asset-integration.md", "WP-04", "资产入库验收报告"),
    ("docs/GDD-assets/MANIFEST.json", "WP-05", "资产包台账"),
    ("docs/GDD-assets/INTEGRATION.md", "WP-05", "资产接线说明"),
    ("docs/GDD/PUSH-MANIFEST.md", "WP-06", "推送清单与仓库卫生"),
    ("docs/GDD/FONTS-FIX.md", "WP-07", "字体 P0-1 修复报告"),
    ("docs/GDD/WRAP-UP.md", "WP-10", "收工总说明"),
    ("docs/GDD/W0-CLAIM-AUDIT.md", "WP-11", "存量 P0 主张审计"),
    ("docs/GDD/run-wrapup-checks.sh", "WP-12", "一键 QA harness"),
    ("docs/GDD/WRAP-UP-QA.txt", "WP-12", "harness 运行输出"),
    ("docs/GDD/check-consistency.py", "WP-13", "一致性扫描器（本脚本）"),
    ("docs/GDD/canon/asset-code-verify.md", "WP-14", "入库资产代码契约核对"),
    ("docs/GDD/canon/verify_asset_code_contracts.py", "WP-14", "资产契约核对脚本"),
    ("docs/GDD/GIT-PUSH-PLAN.md", "WP-15", "Git 推送计划"),
    ("docs/GDD/canon/W1-PATCH-KIT.md", "WP-16", "W1 补丁包"),
    ("docs/GDD/canon/firstNightData.patch.md", "WP-16", "firstNightData patch 文本"),
    ("docs/GDD/G0-A-PACK.md", "baseline+WP-09", "G0-a 验收总结"),
    ("docs/GDD/README.md", "baseline+WP-08", "GDD 入口"),
    ("docs/GDD-assets/README.md", "baseline", "资产包说明"),
]

ROUND_MARKERS = [
    ("docs/GDD/G0-A-PACK.md", r"已裁决[（(]\s*W0-DECISIONS\s*[）)]", "WP-09 §4 每条冲突标注「已裁决（W0-DECISIONS）」"),
    ("docs/GDD/G0-A-PACK.md", r"资产入库状态", "WP-09 新增「资产入库状态」小节"),
    ("docs/GDD/G0-A-PACK.md", r"收工验证", "WP-09 新增「收工验证」小节"),
    ("docs/GDD/G0-A-PACK.md", r"遗留未验证", "WP-09 新增「遗留未验证」小节"),
    ("docs/GDD/G0-A-PACK.md", r"cd\s+docs/g0a-refs/m\d+", "WP-09 §5 复跑命令改为最终路径 docs/g0a-refs/"),
    ("docs/GDD/README.md", r"收工状态", "WP-08 追加「收工状态」小节"),
]

JSON_FILES = [
    "docs/GDD/canon/w0-decisions.json",
    "docs/GDD/canon/slice-spec-v2.json",
    "docs/GDD/canon/world-map-v2.json",
    "docs/GDD-assets/MANIFEST.json",
]

ASSET_PARITY = [
    ("public/assets/astronaut.glb", "docs/g0a-refs/m9/out/astronaut.glb"),
    ("public/assets/sol_rover.glb", "docs/g0a-refs/m9/out/sol_rover.glb"),
    ("public/assets/starship_stack.glb", "docs/g0a-refs/m9/out/starship_stack.glb"),
    ("public/assets/drum_crate.glb", "docs/g0a-refs/m9/out/drum_crate.glb"),
    ("public/assets/overhead_crane.glb", "docs/g0a-refs/m16/out/overhead_crane.glb"),
]

# (id, decision, 断言, regex, scope: 'decisions'=W0-DECISIONS.md, 'corpus'=W0 权威文档合集)
KV_CHECKS = [
    ("KV-D1-01", "D1", "watch 7:03.0", r"(?<!\d)7[:：]03(?:\.0)?(?!\d)", "decisions"),
    ("KV-D1-02", "D1", "front 7:45.0", r"(?<!\d)7[:：]45(?:\.0)?(?!\d)", "decisions"),
    ("KV-D1-03", "D1", "peak 8:02.0", r"(?<!\d)8[:：]02(?:\.0)?(?!\d)", "decisions"),
    ("KV-D1-04", "D1", "clearing 8:28.0", r"(?<!\d)8[:：]28(?:\.0)?(?!\d)", "decisions"),
    ("KV-D1-05", "D1", "aftermath 8:56.0", r"(?<!\d)8[:：]56(?:\.0)?(?!\d)", "decisions"),
    ("KV-D1-06", "D1", "calm 9:51.0", r"(?<!\d)9[:：]51(?:\.0)?(?!\d)", "decisions"),
    ("KV-D1-07", "D1", "front→calm 125.567 s", r"125\.567", "decisions"),
    ("KV-D1-08", "D1", "生活舱起尘 7:49.2", r"(?<!\d)7[:：]49\.2(?!\d)", "corpus"),
    ("KV-D1-09", "D1", "生活舱清尘 8:42.6", r"(?<!\d)8[:：]42\.6(?!\d)", "corpus"),
    ("KV-D1-10", "D1", "观星丘起尘 7:54.8", r"(?<!\d)7[:：]54\.8(?!\d)", "corpus"),
    ("KV-D1-11", "D1", "观星丘清尘 8:46.8", r"(?<!\d)8[:：]46\.8(?!\d)", "corpus"),
    ("KV-D2-01", "D2", "验收夹具 trust 85.3", r"85\.3", "decisions"),
    ("KV-D2-02", "D2", "验收夹具 trust 63.3", r"63\.3", "decisions"),
    ("KV-D2-03", "D2", "验收夹具 trust 68.7", r"68\.7", "decisions"),
    ("KV-D2-04", "D2", "验收夹具 trust 31.5", r"31\.5", "decisions"),
    ("KV-D2-05", "D2", "B2 账本口径 62.5", r"62\.5", "decisions"),
    ("KV-D2-06", "D2", "B2 账本口径 67.9", r"67\.9", "decisions"),
    ("KV-D2-07", "D2", "B2 账本口径 31.9", r"31\.9", "decisions"),
    ("KV-D2-08", "D2", "真实动力学 67.1", r"67\.1", "decisions"),
    ("KV-D2-09", "D2", "真实动力学 29.7", r"29\.7", "decisions"),
    ("KV-D3-01", "D3", "并网计数依据 GRID_COUNT", r"GRID_COUNT", "decisions"),
    ("KV-D3-02", "D3", "明确选择 6/6 或 5/5", r"6\s*/\s*6|5\s*/\s*5", "decisions"),
    ("KV-D3-03", "D3", "并网证据 launch/onlineAtStart/districtRigs", r"launch|onlineAtStart|districtRigs", "decisions"),
    ("KV-D4-01", "D4", "PULSE.states", r"PULSE\.states|PULSE\s+states", "decisions"),
    ("KV-D4-02", "D4", "状态顺序 CRITICAL→THRIVING→STEADY→STRAINED",
     r"CRITICAL[\s\S]{0,120}?THRIVING[\s\S]{0,120}?STEADY[\s\S]{0,120}?STRAINED", "decisions"),
    ("KV-D5-01", "D5", "采纳 X-04", r"X-04", "decisions"),
    ("KV-D5-02", "D5", "排期 41 pd", r"41(?:\.0)?\s*pd", "decisions"),
    ("KV-D5-03", "D5", "缓冲 48.3%", r"48\.3\s*%", "decisions"),
    ("KV-D6-01", "D6", "9 槽预览留 G0-b", r"9\s*槽", "decisions"),
    ("KV-D6-02", "D6", "400 PT 钱包留 G0-b", r"400\s*PT", "decisions"),
    ("KV-D6-03", "D6", "G0-b 归属", r"G0-b", "decisions"),
    ("KV-D7-01", "D7", "hardStop 1080 s", r"1080", "decisions"),
    ("KV-D7-02", "D7", "18:00", r"18[:：]00", "decisions"),
    ("KV-D8-01", "D8", "PA-102 时长 25→18", r"PA-102[^\n]{0,120}?18|18[^\n]{0,60}?PA-102", "decisions"),
    ("KV-D8-02", "D8", "以 slice.scripts 168 s 为准", r"168\s*s", "decisions"),
    ("KV-D9-01", "D9", "LOADOUTS[1].apply", r"LOADOUTS\[1\]\.apply", "decisions"),
    ("KV-D9-02", "D9", "inertial modifier", r"inertial|惯性", "decisions"),
    ("KV-D9-03", "D9", "NAV.DECAY×0.45", r"0\.45", "decisions"),
    ("KV-D9-04", "D9", "LAND_R×1.25", r"1\.25", "decisions"),
    ("KV-D9-05", "D9", "禁止走 comms", r"comms", "decisions"),
    ("KV-D9-06", "D9", "G0-b RigSpec navLandMul", r"navLandMul", "decisions"),
    ("KV-D10-01", "D10", "A10 口径", r"A10", "decisions"),
    ("KV-D10-02", "D10", "二选一：从 load>LOSS 起 ≥1.8× 或阈值 ≥1.5× 保留首尘",
     r"(?:load\s*>\s*LOSS|LOSS)[^\n]{0,80}1\.8|1\.8[^\n]{0,80}(?:load\s*>\s*LOSS|LOSS)|"
     r"1\.5[^\n]{0,80}首尘|首尘[^\n]{0,80}1\.5", "decisions"),
    ("KV-D11-01", "D11", "2AA face ≤691.0 m", r"691(?:\.0)?", "decisions"),
    ("KV-D11-02", "D11", "3 城区 ≤1.5 km²", r"1\.5\s*km", "decisions"),
    ("KV-D11-03", "D11", "4.083 km² 归 P3A/G2 后", r"4\.083", "decisions"),
    ("KV-D11-04", "D11", "980 m 修复版", r"980", "decisions"),
    ("KV-D11-05", "D11", "C2=310", r"C2\s*[=＝]?\s*310", "corpus"),
    ("KV-D11-06", "D11", "C3=820", r"C3\s*[=＝]?\s*820", "corpus"),
    ("KV-D11-07", "D11", "外环地标 r=940/910/945/900/945",
     r"940[^\n]{0,16}910[^\n]{0,16}945[^\n]{0,16}900[^\n]{0,16}945", "corpus"),
    ("KV-D12-01", "D12", "c1_angles", r"c1_angles", "decisions"),
    ("KV-D12-02", "D12", "4 个 E/W 连接角", r"E/W|E-W|东/西|东西", "decisions"),
    ("KV-D12-03", "D12", "final_metrics_fixed.py", r"final_metrics_fixed|final_metrics\.py", "corpus"),
    ("KV-D13-01", "D13", "Tab 归 Pulse 全屏", r"Tab[^\n]{0,80}Pulse|Pulse[^\n]{0,80}Tab", "decisions"),
    ("KV-D13-02", "D13", "跳过=点击/E（≥2 s）", r"跳过[^\n]{0,80}E[^\n]{0,40}2\s*s|跳过[^\n]{0,80}2\s*s[^\n]{0,40}E", "decisions"),
]


def collect_w0_files() -> list[tuple[str, str]]:
    paths = [
        "docs/GDD/W0-DECISIONS.md",
        "docs/GDD/G0-A-PACK.md",
        "docs/GDD/README.md",
        "docs/GDD/WRAP-UP.md",
        "docs/GDD/W0-CLAIM-AUDIT.md",
        "docs/GDD/FONTS-FIX.md",
        "docs/GDD/PUSH-MANIFEST.md",
        "docs/GDD/GIT-PUSH-PLAN.md",
        "docs/GDD/WRAP-UP-QA.txt",
        "docs/GDD/check-consistency.py",
        "docs/GDD-assets/README.md",
        "docs/GDD-assets/INTEGRATION.md",
        "docs/GDD-assets/MANIFEST.json",
    ]
    out: list[tuple[str, str]] = []
    for rp in paths:
        p = REPO / rp
        if p.is_file():
            out.append((rp, read_text(p)))
    canon = GDD / "canon"
    if canon.exists():
        for p in sorted(canon.glob("*")):
            if p.is_file() and p.suffix.lower() in {".md", ".json", ".txt"}:
                out.append((rel(p), read_text(p)))
    seen = set()
    dedup = []
    for rp, txt in out:
        if rp not in seen:
            seen.add(rp)
            dedup.append((rp, txt))
    return dedup


def scan_w0() -> dict:
    required = []
    for path, owner, desc in REQUIRED_FILES:
        p = REPO / path
        if p.is_file():
            size = p.stat().st_size
            ok = size > 0
            required.append({
                "path": path, "owner": owner, "desc": desc, "exists": True,
                "size": size, "sha": sha256_file(p)[:16], "ok": ok,
                "status": "PASS" if ok else "FAIL（空文件）",
            })
        else:
            required.append({
                "path": path, "owner": owner, "desc": desc, "exists": False,
                "size": None, "sha": None, "ok": False, "status": "FAIL（缺失）",
            })
    missing = [r for r in required if not r["ok"]]

    markers = []
    for path, rx, desc in ROUND_MARKERS:
        p = REPO / path
        found = False
        lineno = None
        snippet = ""
        if p.is_file():
            for i, line in enumerate(read_text(p).splitlines(), 1):
                if re.search(rx, line):
                    found = True
                    lineno = i
                    snippet = clip(line, 120)
                    break
        markers.append({
            "path": path, "regex": rx, "desc": desc,
            "ok": found, "line": lineno, "snippet": snippet,
        })
    bad_markers = [m for m in markers if not m["ok"]]

    json_checks = []
    for path in JSON_FILES:
        p = REPO / path
        if not p.is_file():
            json_checks.append({"path": path, "ok": False, "detail": "文件缺失（已计入 4.1 必需文件）"})
            continue
        try:
            data = json.loads(read_text(p))
            detail = f"合法 JSON（顶层 {type(data).__name__}）"
            ok = True
        except Exception as exc:  # noqa: BLE001
            ok = False
            detail = f"JSON 解析失败: {exc}"
        json_checks.append({"path": path, "ok": ok, "detail": detail})
    bad_json = [j for j in json_checks if not j["ok"]]

    w0_files = collect_w0_files()
    corpus_text = "\n".join(f"<!-- FILE: {rp} -->\n{txt}" for rp, txt in w0_files)
    decisions_path = REPO / "docs/GDD/W0-DECISIONS.md"
    decisions_text = read_text(decisions_path) if decisions_path.is_file() else ""

    label_checks = []
    for i in range(1, 14):
        rx = re.compile(rf"(?<![A-Za-z0-9])D{i}(?!\d)")
        m = rx.search(decisions_text)
        label_checks.append({"label": f"D{i}", "ok": bool(m)})
    bad_labels = [lc for lc in label_checks if not lc["ok"]]

    kv_results = []
    for kid, dec, desc, rx, scope in KV_CHECKS:
        text = decisions_text if scope == "decisions" else corpus_text
        m = re.search(rx, text)
        kv_results.append({
            "id": kid, "decision": dec, "desc": desc, "regex": rx,
            "scope": scope, "ok": bool(m),
            "match": clip(m.group(0), 60) if m else "",
        })
    bad_kv = [k for k in kv_results if not k["ok"]]

    asset_checks = []
    for pub, src in ASSET_PARITY:
        pp, sp = REPO / pub, REPO / src
        if not pp.is_file() or not sp.is_file():
            asset_checks.append({"pub": pub, "src": src, "ok": False, "detail": "文件缺失",
                                 "pub_sha": "", "src_sha": ""})
            continue
        h_pub, h_src = sha256_file(pp), sha256_file(sp)
        asset_checks.append({
            "pub": pub, "src": src, "ok": h_pub == h_src,
            "detail": "sha256 一致" if h_pub == h_src else "sha256 不一致",
            "pub_sha": h_pub[:16], "src_sha": h_src[:16],
        })
    bad_assets = [a for a in asset_checks if not a["ok"]]

    gitignore = REPO / ".gitignore"
    gitignore_ok = False
    gitignore_detail = "文件缺失"
    if gitignore.is_file():
        lines = [ln.strip() for ln in read_text(gitignore).splitlines()]
        gitignore_ok = ".scratch/" in lines
        gitignore_detail = "已忽略 .scratch/" if gitignore_ok else "缺少 .scratch/ 忽略项"

    passed = (
        len(missing) == 0 and len(bad_markers) == 0 and len(bad_json) == 0
        and len(bad_labels) == 0 and len(bad_kv) == 0 and len(bad_assets) == 0
        and gitignore_ok
    )
    return {
        "passed": passed,
        "required": required,
        "missing": missing,
        "markers": markers,
        "bad_markers": bad_markers,
        "json_checks": json_checks,
        "bad_json": bad_json,
        "label_checks": label_checks,
        "bad_labels": bad_labels,
        "kv": kv_results,
        "bad_kv": bad_kv,
        "assets": asset_checks,
        "bad_assets": bad_assets,
        "gitignore_ok": gitignore_ok,
        "gitignore_detail": gitignore_detail,
        "corpus_files": [rp for rp, _ in w0_files],
        "summary": (
            f"必需文件 {sum(1 for r in required if r['ok'])}/{len(required)} 存在非空"
            f"（缺 {len(missing)}）；收尾标记失败 {len(bad_markers)}；JSON 失败/缺失 {len(bad_json)}；"
            f"W0-DECISIONS D1–D13 覆盖 {sum(1 for l in label_checks if l['ok'])}/13；"
            f"关键值 {sum(1 for k in kv_results if k['ok'])}/{len(kv_results)} 通过；"
            f"资产 sha256 {sum(1 for a in asset_checks if a['ok'])}/{len(asset_checks)} 一致"
        ),
    }


# ---------------------------------------------------------------------------
# D. docs/GDD-refs/smy1jjz8j 路径残留
# ---------------------------------------------------------------------------

RESIDUE_RE = re.compile(r"GDD-refs[/\\]smy1jjz8j")
LEGACY_ULTRA_RE = re.compile(r"\.ultramath[/\\]smy1jjz8j")
# 扫描器自身与自产报告必须引用该字面量作为检测目标/报告文本，不计入残留命中
RESIDUE_SELF_EXCLUDE = {
    "docs/GDD/check-consistency.py",
    "docs/GDD/CONSISTENCY-REPORT.md",
}


def scan_path_residue(text_files: list[Path]) -> dict:
    hits = []
    legacy_files = 0
    legacy_occurrences = 0
    for p in text_files:
        rp = rel(p)
        if rp in RESIDUE_SELF_EXCLUDE:
            continue
        text = read_text(p)
        for i, line in enumerate(text.splitlines(), 1):
            if RESIDUE_RE.search(line):
                hits.append({"path": rp, "line": i, "snippet": clip(line, 140)})
        n = len(LEGACY_ULTRA_RE.findall(text))
        if n:
            legacy_files += 1
            legacy_occurrences += n

    global_hits = []
    for p in global_docs_text_files():
        if rel(p) in RESIDUE_SELF_EXCLUDE:
            continue
        text = read_text(p)
        for i, line in enumerate(text.splitlines(), 1):
            if RESIDUE_RE.search(line):
                global_hits.append({"path": rel(p), "line": i, "snippet": clip(line, 140)})

    migrated_dir = GDD_REFS / "smy1jjz8j"
    migrated_dir_exists = migrated_dir.exists()
    target_dir = G0A
    target_dir_exists = target_dir.is_dir()
    passed = (len(hits) == 0 and len(global_hits) == 0
              and not migrated_dir_exists and target_dir_exists)
    return {
        "passed": passed,
        "hits": hits,
        "global_hits": global_hits,
        "scanned_files": len(text_files),
        "migrated_dir": "docs/GDD-refs/smy1jjz8j",
        "migrated_dir_exists": migrated_dir_exists,
        "target_dir": "docs/g0a-refs",
        "target_dir_exists": target_dir_exists,
        "legacy_ultramath_files": legacy_files,
        "legacy_ultramath_occurrences": legacy_occurrences,
        "summary": (
            f"扫描文本文件 {len(text_files)} 个；docs/GDD-refs/smy1jjz8j 命中 {len(hits)}；"
            f"全局 docs/ 兜底命中 {len(global_hits)}；"
            f"docs/GDD-refs/smy1jjz8j 目录存在={migrated_dir_exists}；docs/g0a-refs 存在={target_dir_exists}"
        ),
    }


# ---------------------------------------------------------------------------
# 报告渲染
# ---------------------------------------------------------------------------

def verdict(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def render_report(a: dict, b: dict, c: dict, d: dict, md_files: list[Path], text_files: list[Path]) -> str:
    overall = a["passed"] and b["passed"] and c["passed"] and d["passed"]
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    head = git_head()
    L: list[str] = []
    add = L.append

    add("# 一致性扫描报告 · RED STARBASE 3A GDD / G0-a 收工（WP-13 / m13）")
    add("")
    add("> 生成命令：`python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md`  ")
    add(f"> 生成时间：{now} · 仓库 HEAD：`{head}` · 只读扫描，未修改任何被扫描文件  ")
    add(f"> **总判定：{verdict(overall)}** — A 旧值残留 {verdict(a['passed'])} · B 链接 {verdict(b['passed'])} · "
        f"C W0 文件与关键值 {verdict(c['passed'])} · D 路径残留 {verdict(d['passed'])}")
    add("")
    add("## 0. PASS/FAIL 总览")
    add("")
    add("| # | 检查项 | 结果 | 摘要 |")
    add("|---|---|---|---|")
    add(f"| A | 旧值残留（仅限历史+勘误+白名单） | **{verdict(a['passed'])}** | {escape_pipes(a['summary'])} |")
    add(f"| B | 相对链接死链 | **{verdict(b['passed'])}** | {escape_pipes(b['summary'])} |")
    add(f"| C | W0 必需文件与关键值 | **{verdict(c['passed'])}** | {escape_pipes(c['summary'])} |")
    add(f"| D | docs/GDD-refs/smy1jjz8j 残留路径 | **{verdict(d['passed'])}** | {escape_pipes(d['summary'])} |")
    add("")
    add("## 1. 扫描范围")
    add("")
    add(f"- Markdown 文档 {len(md_files)} 篇：`docs/GDD/**/*.md` + `docs/GDD-assets/*.md` + `docs/g0a-refs/*/*.md`")
    add(f"- 文本文件 {len(text_files)} 个（用于 (d) 路径残留）：上述三目录内 `.md/.json/.py/.sh/.txt/.yml/.yaml/.csv`（g0a-refs 仅顶层成员文件）")
    add("- 只读：本脚本不写入除 `--out` 指定文件外的任何路径；不运行其他成员脚本。")
    add("")

    # ---------------- A ----------------
    add("## 2. A. 旧值残留检查")
    add("")
    add("### 2.1 检测规则")
    add("")
    add("| 规则 | 模式（正则） | 说明 |")
    add("|---|---|---|")
    for rid, rx, desc in OLD_VALUE_RULES:
        add(f"| {rid} | `{rx}` | {escape_pipes(desc)} |")
    add("")
    add("> 说明：49.4 / 56.3 / 690 仅在「黄金轨迹上下文」检测（`t=60 … 49.4`、`t=600 … 56.3`、`t=690`），"
        "避免误伤合法数值（如 `SAND_TILES = 49.4`、`货运 56.3 s`、任务奖励 `690 PT`、`main.js:690`）。")
    add("")
    add("### 2.2 历史/证据白名单登记（锚点自证）")
    add("")
    add("| 文件 | 类别 | 登记理由 | 锚点校验 | 结论 |")
    add("|---|---|---|---|---|")
    for w in a["whitelist"]:
        anchors = "；".join(f"`{x}`" for x in w["anchors"])
        if w["present"]:
            st = "PASS" if w["valid"] else "FAIL（缺锚点：" + "、".join(w["missing_anchors"]) + "）"
        else:
            st = "待生成（本脚本首次运行后存在）" if w["valid"] else "FAIL（文件缺失）"
        add(f"| `{w['path']}` | {escape_pipes(w['label'])} | {escape_pipes(w['reason'])} | {escape_pipes(anchors)} | {st} |")
    add("")
    add("> 非白名单文件中的旧值，仅当所在行命中勘误/作废/修正/对比上下文关键词，"
        "或同行给出权威新值（新旧对照）时放行；其余一律判 FAIL。")
    add("> 自产报告 `docs/GDD/CONSISTENCY-REPORT.md` 按设计引用旧值字符串，不计入旧值命中统计。")
    add("")
    add("### 2.3 命中统计（按文件）")
    add("")
    add("| 文件 | 命中行 | 允许 | 未登记（FAIL） |")
    add("|---|---:|---:|---:|")
    if a["per_file"]:
        for rp in sorted(a["per_file"]):
            st = a["per_file"][rp]
            add(f"| `{rp}` | {st['total']} | {st['allowed']} | {st['violations']} |")
    else:
        add("| （无命中） | 0 | 0 | 0 |")
    add("")
    add("### 2.4 未登记旧值（FAIL）")
    add("")
    if a["violations"]:
        add("| 文件:行 | 规则 | 代码片段 |")
        add("|---|---|---|")
        for f in a["violations"]:
            add(f"| `{f['path']}:{f['line']}` | {', '.join(f['rules'])} | `{escape_pipes(f['snippet'])}` |")
    else:
        add("无。")
    add("")
    add("### 2.5 全部命中明细（白名单/勘误/对照）")
    add("")
    if a["findings"]:
        add("| 文件:行 | 规则 | 判定 | 依据 | 片段 |")
        add("|---|---|---|---|---|")
        for f in a["findings"]:
            add(f"| `{f['path']}:{f['line']}` | {', '.join(f['rules'])} | {f['status']} | "
                f"{escape_pipes(f['reason'])} | `{escape_pipes(f['snippet'])}` |")
    else:
        add("无命中。")
    add("")

    # ---------------- B ----------------
    add("## 3. B. 链接检查")
    add("")
    add(f"- Markdown 文件：{b['scanned_files']}；相对链接：{b['checked']} 条；外链（http/mailto 等）跳过：{b['external_skipped']} 条")
    add(f"- 未登记死链（FAIL）：**{len(b['violations'])}**；历史基线死链（已登记并核验归档实体）：**{len(b['baseline'])}**")
    add("")
    add("### 3.1 未登记死链（FAIL）")
    add("")
    if b["violations"]:
        add("| 文件:行 | 链接目标 | 说明 |")
        add("|---|---|---|")
        for x in b["violations"]:
            add(f"| `{x['path']}:{x['line']}` | `{escape_pipes(x['target'])}` | {escape_pipes(x['reason'])} |")
    else:
        add("无。")
    add("")
    add("### 3.2 历史章节既有死链（基线白名单，未修改历史章节）")
    add("")
    if b["baseline"]:
        add("| 文件:行 | 链接目标 | 归档实体（已核验存在） | 说明 |")
        add("|---|---|---|---|")
        for x in b["baseline"]:
            add(f"| `{x['path']}:{x['line']}` | `{escape_pipes(x['target'])}` | `{x['actual']}` | {escape_pipes(x['reason'])} |")
    else:
        add("无。")
    add("")
    bad_wl = b["bad_whitelist"]
    if bad_wl:
        add("**白名单归档实体缺失（FAIL）**：")
        add("")
        for w in bad_wl:
            add(f"- `{w['file']}` → `{w['target']}`；声明归档 `{w['actual']}` 不存在")
        add("")

    # ---------------- C ----------------
    add("## 4. C. W0 必需文件与关键值")
    add("")
    add("### 4.1 必需文件")
    add("")
    add("| 文件 | 负责 | 用途 | 结果 | 字节 | sha256[:16] |")
    add("|---|---|---|---|---:|---|")
    for r in c["required"]:
        size = str(r["size"]) if r["size"] is not None else "—"
        sha = r["sha"] if r["sha"] else "—"
        add(f"| `{r['path']}` | {r['owner']} | {escape_pipes(r['desc'])} | {r['status']} | {size} | `{sha}` |")
    add("")
    add("### 4.2 收尾落地标记（G0-A-PACK / README）")
    add("")
    add("| 文件 | 标记 | 结果 | 行号 | 命中片段 |")
    add("|---|---|---|---:|---|")
    for m in c["markers"]:
        ln = str(m["line"]) if m["line"] else "—"
        add(f"| `{m['path']}` | {escape_pipes(m['desc'])} | {verdict(m['ok'])} | {ln} | `{escape_pipes(m['snippet'])}` |")
    add("")
    add("### 4.3 JSON 可解析性")
    add("")
    add("| 文件 | 结果 | 详情 |")
    add("|---|---|---|")
    for j in c["json_checks"]:
        add(f"| `{j['path']}` | {verdict(j['ok'])} | {escape_pipes(j['detail'])} |")
    add("")
    add("### 4.4 W0-DECISIONS 对 D1–D13 的逐条覆盖")
    add("")
    ok_labels = [l["label"] for l in c["label_checks"] if l["ok"]]
    bad_labels = [l["label"] for l in c["label_checks"] if not l["ok"]]
    add(f"- 覆盖：{len(ok_labels)}/13（{', '.join(ok_labels) if ok_labels else '无'}）")
    add(f"- 缺失：{', '.join(bad_labels) if bad_labels else '无'}")
    add("")
    add("### 4.5 关键值断言（W0 决策/权威文档合集）")
    add("")
    add("| 断言 ID | 决策 | 断言 | 作用域 | 结果 | 命中片段 |")
    add("|---|---|---|---|---|---|")
    for k in c["kv"]:
        scope = "W0-DECISIONS.md" if k["scope"] == "decisions" else "W0 权威合集"
        mt = k["match"].replace("|", "\\|")
        add(f"| {k['id']} | {k['decision']} | {escape_pipes(k['desc'])} | {scope} | {verdict(k['ok'])} | `{mt}` |")
    add("")
    add("> 作用域：`W0-DECISIONS.md` = `docs/GDD/W0-DECISIONS.md`；"
        "`W0 权威合集` = W0-DECISIONS.md + docs/GDD/canon/* + G0-A-PACK.md + README + WRAP-UP 等收尾文档。")
    add("")
    add("### 4.6 已完成声明抽查：5 件入库资产 sha256 parity")
    add("")
    add("| public/assets 文件 | 来源归档 | 结果 | 详情 |")
    add("|---|---|---|---|")
    for a_ in c["assets"]:
        add(f"| `{a_['pub']}` | `{a_['src']}` | {verdict(a_['ok'])} | {escape_pipes(a_['detail'])} |")
    add("")
    add("### 4.7 `.gitignore` 守门")
    add("")
    add(f"- `{c['gitignore_detail']}` → **{verdict(c['gitignore_ok'])}**")
    add("")
    add("### 4.8 缺失项汇总（FAIL）")
    add("")
    if (c["missing"] or c["bad_markers"] or c["bad_json"] or c["bad_labels"]
            or c["bad_kv"] or c["bad_assets"] or not c["gitignore_ok"]):
        for r in c["missing"]:
            add(f"- 缺失/空文件：`{r['path']}`（{r['owner']}）")
        for m in c["bad_markers"]:
            add(f"- 收尾标记缺失：`{m['path']}` — {m['desc']}")
        for j in c["bad_json"]:
            add(f"- JSON 失败：`{j['path']}` — {j['detail']}")
        if c["bad_labels"]:
            add(f"- W0-DECISIONS 缺失条目：{', '.join(l['label'] for l in c['bad_labels'])}")
        for k in c["bad_kv"]:
            add(f"- 关键值断言失败：{k['id']}（{k['decision']}）{k['desc']}")
        for a_ in c["bad_assets"]:
            add(f"- 资产 parity 失败：`{a_['pub']}` vs `{a_['src']}` — {a_['detail']}")
        if not c["gitignore_ok"]:
            add(f"- .gitignore：{c['gitignore_detail']}")
    else:
        add("无。")
    add("")

    # ---------------- D ----------------
    add("## 5. D. 路径残留检查（docs/GDD-refs/smy1jjz8j → docs/g0a-refs）")
    add("")
    add(f"- 扫描文本文件：{d['scanned_files']} 个（docs/GDD、docs/GDD-assets 递归文本；docs/g0a-refs 顶层成员文件）")
    add(f"- `docs/GDD-refs/smy1jjz8j` 命中：**{len(d['hits'])}**（要求 0）")
    add(f"- 全局兜底（`docs/` 全目录文本 + 根 `README.md`）命中：**{len(d['global_hits'])}**（要求 0）")
    add(f"- 目录检查：`docs/GDD-refs/smy1jjz8j` 存在 = {d['migrated_dir_exists']}（要求 False）；"
        f"`docs/g0a-refs` 存在 = {d['target_dir_exists']}（要求 True）")
    add("- 自身豁免：`docs/GDD/check-consistency.py` 与 `docs/GDD/CONSISTENCY-REPORT.md` 因检测器/报告文本必须引用该路径字面量，不计入残留命中（目录存在性仍检查）")
    add(f"- 信息（不计 FAIL）：`.ultramath/smy1jjz8j/` 历史原始归档路径仍在 {d['legacy_ultramath_files']} 个文件中出现 "
        f"{d['legacy_ultramath_occurrences']} 处（第三轮成员原始工作目录引用，非本次迁移路径 `docs/GDD-refs/smy1jjz8j`）")
    add("")
    if d["hits"] or d["global_hits"]:
        add("| 范围 | 文件:行 | 片段 |")
        add("|---|---|---|")
        for x in d["hits"]:
            add(f"| 三目录 | `{x['path']}:{x['line']}` | `{escape_pipes(x['snippet'])}` |")
        for x in d["global_hits"]:
            add(f"| docs/ 兜底 | `{x['path']}:{x['line']}` | `{escape_pipes(x['snippet'])}` |")
        add("")
    else:
        add("未发现残留路径。")
        add("")

    # ---------------- 结论 ----------------
    add("## 6. 结论与复跑")
    add("")
    add(f"- **总判定：{verdict(overall)}**")
    add("- 复跑：`python3 docs/GDD/check-consistency.py --out docs/GDD/CONSISTENCY-REPORT.md`（在仓库根执行；退出码 0=PASS，1=FAIL）")
    add("- 本扫描只读；不修改 src/、历史章节、docs/g0a-refs 或 docs/GDD-refs。")
    add("")
    add("### 附：扫描的 Markdown 文件清单")
    add("")
    for p in md_files:
        add(f"- `{rel(p)}`")
    add("")

    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="RED STARBASE G0-a/W0 一致性扫描器（WP-13）")
    ap.add_argument("--out", metavar="PATH", help="写出 Markdown 报告到路径（相对仓库根或绝对路径）")
    ap.add_argument("--json", dest="json_out", metavar="PATH", help="写出机器可读 JSON 结果到路径")
    args = ap.parse_args()

    md_files = scope_markdown_files()
    text_files = scope_text_files()

    a = scan_old_values(md_files)
    b = scan_links(md_files)
    c = scan_w0()
    d = scan_path_residue(text_files)

    overall = a["passed"] and b["passed"] and c["passed"] and d["passed"]
    report = render_report(a, b, c, d, md_files, text_files)

    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = REPO / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"[check-consistency] report written: {rel(out)} ({len(report.encode('utf-8'))} bytes)")
    else:
        sys.stdout.write(report)

    if args.json_out:
        jout = Path(args.json_out)
        if not jout.is_absolute():
            jout = REPO / jout
        jout.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "overall": "PASS" if overall else "FAIL",
            "sections": {
                "A_old_values": {"passed": a["passed"], "summary": a["summary"],
                                 "violations": a["violations"],
                                 "whitelist": [{k: w[k] for k in ("path", "valid", "missing_anchors")}
                                               for w in a["whitelist"]]},
                "B_links": {"passed": b["passed"], "summary": b["summary"],
                            "violations": b["violations"], "baseline": b["baseline"]},
                "C_w0": {"passed": c["passed"], "summary": c["summary"],
                         "missing": [r["path"] for r in c["missing"]],
                         "bad_markers": [m["desc"] for m in c["bad_markers"]],
                         "bad_json": c["bad_json"],
                         "bad_labels": [l["label"] for l in c["bad_labels"]],
                         "bad_kv": [k["id"] for k in c["bad_kv"]],
                         "bad_assets": c["bad_assets"]},
                "D_path_residue": {"passed": d["passed"], "summary": d["summary"],
                                   "hits": d["hits"], "global_hits": d["global_hits"]},
            },
        }
        jout.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[check-consistency] json written: {rel(jout)}")

    print(
        "[check-consistency] "
        f"A={'PASS' if a['passed'] else 'FAIL'} "
        f"B={'PASS' if b['passed'] else 'FAIL'} "
        f"C={'PASS' if c['passed'] else 'FAIL'} "
        f"D={'PASS' if d['passed'] else 'FAIL'} "
        f"overall={'PASS' if overall else 'FAIL'}"
    )
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
