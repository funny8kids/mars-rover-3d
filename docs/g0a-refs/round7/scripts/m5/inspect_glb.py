#!/usr/bin/env python3
"""Summarise mega_maglev.glb for the report: nodes, local bboxes, materials, images, budgets."""
import json, struct, sys, os, math

p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "mega_maglev.glb")
data = open(p, "rb").read()
clen, _ = struct.unpack("<II", data[12:20])
j = json.loads(data[20:20 + clen])
acc = j["accessors"]
out = {"file": os.path.basename(p), "bytes": len(data), "kb": round(len(data) / 1024, 1),
       "generator": j["asset"].get("generator"), "extensionsUsed": j.get("extensionsUsed")}
# images
boff = 20 + clen + 8
imgs = []
for im in j.get("images", []):
    bv = j["bufferViews"][im["bufferView"]]
    b = data[boff + bv.get("byteOffset", 0): boff + bv.get("byteOffset", 0) + bv["byteLength"]]
    w, h = struct.unpack(">II", b[16:24])
    imgs.append({"name": im.get("name"), "w": w, "h": h, "bytes": len(b), "mime": im.get("mimeType")})
out["images"] = imgs
out["tex_px_x4_MB"] = round(sum(i["w"] * i["h"] for i in imgs) * 4 / 1e6, 2)
# materials
mats = []
for m in j.get("materials", []):
    pbr = m.get("pbrMetallicRoughness", {})
    mats.append({
        "name": m["name"],
        "base": [round(c, 4) for c in pbr.get("baseColorFactor", [1, 1, 1, 1])[:3]],
        "metallic": round(pbr.get("metallicFactor", 1), 3),
        "rough": round(pbr.get("roughnessFactor", 1), 3),
        "emissive": [round(c, 4) for c in m.get("emissiveFactor", [0, 0, 0])],
        "emissiveTex": "emissiveTexture" in m,
        "strength": m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1.0),
        "doubleSided": m.get("doubleSided", False),
        "alphaMode": m.get("alphaMode", "OPAQUE"),
    })
out["materials"] = mats
# meshes / nodes
nodes = []
tot_t = tot_v = 0
for n in j["nodes"]:
    mesh = j["meshes"][n["mesh"]]
    t = v = 0
    mats_used = []
    mn = [1e9] * 3
    mx = [-1e9] * 3
    for pr in mesh["primitives"]:
        pa = acc[pr["attributes"]["POSITION"]]
        t += acc[pr["indices"]]["count"] // 3
        v += pa["count"]
        mats_used.append(j["materials"][pr["material"]]["name"])
        for k in range(3):
            mn[k] = min(mn[k], pa["min"][k]); mx[k] = max(mx[k], pa["max"][k])
        has_uv = "TEXCOORD_0" in pr["attributes"]
    tot_t += t; tot_v += v
    nodes.append({"name": n["name"], "translation_gltf": [round(c, 3) for c in n.get("translation", [0, 0, 0])],
                  "tris": t, "verts": v, "prims": len(mesh["primitives"]),
                  "local_bbox_min_XYZ_gltfYup": [round(c, 3) for c in mn],
                  "local_bbox_max": [round(c, 3) for c in mx],
                  "dims_m": [round(mx[k] - mn[k], 3) for k in range(3)],
                  "materials_used": mats_used})
out["nodes"] = nodes
out["totals"] = {"tris": tot_t, "verts": tot_v, "materials": len(mats), "images": len(imgs),
                 "draw_prims": sum(n["prims"] for n in nodes)}
print(json.dumps(out, indent=1))
