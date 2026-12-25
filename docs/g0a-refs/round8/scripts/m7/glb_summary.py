#!/usr/bin/env python3
"""Summarise mega_airships.glb per kit node (tris / verts / materials / local bbox)."""
import json, struct, sys
import numpy as np

path = sys.argv[1] if len(sys.argv) > 1 else "out/mega_airships.glb"
data = open(path, "rb").read()
clen, _ = struct.unpack("<II", data[12:20])
j = json.loads(data[20:20 + clen])
bin0 = 20 + clen + 8
CT = {5126: ("f", 4), 5123: ("H", 2), 5125: ("I", 4), 5121: ("B", 1)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def acc(i):
    a = j["accessors"][i]
    bv = j["bufferViews"][a["bufferView"]]
    off = bin0 + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    n = a["count"]; c = NC[a["type"]]; fmt, sz = CT[a["componentType"]]
    return np.frombuffer(data, dtype=np.dtype(fmt), count=n * c, offset=off).reshape(n, c)


mats = [m["name"] for m in j["materials"]]
summary = {"file": path, "bytes": len(data), "materials": mats, "nodes": {}}
tot_t = tot_v = 0
for node in j["nodes"]:
    mesh = j["meshes"][node["mesh"]]
    t = v = 0
    mn = np.array([1e9] * 3); mx = np.array([-1e9] * 3)
    used = []
    for p in mesh["primitives"]:
        pos = acc(p["attributes"]["POSITION"])
        idx = acc(p["indices"]).reshape(-1)
        t += len(idx) // 3
        v += len(pos)
        mn = np.minimum(mn, pos.min(0)); mx = np.maximum(mx, pos.max(0))
        used.append(mats[p["material"]])
    tot_t += t; tot_v += v
    summary["nodes"][node["name"]] = {
        "translation_gltf": node.get("translation", [0, 0, 0]),
        "tris": int(t), "verts": int(v), "primitives": len(mesh["primitives"]),
        "materials": sorted(set(used)),
        "local_bbox_min": [round(float(x), 2) for x in mn],
        "local_bbox_max": [round(float(x), 2) for x in mx],
        "size_xyz": [round(float(x), 2) for x in (mx - mn)],
    }
summary["totals"] = {"tris": int(tot_t), "verts_reported": int(tot_v)}
print(json.dumps(summary, indent=1))
if len(sys.argv) > 2:
    open(sys.argv[2], "w").write(json.dumps(summary, indent=1) + "\n")
