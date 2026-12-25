#!/usr/bin/env python3
# m12 -- standalone GLB inventory for mega_show_arrays.glb (pure stdlib, mirrors m15 verify semantics):
# per-node tris/verts/local bbox (node TRS ignored, glTF Y-up), palette, neon emissive strengths,
# per-node closed-shell boundary check (weld Q=1e4), extension list. Writes audits/glb_report.json
import json, os, struct, sys

PATH = os.path.abspath(sys.argv[1])
OUTJ = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
data = open(PATH, "rb").read()
clen, ctype = struct.unpack_from("<II", data, 12)
j = json.loads(data[20:20 + clen].decode("utf8"))
bin_off = 20 + clen + 8
COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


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
PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red",
           "mega_windows", "mega_ads"]
NEON = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0, "neon_red": 6.0}
rep = {"file": PATH, "bytes": len(data), "kb": round(len(data) / 1024.0, 1),
       "extensionsUsed": j.get("extensionsUsed", []),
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
rep["checks"]["mats_le_10"] = len(mat_names) <= 10
rep["checks"]["neon_strength_ok"] = not bad_neon
rep["checks"]["bad_materials"] = bad_pal
rep["checks"]["bad_neon"] = bad_neon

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
        for (x, y, z) in pos:
            for k, v in enumerate((x, y, z)):
                mn[k] = min(mn[k], v); mx[k] = max(mx[k], v)
        for t in range(pt):
            a, b, c = vid(*pos[idx[3 * t]]), vid(*pos[idx[3 * t + 1]]), vid(*pos[idx[3 * t + 2]])
            for u, v in ((a, b), (b, c), (c, a)):
                k = (u, v) if u < v else (v, u)
                edges[k] = edges.get(k, 0) + 1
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
rep["checks"]["required_nodes"] = all(k in rep["nodes"] for k in ("beam_pod", "ring_emitter", "holo_lens", "laser_mast"))
rep["checks"]["all_closed"] = all(v["closed"] for v in rep["nodes"].values())
rep["checks"]["tris_le_25000"] = tris <= 25000
rep["checks"]["verts_le_30000"] = verts <= 30000
rep["checks"]["kb_le_3072"] = len(data) / 1024.0 <= 3072
rep["checks"]["per_node_caps"] = {k: rep["nodes"][k]["tris"] <= c for k, c in
                                  (("beam_pod", 6000), ("ring_emitter", 5500), ("holo_lens", 4500), ("laser_mast", 5000))}
print(json.dumps(rep, indent=1))
if OUTJ:
    os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
    open(OUTJ, "w").write(json.dumps(rep, indent=1))
