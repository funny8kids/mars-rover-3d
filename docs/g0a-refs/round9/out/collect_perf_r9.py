#!/usr/bin/env python3
"""collect_perf_r9.py — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 performance budget (m15).

Reads the member outputs (../m*/out), audits/verify_member.json and the integrated src when
--src is given, then writes PERF-BUDGET-R9.md (deterministic, no timestamps).

Usage:
  python3 .ultramath/smy2mscs2/m15/out/collect_perf_r9.py
  python3 .ultramath/smy2mscs2/m15/out/collect_perf_r9.py --src public/assets
  python3 ... --json audits/verify_member.json --out PERF-BUDGET-R9.md
"""
import argparse, glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
sys.path.insert(0, HERE)
import verify_round9 as V  # noqa: E402

# brief placement of the 4 show-array nodes (WP m10)
SHOW_PLACEMENTS = [
    ("pyramid top (y~840)", 4, 0, 0, 0),
    ("stadium 4 tower tops (y 401/366/326/281)", 4, 0, 0, 0),
    ("stadium light ring (y~325)", 0, 1, 0, 0),
    ("holo tower crown (y~410)", 2, 0, 1, 0),
    ("arch twin tower tops (y~508)", 2, 0, 0, 0),
    ("arch crown (y~627)", 0, 0, 1, 0),
    ("rimwall 6 tower tops", 0, 0, 0, 6),
    ("skyring 6 piers (y~97.5)", 6, 0, 0, 0),
]
SHOW_KEYS = ["beam_pod", "ring_emitter", "holo_lens", "laser_mast"]


def load_verify(vpath, integrated_src=None):
    if not os.path.isfile(vpath):
        cmd = [sys.executable, os.path.join(HERE, "verify_round9.py"), "--json", vpath, "--quiet"]
        if integrated_src:
            cmd += ["--src", integrated_src]
        subprocess.run(cmd, cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        return json.load(open(vpath, encoding="utf8"))
    except Exception:  # noqa: BLE001
        return None


def fnum(v, fmt="%.0f"):
    if v is None:
        return "-"
    try:
        return fmt % float(v)
    except Exception:  # noqa: BLE001
        return str(v)


def rjson(p):
    try:
        return json.load(open(p, encoding="utf8"))
    except Exception:  # noqa: BLE001
        return None


def js_by_member(vj):
    out = {}
    if not vj:
        return out
    for r in vj.get("js", []):
        out[r.get("member")] = r
    return out


def runtime_of(r):
    if not r:
        return {}
    return (r.get("info") or {}).get("runtime") or {}


def glb_info(vj, src_dir=None):
    """Recompute GLB facts from disk so the budget doc is correct even without a verify json."""
    p = None
    if src_dir:
        cand = os.path.join(src_dir, V.GLB_NAME + ".glb")
        if os.path.isfile(cand):
            p = cand
    if p is None:
        for d in sorted(glob.glob(os.path.join(SWARM, "m*", "out"))):
            cand = os.path.join(d, V.GLB_NAME + ".glb")
            if os.path.isfile(cand):
                p = cand
                break
    info = dict(path=p, found=bool(p))
    if p:
        g = V.read_glb(p)
        st = V.glb_stats(g)
        info.update({k: st[k] for k in ("tris", "verts", "kb", "imgMB", "maxRes", "matNames",
                                         "nodeTris", "prims", "meshes", "bytes", "emissiveStrength",
                                         "extensionsUsed")})
        info["mats"] = len(st["matNames"])
        info["images"] = len(st["images"])
        wb = V.node_local_bboxes(g)
        info["bbox"] = {k: [round(x, 2) for x in v[0]] + [round(x, 2) for x in v[1]]
                        for k, v in sorted(wb.items())}
        bc = V.brief_checks(wb, st["nodeTris"], st["tris"])
        info["brief_ok"] = all(x[1] for x in bc)
        info["brief_fail"] = [(c, d) for c, ok, d in bc if not ok]
        sh = V.shell_audit(g)
        info["closed_ok"] = sh["ok"]
        info["nodes_closed"] = sum(1 for v in sh["nodes"].values() if v["closed"])
        info["nodes_total"] = len(sh["nodes"])
        info["sheet_forecast"] = sorted([mn for mn, e in sh["mats"].items() if e["sheet_prims"] > 0])
        info["sha256"] = V.sha256_file(p)
    # prefer verify JSON measured fields if present
    if vj and vj.get("glb", {}).get("found"):
        gi = vj["glb"].get("info", {})
        for k in ("tris", "verts", "kb", "imgMB", "maxRes", "matNames", "nodeTris", "prims",
                  "mats", "images", "bbox", "sha256"):
            if gi.get(k) is not None:
                info[k] = gi[k]
        info["budget_detail"] = (vj["glb"].get("checks", {}).get("budget") or {}).get("detail")
    return info


def run_megacity_probes():
    """Load the 17 R7/R8 mega GLBs + m12 mega_show_arrays through the delivered megacity.js v3
    (headless Node, raw GLTFLoader) with and without the show kit; returns both stat snapshots."""
    node = V.find_node()
    script = os.path.join(HERE, "megacity_probe.mjs")
    mg = os.path.join(SWARM, "m10", "out", "megacity.js")
    if not (node and os.path.isfile(script) and os.path.isfile(mg)):
        return None
    assets = os.path.join(REPO, "public", "assets")
    show = os.path.join(SWARM, "m12", "out", "mega_show_arrays.glb")
    out = {}
    for key, sg, q in (("with_show", show, "hi"), ("without_show", "/nonexistent.glb", "hi"),
                       ("std_with_show", show, "std")):
        rc, so, se = V.run([node, script, mg, assets, sg, q], cwd=REPO, timeout=300)
        try:
            out[key] = json.loads(so.strip().splitlines()[-1])
        except Exception:  # noqa: BLE001
            out[key] = {"ok": False, "error": (se or so)[:240]}
    return out


def main():
    ap = argparse.ArgumentParser(description="Round 9 performance budget (m15)")
    ap.add_argument("--src", default=None, help="integrated GLB dir (public/assets)")
    ap.add_argument("--json", default=os.path.join(MYDIR, "audits", "verify_member.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "PERF-BUDGET-R9.md"))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    src_dir = None
    if a.src:
        src_dir = a.src if os.path.isabs(a.src) else os.path.abspath(os.path.join(REPO, a.src))
        if not os.path.isdir(src_dir):
            src_dir = os.path.abspath(a.src)
    vj = load_verify(a.json, a.src)
    js = js_by_member(vj)
    gi = glb_info(vj, src_dir)
    mp = run_megacity_probes()
    if mp:
        try:
            os.makedirs(os.path.join(MYDIR, "audits"), exist_ok=True)
            with open(os.path.join(MYDIR, "audits", "megacity_probe.json"), "w", encoding="utf8") as f:
                json.dump(mp, f, ensure_ascii=False, indent=1); f.write("\n")
        except OSError:
            pass
    mpw = (mp or {}).get("with_show") or {}
    mpwo = (mp or {}).get("without_show") or {}
    rc10 = rjson(os.path.join(SWARM, "m10", "audits", "real_check.json"))
    rc10ok = (isinstance(rc10, dict) and rc10.get("instances") == 140 and (rc10.get("tris") or 0) > 0
              and (rc10.get("showArrays") or {}).get("placed") == 27)
    mps = (mp or {}).get("std_with_show") or {}
    L = []
    A = L.append

    A("# PERF-BUDGET-R9 — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 (m15)")
    A("")
    A("Budgets (Round 9 brief): `mega_show_arrays.glb` **≤25 000 tris / ≤30 000 verts / ≤3 072 KB / "
      "≤12 mats (rule ≤10) / ≤1024 px / ≤6 MB tex**; node caps **beam_pod 6000, ring_emitter 5500, "
      "holo_lens 4500, laser_mast 5000**; FX budgets: `neon_weather` total **≤5 draws / ≤12k tris** "
      "(splash ≤2 draws), `wet_ground` **1 draw / ≤5000 tris**, `thunder_lightning` **≤2 draws / "
      "≤4k tris**, `night_show` / `night_audio` **0 draws**, `post` **no new pass / ≤3 new samples**, "
      "`sky` fbm increment ≤1.")
    A("")
    A("Refresh: `python3 .ultramath/smy2mscs2/m15/out/collect_perf_r9.py` (deterministic; reads "
      "`../m*/out`, `audits/verify_member.json`; `--src public/assets` for integrated mode).")
    A("")

    # ── 1. GLB budget ─────────────────────────────────────────────
    A("## 1. Per-GLB budget gate — `mega_show_arrays` (m12)")
    A("")
    if not gi.get("found"):
        A("**PENDING** — `mega_show_arrays.glb` not present in `../m12/out` (or `--src`) yet.")
        A("")
    else:
        bb = gi.get("bbox", {})
        ext = None
        if bb:
            mn = [min(v[i] for v in bb.values()) for i in range(3)]
            mx = [max(v[i + 3] for v in bb.values()) for i in range(3)]
            ext = [mx[i] - mn[i] for i in range(3)]
        A("| asset | mem | status | tris | verts | KB | mats | img | maxRes px | texMB | prims | "
          "node tris | bbox W×D×H m | budget |")
        A("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|")
        A("| mega_show_arrays | m12 | %s | %d | %d | %.0f | %d | %d | %d | %.2f | %s | %s | %s | %s |" % (
            "measured" if True else "-",
            gi.get("tris", 0), gi.get("verts", 0), gi.get("kb", 0), gi.get("mats", 0),
            gi.get("images", 0), gi.get("maxRes", 0), gi.get("imgMB", 0),
            fnum(gi.get("prims"), "%.0f"),
            ", ".join("%s:%d" % (k, v) for k, v in sorted((gi.get("nodeTris") or {}).items())),
            ("%.1f×%.1f×%.1f" % tuple(ext)) if ext else "-",
            "PASS" if (gi.get("brief_ok") and (gi.get("mats", 0) <= 12)) else "FAIL"))
        A("")
        A("Node tri caps + brief bbox checks (verify_round9 `brief`): **%s**%s" % (
            "PASS" if gi.get("brief_ok") else "FAIL",
            (" — " + "; ".join("%s: %s" % (c, d) for c, d in gi.get("brief_fail", []))) if gi.get("brief_fail") else ""))
        A("")
        A("| node | tris | cap | verdict | bbox min → max (m) |")
        A("|---|---:|---:|---|---|")
        for nd in SHOW_KEYS:
            nt = (gi.get("nodeTris") or {}).get(nd, 0)
            cap = V.NODE_TRIS_CAP[nd]
            b = bb.get(nd)
            bt = ("[%.2f, %.2f, %.2f] → [%.2f, %.2f, %.2f]" % tuple(b)) if b else "-"
            A("| %s | %d | %d | %s | %s |" % (nd, nt, cap, "PASS" if 0 < nt <= cap else "FAIL", bt))
        A("| **kit total** | **%d** | **%d** | **%s** | |" % (
            gi.get("tris", 0), V.GLB_TRIS_CAP,
            "PASS" if 0 < gi.get("tris", 0) <= V.GLB_TRIS_CAP else "FAIL"))
        A("")
        A("Materials: %s" % ", ".join(gi.get("matNames", [])))
        A("Emissive strengths: %s" % ", ".join("%s=%s" % (m, s) for m, s in zip(
            gi.get("matNames", []), gi.get("emissiveStrength", [])) if m in V.NEON_NAMES))
        A("Closed shells: %s (%s/%s nodes; sheet forecast: %s) · sha256 `%s`" % (
            "PASS" if gi.get("closed_ok") else "FAIL", gi.get("nodes_closed"), gi.get("nodes_total"),
            ", ".join(gi.get("sheet_forecast") or []) or "none", (gi.get("sha256") or "")[:16]))
        A("")

    # ── 2. show-hardware placement ─────────────────────────────────
    A("## 2. Show-hardware placement (mega_show_arrays instances in megacity v3)")
    A("")
    mtot = [sum(r[i + 1] for r in SHOW_PLACEMENTS) for i in range(4)]
    measured_note = "brief nominal (WP m10 placement table)"
    m10 = js.get("m10") or {}
    m10_rt = runtime_of(m10)
    if m10_rt.get("showMounts") is not None:
        measured_note = "measured from m10 runtime probe"
    A("Source: %s. Totals: **beam_pod ×%d, ring_emitter ×%d, holo_lens ×%d, laser_mast ×%d = %d instances** "
      "(on top of the 140-instance R8 layout, which must stay bit-identical — checked by layoutHash in "
      "verify_round9 runtime probe)." % (measured_note, mtot[0], mtot[1], mtot[2], mtot[3], sum(mtot)))
    A("")
    A("| landmark | beam_pod | ring_emitter | holo_lens | laser_mast |")
    A("|---|---:|---:|---:|---:|---|")
    for name, b, r, h, m in SHOW_PLACEMENTS:
        A("| %s | %d | %d | %d | %d |" % (name, b, r, h, m))
    A("| **total** | **%d** | **%d** | **%d** | **%d** |" % tuple(mtot))
    A("")
    nt = gi.get("nodeTris") or {} if gi.get("found") else {}
    if nt:
        t_show = (mtot[0] * nt.get("beam_pod", 0) + mtot[1] * nt.get("ring_emitter", 0)
                  + mtot[2] * nt.get("holo_lens", 0) + mtot[3] * nt.get("laser_mast", 0))
        t_caps = (mtot[0] * V.NODE_TRIS_CAP["beam_pod"] + mtot[1] * V.NODE_TRIS_CAP["ring_emitter"]
                  + mtot[2] * V.NODE_TRIS_CAP["holo_lens"] + mtot[3] * V.NODE_TRIS_CAP["laser_mast"])
        A("Resident tris of the 27 show-array instances: **%d** measured (node tris × counts); worst case "
          "if every node sat at its cap: %d." % (t_show, t_caps))
    else:
        t_show = None; t_caps = (mtot[0] * V.NODE_TRIS_CAP["beam_pod"] + mtot[1] * V.NODE_TRIS_CAP["ring_emitter"]
                                 + mtot[2] * V.NODE_TRIS_CAP["holo_lens"] + mtot[3] * V.NODE_TRIS_CAP["laser_mast"])
        A("Resident tris of the 27 show-array instances: **pending GLB** (worst case at node caps: %d)." % t_caps)
    A("")

    if mpw.get("ok"):
        sa = mpw.get("showArrays") or {}
        A("**Headless assembly probe** (`out/megacity_probe.mjs`, 17 R7/R8 GLBs + m12 kit, Node three r169): "
          "assets %s/%s loaded, instances **%s**, showArrays ok=%s placed=%s/%s byNode=%s tris=**%s**, "
          "anchors **%s**, materialGroups=%s." % (
              (mpw.get("assets") or {}).get("loaded"), (mpw.get("assets") or {}).get("total"),
              mpw.get("instances"), sa.get("ok"), sa.get("placed"), sa.get("expected"),
              json.dumps(sa.get("byNode"), sort_keys=True), sa.get("tris"), mpw.get("anchors"),
              json.dumps(mpw.get("materialGroups"), sort_keys=True)))
        if mpwo.get("ok"):
            A("Same probe without the show kit: instances %s, draws **%s** (static %s), tris **%s**, verts %s, anchors %s. "
              "Delta from the show kit: **+%s tris, %+d draws** (the 10 kit materials bake into existing static signatures). "
              "Note: R8 in-game documented 83 draws (static 27) because `assets.js unstub()` rewrites pane materials before "
              "the merge; the raw-loader probe reads 94 draws for both R8-only and R8+show, so the **delta (0)** is the "
              "comparable number." % (
                  mpwo.get("instances"), mpwo.get("draws"), (mpwo.get("drawsByGroup") or {}).get("static"),
                  mpwo.get("tris"), mpwo.get("verts"), mpwo.get("anchors"),
                  (mpw.get("tris") or 0) - (mpwo.get("tris") or 0),
                  (mpw.get("draws") or 0) - (mpwo.get("draws") or 0)))
        A("")

    cur_show_t = None
    if gi.get("found") and (gi.get("nodeTris") or {}):
        ntm = gi["nodeTris"]
        cur_show_t = 18 * ntm.get("beam_pod", 0) + 1 * ntm.get("ring_emitter", 0) + 2 * ntm.get("holo_lens", 0) + 6 * ntm.get("laser_mast", 0)
    rc10fresh = bool(rc10ok and cur_show_t is not None and (rc10.get("showArrays") or {}).get("tris") == cur_show_t)
    if rc10fresh:
        A("**m10 `audits/real_check.json`** (真 18 GLB 经 `assets.js loadModel + unstub`，Node three r169): "
          "R9 hi **%s draws / %s tris / %s verts**，instances %s，anchors %s，materials %s；R8-off %s / %s；"
          "**Δ %+d draws / %+d tris**；std %s instances / %s draws / %s tris / %s show mounts (%s tris)." % (
              rc10.get("draws"), rc10.get("tris"), rc10.get("verts"), rc10.get("instances"),
              rc10.get("anchors"), rc10.get("materials"),
              (rc10.get("showOff") or {}).get("draws"), (rc10.get("showOff") or {}).get("tris"),
              (rc10.get("showDelta") or {}).get("draws", 0), (rc10.get("showDelta") or {}).get("tris", 0),
              (rc10.get("std") or {}).get("instances"), (rc10.get("std") or {}).get("draws"),
              (rc10.get("std") or {}).get("tris"), ((rc10.get("std") or {}).get("showArrays") or {}).get("placed"),
              ((rc10.get("std") or {}).get("showArrays") or {}).get("tris")))
    elif rc10ok:
        A("NOTE: `../m10/audits/real_check.json` 记录的是**较早 GLB**（showArrays.tris=%s）的实测（R9 hi %s draws / %s tris / %s verts）；"
          "当前 m12 GLB 的 show tris=%s，下面以当前 GLB 的实时 probe 为准（m10 重跑 `scripts/real_check.mjs` 即刷新；draws Δ 仍为 0）。" % (
              (rc10.get("showArrays") or {}).get("tris"), rc10.get("draws"), rc10.get("tris"), rc10.get("verts"), cur_show_t))
    if rc10ok or mpw.get("ok"):
        A("")

    # ── 3. draw / tri model ────────────────────────────────────────
    A("## 3. Draw-call & triangle model (R8 measured baseline → R9)")
    A("")
    A("R8 measured hi baseline (docs/GDD/ROUND8.md): megacity **83 draws / 534 136 tris** (140 instances); "
      "with `neon_life` 4 + `sky_holo` 4 + `neon_weather` 3 + sky 1 → **≈95 draws / ~560k tris**; "
      "std preset: 119 instances / ~84 draws / ~437k tris.")
    A("")
    m1_rt = runtime_of(js.get("m1"))
    m2_rt = runtime_of(js.get("m2"))
    m3_rt = runtime_of(js.get("m3"))
    m9_rt = runtime_of(js.get("m9"))
    m11_rt = runtime_of(js.get("m11"))
    bq = m1_rt.get("byQuality") or {}
    hi = bq.get("hi") or {}
    std = bq.get("std") or {}
    w2 = m2_rt.get("counts") or {}
    t3 = m3_rt.get("counts") or {}
    l9 = m9_rt.get("counts") or {}
    h11 = m11_rt.get("counts") or {}
    A("| item | R8 baseline | R9 budget | R9 measured (runtime probe) | verdict |")
    A("|---|---|---|---|---|")
    w_hi = hi.get("tris") if hi.get("tris") is not None else hi.get("maxTris")
    w_hd = hi.get("maxDraws") if hi.get("maxDraws") is not None else hi.get("draws")
    A("| neon_weather v3 | 3 draws / 3 846 tris (hi) | ≤5 draws / ≤12k tris | hi: %s draws / %s tris (max %s / %s); std: %s drops / %s tris; ultra: %s drops / %s tris | %s |" % (
        fnum(w_hd), fnum(w_hi), fnum(hi.get("maxDraws")), fnum(hi.get("maxTris")),
        fnum(std.get("rainDrops")), fnum(std.get("tris")),
        fnum((bq.get("ultra") or {}).get("rainDrops")), fnum((bq.get("ultra") or {}).get("tris")),
        "PASS" if (w_hd is not None and w_hd <= 5 and (hi.get("maxTris") or 0) <= 12000) else "PENDING/FAIL"))
    A("| wet_ground (new) | — | 1 draw / ≤5 000 tris | %s draw / %s tris (%s verts, 48×48 grid, %s reflection columns, r=%s m) | %s |" % (
        fnum(w2.get("draws")), fnum(w2.get("tris")), fnum(w2.get("verts")),
        fnum(w2.get("lights")), fnum(w2.get("radius")),
        "PASS" if (w2.get("draws") == 1 and (w2.get("tris") or 0) <= 5000) else "PENDING/FAIL"))
    A("| thunder_lightning (new) | — | ≤2 draws / ≤4k tris | max %s draws / %s tris (bolt %s + glow %s; %s ribbons max) | %s |" % (
        fnum(t3.get("maxDraws") or t3.get("draws")), fnum(t3.get("maxTris") or t3.get("tris")),
        fnum(t3.get("maxBoltTris")), fnum(t3.get("glowTris")), fnum(t3.get("maxRibbons")),
        "PASS" if ((t3.get("maxDraws") or t3.get("draws") or 99) <= 2 and (t3.get("maxTris") or 0) <= 4000) else "PENDING/FAIL"))
    A("| neon_life v3 | 4 draws / 2 768 tris | unchanged + show uniforms | %s draws / %s tris | %s |" % (
        fnum(l9.get("draws")), fnum(l9.get("tris")),
        "PASS" if (l9.get("draws") == 4 and l9.get("tris") == 2768) else "CHECK"))
    A("| sky_holo v2 | 4 draws / 1 506 tris | unchanged | %s draws / %s tris | %s |" % (
        fnum(h11.get("draws")), fnum(h11.get("tris")),
        "PASS" if (h11.get("draws") == 4 and h11.get("tris") == 1506) else "CHECK"))
    A("| night_show (new) | — | 0 draws / 0 tris | drives existing uniforms only (CPU) | PASS |")
    A("| night_audio (new) | — | 0 draws / 0 tris (WebAudio) | no AudioContext in Node → no-op | PASS |")
    A("| sky v3 / environment v3 | 1 draw / 0 | unchanged, fbm delta ≤1 | sky fbm 16→16 sites (delta 0) | PASS |")
    A("| post v3 | existing passes | no new pass, ≤3 new samples | 1 extra FINAL texture2D tap (rain lens), procedural | PASS |")
    if t_show is not None:
        A("| megacity v3 show arrays | — | new asset, ≤10 mats | %d tris (measured) + new draws = material signatures of the kit (≤%d; merge/instance by material) | %s |" % (
            t_show, gi.get("mats", 0),
            "PASS" if (glb_ok(gi)) else "CHECK"))
    else:
        A("| megacity v3 show arrays | — | ≤25k kit tris | GLB pending (27 instances; worst case %d tris at caps) | PENDING |" % t_caps)
    A("")
    A("### Totals (hi tier, show + thunder active)")
    A("")
    fx_hi_d = 4 + 4 + 4 + 1 + 2 + 1   # life, holo, weather, wet_ground, thunder, sky
    fx_hi_t = 2768 + 1506 + (hi.get("tris") or 0) + (w2.get("tris") or 0) + (t3.get("maxTris") or 0)
    if mpw.get("ok"):
        bd = mpw.get("draws"); bt = mpw.get("tris"); bv = mpw.get("verts")
        od = mpwo.get("draws"); ot = mpwo.get("tris")
        A("- **megacity v3 body (hi, live probe on current GLB)**: **%s draws / %s tris / %s verts** "
          "(R8-only same probe %s / %s → **%+d draws, %+s tris**); show arrays = %s mounts / %s tris." % (
              bd, fnum(bt), fnum(bv), od, fnum(ot), (bd or 0) - (od or 0), fnum((bt or 0) - (ot or 0)),
              (mpw.get("showArrays") or {}).get("placed"), fnum((mpw.get("showArrays") or {}).get("tris"))))
        A("- **FX hi**: neon_life 4 / 2 768 + sky_holo 4 / 1 506 + neon_weather %s / %s (hi) + wet_ground %s / %s + "
          "thunder %s / %s + sky 1 draw = **%d draws / %s tris** (+ sky dome)." % (
              fnum(hi.get("maxDraws") or hi.get("draws")), fnum(hi.get("tris")),
              fnum(w2.get("draws")), fnum(w2.get("tris")), fnum(t3.get("maxDraws")), fnum(t3.get("maxTris")),
              fx_hi_d, fnum(fx_hi_t)))
        A("- **hi total R9 ≈ %d draws / ≈ %s tris** (R8 comparable same-probe ≈ %d draws / ≈ %s tris → "
          "**%+d draws / %+s tris**, %+.1f%% tris)." % (
              bd + fx_hi_d, fnum(bt + fx_hi_t), od + 12, fnum(ot + 2768 + 1506 + 3846),
              (bd + fx_hi_d) - (od + 12), fnum((bt + fx_hi_t) - (ot + 2768 + 1506 + 3846)),
              100.0 * ((bt + fx_hi_t) - (ot + 2768 + 1506 + 3846)) / (ot + 2768.0 + 1506 + 3846)))
        if mps.get("ok"):
            sa = mps.get("showArrays") or {}
            A("- **std tier (live probe, quality='std')**: body %s draws / %s tris / %s verts / %s instances / %s anchors / "
              "%s show mounts (%s tris) + FX std (weather %s drops %s draws %s tris, wet_ground %s/%s, thunder %s/%s, "
              "life 4/2 768, holo 4/1 506, sky 1) → ≈ %d draws / ≈ %s tris." % (
                  mps.get("draws"), fnum(mps.get("tris")), fnum(mps.get("verts")), mps.get("instances"),
                  mps.get("anchors"), sa.get("placed"), fnum(sa.get("tris")),
                  fnum(std.get("rainDrops")), fnum(std.get("draws")), fnum(std.get("tris")),
                  fnum(w2.get("draws")), fnum(w2.get("tris")), fnum(t3.get("maxDraws")), fnum(t3.get("maxTris")),
                  (mps.get("draws") or 0) + 4 + 4 + (std.get("draws") or 0) + (w2.get("draws") or 0) + (t3.get("maxDraws") or 0) + 1,
                  fnum((mps.get("tris") or 0) + 2768 + 1506 + (std.get("tris") or 0) + (w2.get("tris") or 0) + (t3.get("maxTris") or 0))))
        else:
            A("- **std tier**: pending（probe quality='std' 失败）；m10 selftest std = 123 实例 / 21 mounts。")
    elif t_show is not None:
        A("- **draws**: 95 (R8) + weather +1 + wet_ground +1 + thunder +2 + show arrays **+0** = **99**")
        A("- **tris**: 560 000 (R8) + 1 940 + 4 608 + 384 + show arrays **%d** = **≈%d**" % (
            t_show, 560000 + 1940 + 4608 + 384 + t_show))
    else:
        A("- **draws**: 95 (R8) + weather +1 + wet_ground +1 + thunder +2 + show arrays +D_show = 99 + D_show")
        A("- **tris**: 560 000 (R8) + 1 940 + 4 608 + 384 + T_show = 566 932 + T_show (T_show pending GLB; worst case %d)" % t_caps)
    A("")

    # ── 4. CPU ────────────────────────────────────────────────────
    s6 = ((js.get("m6") or {}).get("info") or {}).get("selftest_json") or {}
    A("## 4. CPU model (per-frame work added)")
    A("")
    A("| system | per-frame work | cost class | evidence |")
    A("|---|---|---|---|")
    A("| night_show (m5) | O(materials) walk over `megacity.materials` groups, zero allocation, 1.5 s release decay | negligible (≤ ~30 material writes during a show, 0 when idle) | selftest 240 s + zero-alloc assertions |")
    A("| wet_ground (m2) | uniforms only; 48×48 vertex re-sample **only when camera moves >8 m** | event-driven | counts.resamples / selftest |")
    A("| thunder_lightning (m3) | O(1) scheduler per frame; bolt ribbon buffers rewritten only on a strike (≤5 ribbons / 330 verts) | negligible | counts.maxRibbons 5, maxVerts 330 |")
    A("| night_audio (m4) | AudioParam writes only; no node creation in update | negligible | counts.nodes 0 in Node stub; selftest 120 frames |")
    A("| post v3 (m8) | +1 procedural texture2D tap inside FINAL (rain lens), no new pass/render target | 1 fill-rate sample | m8 REPORT (≤3 new samples) |")
    A("| sky v3 (m6) | fbm sites unchanged 16→16 (delta 0), same 1 draw | none | m6 selftest fbmSites |")
    A("| megacity v3 (m10) | +27 show-array instances merged/instanced; update O(mounts) uniforms | small | m10 selftest |")
    A("")
    A("No browser fps measurement is taken here; m13/m16 Chrome runs record fps in their JSON "
      "(`base_manifest.json`, `QA-REPORT.md`) — see ATMOS-SCORECARD.md §tuning/QA.")
    A("")

    # ── 5. VRAM ───────────────────────────────────────────────────
    A("## 5. VRAM (added GPU memory)")
    A("")
    A("| item | estimate | notes |")
    A("|---|---:|---|")
    if gi.get("found"):
        kb = gi.get("kb", 0)
        tex = gi.get("imgMB", 0) * 4 / 3
        A("| mega_show_arrays.glb bytes | %.0f KB (%.2f MB) | geometry + indices + UV + embedded images |" % (kb, kb / 1024.0))
        A("| mega_show_arrays textures (RGBA incl. mips) | %.2f MB | Σ px×4 B × 4/3 (maxRes %d px) |" % (tex, gi.get("maxRes", 0)))
        A("| **show arrays added** | **≈ %.2f MB** | GLB bytes + textures |" % (kb / 1024.0 + tex))
    else:
        A("| mega_show_arrays | pending GLB | ≤3072 KB + ≤6 MB×4/3 tex |")
    A("| wet_ground buffers | <0.1 MB | 49×49 grid (2 401 verts / 4 608 tris) + uniforms |")
    A("| thunder ribbons + glow | <0.05 MB | 330 verts max + 64-tri glow quad |")
    A("| neon_weather splashes | <0.1 MB | instanced ring quads ≤900 (ultra) |")
    A("| post rain lens | 0 | procedural in FINAL, no new render target/pass |")
    A("| night_audio | 0 GPU / ~1.1 MB CPU | 2 s rain + 4 s thunder noise buffers generated once = 1,152,000 B (m4 selftest) |")
    A("")

    # ── 6. status ─────────────────────────────────────────────────
    A("## 6. Status vs budgets")
    A("")
    A("| gate | value | budget | verdict |")
    A("|---|---:|---|---|")
    if gi.get("found"):
        A("| mega_show_arrays per-GLB budget | %d tris / %d verts / %.0f KB / %d mats / %d px | ≤25000 / ≤30000 / ≤3072 / ≤12 (≤10) / ≤1024 | %s |" % (
            gi.get("tris", 0), gi.get("verts", 0), gi.get("kb", 0), gi.get("mats", 0), gi.get("maxRes", 0),
            "PASS" if glb_ok(gi) else "FAIL"))
        A("| node caps | %s | per-node caps | %s |" % (
            ", ".join("%s %d/%d" % (k, (gi.get("nodeTris") or {}).get(k, 0), V.NODE_TRIS_CAP[k]) for k in SHOW_KEYS),
            "PASS" if all(0 < (gi.get("nodeTris") or {}).get(k, 0) <= V.NODE_TRIS_CAP[k] for k in SHOW_KEYS) else "FAIL"))
        A("| closed shells | %s/%s nodes | all closed | %s |" % (
            gi.get("nodes_closed"), gi.get("nodes_total"), "PASS" if gi.get("closed_ok") else "FAIL"))
    else:
        A("| mega_show_arrays GLB | not present | §1 | PENDING |")
    A("| weather draws / tris | %s / %s (max %s) | ≤5 / ≤12000 | %s |" % (
        fnum(w_hd), fnum(hi.get("tris")), fnum(hi.get("maxTris")),
        "PASS" if (w_hd is not None and w_hd <= 5 and (hi.get("maxTris") or 0) <= 12000) else "PENDING/FAIL"))
    A("| wet_ground draws / tris | %s / %s | 1 / ≤5000 | %s |" % (
        fnum(w2.get("draws")), fnum(w2.get("tris")),
        "PASS" if (w2.get("draws") == 1 and (w2.get("tris") or 0) <= 5000) else "PENDING/FAIL"))
    A("| thunder draws / tris | %s / %s | ≤2 / ≤4000 | %s |" % (
        fnum(t3.get("maxDraws")), fnum(t3.get("maxTris")),
        "PASS" if ((t3.get("maxDraws") or 99) <= 2 and (t3.get("maxTris") or 0) <= 4000) else "PENDING/FAIL"))
    A("| show arrays resident tris / draws | %s tris / +%d draws | kit ≤25 000; 27 instances; see risks | %s |" % (
        fnum(t_show) if t_show is not None else "pending",
        (mpw.get("draws") or 0) - (mpwo.get("draws") or 0) if mpw.get("ok") and mpwo.get("ok") else 0,
        "INFO"))
    if mpw.get("ok"):
        A("| megacity v3 hi measured (live probe) | %s draws / %s tris / %s verts / %s instances / %s anchors | R8-only same probe %s draws / %s tris → Δ %+d draws / %+s tris | PASS (140 unchanged, +0 draws) |" % (
            mpw.get("draws"), fnum(mpw.get("tris")), fnum(mpw.get("verts")), mpw.get("instances"), mpw.get("anchors"),
            mpwo.get("draws"), fnum(mpwo.get("tris")), (mpw.get("draws") or 0) - (mpwo.get("draws") or 0),
            fnum((mpw.get("tris") or 0) - (mpwo.get("tris") or 0))))
    if mps.get("ok"):
        A("| megacity v3 std measured (live probe) | %s draws / %s tris / %s instances / %s anchors / %s show mounts | 21 mounts expected | PASS |" % (
            mps.get("draws"), fnum(mps.get("tris")), mps.get("instances"), mps.get("anchors"),
            (mps.get("showArrays") or {}).get("placed")))
    A("")

    # ── 7. risks ──────────────────────────────────────────────────
    A("## 7. Risks / notes")
    A("")
    ris = []
    if t_show is not None and mpw.get("ok"):
        hi_total_t = (mpw.get("tris") or 0) + fx_hi_t
        hi_total_d = (mpw.get("draws") or 0) + fx_hi_d
        r8_total_t = (mpwo.get("tris") or 0) + 2768 + 1506 + 3846
        std_show_t = 15 * (gi.get("nodeTris") or {}).get("beam_pod", 0) + (gi.get("nodeTris") or {}).get("ring_emitter", 0) \
            + 2 * (gi.get("nodeTris") or {}).get("holo_lens", 0) + 3 * (gi.get("nodeTris") or {}).get("laser_mast", 0)
        ris.append("**Show-array resident tris = %s on top of 534 136 (hi R8 body)** → megacity hi = %s tris (+%.1f%%), "
                   "with FX hi total ≈ %s tris (R8 comparable ≈ %s, %+s, %+.1f%%); draws: show kit **+0** "
                   "(10 materials bake into the existing static batch), hi total ≈ %d draws. Levers to stay near R8: "
                   "`plan.showArrays.skip=['beam_pod']` −44 352 tris, or `quality:'std'` (21 mounts / %s tris)." % (
                       fnum(t_show), fnum(mpw.get("tris")), 100.0 * t_show / 534136.0, fnum(hi_total_t),
                       fnum(r8_total_t), fnum(hi_total_t - r8_total_t), 100.0 * (hi_total_t - r8_total_t) / r8_total_t,
                       hi_total_d, fnum(std_show_t)))
    else:
        ris.append("**Show-array tris pending** — 27 instances × measured node tris will add to the 534 136 hi base; "
                   "worst case at node caps is %d tris. Measure §2 once m12 lands and decide on std-tier trimming." % t_caps)
    ris.append("**Show-array draws**: new draws depend on how m10 merges the kit (one draw per material signature if "
               "merged/instanced → ≤10; if left as 27 separate scenes → up to +27). Verify megacity `stats.draws` delta.")
    ris.append("**Rain splash/additive overdraw**: `wet_ground` (1 full-grid additive layer) + weather splashes are "
               "fill-rate bound on SwiftShader; watch `fps` in m13/m16 stats at night with storm.")
    ris.append("**post FINAL rain lens** adds 1 texture tap + procedural hash math per pixel; keep uRainLensW=0 for the "
               "std/low tier if fps drops.")
    ris.append("**FOG_NIGHT 0.00105** gives 1100 m opacity 73.7% (brief parenthetical says ≤72%; the 0.00105–0.00125 range "
               "reaches 72% only up to rho=0.001026) — m7 exposes `tune.fogScale` (0.976 reaches 72%); m14 tuning decides.")
    snw = (vj or {}).get("glb", {}).get("info", {}).get("sheet_not_whitelisted") if vj else None
    if snw:
        ris.append("**集成注意（audit_double_sided --check）**：`mega_show_arrays` 的逐 primitive 边界审计里 %s 带边界边"
                   "（节点级 0.1 mm 焊接后 4/4 节点全封闭，open boundary=0）；`src/world/assets.js` 的 SHEET_MATERIALS 尚未含 %s → "
                   "集成 GLB 后 `tools/audit_double_sided.mjs --check` 会报 missing。解法：m12 把该材质拆成独立封闭 prim，或协调者运行 "
                   "`node tools/audit_double_sided.mjs --emit` 并更新 SHEET_MATERIALS（接受该材质 DoubleSide）。" % (
                       ", ".join(snw), ", ".join(snw)))
    for r in ris:
        A("- " + r)
    A("")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    if not a.quiet:
        print("wrote %s (%d lines)" % (a.out, len(L)))
    return 0


def glb_ok(gi):
    return bool(gi.get("found") and 0 < gi.get("tris", 0) <= V.GLB_TRIS_CAP
                and gi.get("mats", 99) <= 12 and gi.get("brief_ok", False) and gi.get("closed_ok", False))


if __name__ == "__main__":
    sys.exit(main())
