#!/usr/bin/env python3
"""verify_round7.py — RED STARBASE Round 7 ("Neon Afterglow") acceptance gate (m16).

Checks the nine new megacity GLBs and (when integrated) the Round 7 JS deliverables.

Usage:
  python3 .ultramath/smy2g33zh/m16/out/verify_round7.py
      member mode (default): scans  ../m*/out/<name>.glb  next to this script's member dir.
  python3 .ultramath/smy2g33zh/m16/out/verify_round7.py --src public/assets
      integrated mode: GLBs are taken from --src (default public/assets), and the repo-level
      gates are added: tools/audit_double_sided.mjs --check, tools/qa/check-js.mjs,
      tools/qa/check-imports.mjs, plus node --check on the six Round 7 JS deliverables.
  python3 .ultramath/smy2g33zh/m16/out/verify_round7.py --glb-dir DIR [--glb-dir ...]
      explicit search dirs (searched recursively for <name>.glb); combines with member mode.
  python3 .ultramath/smy2g33zh/m16/out/verify_round7.py --js      (member mode: also syntax-check
      the JS deliverables found in ../m10..m15/out and run m13/m14 selftest.mjs)

Per GLB (all must PASS):
  1 exists                 file present (searched by name)
  2 budget                 docs/GDD-refs/m14/art_budget_check.py --repo <repo> <glb>  exits 0
                           (prop_kit: <=25000 tris, <=30000 verts, <=3072 KB, <=1024 px, <=12 mats, <=6 MB tex)
  3 palette                every material name is in the shared Round-7 palette (<=10 materials;
                           mega_ads only in mega_holo_ads / mega_airships)
  4 nodes                  required node names present (28-34 sky_tower_XX for mega_skyline)
  5 three_load_check       .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs  ok:true
  6 closed_shells          own boundary-edge audit (same weld/edge rule as tools/audit_double_sided.mjs
                           with RSB_SHEET=0): no open-sheet primitive unless its material is
                           mega_ads / mega_windows (rule 8 exception, must be noted in REPORT)
Integrated mode adds: audit_double_sided --check, check-js, check-imports, JS files + node --check.

Output: per-asset table + PASS/FAIL summary; exit 0 iff every enabled check PASSed.
Deterministic (no timestamps in the table; --json writes a stable report).
"""
import argparse, glob, json, os, shutil, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)                                  # .ultramath/<swarm>/m16
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))

PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red",
           "mega_windows", "mega_ads"]
NEON_STRENGTH = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0, "neon_red": 6.0}
ADS_ALLOWED = {"mega_holo_ads", "mega_airships"}               # rule 7: mega_ads only in m6 / m7
SHEET_EXCEPTIONS = {"mega_ads", "mega_windows"}                # rule 8
MAX_MATERIALS = 10                                              # rule 7 (stricter than art_budget's 12)

EXPECTED = {
    "mega_spire": dict(member="m1", nodes=["spire_base", "spire_shaft", "spire_crown", "spire_tether",
                                           "spire_climber_1", "spire_climber_2", "spire_climber_3"]),
    "mega_arcology_a": dict(member="m2", nodes=["arcology_assembly"]),
    "mega_arcology_b": dict(member="m3", nodes=["arcology_b_root", "twin_a", "twin_b",
                                                "skybridge_1", "skybridge_2", "skybridge_3", "podium"]),
    "mega_skyline": dict(member="m4", nodes=[], sky_towers=(28, 34)),
    "mega_maglev": dict(member="m5", nodes=["maglev_span", "maglev_pylon", "maglev_station"]),
    "mega_holo_ads": dict(member="m6", nodes=["billboard_a", "billboard_b", "billboard_c", "neon_arch", "light_pylon"]),
    "mega_airships": dict(member="m7", nodes=["airship_a", "airship_b", "flyer_a", "flyer_b"]),
    "mega_gate": dict(member="m8", nodes=["gate_ring", "gate_pylon_l", "gate_pylon_r", "gate_base"]),
    "mega_refinery": dict(member="m9", nodes=["stack_1", "stack_2", "stack_3", "stack_4", "cooling_a",
                                              "cooling_b", "furnace", "pipe_rack_1", "pipe_rack_2"]),
}
ORDER = ["mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_skyline", "mega_maglev",
         "mega_holo_ads", "mega_airships", "mega_gate", "mega_refinery"]

JS_DELIVERABLES = {                    # member -> (file, integrated src glob)
    "m10": ("sky.js", "src/world/sky.js"),
    "m11": ("environment.js", "src/world/environment.js"),
    "m12": ("post.js", "src/fx/post.js"),
    "m13": ("neon_life.js", None),
    "m14": ("neon_weather.js", None),
    "m15": ("megacity.js", None),
}

COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

# ───────────────────────────── GLB reader ─────────────────────────────
def read_glb(path):
    data = open(path, "rb").read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("not a GLB (bad magic)")
    ver, total = struct.unpack_from("<II", data, 4)
    clen, ctype = struct.unpack_from("<II", data, 12)
    if ctype != 0x4E4F534A:
        raise ValueError("first chunk is not JSON")
    j = json.loads(data[20:20 + clen].decode("utf8"))
    bin_off = 20 + clen + 8
    if bin_off > len(data):
        bin_off = None
    return dict(data=data, json=j, bin_off=bin_off, bytes=len(data))

def glb_stats(g):
    j = g["json"]; acc = j.get("accessors", [])
    tris = verts = 0
    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                tris += acc[pos]["count"] // 3
            if pos is not None:
                verts += acc[pos]["count"]
    imgs = []
    bvs = j.get("bufferViews", [])
    if g["bin_off"] is not None:
        data = g["data"]; boff = g["bin_off"]
        for im in j.get("images", []):
            w = h = 0
            if "bufferView" in im:
                v = bvs[im["bufferView"]]
                b = data[boff + v.get("byteOffset", 0): boff + v.get("byteOffset", 0) + v["byteLength"]]
                if b[:8] == b"\x89PNG\r\n\x1a\n":
                    w, h = struct.unpack(">II", b[16:24])
                elif b[:2] == b"\xff\xd8":
                    i = 2
                    while i < len(b) - 9:
                        if b[i] != 0xFF: i += 1; continue
                        mk = b[i + 1]
                        if mk in (0xC0, 0xC1, 0xC2):
                            h, w = struct.unpack(">HH", b[i + 5:i + 9]); break
                        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
            imgs.append(dict(w=w, h=h, mime=im.get("mimeType", "")))
    mats = j.get("materials", [])
    created_ext = []
    for m in mats:
        ext = m.get("extensions", {})
        if "KHR_materials_emissive_strength" in ext:
            created_ext.append(m.get("name", ""))
    return dict(tris=tris, verts=verts, bytes=g["bytes"], kb=g["bytes"] / 1024.0,
                meshes=len(j.get("meshes", [])), images=imgs,
                img_px=sum(i["w"] * i["h"] for i in imgs),
                imgMB=sum(i["w"] * i["h"] for i in imgs) * 4 / 1e6,
                maxRes=max([max(i["w"], i["h"]) for i in imgs] + [0]),
                matNames=[m.get("name", "") for m in mats],
                matDoubleSided=[bool(m.get("doubleSided")) for m in mats],
                emissiveStrength=[m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength") for m in mats],
                nodeNames=[n.get("name", "") for n in j.get("nodes", [])],
                extensionsUsed=j.get("extensionsUsed", []))

# ───────────────────────────── boundary-edge (sheet) audit ─────────────────────────────
def _read_acc(g, ai):
    j = g["json"]; a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
    fmt, sz = COMP[a["componentType"]]; nc = NCOMP[a["type"]]
    off = g["bin_off"] + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or sz * nc
    data = g["data"]
    if stride == sz * nc:
        flat = struct.unpack_from("<" + fmt * (nc * a["count"]), data, off)
        return [flat[i * nc:(i + 1) * nc] for i in range(a["count"])], nc
    out = []
    for i in range(a["count"]):
        out.append(struct.unpack_from("<" + fmt * nc, data, off + i * stride))
    return out, nc

def shell_audit(g):
    """Two closure views of a GLB (vertices welded at 0.1 mm = audit_double_sided Q=1e4).

    nodes:  per mesh node, ALL primitives welded together.  A node counts as a closed solid when
            every boundary edge (used by exactly one face) belongs to an allowed thin-sheet
            material (mega_ads / mega_windows, rule 8 exception) or there are none.  An open tube
            or bare quad in mega_steel / neon_* therefore FAILS; a closed box with a window sheet
            attached PASSES.
    mats:   per material, per-primitive boundary statistics = exactly what
            tools/audit_double_sided.mjs computes (it audits each primitive alone).  A solid whose
            faces are split across materials (side wall in mega_steel, caps in mega_dark) shows up
            here as an open primitive although the node is closed; integration then needs either
            per-primitive closed shells or SHEET_MATERIALS regenerated via
            `node tools/audit_double_sided.mjs --emit`.
    """
    j = g["json"]
    mats = j.get("materials", [])
    mat_names = [m.get("name", "") for m in mats]
    out_nodes = {}
    mat_fc = {}
    for mn in mat_names:
        mat_fc[mn] = dict(tris=0, sheet_tris=0, sheet_prims=0, prims=0, boundary_edges=0)
    if g["bin_off"] is None:
        return dict(nodes=out_nodes, mats=mat_fc, ok=False)
    Q = 1e4
    for node in j.get("nodes", []):
        if "mesh" not in node: continue
        nm = node.get("name", "(unnamed)")
        mesh = j["meshes"][node["mesh"]]
        weld = {}; edges = {}          # edge -> [count, exempt_flag_of_first_face]
        def vid(x, y, z):
            k = (round(x * Q), round(y * Q), round(z * Q))
            u = weld.get(k)
            if u is None:
                u = len(weld); weld[k] = u
            return u
        tris_sum = 0; prims_n = 0
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4: continue
            pi = prim.get("attributes", {}).get("POSITION")
            if pi is None: continue
            pos, _ = _read_acc(g, pi)
            if "indices" in prim:
                idx, _ = _read_acc(g, prim["indices"]); idx = [v[0] for v in idx]
            else:
                idx = list(range(len(pos)))
            nt = len(idx) // 3
            if nt == 0: continue
            prims_n += 1; tris_sum += nt
            mname = mat_names[prim["material"]] if prim.get("material") is not None and prim["material"] < len(mat_names) else "(none)"
            exempt = mname in SHEET_EXCEPTIONS
            e = mat_fc.setdefault(mname, dict(tris=0, sheet_tris=0, sheet_prims=0, prims=0, boundary_edges=0))
            e["tris"] += nt; e["prims"] += 1
            # per-primitive view (audit_double_sided alike)
            w_p = {}; ed_p = {}
            def vp(x, y, z, _w=w_p):
                k = (round(x * Q), round(y * Q), round(z * Q))
                u = _w.get(k)
                if u is None:
                    u = len(_w); _w[k] = u
                return u
            for t in range(nt):
                a, b, c = vp(*pos[idx[t * 3]]), vp(*pos[idx[t * 3 + 1]]), vp(*pos[idx[t * 3 + 2]])
                for u, v in ((a, b), (b, c), (c, a)):
                    k = (u, v) if u < v else (v, u)
                    ed_p[k] = ed_p.get(k, 0) + 1
            bnd_p = sum(1 for c in ed_p.values() if c == 1)
            if bnd_p > 0:
                e["sheet_tris"] += nt; e["sheet_prims"] += 1; e["boundary_edges"] += bnd_p
            # node union
            for t in range(nt):
                a, b, c = vid(*pos[idx[t * 3]]), vid(*pos[idx[t * 3 + 1]]), vid(*pos[idx[t * 3 + 2]])
                for u, v in ((a, b), (b, c), (c, a)):
                    k = (u, v) if u < v else (v, u)
                    rec = edges.get(k)
                    if rec is None: edges[k] = [1, exempt]
                    else: rec[0] += 1
        if not prims_n: continue
        bnd_edges = [rec for rec in edges.values() if rec[0] == 1]
        b_bad = sum(1 for rec in bnd_edges if not rec[1])
        b_exempt = sum(1 for rec in bnd_edges if rec[1])
        out_nodes[nm] = dict(prims=prims_n, tris=tris_sum, boundary_all=len(bnd_edges),
                             boundary_open_non_sheet=b_bad, boundary_allowed_sheet=b_exempt,
                             closed=(b_bad == 0))
    ok = all(n["closed"] for n in out_nodes.values())
    return dict(nodes=out_nodes, mats=mat_fc, ok=ok)

def read_sheet_materials(repo):
    p = os.path.join(repo, "src", "world", "assets.js")
    try:
        src = open(p, encoding="utf8").read()
    except Exception:  # noqa: BLE001
        return None
    import re
    m = re.search(r"const SHEET_MATERIALS = new Set\(\[([\s\S]*?)\]\)", src)
    if not m: return None
    body = re.sub(r"^[ \t]*//.*$", "", m.group(1), flags=re.M)
    return set(re.findall(r"'([^']+)'", body))

# ───────────────────────────── subprocess helpers ─────────────────────────────
def run(cmd, cwd=None, timeout=180):
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # noqa: BLE001
        return 127, "", str(e)

def find_node():
    cand = os.path.join(REPO, ".scratch", "node", "bin", "node")
    if os.path.isfile(cand): return cand
    w = shutil.which("node")
    return w

# ───────────────────────────── per-GLB verification ─────────────────────────────
def verify_glb(name, path, repo):
    exp = EXPECTED[name]
    r = dict(asset=name, member=exp["member"], path=path, found=bool(path), checks={}, info={}, errors=[])
    def chk(k, ok, detail=""):
        r["checks"][k] = dict(pass_=bool(ok), detail=detail)
        if not ok: r["errors"].append("%s: %s" % (k, detail))
    if not path or not os.path.isfile(path):
        for k in ("exists", "budget", "palette", "nodes", "three_load_check", "closed_shells"):
            chk(k, False, "file not found")
        r["pass_"] = False
        return r
    chk("exists", True, os.path.relpath(path, repo) if path.startswith(repo) else path)
    try:
        g = read_glb(path)
    except Exception as e:  # noqa: BLE001
        for k in ("budget", "palette", "nodes", "three_load_check", "closed_shells"):
            chk(k, False, "unreadable GLB: %s" % e)
        r["pass_"] = False
        return r
    st = glb_stats(g); r["info"].update({k: st[k] for k in ("tris", "verts", "kb", "imgMB", "maxRes", "matNames")})
    r["info"]["mats"] = len(st["matNames"])
    r["info"]["images"] = len(st["images"])
    r["info"]["nodeCount"] = len(st["nodeNames"])

    # 2 budget: official art_budget_check.py
    budget_py = os.path.join(repo, "docs", "GDD-refs", "m14", "art_budget_check.py")
    if os.path.isfile(budget_py):
        rc, so, se = run([sys.executable, budget_py, "--repo", repo, path])
        line = [l for l in so.splitlines() if l.startswith(name + " ")]
        chk("budget", rc == 0, (line[0].split(None, 1)[1] if line else (so.strip().splitlines()[-1] if so.strip() else se.strip())))
        r["info"]["budget_line"] = line[0] if line else ""
    else:
        chk("budget", False, "art_budget_check.py missing at %s" % budget_py)

    # 3 palette
    bad = [m for m in st["matNames"] if m not in PALETTE]
    detail = []
    ok = True
    if bad:
        ok = False; detail.append("unknown materials: %s" % ", ".join(repr(b) for b in bad))
    if len(st["matNames"]) > MAX_MATERIALS:
        ok = False; detail.append("%d materials > %d" % (len(st["matNames"]), MAX_MATERIALS))
    if name not in ADS_ALLOWED and "mega_ads" in st["matNames"]:
        ok = False; detail.append("mega_ads is only allowed in m6/mega_holo_ads and m7/mega_airships")
    # emissive strength sanity for neon_* (warn-level detail; PASS stays true unless missing extension)
    missing_em = []
    for i, mn in enumerate(st["matNames"]):
        if mn in NEON_STRENGTH:
            es = st["emissiveStrength"][i]
            if es is None or abs(float(es) - NEON_STRENGTH[mn]) > 0.51:
                missing_em.append("%s(emissiveStrength=%s, want~%.1f)" % (mn, es, NEON_STRENGTH[mn]))
    if missing_em:
        detail.append("neon strength off: " + ", ".join(missing_em))
        ok = False
    if "mega_windows" in st["matNames"] and not any(i["w"] > 0 for i in st["images"]):
        ok = False; detail.append("mega_windows without a texture image")
    if "mega_ads" in st["matNames"] and not any(i["w"] > 0 for i in st["images"]):
        ok = False; detail.append("mega_ads without a texture image")
    chk("palette", ok, "; ".join(detail) if detail else "%d mats all palette" % len(st["matNames"]))

    # 4 required nodes
    nn = set(st["nodeNames"])
    if name == "mega_skyline":
        lo, hi = exp["sky_towers"]
        towers = sorted([n for n in nn if n.startswith("sky_tower_") and n[len("sky_tower_"):].isdigit()])
        ok = lo <= len(towers) <= hi
        chk("nodes", ok, "%d sky_tower_XX (want %d..%d)%s" % (len(towers), lo, hi,
                                                              "" if ok else " missing=" + ",".join(
                                                                  "sky_tower_%02d" % i for i in range(lo) if "sky_tower_%02d" % i not in nn)))
    else:
        miss = [n for n in exp["nodes"] if n not in nn]
        chk("nodes", not miss, "all %d required nodes present" % len(exp["nodes"]) if not miss else "missing: " + ", ".join(miss))

    # 5 three_load_check
    node = find_node()
    tlc = os.path.join(repo, ".ultramath", "smy2cen3n", "m16", "scripts", "three_load_check.mjs")
    if node and os.path.isfile(tlc):
        rc, so, se = run([node, tlc, path], cwd=repo)
        ok = False; det = ""
        try:
            js = json.loads(so.strip().splitlines()[-1])
            rec = js.get("files", {}).get(path) or next(iter(js.get("files", {}).values()), {})
            ok = bool(js.get("ok")) and bool(rec.get("ok"))
            det = "meshes=%s tris=%s nodes=%s" % (rec.get("meshes"), rec.get("tris"), rec.get("nodeCount"))
            if ok:
                r["info"]["bbox"] = rec.get("bbox")
                r["info"]["three_tris"] = rec.get("tris")
        except Exception as e:  # noqa: BLE001
            det = "parse error: %s | %s" % (e, (se or so)[:160])
        chk("three_load_check", ok, det)
    else:
        chk("three_load_check", False, "node or three_load_check.mjs missing (%s, %s)" % (node, tlc))

    # 6 closed shells: per-node geometric closure (+ audit_double_sided forecast)
    try:
        sh = shell_audit(g)
        open_nodes = ["%s(%d open non-sheet boundary edges, %d tris)" % (k, v["boundary_open_non_sheet"], v["tris"])
                      for k, v in sorted(sh["nodes"].items()) if not v["closed"]]
        ok = not open_nodes
        nclosed = sum(1 for v in sh["nodes"].values() if v["closed"])
        det = "%d/%d mesh nodes closed (all primitives welded, 0.1 mm)" % (nclosed, len(sh["nodes"]))
        if open_nodes: det = "open nodes: " + "; ".join(open_nodes[:8])
        chk("closed_shells", ok, det)
        r["info"]["nodes_closed"] = nclosed
        r["info"]["nodes_total"] = len(sh["nodes"])
        # forecast: what tools/audit_double_sided.mjs would put in SHEET_MATERIALS
        fc = sorted([mn for mn, e in sh["mats"].items() if e["sheet_prims"] > 0 and mn not in SHEET_EXCEPTIONS])
        allowed_open = sorted([mn for mn, e in sh["mats"].items() if e["sheet_prims"] > 0 and mn in SHEET_EXCEPTIONS])
        r["info"]["sheet_forecast"] = fc
        r["info"]["allowed_sheets"] = allowed_open
        r["info"]["sheet_detail"] = {mn: dict(sheet_tris=e["sheet_tris"], tris=e["tris"], boundary_edges=e["boundary_edges"])
                                     for mn, e in sorted(sh["mats"].items()) if e["sheet_prims"] > 0}
    except Exception as e:  # noqa: BLE001
        chk("closed_shells", False, "audit error: %s" % e)
    r["pass_"] = all(c["pass_"] for c in r["checks"].values())
    return r

# ───────────────────────────── integrated repo gates ─────────────────────────────
def verify_repo(repo, src_dir):
    rows = []
    node = find_node()
    def row(name, cmd, cwd=repo):
        if not node and cmd[0] == "node": cmd = ["node"] + cmd[1:]
        rc, so, se = run([node] + cmd[1:] if cmd[0] == "node" and node else cmd, cwd=cwd)
        tail = (so.strip().splitlines()[-1] if so.strip() else se.strip().splitlines()[-1] if se.strip() else "")
        rows.append(dict(check=name, pass_=rc == 0, detail=tail[:220]))
        return rc
    # GLB version of audit_double_sided --check (reads public/assets + src/world/assets.js)
    row("audit_double_sided --check", ["node", "tools/audit_double_sided.mjs", "--check"])
    row("check-js", ["node", "tools/qa/check-js.mjs"])
    row("check-imports", ["node", "tools/qa/check-imports.mjs"])
    # JS deliverables present under src/ + syntax
    for mem in ("m10", "m11", "m12", "m13", "m14", "m15"):
        fn, rel = JS_DELIVERABLES[mem]
        hits = []
        if rel and os.path.isfile(os.path.join(repo, rel)): hits = [os.path.join(repo, rel)]
        else: hits = glob.glob(os.path.join(repo, "src", "**", fn), recursive=True)
        if not hits:
            rows.append(dict(check="js-present %s" % fn, pass_=False, detail="not found under src/"))
            continue
        ok = True; det = []
        for h in hits:
            rc, so, se = run([node, "--check", h]) if node else (127, "", "no node")
            ok = ok and rc == 0
            det.append(os.path.relpath(h, repo) + (" ok" if rc == 0 else " SYNTAX: " + (se.strip().splitlines()[-1] if se.strip() else "")))
        rows.append(dict(check="js-present %s" % fn, pass_=ok, detail=", ".join(det)))
    # member out js syntax (optional info when integrated dirs still hold them)
    return rows

def verify_js_members(repo):
    rows = []
    node = find_node()
    for mem in ("m10", "m11", "m12", "m13", "m14", "m15"):
        fn, _ = JS_DELIVERABLES[mem]
        d = os.path.join(os.path.dirname(MYDIR), mem, "out")
        p = os.path.join(d, fn)
        if not os.path.isfile(p):
            rows.append(dict(check="js %s/%s" % (mem, fn), pass_=False, detail="missing in %s" % os.path.relpath(d, repo)))
            continue
        rc, so, se = run([node, "--check", p]) if node else (127, "", "no node")
        det = "node --check ok" if rc == 0 else "SYNTAX: " + (se.strip().splitlines()[-1] if se.strip() else "?")
        ok = rc == 0
        st = os.path.join(d, "selftest.mjs")
        if os.path.isfile(st):
            rc2, so2, se2 = run([node, st], cwd=d, timeout=300) if node else (127, "", "no node")
            ok = ok and rc2 == 0
            det += " | selftest exit %d" % rc2
            if rc2 != 0: det += " " + ((se2 or so2).strip().splitlines()[-1] if (se2 or so2).strip() else "")
        rows.append(dict(check="js %s/%s" % (mem, fn), pass_=ok, detail=det))
    return rows

# ───────────────────────────── main ─────────────────────────────
def locate_member_glbs():
    found = {}
    base = os.path.dirname(MYDIR)
    dirs = sorted(glob.glob(os.path.join(base, "m*", "out")))
    for name in EXPECTED:
        for d in dirs:
            p = os.path.join(d, name + ".glb")
            if os.path.isfile(p):
                found[name] = p; break
    return found

def locate_explicit(dirs):
    found = {}
    for d in dirs:
        for name in EXPECTED:
            for root, _sub, files in os.walk(d):
                if name + ".glb" in files:
                    found.setdefault(name, os.path.join(root, name + ".glb"))
    return found

def main():
    ap = argparse.ArgumentParser(description="RED STARBASE Round 7 acceptance gate (m16)")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--src", default=None, help="integrated GLB dir, e.g. public/assets -> integrated mode")
    ap.add_argument("--glb-dir", action="append", default=[], help="extra dirs searched recursively for <name>.glb")
    ap.add_argument("--js", action="store_true", help="member mode: also syntax-check member JS deliverables + selftests")
    ap.add_argument("--json", default=None, help="write machine-readable report to this path")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    integrated = a.src is not None
    if integrated:
        src_dir = a.src if os.path.isabs(a.src) else os.path.abspath(os.path.join(os.getcwd(), a.src))
        if not os.path.isdir(src_dir):
            src_dir = os.path.join(repo, a.src)
        paths = {n: os.path.join(src_dir, n + ".glb") for n in EXPECTED}
        paths = {n: (p if os.path.isfile(p) else None) for n, p in paths.items()}
        mode = "integrated src=%s" % os.path.relpath(src_dir, repo)
    else:
        paths = locate_member_glbs()
        if a.glb_dir:
            for k, v in locate_explicit(a.glb_dir).items():
                paths.setdefault(k, v)
        mode = "member out dirs (%s/m*/out)" % os.path.relpath(os.path.dirname(MYDIR), repo)
    rows = [verify_glb(n, paths.get(n), repo) for n in ORDER]
    repo_rows = []
    if integrated:
        repo_rows = verify_repo(repo, src_dir)
    elif a.js:
        repo_rows = verify_js_members(repo)

    # ── table ──
    hdr = "%-16s %-3s %6s %7s %6s %7s %4s %-6s %-6s %-6s %-6s %-7s %s" % (
        "asset", "mem", "KB", "tris", "verts", "mats", "img", "budget", "palette", "nodes", "load", "shell", "verdict")
    if not a.quiet:
        print("RED STARBASE Round 7 acceptance gate — mode: %s" % mode)
        print(hdr); print("-" * len(hdr))
    def pn(b): return "PASS" if b else "FAIL"
    for r in rows:
        i = r["info"]; c = r["checks"]
        if not r["found"]:
            if not a.quiet: print("%-16s %-3s %6s %7s %6s %7s %4s %-6s %-6s %-6s %-6s %-7s %s" % (
                r["asset"], r["member"], "-", "-", "-", "-", "-", "FAIL", "FAIL", "FAIL", "FAIL", "FAIL", "MISSING"))
            continue
        if not a.quiet:
            print("%-16s %-3s %6.0f %7d %6d %7d %4d %-6s %-6s %-6s %-6s %-7s %s" % (
                r["asset"], r["member"], i.get("kb", 0), i.get("tris", 0), i.get("verts", 0), i.get("mats", 0),
                i.get("images", 0), pn(c["budget"]["pass_"]), pn(c["palette"]["pass_"]), pn(c["nodes"]["pass_"]),
                pn(c["three_load_check"]["pass_"]), pn(c["closed_shells"]["pass_"]),
                "PASS" if r["pass_"] else "FAIL"))
    fails = [r for r in rows if not r["pass_"]]
    if fails and not a.quiet:
        print("\nFAIL DETAIL")
        for r in fails:
            if not r["found"]:
                print("  %-16s exists: file not found (searched member out dirs)" % r["asset"])
                continue
            for e in r["errors"]:
                print("  %-16s %s" % (r["asset"], e))
    # info lines for passing assets (nodes/material breakdown kept compact)
    if not a.quiet:
        print("\nINFO (passing assets)")
        for r in rows:
            if not r["found"]: continue
            c = r["checks"]; i = r["info"]
            print("  %-16s nodes=%-3d closed=%s/%s mats=[%s] allowed_sheets=[%s] %s" % (
                r["asset"], i.get("nodeCount", 0), i.get("nodes_closed", 0), i.get("nodes_total", 0),
                ",".join(i.get("matNames", [])), ",".join(i.get("allowed_sheets", [])),
                c["budget"].get("detail", "")[:70]))
            if i.get("sheet_forecast"):
                print("  %-16s   audit_double_sided forecast (per-primitive open): %s" % ("", ", ".join(i["sheet_forecast"])))
    if repo_rows:
        if not a.quiet:
            print("\nREPO / JS GATES")
            for rr in repo_rows:
                print("  %-28s %-4s %s" % (rr["check"], pn(rr["pass_"]), rr["detail"][:120]))
    total = len(rows) + len(repo_rows)
    nfail = len(fails) + len([r for r in repo_rows if not r["pass_"]])
    npas = total - nfail
    if not a.quiet:
        print("\nSUMMARY assets=%d pass=%d fail=%d | repo/js gates=%d fail=%d | TOTAL pass=%d fail=%d  -> %s (exit %d)" % (
            len(rows), len(rows) - len(fails), len(fails), len(repo_rows),
            len([r for r in repo_rows if not r["pass_"]]), npas, nfail, "PASS" if nfail == 0 else "FAIL", 0 if nfail == 0 else 1))
    if a.json:
        rep = dict(mode=mode, repo=repo, integrated=integrated,
                   assets=[dict(asset=r["asset"], member=r["member"], pass_=r["pass_"], found=r["found"],
                                info={k: v for k, v in r["info"].items() if k != "sheets"},
                                checks={k: dict(pass_=v["pass_"], detail=v["detail"]) for k, v in r["checks"].items()})
                           for r in rows],
                   repo_gates=repo_rows,
                   summary=dict(assets=len(rows), asset_fail=len(fails), repo_rows=len(repo_rows),
                                repo_fail=len([r for r in repo_rows if not r["pass_"]]),
                                pass_=npas, fail=nfail, ok=nfail == 0))
        with open(a.json, "w", encoding="utf8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1); f.write("\n")
        if not a.quiet: print("wrote", a.json)
    return 0 if nfail == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
