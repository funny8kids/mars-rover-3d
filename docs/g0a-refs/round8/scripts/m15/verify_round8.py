#!/usr/bin/env python3
"""verify_round8.py — RED STARBASE Round 8 「天穹围城」 acceptance gate (m15).

Checks the eight new megastructure GLBs (m1..m8), the six JS deliverables (m9..m14), the
m12 round8_plan.json and (in integrated mode) the repo-level gates.

Usage:
  python3 .ultramath/smy2ic203/m15/out/verify_round8.py
      member mode (default): scans ../m*/out for the 8 GLBs, the 6 JS deliverables (+ selftest.mjs),
      the visual_audit json (../m*/out/audits/audit_<name>.json) and ../m12/out/round8_plan.json.
  python3 .ultramath/smy2ic203/m15/out/verify_round8.py --src public/assets
      integrated mode: GLBs are taken from --src (default public/assets) and the repo gates run:
      tools/audit_double_sided.mjs --check, tools/qa/check-js.mjs, tools/qa/check-imports.mjs,
      node --check on the six JS files under src/, plus presence checks (8 asset names referenced
      by src/world/megacity.js, sky_holo imported under src/).
  python3 .ultramath/smy2ic203/m15/out/verify_round8.py --glb-dir DIR [--glb-dir DIR ...]
      extra dirs searched recursively for <name>.glb (member mode).
  --no-js            member mode: skip the JS/plan gates (GLBs only).
  --allow-missing-audit   downgrade a missing visual_audit json to a warning (default: FAIL).
  --json PATH        write the machine-readable report (deterministic, no timestamps).

Per GLB (all must PASS unless noted):
  1 exists             file present (searched by name)
  2 budget             docs/GDD-refs/m14/art_budget_check.py --repo <repo> <glb> exits 0
                       (prop_kit: <=25000 tris, <=30000 verts, <=3072 KB, <=1024 px, <=12 mats, <=6 MB tex)
  3 palette            every material name is in the Round-8 shared palette; <=10 materials
                       (11-12 -> WARN, >12 -> FAIL; brief rule 7); mega_ads only in
                       mega_holotower (m6) / mega_flagship (m7); neon_* emissive strength present;
                       mega_windows / mega_ads backed by a texture image.
  4 nodes              required node names present (rimwall_a/b, skyring_span/pier, megablock_a..f, ...)
  5 brief              measured world node bboxes vs the brief dimensions (tolerance bands) and
                       per-node / per-kit triangle caps (rimwall 7500/node, 14000 kit; megablocks
                       4000/node, 23000 kit; flagship mothership <=22000; skyring kit <=5000; ...)
  6 three_load_check   .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs  ok:true
  7 closed_shells      own boundary-edge audit (weld 0.1 mm): no open boundary edge outside the
                       sheet-exempt materials mega_ads / mega_windows (rule 8).
  8 audit              member's visual_audit json audit_<name>.json: inverted_closed_shells == 0 and
                       degenerate_faces == 0 (FAIL otherwise); nm/bnd/floating counted as warnings.

Member JS gates (m9..m14):
  sky.js (m9) / environment.js (m10) / post.js (m11) / megacity.js (m12) / neon_life.js (m13) /
  sky_holo.js (m14): file present in ../m<k>/out, `node --check` passes, selftest.mjs runs exit 0.
  m12 round8_plan.json: exists, parses, has instances + droppedSkyline, all 8 R8 assets represented.

Exit code 0 iff every enabled check PASSed (warnings do not fail).
Deterministic: sorted traversal, no timestamps, PYTHONHASHSEED-independent.
"""
import argparse, glob, json, os, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)                                   # .ultramath/<swarm>/m15
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))

PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red",
           "mega_windows", "mega_ads"]
NEON_STRENGTH = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0, "neon_red": 6.0}
ADS_ALLOWED = {"mega_holotower", "mega_flagship"}               # rule 7: mega_ads only in m6 / m7
SHEET_EXCEPTIONS = {"mega_ads", "mega_windows"}                 # rule 8
MAX_MATERIALS_HARD = 12                                         # art_budget limit
MAX_MATERIALS_RULE = 10                                         # brief rule 7 (尽量 <=10)

ORDER = ["mega_rimwall", "mega_skyring", "mega_pyramid", "mega_stadium",
         "mega_megablocks", "mega_holotower", "mega_flagship", "mega_arch"]

EXPECTED = {
    "mega_rimwall":    dict(member="m1", nodes=["rimwall_a", "rimwall_b"]),
    "mega_skyring":    dict(member="m2", nodes=["skyring_span", "skyring_pier"]),
    "mega_pyramid":    dict(member="m3", nodes=["pyramid_assembly"]),
    "mega_stadium":    dict(member="m4", nodes=["stadium_assembly"]),
    "mega_megablocks": dict(member="m5", nodes=["megablock_a", "megablock_b", "megablock_c",
                                                 "megablock_d", "megablock_e", "megablock_f"]),
    "mega_holotower":  dict(member="m6", nodes=["holotower_assembly"]),
    "mega_flagship":   dict(member="m7", nodes=["mothership_a", "escort_a"]),
    "mega_arch":       dict(member="m8", nodes=["arch_assembly"]),
}

JS_DELIVERABLES = {                                             # member -> (out file, integrated src rel path)
    "m9":  ("sky.js",         "src/world/sky.js"),
    "m10": ("environment.js", "src/world/environment.js"),
    "m11": ("post.js",        "src/fx/post.js"),
    "m12": ("megacity.js",    "src/world/megacity.js"),
    "m13": ("neon_life.js",   "src/fx/neon_life.js"),
    "m14": ("sky_holo.js",    None),                            # new module, search src/**/sky_holo.js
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
    node_tris = {}
    def mesh_tris(mi):
        t = 0
        for p in j["meshes"][mi].get("primitives", []):
            if p.get("mode", 4) != 4:
                continue
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p:
                t += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                t += acc[pos]["count"] // 3
        return t
    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                tris += acc[pos]["count"] // 3
            if pos is not None:
                verts += acc[pos]["count"]
    for n in j.get("nodes", []):
        if "mesh" in n:
            node_tris[n.get("name", "(unnamed)")] = node_tris.get(n.get("name", "(unnamed)"), 0) + mesh_tris(n["mesh"])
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
                        if b[i] != 0xFF:
                            i += 1; continue
                        mk = b[i + 1]
                        if mk in (0xC0, 0xC1, 0xC2):
                            h, w = struct.unpack(">HH", b[i + 5:i + 9]); break
                        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
            imgs.append(dict(w=w, h=h, mime=im.get("mimeType", "")))
    mats = j.get("materials", [])
    return dict(tris=tris, verts=verts, bytes=g["bytes"], kb=g["bytes"] / 1024.0,
                meshes=len(j.get("meshes", [])), images=imgs,
                img_px=sum(i["w"] * i["h"] for i in imgs),
                imgMB=sum(i["w"] * i["h"] for i in imgs) * 4 / 1e6,
                maxRes=max([max(i["w"], i["h"]) for i in imgs] + [0]),
                matNames=[m.get("name", "") for m in mats],
                emissiveStrength=[m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength") for m in mats],
                nodeNames=[n.get("name", "") for n in j.get("nodes", [])],
                nodeTris=node_tris,
                extensionsUsed=j.get("extensionsUsed", []))


# ───────────────────────────── node world bboxes (pure stdlib) ─────────────────────────────
def _mat_mul(a, b):
    r = [0.0] * 16
    for c in range(4):
        for rr in range(4):
            s = 0.0
            for k in range(4):
                s += a[k * 4 + rr] * b[c * 4 + k]
            r[c * 4 + rr] = s
    return r


def _trs_matrix(n):
    if "matrix" in n:
        return [float(v) for v in n["matrix"]]
    t = n.get("translation", [0.0, 0.0, 0.0])
    q = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
    s = n.get("scale", [1.0, 1.0, 1.0])
    x, y, z, w = q
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return [
        (1 - 2 * (yy + zz)) * s[0], (2 * (xy + wz)) * s[0], (2 * (xz - wy)) * s[0], 0.0,
        (2 * (xy - wz)) * s[1], (1 - 2 * (xx + zz)) * s[1], (2 * (yz + wx)) * s[1], 0.0,
        (2 * (xz + wy)) * s[2], (2 * (yz - wx)) * s[2], (1 - 2 * (xx + yy)) * s[2], 0.0,
        float(t[0]), float(t[1]), float(t[2]), 1.0,
    ]


def _read_vec3(g, ai):
    j = g["json"]; a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
    off = g["bin_off"] + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or 12
    data = g["data"]
    if stride == 12:
        flat = struct.unpack_from("<" + "f" * (3 * a["count"]), data, off)
        return [(flat[i * 3], flat[i * 3 + 1], flat[i * 3 + 2]) for i in range(a["count"])]
    return [struct.unpack_from("<fff", data, off + i * stride) for i in range(a["count"])]


def node_world_bboxes(g, local=False):
    """{node_name: (min[3], max[3])} in glTF world space (Y-up), exact vertex transform.
    local=True: each root-level mesh node is measured in its own frame (the kit display offset /
    node TRS is ignored), which is how the coordinator places multi-node kits (reset to origin)."""
    j = g["json"]
    out = {}
    if g["bin_off"] is None:
        return out
    ident = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
    nodes = j.get("nodes", [])
    scenes = j.get("scenes", [])
    roots = scenes[0].get("nodes", list(range(len(nodes)))) if scenes else list(range(len(nodes)))
    def walk(ni, P):
        n = nodes[ni]
        M = _mat_mul(P, _trs_matrix(n))
        G = P if local else M
        if "mesh" in n:
            mn = [1e30, 1e30, 1e30]; mx = [-1e30, -1e30, -1e30]
            for p in j["meshes"][n["mesh"]].get("primitives", []):
                pi = p.get("attributes", {}).get("POSITION")
                if pi is None:
                    continue
                for v in _read_vec3(g, pi):
                    wx = G[0] * v[0] + G[4] * v[1] + G[8] * v[2] + G[12]
                    wy = G[1] * v[0] + G[5] * v[1] + G[9] * v[2] + G[13]
                    wz = G[2] * v[0] + G[6] * v[1] + G[10] * v[2] + G[14]
                    if wx < mn[0]: mn[0] = wx
                    if wy < mn[1]: mn[1] = wy
                    if wz < mn[2]: mn[2] = wz
                    if wx > mx[0]: mx[0] = wx
                    if wy > mx[1]: mx[1] = wy
                    if wz > mx[2]: mx[2] = wz
            if mx[0] > mn[0] - 1e20:
                nm = n.get("name", "(unnamed %d)" % ni)
                if nm in out:
                    a, b = out[nm]
                    out[nm] = ([min(a[i], mn[i]) for i in range(3)], [max(b[i], mx[i]) for i in range(3)])
                else:
                    out[nm] = (mn, mx)
        for c in n.get("children", []):
            walk(c, M)
    for ri in roots:
        walk(ri, ident)
    return out


def node_local_bboxes(g):
    return node_world_bboxes(g, local=True)


def _bb_ext(bb):
    return [bb[1][i] - bb[0][i] for i in range(3)]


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
    """Per-node closure after welding at 0.1 mm (same Q=1e4 as tools/audit_double_sided.mjs).
    A node is closed when every boundary edge (used by exactly one triangle) belongs to an
    allowed sheet material (mega_ads / mega_windows). Also returns the per-material per-primitive
    forecast that tools/audit_double_sided.mjs would classify as SHEET_MATERIALS."""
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
        if "mesh" not in node:
            continue
        nm = node.get("name", "(unnamed)")
        mesh = j["meshes"][node["mesh"]]
        weld = {}; edges = {}
        def vid(x, y, z):
            k = (round(x * Q), round(y * Q), round(z * Q))
            u = weld.get(k)
            if u is None:
                u = len(weld); weld[k] = u
            return u
        tris_sum = 0; prims_n = 0
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            pi = prim.get("attributes", {}).get("POSITION")
            if pi is None:
                continue
            pos, _ = _read_acc(g, pi)
            if "indices" in prim:
                idx, _ = _read_acc(g, prim["indices"]); idx = [v[0] for v in idx]
            else:
                idx = list(range(len(pos)))
            nt = len(idx) // 3
            if nt == 0:
                continue
            prims_n += 1; tris_sum += nt
            mname = mat_names[prim["material"]] if prim.get("material") is not None and prim["material"] < len(mat_names) else "(none)"
            exempt = mname in SHEET_EXCEPTIONS
            e = mat_fc.setdefault(mname, dict(tris=0, sheet_tris=0, sheet_prims=0, prims=0, boundary_edges=0))
            e["tris"] += nt; e["prims"] += 1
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
            for t in range(nt):
                a, b, c = vid(*pos[idx[t * 3]]), vid(*pos[idx[t * 3 + 1]]), vid(*pos[idx[t * 3 + 2]])
                for u, v in ((a, b), (b, c), (c, a)):
                    k = (u, v) if u < v else (v, u)
                    rec = edges.get(k)
                    if rec is None:
                        edges[k] = [1, exempt]
                    else:
                        rec[0] += 1
        if not prims_n:
            continue
        bnd_edges = [rec for rec in edges.values() if rec[0] == 1]
        b_bad = sum(1 for rec in bnd_edges if not rec[1])
        b_exempt = sum(1 for rec in bnd_edges if rec[1])
        out_nodes[nm] = dict(prims=prims_n, tris=tris_sum, boundary_all=len(bnd_edges),
                             boundary_open_non_sheet=b_bad, boundary_allowed_sheet=b_exempt,
                             closed=(b_bad == 0))
    ok = all(n["closed"] for n in out_nodes.values())
    return dict(nodes=out_nodes, mats=mat_fc, ok=ok)


# ───────────────────────────── brief geometry checks ─────────────────────────────
def _in(v, lo, hi):
    return lo <= v <= hi


def brief_checks(name, wb, node_tris, total_tris):
    """Return list of (id, ok, detail) from measured world node bboxes + tri counts."""
    out = []
    def add(cid, ok, det):
        out.append((cid, bool(ok), det))
    def bb(node):
        return wb.get(node)
    if name == "mega_rimwall":
        for nd in ("rimwall_a", "rimwall_b"):
            b = bb(nd)
            if not b:
                add("rimwall:%s" % nd, False, "node missing"); continue
            e = _bb_ext(b)
            ok = (_in(e[0], 212, 244) and _in(e[2], 40, 60) and _in(b[1][1], 160, 205) and _in(b[0][1], -70, -35))
            add("rimwall:%s" % nd, ok, "X %.1f (228±7%%) Z %.1f (~48) top %.1f (<=~190) baseY %.1f (埋深-50)"
                % (e[0], e[2], b[1][1], b[0][1]))
            nt = node_tris.get(nd, 0)
            add("rimwall:%s:tris<=7500" % nd, 0 < nt <= 7500, "%d tris" % nt)
        add("rimwall:kit<=14000", 0 < total_tris <= 14000, "%d tris" % total_tris)
    elif name == "mega_skyring":
        b = bb("skyring_span")
        if b:
            e = _bb_ext(b)
            ok = _in(e[0], 124, 150) and _in(e[2], 12, 24) and _in(b[1][1], 7, 15) and _in(b[0][1], -2, 1.5)
            add("skyring:span", ok, "X %.1f (136) Z %.1f (16) top %.1f (~9) baseY %.1f (0)" % (e[0], e[2], b[1][1], b[0][1]))
            nt = node_tris.get("skyring_span", 0)
            add("skyring:span:tris", 0 < nt <= 2500, "%d tris" % nt)
        else:
            add("skyring:span", False, "node missing")
        b = bb("skyring_pier")
        if b:
            e = _bb_ext(b)
            ok = _in(b[1][1], 88, 104) and _in(b[0][1], -62, -30) and _in(e[0], 10, 34) and _in(e[2], 10, 34)
            add("skyring:pier", ok, "top %.1f (96) baseY %.1f (承台-45) X %.1f Z %.1f" % (b[1][1], b[0][1], e[0], e[2]))
            nt = node_tris.get("skyring_pier", 0)
            add("skyring:pier:tris", 0 < nt <= 2500, "%d tris" % nt)
        else:
            add("skyring:pier", False, "node missing")
        add("skyring:kit<=5000", 0 < total_tris <= 5000, "%d tris" % total_tris)
    elif name == "mega_pyramid":
        b = bb("pyramid_assembly")
        if b:
            e = _bb_ext(b)
            ok = _in(e[0], 200, 300) and _in(e[2], 200, 300) and _in(b[1][1], 760, 880) and _in(b[0][1], -75, -35)
            add("pyramid:bbox", ok, "X %.1f Z %.1f (底240) top %.1f (~840) baseY %.1f (埋深-55)"
                % (e[0], e[2], b[1][1], b[0][1]))
        else:
            add("pyramid:bbox", False, "node missing")
        add("pyramid:tris<=25000", 0 < total_tris <= 25000, "%d tris" % total_tris)
    elif name == "mega_stadium":
        b = bb("stadium_assembly")
        if b:
            e = _bb_ext(b)
            ok = _in(e[0], 325, 395) and _in(e[2], 325, 395) and _in(b[1][1], 360, 430) and _in(b[0][1], -70, -30)
            add("stadium:bbox", ok, "X %.1f Z %.1f (Ø360) top %.1f (~400) baseY %.1f (埋深-45)"
                % (e[0], e[2], b[1][1], b[0][1]))
        else:
            add("stadium:bbox", False, "node missing")
        add("stadium:tris<=25000", 0 < total_tris <= 25000, "%d tris" % total_tris)
    elif name == "mega_megablocks":
        nominal = {"megablock_a": 300, "megablock_b": 360, "megablock_c": 420,
                   "megablock_d": 480, "megablock_e": 560, "megablock_f": 640}
        for nd, want in nominal.items():
            b = bb(nd)
            if not b:
                add("megablock:%s" % nd, False, "node missing"); continue
            e = _bb_ext(b)
            top = b[1][1]
            ok = _in(top, want * 0.88, want * 1.12) and _in(e[0], 45, 140) and _in(e[2], 35, 105) and _in(b[0][1], -10, 4)
            add("megablock:%s" % nd, ok, "top %.1f (want %d) %.0fx%.0f baseY %.1f" % (top, want, e[0], e[2], b[0][1]))
            nt = node_tris.get(nd, 0)
            add("megablock:%s:tris<=4000" % nd, 0 < nt <= 4000, "%d tris" % nt)
        add("megablocks:total<=23000", 0 < total_tris <= 23000, "%d tris" % total_tris)
    elif name == "mega_holotower":
        b = bb("holotower_assembly")
        if b:
            e = _bb_ext(b)
            # overall bbox includes the Ø130 m emitter rings + side screens around the 90×90 base
            ok = _in(e[0], 70, 150) and _in(e[2], 70, 150) and _in(b[1][1], 395, 465) and _in(b[0][1], -70, -30)
            add("holotower:bbox", ok, "X %.1f Z %.1f (base 90; rings Ø130) top %.1f (~430) baseY %.1f (埋深-45)"
                % (e[0], e[2], b[1][1], b[0][1]))
        else:
            add("holotower:bbox", False, "node missing")
        add("holotower:tris<=25000", 0 < total_tris <= 25000, "%d tris" % total_tris)
    elif name == "mega_flagship":
        b = bb("mothership_a")
        if b:
            e = _bb_ext(b)
            cx = (b[0][0] + b[1][0]) / 2; cz = (b[0][2] + b[1][2]) / 2
            # hull max Ø108; 8 tail fins / engine pods widen the overall bbox (observed ~155 m)
            ok = _in(e[2], 400, 442) and _in(e[0], 82, 175) and _in(e[1], 82, 175) and abs(cx) <= 25 and abs(cz) <= 25
            add("flagship:mothership", ok, "lenZ %.1f (~420) X %.1f Y %.1f (hull Ø108 + fins) center(%.1f,%.1f)"
                % (e[2], e[0], e[1], cx, cz))
            nt = node_tris.get("mothership_a", 0)
            add("flagship:mothership:tris<=22000", 0 < nt <= 22000, "%d tris" % nt)
        else:
            add("flagship:mothership", False, "node missing")
        b = bb("escort_a")
        if b:
            e = _bb_ext(b)
            ok = _in(e[2], 50, 76) and _in(e[0], 10, 40) and _in(e[1], 8, 36)
            add("flagship:escort", ok, "lenZ %.1f (~62) X %.1f Y %.1f" % (e[2], e[0], e[1]))
        else:
            add("flagship:escort", False, "node missing")
        add("flagship:kit<=25000", 0 < total_tris <= 25000, "%d tris" % total_tris)
    elif name == "mega_arch":
        b = bb("arch_assembly")
        if b:
            e = _bb_ext(b)
            ok = _in(e[0], 500, 585) and _in(e[2], 65, 125) and _in(b[1][1], 490, 650) and _in(b[0][1], -70, -35)
            add("arch:bbox", ok, "X %.1f (~520) Z %.1f (~90) top %.1f (~520 + crown/beacon) baseY %.1f (埋深-50)"
                % (e[0], e[2], b[1][1], b[0][1]))
        else:
            add("arch:bbox", False, "node missing")
        add("arch:tris<=25000", 0 < total_tris <= 25000, "%d tris" % total_tris)
    return out


# ───────────────────────────── subprocess helpers ─────────────────────────────
def run(cmd, cwd=None, timeout=240):
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # noqa: BLE001
        return 127, "", str(e)


def find_node():
    cand = os.path.join(REPO, ".scratch", "node", "bin", "node")
    if os.path.isfile(cand):
        return cand
    return shutil.which("node")


def locate_audit(name, glb_path):
    cands = []
    if glb_path:
        d = os.path.dirname(glb_path)
        cands += [os.path.join(d, "audits", "audit_%s.json" % name), os.path.join(d, "audit_%s.json" % name)]
    for pat in ("m*/out/audits", "m*/audits", "m*/out", "m*/work", "m*/audits/*", "m*/scripts"):
        for p in sorted(glob.glob(os.path.join(SWARM, pat, "audit_%s.json" % name))):
            if p not in cands:
                cands.append(p)
    for p in sorted(glob.glob(os.path.join(SWARM, "m*", "**", "audit_%s.json" % name), recursive=True)):
        if p not in cands:
            cands.append(p)
    for p in cands:
        if os.path.isfile(p):
            return p
    return None


# ───────────────────────────── per-GLB verification ─────────────────────────────
def verify_glb(name, path, repo, allow_missing_audit=False):
    exp = EXPECTED[name]
    r = dict(asset=name, member=exp["member"], path=path, found=bool(path), checks={}, info={}, errors=[], warnings=[])
    def chk(k, ok, detail=""):
        r["checks"][k] = dict(pass_=bool(ok), detail=detail)
        if not ok:
            r["errors"].append("%s: %s" % (k, detail))
    if not path or not os.path.isfile(path):
        for k in ("exists", "budget", "palette", "nodes", "brief", "three_load_check", "closed_shells", "audit"):
            chk(k, False, "file not found")
        r["pass_"] = False
        return r
    chk("exists", True, os.path.relpath(path, repo) if path.startswith(repo) else path)
    try:
        g = read_glb(path)
    except Exception as e:  # noqa: BLE001
        for k in ("budget", "palette", "nodes", "brief", "three_load_check", "closed_shells", "audit"):
            chk(k, False, "unreadable GLB: %s" % e)
        r["pass_"] = False
        return r
    st = glb_stats(g)
    r["info"].update({k: st[k] for k in ("tris", "verts", "kb", "imgMB", "maxRes", "matNames")})
    r["info"]["mats"] = len(st["matNames"])
    r["info"]["images"] = len(st["images"])
    r["info"]["nodeCount"] = len(st["nodeNames"])
    r["info"]["nodeTris"] = st["nodeTris"]

    # 2 budget: official art_budget_check.py
    budget_py = os.path.join(repo, "docs", "GDD-refs", "m14", "art_budget_check.py")
    if os.path.isfile(budget_py):
        line = []
        for attempt in range(3):
            rc, so, se = run([sys.executable, budget_py, "--repo", repo, path])
            line = [l for l in so.splitlines() if l.startswith(name + " ")]
            if line and rc == 0:
                break
            time.sleep(1.5)          # member may be rewriting the GLB; retry once/twice
        chk("budget", rc == 0 and bool(line),
            (line[0].split(None, 1)[1] if line else (so.strip().splitlines()[-1] if so.strip() else se.strip())))
        r["info"]["budget_line"] = line[0] if line else ""
    else:
        chk("budget", False, "art_budget_check.py missing at %s" % budget_py)

    # 3 palette
    bad = [m for m in st["matNames"] if m not in PALETTE]
    detail = []
    ok = True
    if bad:
        ok = False; detail.append("unknown materials: %s" % ", ".join(repr(b) for b in bad))
    if len(st["matNames"]) > MAX_MATERIALS_HARD:
        ok = False; detail.append("%d materials > %d" % (len(st["matNames"]), MAX_MATERIALS_HARD))
    elif len(st["matNames"]) > MAX_MATERIALS_RULE:
        r["warnings"].append("materials %d > %d (brief rule 7 '尽量<=10')" % (len(st["matNames"]), MAX_MATERIALS_RULE))
        detail.append("%d mats (>%d, allowed <=%d)" % (len(st["matNames"]), MAX_MATERIALS_RULE, MAX_MATERIALS_HARD))
    if name not in ADS_ALLOWED and "mega_ads" in st["matNames"]:
        ok = False; detail.append("mega_ads only allowed in mega_holotower (m6) / mega_flagship (m7)")
    missing_em = []
    for i, mn in enumerate(st["matNames"]):
        if mn in NEON_STRENGTH:
            es = st["emissiveStrength"][i]
            if es is None or abs(float(es) - NEON_STRENGTH[mn]) > 0.51:
                missing_em.append("%s(emissiveStrength=%s, want~%.1f)" % (mn, es, NEON_STRENGTH[mn]))
    if missing_em:
        detail.append("neon strength off: " + ", ".join(missing_em)); ok = False
    if "mega_windows" in st["matNames"] and not any(i["w"] > 0 for i in st["images"]):
        ok = False; detail.append("mega_windows without a texture image")
    if "mega_ads" in st["matNames"] and not any(i["w"] > 0 for i in st["images"]):
        ok = False; detail.append("mega_ads without a texture image")
    chk("palette", ok, "; ".join(detail) if detail else "%d mats all palette" % len(st["matNames"]))

    # 4 required nodes
    nn = set(st["nodeNames"])
    miss = [n for n in exp["nodes"] if n not in nn]
    chk("nodes", not miss, ("all %d required nodes present: %s" % (len(exp["nodes"]), ",".join(exp["nodes"])))
        if not miss else "missing: " + ", ".join(miss))

    # 5 brief geometry
    try:
        wb = node_local_bboxes(g)
        bc = brief_checks(name, wb, st["nodeTris"], st["tris"])
        fails = [x for x in bc if not x[1]]
        r["info"]["brief"] = {cid: dict(ok=ok_, detail=det) for cid, ok_, det in bc}
        r["info"]["bbox"] = {k: [round(v, 2) for v in v[0]] + [round(v, 2) for v in v[1]] for k, v in sorted(wb.items())}
        if name == "mega_arch" and "arch_assembly" in wb and wb["arch_assembly"][1][1] > 560:
            r["warnings"].append("arch top %.1f m is +%.0f%% over the brief's ~520 m crown (crown / beacon / antenna)" % (
                wb["arch_assembly"][1][1], 100.0 * (wb["arch_assembly"][1][1] - 520.0) / 520.0))
        chk("brief", not fails, ("%d/%d brief checks pass: " % (len(bc), len(bc)) + "; ".join("%s [%s]" % (c, d) for c, _, d in bc))
            if not fails else "; ".join("%s: %s" % (c, d) for c, _, d in fails))
    except Exception as e:  # noqa: BLE001
        chk("brief", False, "bbox/brief error: %s" % e)

    # 6 three_load_check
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
                r["info"]["three_bbox"] = rec.get("bbox")
                r["info"]["three_tris"] = rec.get("tris")
                if rec.get("tris") is not None and rec.get("tris") != st["tris"]:
                    r["warnings"].append("three tris %s != raw %s" % (rec.get("tris"), st["tris"]))
        except Exception as e:  # noqa: BLE001
            det = "parse error: %s | %s" % (e, (se or so)[:160])
        chk("three_load_check", ok, det)
    else:
        chk("three_load_check", False, "node or three_load_check.mjs missing (%s, %s)" % (node, tlc))

    # 7 closed shells
    try:
        sh = shell_audit(g)
        open_nodes = ["%s(%d open non-sheet boundary edges, %d tris)" % (k, v["boundary_open_non_sheet"], v["tris"])
                      for k, v in sorted(sh["nodes"].items()) if not v["closed"]]
        ok = not open_nodes
        nclosed = sum(1 for v in sh["nodes"].values() if v["closed"])
        det = "%d/%d mesh nodes closed (all primitives welded, 0.1 mm)" % (nclosed, len(sh["nodes"]))
        if open_nodes:
            det = "open nodes: " + "; ".join(open_nodes[:8])
        chk("closed_shells", ok, det)
        r["info"]["nodes_closed"] = nclosed
        r["info"]["nodes_total"] = len(sh["nodes"])
        fc = sorted([mn for mn, e in sh["mats"].items() if e["sheet_prims"] > 0 and mn not in SHEET_EXCEPTIONS])
        r["info"]["sheet_forecast"] = fc
        r["info"]["allowed_sheets"] = sorted([mn for mn, e in sh["mats"].items() if e["sheet_prims"] > 0 and mn in SHEET_EXCEPTIONS])
    except Exception as e:  # noqa: BLE001
        chk("closed_shells", False, "audit error: %s" % e)

    # 8 member visual_audit json
    ap = locate_audit(name, path)
    if not ap:
        det = "audit_%s.json not found (expected in out/audits/)" % name
        if allow_missing_audit:
            r["checks"]["audit"] = dict(pass_=True, detail="WARN " + det)
            r["warnings"].append(det)
        else:
            chk("audit", False, det)
    else:
        try:
            aj = json.load(open(ap, encoding="utf8"))
            t = aj.get("totals", {})
            inv = int(t.get("inverted_closed_shells", -1))
            deg = int(t.get("degenerate_faces", -1))
            nm = int(t.get("nonmanifold_edges", 0))
            bnd = int(t.get("boundary_edges", 0))
            flo = int(aj.get("n_floating", 0))
            gap = int(aj.get("n_loose_gap", 0))
            inter = int(aj.get("n_intersecting_object_pairs", 0))
            copl = int(aj.get("n_coplanar_pairs", 0))
            ok = (inv == 0 and deg == 0)
            det = "inverted=%d deg=%d | warn: nm=%d bnd=%d floating=%d gap=%d inter=%d copl=%d (%s)" % (
                inv, deg, nm, bnd, flo, gap, inter, copl, os.path.relpath(ap, repo))
            chk("audit", ok, det)
            r["info"]["audit"] = dict(file=os.path.relpath(ap, repo), inverted=inv, deg=deg, nm=nm, bnd=bnd,
                                      floating=flo, loose_gap=gap, inter=inter, copl=copl,
                                      ground_below=aj.get("ground", {}).get("below_zero_depth"))
            for k_, v_ in (("nm", nm), ("bnd", bnd), ("floating", flo), ("loose_gap", gap), ("inter", inter), ("copl", copl)):
                if v_:
                    r["warnings"].append("audit %s=%d" % (k_, v_))
        except Exception as e:  # noqa: BLE001
            chk("audit", False, "audit json unreadable: %s" % e)
    r["pass_"] = all(c["pass_"] for c in r["checks"].values())
    return r


# ───────────────────────────── JS / plan gates (member mode) ─────────────────────────────
def verify_js_members():
    rows = []
    node = find_node()
    for mem in ("m9", "m10", "m11", "m12", "m13", "m14"):
        fn, _ = JS_DELIVERABLES[mem]
        d = os.path.join(SWARM, mem, "out")
        p = os.path.join(d, fn)
        if not os.path.isfile(p):
            hits = sorted(glob.glob(os.path.join(d, "**", fn), recursive=True))
            p = hits[0] if hits else p
        if not os.path.isfile(p):
            rows.append(dict(check="js %s/%s" % (mem, fn), pass_=False, detail="missing in %s" % os.path.relpath(d, REPO)))
            continue
        rc, so, se = run([node, "--check", p]) if node else (127, "", "no node")
        det = "node --check ok" if rc == 0 else "SYNTAX: " + ((se or so).strip().splitlines()[-1] if (se or so).strip() else "?")
        ok = rc == 0
        st = os.path.join(os.path.dirname(p), "selftest.mjs")
        if not os.path.isfile(st):
            cands = sorted(glob.glob(os.path.join(d, "**", "selftest*.mjs"), recursive=True))
            st = cands[0] if cands else None
        if st and os.path.isfile(st):
            rc2, so2, se2 = run([node, st], cwd=os.path.dirname(st), timeout=420) if node else (127, "", "no node")
            ok = ok and rc2 == 0
            tail = ((so2 or se2).strip().splitlines()[-1] if (so2 or se2).strip() else "")
            det += " | selftest exit %d (%s) %s" % (rc2, os.path.relpath(st, REPO), tail[:120])
        else:
            ok = False
            det += " | selftest.mjs missing"
        rows.append(dict(check="js %s/%s" % (mem, fn), pass_=ok, detail=det))
    rows.extend(verify_plan_m12())
    return rows


def verify_plan_m12():
    rows = []
    p = os.path.join(SWARM, "m12", "out", "round8_plan.json")
    if not os.path.isfile(p):
        rows.append(dict(check="m12 round8_plan.json", pass_=False,
                         detail="missing at %s" % os.path.relpath(p, REPO)))
        return rows
    try:
        j = json.load(open(p, encoding="utf8"))
    except Exception as e:  # noqa: BLE001
        rows.append(dict(check="m12 round8_plan.json", pass_=False, detail="unparsable: %s" % e))
        return rows
    ins = j.get("instances")
    drop = j.get("droppedSkyline")
    ok = isinstance(ins, list) and isinstance(drop, list) and len(ins) > 0
    by = {}
    for it in (ins or []):
        by[it.get("asset", "?")] = by.get(it.get("asset", "?"), 0) + 1
    missing = [a for a in ORDER if by.get(a, 0) == 0]
    ok = ok and not missing
    keys = ["name", "asset", "node", "x", "y", "z", "ry", "scale"]
    bad = [it.get("name", "?") for it in (ins or [])[:200] if not all(k in it for k in ("name", "asset", "x", "y", "z", "ry"))]
    ok = ok and not bad
    det = "instances=%d droppedSkyline=%d assets: %s" % (len(ins or []), len(drop or []),
                                                          ", ".join("%s×%d" % (a.replace("mega_", ""), by.get(a, 0)) for a in ORDER))
    if missing:
        det += " | MISSING assets: " + ",".join(missing)
    if bad:
        det += " | %d instances miss required keys" % len(bad)
    rows.append(dict(check="m12 round8_plan.json", pass_=ok, detail=det))
    return rows


# ───────────────────────────── integrated repo gates ─────────────────────────────
def verify_repo(src_dir):
    rows = []
    node = find_node()
    def row(name, cmd, cwd=REPO):
        rc, so, se = run([node] + cmd[1:] if cmd[0] == "node" and node else cmd, cwd=cwd, timeout=420)
        tail = (so.strip().splitlines()[-1] if so.strip() else (se.strip().splitlines()[-1] if se.strip() else ""))
        rows.append(dict(check=name, pass_=rc == 0, detail=tail[:220]))
        return rc
    row("audit_double_sided --check", ["node", "tools/audit_double_sided.mjs", "--check"])
    row("check-js", ["node", "tools/qa/check-js.mjs"])
    row("check-imports", ["node", "tools/qa/check-imports.mjs"])
    for mem in ("m9", "m10", "m11", "m12", "m13", "m14"):
        fn, rel = JS_DELIVERABLES[mem]
        hits = []
        if rel and os.path.isfile(os.path.join(REPO, rel)):
            hits = [os.path.join(REPO, rel)]
        else:
            hits = sorted(glob.glob(os.path.join(REPO, "src", "**", fn), recursive=True))
        if not hits:
            rows.append(dict(check="js-present %s" % fn, pass_=False, detail="not found under src/"))
            continue
        ok = True; det = []
        for h in hits:
            rc, so, se = run([node, "--check", h]) if node else (127, "", "no node")
            ok = ok and rc == 0
            det.append(os.path.relpath(h, REPO) + (" ok" if rc == 0 else " SYNTAX: " + ((se or so).strip().splitlines()[-1] if (se or so).strip() else "")))
        rows.append(dict(check="js-present %s" % fn, pass_=ok, detail=", ".join(det)))
    # integration wiring: megacity.js must reference all eight R8 asset names
    mg = os.path.join(REPO, "src", "world", "megacity.js")
    if os.path.isfile(mg):
        txt = open(mg, encoding="utf8", errors="replace").read()
        miss = [a for a in ORDER if a not in txt]
        rows.append(dict(check="megacity refs 8 R8 assets", pass_=not miss,
                         detail="all present" if not miss else "missing: " + ", ".join(miss)))
    else:
        rows.append(dict(check="megacity refs 8 R8 assets", pass_=False, detail="src/world/megacity.js missing"))
    # sky_holo wiring: imported from somewhere under src/
    hits = sorted(glob.glob(os.path.join(REPO, "src", "**", "*.js"), recursive=True))
    imported = []
    for h in hits:
        if os.path.basename(h) in ("sky_holo.js",):
            continue
        try:
            tx = open(h, encoding="utf8", errors="replace").read()
        except Exception:  # noqa: BLE001
            continue
        if "sky_holo" in tx:
            imported.append(os.path.relpath(h, REPO))
    rows.append(dict(check="sky_holo imported", pass_=bool(imported),
                     detail=("imported by " + ", ".join(imported)) if imported else "no src file references sky_holo"))
    return rows


# ───────────────────────────── main ─────────────────────────────
def locate_member_glbs():
    found = {}
    dirs = sorted(glob.glob(os.path.join(SWARM, "m*", "out")))
    for name in ORDER:
        for d in dirs:
            p = os.path.join(d, name + ".glb")
            if os.path.isfile(p):
                found[name] = p; break
    return found


def locate_explicit(dirs):
    found = {}
    for d in dirs:
        for name in ORDER:
            for root, _sub, files in os.walk(d):
                if name + ".glb" in files:
                    found.setdefault(name, os.path.join(root, name + ".glb"))
    return found


def main():
    ap = argparse.ArgumentParser(description="RED STARBASE Round 8 acceptance gate (m15)")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--src", default=None, help="integrated GLB dir, e.g. public/assets -> integrated mode")
    ap.add_argument("--glb-dir", action="append", default=[], help="extra dirs searched recursively for <name>.glb")
    ap.add_argument("--no-js", action="store_true", help="member mode: skip JS/plan gates")
    ap.add_argument("--allow-missing-audit", action="store_true", help="missing visual_audit json -> warning only")
    ap.add_argument("--json", default=None, help="write machine-readable report to this path")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    integrated = a.src is not None
    if integrated:
        src_dir = a.src if os.path.isabs(a.src) else os.path.abspath(os.path.join(os.getcwd(), a.src))
        if not os.path.isdir(src_dir):
            src_dir = os.path.join(repo, a.src)
        paths = {n: os.path.join(src_dir, n + ".glb") for n in ORDER}
        paths = {n: (p if os.path.isfile(p) else None) for n, p in paths.items()}
        mode = "integrated src=%s" % os.path.relpath(src_dir, repo)
    else:
        paths = locate_member_glbs()
        if a.glb_dir:
            for k, v in locate_explicit(a.glb_dir).items():
                paths.setdefault(k, v)
        mode = "member out dirs (%s/m*/out)" % os.path.relpath(SWARM, repo)
    rows = [verify_glb(n, paths.get(n), repo, a.allow_missing_audit or integrated) for n in ORDER]
    repo_rows = []
    if integrated:
        repo_rows = verify_repo(src_dir)
    elif not a.no_js:
        repo_rows = verify_js_members()

    hdr = "%-15s %-3s %6s %6s %6s %4s %4s %-6s %-6s %-5s %-6s %-6s %-5s %-6s %s" % (
        "asset", "mem", "KB", "tris", "verts", "mats", "img", "budget", "palette", "nodes", "brief", "load", "shell", "audit", "verdict")
    if not a.quiet:
        print("RED STARBASE Round 8 acceptance gate — mode: %s" % mode)
        print(hdr); print("-" * len(hdr))
    def pn(b): return "PASS" if b else "FAIL"
    def ck(r, k):
        c = r["checks"].get(k)
        if not c: return "  -  "
        if c["pass_"] and c["detail"].startswith("WARN"):
            return "WARN"
        return pn(c["pass_"])
    for r in rows:
        i = r["info"]; c = r["checks"]
        if not r["found"]:
            if not a.quiet:
                print("%-15s %-3s %6s %6s %6s %4s %4s %-6s %-6s %-5s %-6s %-6s %-5s %-6s %s" % (
                    r["asset"], r["member"], "-", "-", "-", "-", "-", "FAIL", "FAIL", "FAIL", "FAIL", "FAIL", "FAIL", "FAIL", "MISSING"))
            continue
        if not a.quiet:
            print("%-15s %-3s %6.0f %6d %6d %4d %4d %-6s %-6s %-5s %-6s %-6s %-5s %-6s %s" % (
                r["asset"], r["member"], i.get("kb", 0), i.get("tris", 0), i.get("verts", 0), i.get("mats", 0),
                i.get("images", 0), ck(r, "budget"), ck(r, "palette"), ck(r, "nodes"), ck(r, "brief"),
                ck(r, "three_load_check"), ck(r, "closed_shells"), ck(r, "audit"),
                "PASS" if r["pass_"] else "FAIL"))
    fails = [r for r in rows if not r["pass_"]]
    if fails and not a.quiet:
        print("\nFAIL DETAIL")
        for r in fails:
            if not r["found"]:
                print("  %-15s exists: file not found (searched member out dirs)" % r["asset"])
                continue
            for e in r["errors"]:
                print("  %-15s %s" % (r["asset"], e))
    warns = [(r["asset"], w) for r in rows if r["found"] for w in r["warnings"]]
    if warns and not a.quiet:
        print("\nWARNINGS (non-fatal)")
        for a_, w in warns:
            print("  %-15s %s" % (a_, w))
    if not a.quiet:
        print("\nINFO (found assets)")
        for r in rows:
            if not r["found"]:
                continue
            i = r["info"]
            print("  %-15s nodes=%-2d closed=%s/%s tris[node]=%s mats=[%s]" % (
                r["asset"], i.get("nodeCount", 0), i.get("nodes_closed", 0), i.get("nodes_total", 0),
                ", ".join("%s:%d" % (k, v) for k, v in sorted(i.get("nodeTris", {}).items())),
                ",".join(i.get("matNames", []))))
            if i.get("sheet_forecast"):
                print("  %-15s   audit_double_sided forecast (per-primitive open): %s" % ("", ", ".join(i["sheet_forecast"])))
    if repo_rows:
        if not a.quiet:
            print("\nJS / PLAN / REPO GATES")
            for rr in repo_rows:
                print("  %-30s %-4s %s" % (rr["check"], pn(rr["pass_"]), rr["detail"][:180]))
    total = len(rows) + len(repo_rows)
    nfail = len(fails) + len([r for r in repo_rows if not r["pass_"]])
    npas = total - nfail
    if not a.quiet:
        print("\nSUMMARY assets=%d pass=%d fail=%d | js/plan gates=%d fail=%d | TOTAL pass=%d fail=%d  -> %s (exit %d)" % (
            len(rows), len(rows) - len(fails), len(fails), len(repo_rows),
            len([r for r in repo_rows if not r["pass_"]]), npas, nfail, "PASS" if nfail == 0 else "FAIL", 0 if nfail == 0 else 1))
    if a.json:
        rep = dict(schema="rsb.round8_verify/v1", mode=mode, repo=repo, integrated=integrated,
                   assets=[dict(asset=r["asset"], member=r["member"], pass_=r["pass_"], found=r["found"],
                                info=r["info"],
                                checks={k: dict(pass_=v["pass_"], detail=v["detail"]) for k, v in r["checks"].items()},
                                warnings=r["warnings"]) for r in rows],
                   js_plan_gates=repo_rows,
                   summary=dict(assets=len(rows), asset_fail=len(fails), repo_rows=len(repo_rows),
                                repo_fail=len([r for r in repo_rows if not r["pass_"]]),
                                pass_=npas, fail=nfail, ok=nfail == 0))
        with open(a.json, "w", encoding="utf8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1); f.write("\n")
        if not a.quiet:
            print("wrote", a.json)
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
