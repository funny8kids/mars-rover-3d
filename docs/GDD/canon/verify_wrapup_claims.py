#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_wrapup_claims.py — 机器校验 docs/GDD/WRAP-UP.md 的收工声明与证据锚点。

只读、stdlib-only、不依赖 node。可在任意目录运行：
    python3 docs/GDD/canon/verify_wrapup_claims.py
    python3 docs/GDD/canon/verify_wrapup_claims.py --wrapup path/to/WRAP-UP.md

校验五类东西：
  1. §3「本轮收工产物」引用的产物文件是否存在（REQUIRED_FILES）；
  2. §8 证据锚点表（<!-- WRAPUP-EVIDENCE:START/END --> 之间以 `| E` 开头的行）的
     每条「文件 + 必须包含的文本」断言（E-id 不得重复）；
  3. WRAP-UP.md 内所有相对 Markdown 链接可达（忽略 http/# 链接与代码块内文本）；
  4. 5 件入库 GLB 与 docs/g0a-refs 源文件逐字节一致（sha256 相同）并打印字节数；
  5. D1–D13 在 WRAP-UP.md 与 W0-DECISIONS.md 中都能找到。
退出码：0 全部 PASS / 1 存在 FAIL。
"""
import hashlib
import os
import re
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_WRAPUP = ROOT / "docs" / "GDD" / "WRAP-UP.md"

# ── 本轮收工产物（16 个 WP 的约定落盘路径；缺任何一件都算 FAIL）──────────────
REQUIRED_FILES = [
    # WP-01 W0 决策登记册
    "docs/GDD/W0-DECISIONS.md",
    "docs/GDD/canon/w0-decisions.json",
    # WP-02 切片规格 v2
    "docs/GDD/canon/slice-spec-v2.md",
    "docs/GDD/canon/slice-spec-v2.json",
    # WP-03 世界地图 v2
    "docs/GDD/canon/world-map-v2.md",
    "docs/GDD/canon/world-map-v2.json",
    "docs/GDD/canon/final_metrics_fixed.py",
    # WP-04 资产入库
    "docs/GDD/canon/asset-integration.md",
    # WP-05 资产包台账
    "docs/GDD-assets/MANIFEST.json",
    "docs/GDD-assets/INTEGRATION.md",
    # WP-06 仓库卫生
    "docs/GDD/PUSH-MANIFEST.md",
    # WP-07 字体 P0-1
    "docs/GDD/FONTS-FIX.md",
    # WP-11 存量 P0 主张审计
    "docs/GDD/W0-CLAIM-AUDIT.md",
    # WP-12 一键 QA harness
    "docs/GDD/run-wrapup-checks.sh",
    "docs/GDD/WRAP-UP-QA.txt",
    # WP-13 一致性扫描器
    "docs/GDD/check-consistency.py",
    "docs/GDD/CONSISTENCY-REPORT.md",
    # WP-14 入库资产代码契约
    "docs/GDD/canon/asset-code-verify.md",
    "docs/GDD/canon/verify_asset_code_contracts.py",
    # WP-15 Git 推送计划
    "docs/GDD/GIT-PUSH-PLAN.md",
    # WP-16 W1 补丁包
    "docs/GDD/canon/W1-PATCH-KIT.md",
    "docs/GDD/canon/firstNightData.patch.md",
    # WP-10 本文件 + 本脚本
    "docs/GDD/WRAP-UP.md",
    "docs/GDD/canon/verify_wrapup_claims.py",
]

# ── 5 件入库 GLB：public/assets 文件 ←→ docs/g0a-refs 源文件 ────────────────
ASSET_PARITY = [
    ("astronaut", "docs/g0a-refs/m9/out/astronaut.glb"),
    ("sol_rover", "docs/g0a-refs/m9/out/sol_rover.glb"),
    ("starship_stack", "docs/g0a-refs/m9/out/starship_stack.glb"),
    ("drum_crate", "docs/g0a-refs/m9/out/drum_crate.glb"),
    ("overhead_crane", "docs/g0a-refs/m16/out/overhead_crane.glb"),
]

# ── 三轮蜂群 / 文件地图里必须存在的归档入口 ────────────────────────────────
ARCHIVE_DIRS = [
    "docs/GDD-refs/smy1hbekp",
    "docs/GDD-refs/m1",
    "docs/GDD-refs/m16",
    "docs/g0a-refs/m1",
    "docs/g0a-refs/m16",
    "docs/GDD-assets/budget-fixes",
    "docs/GDD-assets/crane",
    "docs/GDD-assets/vehicles",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def strip_backticks(cell: str) -> str:
    return cell.strip().strip("`").strip()


def parse_evidence(text: str):
    """返回 [(eid, relpath, needle), ...]，解析 <!-- WRAPUP-EVIDENCE:START --> 块内的表行。"""
    start = text.find("<!-- WRAPUP-EVIDENCE:START -->")
    end = text.find("<!-- WRAPUP-EVIDENCE:END -->")
    if start < 0 or end < 0 or end <= start:
        return None
    block = text[start:end]
    rows = []
    for line in block.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if not re.fullmatch(r"E\d+", cells[0].strip()):
            continue
        rows.append((cells[0].strip(), strip_backticks(cells[1]), cells[2]))
    return rows


def extract_links(md: str):
    # 去掉围栏代码块，避免把代码里的 [..](..) 当链接
    md = re.sub(r"```.*?```", "", md, flags=re.S)
    out = []
    for m in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", md):
        t = m.group(1).strip().strip("<>").strip()
        out.append(t)
    return out


def main() -> int:
    wrapup = DEFAULT_WRAPUP
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "--wrapup":
        wrapup = Path(args[1])
        if not wrapup.is_absolute():
            wrapup = (ROOT / wrapup).resolve()
    if not wrapup.exists():
        print(f"FAIL  wrapup missing: {wrapup}")
        return 1
    text = wrapup.read_text(encoding="utf-8")
    ok = 0
    fail = 0

    def check(cond: bool, tag: str, msg: str):
        nonlocal ok, fail
        if cond:
            ok += 1
            print(f"PASS  {tag:4s} {msg}")
        else:
            fail += 1
            print(f"FAIL  {tag:4s} {msg}")

    # 1. required files
    for rel in REQUIRED_FILES:
        p = ROOT / rel
        check(p.is_file(), "REQ", f"{rel} exists" + ("" if p.is_file() else "  <-- missing"))
    # archive dirs
    for rel in ARCHIVE_DIRS:
        p = ROOT / rel
        check(p.is_dir(), "DIR", f"{rel} exists" + ("" if p.is_dir() else "  <-- missing"))

    # 2. evidence anchors
    rows = parse_evidence(text)
    if rows is None:
        check(False, "EVID", "WRAPUP-EVIDENCE:START/END markers not found in WRAP-UP.md")
        rows = []
    seen = set()
    for eid, rel, needle in rows:
        if eid in seen:
            check(False, eid, f"duplicate evidence id {eid}")
            continue
        seen.add(eid)
        p = ROOT / rel
        if not p.is_file():
            check(False, eid, f"{rel} missing (needle: {needle!r})")
            continue
        body = p.read_text(encoding="utf-8", errors="replace")
        check(needle in body, eid, f"{rel} contains {needle!r}")

    # 3. relative links
    seen_links = []
    for target in extract_links(text):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        clean = urllib.parse.unquote(target.split("#", 1)[0])
        if not clean:
            continue
        p = (wrapup.parent / clean).resolve()
        seen_links.append((target, p))
    for target, p in seen_links:
        check(p.exists(), "LINK", f"{target} -> {os.path.relpath(p, ROOT)}")

    # 4. asset parity
    for name, src in ASSET_PARITY:
        a = ROOT / "public" / "assets" / f"{name}.glb"
        s = ROOT / src
        if not a.is_file() or not s.is_file():
            check(False, "GLB", f"{name}: public/assets or {src} missing")
            continue
        ha, hs = sha256(a), sha256(s)
        check(ha == hs, "GLB", f"{name}.glb == {src} (sha256 {ha[:12]}…, {a.stat().st_size} B)")

    # 5. D1–D13 in WRAP-UP and W0-DECISIONS
    w0 = ROOT / "docs" / "GDD" / "W0-DECISIONS.md"
    w0text = w0.read_text(encoding="utf-8", errors="replace") if w0.is_file() else ""
    for i in range(1, 14):
        tag = f"D{i}"
        check(re.search(rf"\bD{i}\b", text) is not None, "D", f"{tag} present in WRAP-UP.md")
        check(re.search(rf"\bD{i}\b", w0text) is not None, "D", f"{tag} present in W0-DECISIONS.md")

    print(f"\nSUMMARY wrapup_claims pass={ok} fail={fail}  (exit {1 if fail else 0})")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
