#!/usr/bin/env python3
# m12 (R11) -- standalone GLB inventory for mega_festival_kit.glb (pure stdlib, mirrors m15 verify
# semantics): per-node tris/verts/local bbox (node TRS ignored, glTF Y-up), palette, neon
# emissive strengths, per-node closed-shell boundary check (weld Q=1e4), shape/origin checks.
# Writes audits/glb_report.json (or argv[2]); exit 0 iff all checks pass.
import json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "..", "out", "mega_festival_kit.glb")
OUTJ = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(HERE, "..", "audits", "glb_report.json")
ANCH = os.path.join(HERE, "..", "audits", "anchors.json")

data = open(PATH, "rb").read()
clen, ctype = struct.unpack_from("<II", data, 12)
j = json.loads(data[20:20 + clen].decode("utf8"))
bin_off = 20 + clen + 8
COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

NODE_CAPS = {"mortar_pod": 2800, "lantern_rig": 3300, "stage_sign": 2400}
TOTAL_CAP = 8000
PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white"]
NEON = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0}


def read_acc(ai):
    a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
    fmt, sz = COMP[a["componentType"]]; nc = NCOMP[a["type"]]
    off = bin_off + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or sz * nc
    out = []
    for i in range(a["count"]):
        out.append(struct.unpack_from("<" + fmt * nc, data, off + i * stride))
    return out, nc


acc = j["accessors"]
nodes = j["nodes"]
mats = j["materials"]
mat_names = [m.get("name", "") for m in mats]
rep = {"file": PATH, "bytes": len(data), "kb": round(len(data) / 1024.0, 1),
       "extensionsUsed": j.get("extensionsUsed", []),
       "images": len(j.get("images", [])), "textures": len(j.get("textures", [])),
       "materials": [], "nodes": {}, "checks": {}}
tris = verts = 0
for m in mats:
    es = m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength")
    rep["materials"].append({"name": m.get("name"), "emissiveStrength": es,
                             "has_emissive": "emissiveFactor" in m})
bad_pal = [n for n in mat_names if n not in PALETTE]
bad_neon = []
for n in mat_names:
    if n in NEON:
        es = mats[mat_names.index(n)].get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength")
        if es is None or abs(float(es) - NEON[n]) > 0.51:
            bad_neon.append(n)
rep["checks"]["palette_ok"] = not bad_pal
rep["checks"]["mats_le_8"] = len(mat_names) <= 8
rep["checks"]["neon_strength_ok"] = not bad_neon
rep["checks"]["bad_materials"] = bad_pal
rep["checks"]["bad_neon"] = bad_neon

global_mats = set()
open_mat_tris = {}
for ni, n in enumerate(nodes):
    if "mesh" not in n:
        continue
    nm = n.get("name", "node%d" % ni)
    mesh = j["meshes"][n["mesh"]]
    mn = [1e30] * 3; mx = [-1e30] * 3
    nt = nv = 0
    prims = []
    weld = {}; edges = {}
    Q = 1e4

    def vid(x, y, z):
        k = (round(x * Q), round(y * Q), round(z * Q))
        u = weld.get(k)
        if u is None:
            u = len(weld); weld[k] = u
        return u
    mat_tris = {}
    for p in mesh["primitives"]:
        pos = read_acc(p["attributes"]["POSITION"])[0]
        idx = [v[0] for v in read_acc(p["indices"])[0]]
        pt = len(idx) // 3
        nt += pt; nv += len(pos)
        mname = mat_names[p["material"]] if "material" in p else "(none)"
        mat_tris[mname] = mat_tris.get(mname, 0) + pt
        global_mats.add(mname)
        for (x, y, z) in pos:
            for k, v in enumerate((x, y, z)):
                mn[k] = min(mn[k], v); mx[k] = max(mx[k], v)
        for t in range(pt):
            a, b, c = vid(*pos[idx[3 * t]]), vid(*pos[idx[3 * t + 1]]), vid(*pos[idx[3 * t + 2]])
            for u, v in ((a, b), (b, c), (c, a)):
                k = (u, v) if u < v else (v, u)
                edges[k] = edges.get(k, 0) + 1
        # per-primitive open-shell forecast (mirrors tools/audit_double_sided.mjs, Q=1e4 weld)
        pw = {}; pe = {}

        def pvid(x, y, z):
            k = (round(x * Q), round(y * Q), round(z * Q))
            u = pw.get(k)
            if u is None:
                u = len(pw); pw[k] = u
            return u
        for t in range(pt):
            vs = [pvid(*pos[idx[3 * t + k]]) for k in range(3)]
            for u, v in ((vs[0], vs[1]), (vs[1], vs[2]), (vs[2], vs[0])):
                k = (u, v) if u < v else (v, u)
                pe[k] = pe.get(k, 0) + 1
        if any(c == 1 for c in pe.values()):
            open_mat_tris[mname] = open_mat_tris.get(mname, 0) + pt
        prims.append({"material": mname, "tris": pt, "verts": len(pos)})
    bnd = sum(1 for c in edges.values() if c == 1)
    tris += nt; verts += nv
    rep["nodes"][nm] = {
        "tris": nt, "verts_gltf": nv, "primitives": len(prims), "materials": mat_tris,
        "local_bbox_gltf": {"min": [round(v, 3) for v in mn], "max": [round(v, 3) for v in mx]},
        "size_xyz": [round(mx[k] - mn[k], 3) for k in range(3)],
        "boundary_edges": bnd, "closed": bnd == 0,
        "node_translation": n.get("translation", [0, 0, 0]),
    }
rep["total_tris"] = tris
rep["total_verts_gltf"] = verts
rep["node_names"] = [n.get("name") for n in nodes if "mesh" in n]
rep["checks"]["required_nodes"] = all(k in rep["nodes"] for k in NODE_CAPS) and len(rep["nodes"]) == 3
rep["checks"]["all_closed"] = all(v["closed"] for v in rep["nodes"].values())
rep["checks"]["tris_le_8000"] = tris <= TOTAL_CAP
rep["checks"]["verts_le_30000"] = verts <= 30000
rep["checks"]["kb_le_3072"] = len(data) / 1024.0 <= 3072
rep["checks"]["no_textures"] = rep["images"] == 0 and rep["textures"] == 0
rep["checks"]["per_node_caps"] = {k: (rep["nodes"][k]["tris"] <= c if k in rep["nodes"] else False)
                                  for k, c in NODE_CAPS.items()}
ok = rep["checks"]
if all(k in rep["nodes"] for k in NODE_CAPS):
    mp = rep["nodes"]["mortar_pod"]; lr = rep["nodes"]["lantern_rig"]; ss = rep["nodes"]["stage_sign"]
    ok["x_centered_all"] = all(abs(rep["nodes"][k]["local_bbox_gltf"]["min"][0] + rep["nodes"][k]["local_bbox_gltf"]["max"][0]) < 0.6
                               for k in NODE_CAPS)
    ok["z_centered_mortar_lantern"] = all(abs(rep["nodes"][k]["local_bbox_gltf"]["min"][2] + rep["nodes"][k]["local_bbox_gltf"]["max"][2]) < 0.6
                                          for k in ("mortar_pod", "lantern_rig"))
    ok["embed_in_range"] = all(-1.5 <= rep["nodes"][k]["local_bbox_gltf"]["min"][1] <= 0.01 for k in NODE_CAPS)
    ok["mortar_pod_size"] = 8.0 <= mp["size_xyz"][0] <= 11.0 and 7.0 <= mp["size_xyz"][1] <= 9.0
    ok["lantern_rig_size"] = 11.0 <= lr["size_xyz"][0] <= 14.0 and 13.0 <= lr["size_xyz"][1] <= 17.0
    ok["stage_sign_size"] = 12.0 <= ss["size_xyz"][0] <= 15.0 and 10.0 <= ss["size_xyz"][1] <= 13.0
    ok["all_eight_palette_used"] = sorted(global_mats) == sorted(PALETTE)
    ok["each_node_multi_material"] = all(len(rep["nodes"][k]["materials"]) >= 6 for k in NODE_CAPS)

# per-primitive open-shell forecast vs the committed SHEET_MATERIALS (tools/audit_double_sided.mjs)
rep["per_primitive_open_materials"] = open_mat_tris
committed = None
assets_js = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "src", "world", "assets.js"))
if os.path.exists(assets_js):
    import re
    src = open(assets_js, encoding="utf8").read()
    m = re.search(r"const SHEET_MATERIALS = new Set\(\[([\s\S]*?)\]\)", src)
    if m:
        committed = re.findall(r"'([^']+)'", re.sub(r"^[ \t]*//.*$", "", m.group(1), flags=re.M))
if committed is not None:
    missing = sorted(k for k in open_mat_tris if k not in committed)
    rep["sheet_materials_missing"] = missing
    rep["checks"]["sheet_forecast_ok"] = not missing
else:
    rep["checks"]["sheet_forecast_ok"] = all(k in ("mega_dark", "mega_hull", "mega_steel", "mega_trim",
                                                    "neon_cyan", "neon_magenta", "neon_amber") for k in open_mat_tris)

# anchors consistency (when audits/anchors.json exists)
if os.path.exists(ANCH):
    A = json.load(open(ANCH))
    try:
        mp = A["mortar_pod"]; lr = A["lantern_rig"]; ss = A["stage_sign"]
        ok["anchors_muzzles_12"] = len(mp["muzzles"]) == 12 and all(abs(sum(v * v for v in m["dir"]) - 1.0) < 0.02 and m["dir"][1] > 0.85 for m in mp["muzzles"])
        ok["anchors_lanterns_12"] = len(lr["lanterns"]) == 12
        ok["anchors_swags_4"] = len(lr["light_strings"]) == 4
        ok["anchors_marquee_34"] = ss["marquee"]["count"] == 34 and len(ss["marquee"]["bulbs"]) == 34
        ok["anchors_crest_7"] = ss["crest"]["blade_count"] == 7
        def within(p, b, m=2.5):
            return all(b["min"][k] - m <= p[k] <= b["max"][k] + m for k in range(3))
        bad = []
        for m in mp["muzzles"]:
            if not within(m["muzzle_center"], mp["bbox_gltf"]): bad.append("muzzle%d" % m["index"])
        for L in lr["lanterns"]:
            if not within(L["center"], lr["bbox_gltf"]): bad.append("lantern%d" % L["index"])
        for b in ss["marquee"]["bulbs"]:
            if not within([b["x"], b["y"], b["z"]], ss["bbox_gltf"]): bad.append("bulb")
        ok["anchors_inside_bbox"] = not bad
        ok["anchors_recommended_present"] = isinstance(A.get("recommended_mounts"), list) and len(A.get("recommended_mounts", [])) >= 7
        ok["anchors_launch_points"] = isinstance(A.get("firework_launch_points"), list) and len(A.get("firework_launch_points", [])) == 48
    except Exception as e:
        ok["anchors_error"] = "ERROR %s" % e
else:
    ok["anchors_present"] = False

rep["all_checks_ok"] = all(
    (all(bool(x) for x in v.values()) if isinstance(v, dict) else (v == [] if isinstance(v, list) else bool(v)))
    for v in rep["checks"].values())
print(json.dumps(rep, indent=1))
if OUTJ:
    os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
    open(OUTJ, "w").write(json.dumps(rep, indent=1))
sys.exit(0 if rep["all_checks_ok"] else 1)
