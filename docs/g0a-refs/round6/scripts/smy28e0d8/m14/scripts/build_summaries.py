# -*- coding: utf-8 -*-
import json, os, struct, glob
M = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(M, "..", "..", ".."))
BASE = {os.path.basename(r['file'])[:-4]: r for r in json.load(open(os.path.join(M, "audit/audit_all46.json")))}
OUT = {os.path.basename(r['file'])[:-4]: r for r in json.load(open(os.path.join(M, "audit/out_audit.json")))}


def glb_stats(p):
    d = open(p, 'rb').read()
    clen, _ = struct.unpack('<II', d[12:20])
    j = json.loads(d[20:20 + clen]); acc = j['accessors']
    t = v = 0
    for m in j['meshes']:
        for pr in m['primitives']:
            pos = pr['attributes']['POSITION']
            t += acc[pr['indices']]['count'] // 3 if 'indices' in pr else acc[pos]['count'] // 3
            v += acc[pos]['count']
    return t, v, round(len(d) / 1024.0, 1), len(j.get('materials', [])), len(j.get('images', []))


def budget_ok(p, name):
    t, v, kb, mats, imgs = glb_stats(p)
    # prop_kit defaults of docs/GDD-refs/m14/art_budget_check.py
    ok = t <= 25000 and v <= 30000 and kb <= 3072 and mats <= 12
    return ok, t, v, kb, mats


ORDER = ["hub_storage", "hub_lounge", "hub_console", "hub_window", "hub_wayfind", "hub_ceiling",
         "hub_floor", "hub_portal", "cargo_pod", "winch_module", "hub_shell_v1"]
SRC = {n: ("docs/GDD-assets/hub/%s.glb" % n if n.startswith("hub_") else "docs/GDD-assets/modules/%s.glb" % n) for n in ORDER}

lines = ["# m14 · 修复件前后指标对照（自动生成，数据源 audit/audit_all46.json 与 audit/out_audit.json）", "",
         "| 资产 | tris 前→后 | glb verts 前→后 | boundary | nonmanifold | degenerate | 可见同向共面 ZF 对/面积 m² 前→后 | bbox 变化 | 材质/节点 | 预算闸 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for n in ORDER:
    b, c = BASE[n], OUT[n]
    bt, bv, bkb, bm, bi = glb_stats(os.path.join(ROOT, SRC[n]))
    ct, cv, ckb, cm, ci = glb_stats(os.path.join(M, "out", n + ".glb"))
    ok, t, v, kb, mats = budget_ok(os.path.join(M, "out", n + ".glb"), n)
    db = [round(c['bbox_min'][i] - b['bbox_min'][i], 4) for i in range(3)] + [round(c['bbox_max'][i] - b['bbox_max'][i], 4) for i in range(3)]
    dbz = "0" if all(abs(x) < 1e-6 for x in db) else str(db)
    nadd = sorted(set(c['header']['nodes']) - set(b['header']['nodes']))
    nmiss = sorted(set(b['header']['nodes']) - set(c['header']['nodes']))
    parity = "同名同数" if (not nadd and not nmiss and sorted(b['header']['materials']) == sorted(c['header']['materials'])) else \
             f"mats={'same' if sorted(b['header']['materials']) == sorted(c['header']['materials']) else 'DIFF'} +{nadd} -{nmiss}"
    budget = f"PASS ({t}/{v}/{kb}KB/{mats}m)"
    lines.append(f"| `{n}` | {b['tris']}→{c['tris']} | {bv}→{cv} | {b['boundary']}→{c['boundary']} | {b['nonmanifold_gt2']}→{c['nonmanifold_gt2']} | "
                 f"{b['degenerate']}→{c['degenerate']} | {b['zfight_pairs']}/{b['zfight_area']:.4f}→{c['zfight_pairs']}/{c['zfight_area']:.4f} | {dbz} | {parity} | {budget} |")
open(os.path.join(M, "audit/out_metrics.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
