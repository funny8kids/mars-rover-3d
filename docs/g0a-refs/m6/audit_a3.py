#!/usr/bin/env python3
"""audit_a3.py — budget + contract audit for the A3 signage package.

Writes:
  audit/before.json   the status-quo baseline measured from the runtime source
                      (src/world/districts.js signMaterial(): 12 canvas textures,
                      18 meshes/draws, 12 MeshBasicMaterial, 4.915 MB raw RGBA, no GLB)
  audit/after.json    the shipped A3 assets (GLB stats, material/emissive contract,
                      draw-call count, UV-to-atlas-rect coverage, P0 A3 gates)
  audit/audit_summary.txt  human-readable PASS/FAIL lines (exit 1 on any FAIL)

The stat fields mirror docs/GDD-refs/m14/glb_art_audit.py + art_budget_check.py
(same accessor walk, same raw-RGBA image metric) plus the extra A3 contract
checks (1 material, <=2 draw, single 2048^2 page, emissive map == base map,
zh/en UV-only switch, all UVs inside manifest rects).

Run: python3 audit_a3.py   (cwd = this directory)
"""
import hashlib
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "out")
ATLAS = os.path.join(HERE, "atlas")
AUD = os.path.join(HERE, "audit")
os.makedirs(AUD, exist_ok=True)

GLBS = ["sign_panel.glb", "sign_panel_en.glb", "storm_panel.glb", "signs_kit.glb"]
BUDGETS = json.load(open(os.path.join(HERE, "budgets_a3.json")))


def read_glb(path):
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67 and ver == 2 and total == len(data), "bad GLB " + path
    clen, ctype = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    off = 20 + clen
    blen, btype = struct.unpack("<II", data[off:off + 8])
    b = data[off + 8:off + 8 + blen]
    return data, j, b


CT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def acc_floats(j, b, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    fmt, size = CT[a["componentType"]]
    n = NC[a["type"]]
    stride = bv.get("byteStride") or size * n
    base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    out = []
    for i in range(a["count"]):
        vals = struct.unpack_from("<" + fmt * n, b, base + i * stride)
        out.append(vals[0] if n == 1 else vals)
    return out


def image_info(j, b, img):
    bv = j["bufferViews"][img["bufferView"]]
    blob = b[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
    if blob[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", blob[16:24])
        fmt = "png"
    elif blob[:2] == b"\xff\xd8":
        w = h = 0
        i = 2
        while i < len(blob) - 9:
            if blob[i] != 0xFF:
                i += 1
                continue
            m = blob[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", blob[i + 5:i + 9])
                break
            i += 2 + struct.unpack(">H", blob[i + 2:i + 4])[0]
        fmt = "jpg"
    else:
        w = h = 0
        fmt = "?"
    return {"w": w, "h": h, "fmt": fmt, "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}


def glb_stats(path):
    data, j, b = read_glb(path)
    acc = j["accessors"]
    tris = verts = prims = 0
    meshes = j.get("meshes", [])
    for m in meshes:
        for p in m["primitives"]:
            prims += 1
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            else:
                tris += acc[p["attributes"]["POSITION"]]["count"] // 3
            verts += acc[p["attributes"]["POSITION"]]["count"]
    imgs = [image_info(j, b, im) for im in j.get("images", [])]
    mats = j.get("materials", [])
    prims0 = meshes[0]["primitives"][0] if meshes else {}
    uv = acc_floats(j, b, prims0["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in prims0.get("attributes", {}) else []
    pos = acc_floats(j, b, prims0["attributes"]["POSITION"]) if prims0 else []
    xs = [p[0] for p in pos]
    ys = [p[1] for p in pos]
    zs = [p[2] for p in pos]
    mat0 = mats[0] if mats else {}
    pbr = mat0.get("pbrMetallicRoughness", {})
    bct = pbr.get("baseColorTexture", {}).get("index")
    emt = mat0.get("emissiveTexture", {}).get("index")
    tex = j.get("textures", [])
    return {
        "file": os.path.basename(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "kb": round(len(data) / 1024.0, 1),
        "tris": tris, "verts": verts, "primitives": prims, "meshes": len(meshes),
        "nodes": len(j.get("nodes", [])),
        "materials": len(mats),
        "material_names": [m.get("name", "") for m in mats],
        "images": len(imgs),
        "image_detail": imgs,
        "img_bytes": sum(i["bytes"] for i in imgs),
        "tex_px": sum(i["w"] * i["h"] for i in imgs),
        "raw_rgba_mb": round(sum(i["w"] * i["h"] for i in imgs) * 4 / 1e6, 3),
        "max_res_px": max([max(i["w"], i["h"]) for i in imgs] or [0]),
        "draw_calls": prims,
        "double_sided": bool(mat0.get("doubleSided", False)),
        "emissive": bool(emt is not None),
        "emissive_factor": mat0.get("emissiveFactor"),
        "emissive_tex_equals_base_tex": bool(
            emt is not None and bct is not None and tex[emt].get("source") == tex[bct].get("source")
            if tex else False),
        "base_texture_source": tex[bct].get("source") if tex and bct is not None else None,
        "emissive_texture_source": tex[emt].get("source") if tex and emt is not None else None,
        "metallic": pbr.get("metallicFactor"), "roughness": pbr.get("roughnessFactor"),
        "uv_min": [round(min(u[0] for u in uv), 6), round(min(u[1] for u in uv), 6)] if uv else None,
        "uv_max": [round(max(u[0] for u in uv), 6), round(max(u[1] for u in uv), 6)] if uv else None,
        "uv_loops": len(uv),
        "bounds": {"x": [round(min(xs), 4), round(max(xs), 4)],
                   "y": [round(min(ys), 4), round(max(ys), 4)],
                   "z": [round(min(zs), 4), round(max(zs), 4)]},
        "_uv": uv,
    }


def classify(name, budgets):
    for cls, b in budgets.items():
        if re.search(b["match"], name):
            return cls, b
    return None, None


def gate(stats):
    cls, b = classify(os.path.splitext(stats["file"])[0], BUDGETS)
    if b is None:
        return {"class": cls, "ok": False, "violations": ["no budget class"]}
    v = []
    if stats["tris"] > b["maxTris"]:
        v.append("tris %d>%d" % (stats["tris"], b["maxTris"]))
    if stats["verts"] > b["maxVerts"]:
        v.append("verts %d>%d" % (stats["verts"], b["maxVerts"]))
    if stats["kb"] > b["maxKB"]:
        v.append("kb %.0f>%d" % (stats["kb"], b["maxKB"]))
    if stats["max_res_px"] > b["maxResPx"]:
        v.append("res %d>%d" % (stats["max_res_px"], b["maxResPx"]))
    if stats["materials"] > b["maxMats"]:
        v.append("mats %d>%d" % (stats["materials"], b["maxMats"]))
    if stats["raw_rgba_mb"] > b["maxImgMB"]:
        v.append("tex %.2f>%.1f" % (stats["raw_rgba_mb"], b["maxImgMB"]))
    # A3 contract gates from docs/GDD/12-art-pipeline.md:567,273
    if stats["draw_calls"] > 2:
        v.append("draw %d>2" % stats["draw_calls"])
    if stats["materials"] != 1:
        v.append("materials %d!=1" % stats["materials"])
    if stats["material_names"] != ["sign_panel"]:
        v.append("material name %s != sign_panel" % stats["material_names"])
    if not stats["emissive"]:
        v.append("no emissiveTexture")
    if not stats["emissive_tex_equals_base_tex"]:
        v.append("emissive map is not the atlas page")
    if stats["double_sided"]:
        v.append("doubleSided true (closed solids should cull)")
    if stats["images"] != 1 or stats["max_res_px"] != 2048:
        v.append("atlas page not single 2048^2")
    return {"class": cls, "ok": not v, "violations": v}


def manifest_rects(manifest):
    """GLB TEXCOORD_0 is glTF top-left-origin UV (V flipped vs Blender) — compare
    the accessor against the manifest's `gltf_uv` rects, not the Blender `uv`."""
    rects = []
    for e in manifest["entries"]:
        for lang in ("zh", "en"):
            rects.append((e["id"] + ":" + lang, e[lang]["gltf_uv"]))
    for k, h in manifest["hardware"].items():
        rects.append(("hw:" + k, h["gltf_uv"]))
    return rects


def uv_audit(stats, manifest):
    rects = manifest_rects(manifest)
    uv = stats.pop("_uv")
    eps = 2e-5
    inside = 0
    counts = {}
    for u, v in uv:
        cands = []
        for name, (u0, v0, u1, v1) in rects:
            if u0 - eps <= u <= u1 + eps and v0 - eps <= v <= v1 + eps:
                # rects tile the page edge-to-edge; a loop sitting on a shared edge belongs
                # to the rect whose centre it is nearest to in normalised rect coordinates
                du = abs(u - (u0 + u1) * 0.5) / max(1e-9, (u1 - u0) * 0.5)
                dv = abs(v - (v0 + v1) * 0.5) / max(1e-9, (v1 - v0) * 0.5)
                cands.append((du * du + dv * dv, name))
        if cands:
            hit = min(cands)[1]
            inside += 1
            counts[hit] = counts.get(hit, 0) + 1
    return {
        "loops": len(uv),
        "loops_inside_manifest_rects": inside,
        "all_inside": inside == len(uv),
        "hits": counts,
        "face_rect_hits": {k: v for k, v in counts.items() if k.startswith(("district_", "storm_"))},
    }


def before_baseline():
    """Measure the status quo from the runtime source, not from memory."""
    p = os.path.join(REPO, "src/world/districts.js")
    src = open(p, encoding="utf-8").read()
    lines = src.splitlines()

    def line_of(pat):
        for i, l in enumerate(lines, 1):
            if re.search(pat, l):
                return i
        return None

    m = re.search(r"export const FRONTAGES = \[(.*?)\n\];", src, re.S)
    block = m.group(1) if m else ""
    frontages = re.findall(r"name:'([^']+)'", block)
    mw = re.search(r"canvas\.width = side \? (\d+) : (\d+)", src)
    mh = re.search(r"canvas\.height = (\d+)", src)
    mfront = re.search(r"PlaneGeometry\(([\d.]+),([\d.]+)\)", src)
    mblade = re.search(r"PlaneGeometry\(([\d.]+),([\d.]+)\)", src[src.find("const side = signMaterial"):])
    side_w, front_w = int(mw.group(1)), int(mw.group(2))
    ch = int(mh.group(1))
    n = len(frontages)
    tex_front = n * front_w * ch
    tex_side = n * side_w * ch
    raw_bytes = (tex_front + tex_side) * 4
    return {
        "schema": "rsb.signs_audit.before.v1",
        "source": "src/world/districts.js (runtime canvas signs, 1.4.0)",
        "evidence": {
            "file": "src/world/districts.js",
            "FRONTAGES_line": line_of(r"export const FRONTAGES"),
            "signMaterial_line": line_of(r"function signMaterial"),
            "canvas_width_line": line_of(r"canvas\.width = side"),
            "canvas_height_line": line_of(r"canvas\.height"),
            "front_plane_line": line_of(r"PlaneGeometry\(7\.831"),
            "side_blade_line": line_of(r"const blade = new THREE\.Mesh"),
        },
        "frontages": frontages,
        "frontage_count": n,
        "front_canvas_px": [front_w, ch],
        "side_canvas_px": [side_w, ch],
        "front_plane_m": [float(mfront.group(1)), float(mfront.group(2))] if mfront else None,
        "side_blade_m": [float(mblade.group(1)), float(mblade.group(2))] if mblade else None,
        "sign_textures": 2 * n,
        "sign_materials": 2 * n,
        "sign_meshes_draw_calls": 3 * n,
        "material_type": "MeshBasicMaterial (unlit, no emissive, no atlas)",
        "raw_rgba_bytes": raw_bytes,
        "raw_rgba_mb": round(raw_bytes / 1e6, 3),
        "texel_count": tex_front + tex_side,
        "glb_bytes": 0,
        "language_switch": "canvas rebuilt per building in JS; zh/en needs a code change + texture rebuild (m12 §3.4 line 270-271)",
        "emissive": False,
        "atlas": False,
    }


def main():
    manifest = json.load(open(os.path.join(ATLAS, "signs_atlas_manifest.json"), encoding="utf-8"))
    before = before_baseline()
    json.dump(before, open(os.path.join(AUD, "before.json"), "w"), ensure_ascii=False, indent=1)

    after = {
        "schema": "rsb.signs_audit.after.v1",
        "atlas": {
            "file": manifest["page"]["file"],
            "width": manifest["page"]["width"], "height": manifest["page"]["height"],
            "png_bytes": manifest["page"]["png_bytes"],
            "raw_rgba_bytes": manifest["page"]["raw_rgba_bytes"],
            "bc7_bytes": manifest["page"]["bc7_bytes"],
            "sha256": manifest["page"]["sha256"],
            "entries": len(manifest["entries"]),
            "hardware_swatches": len(manifest["hardware"]),
        },
        "assets": {}, "gates": {},
    }
    lines = []
    all_ok = True
    lines.append("A3 SIGNS AUDIT — before (runtime canvas) vs after (atlas + GLB)")
    lines.append("before: %d frontages -> %d canvas textures, %d materials, %d meshes/draws, %.3f MB raw RGBA, 0 GLB, unlit" % (
        before["frontage_count"], before["sign_textures"], before["sign_materials"],
        before["sign_meshes_draw_calls"], before["raw_rgba_mb"]))
    for f in GLBS:
        st = glb_stats(os.path.join(OUT, f))
        uva = uv_audit(st, manifest)
        st["uv_audit"] = uva
        g = gate(st)
        after["assets"][f] = st
        after["gates"][f] = g
        all_ok = all_ok and g["ok"]
        lines.append("%-18s %-11s tris=%6d verts=%6d KB=%6.1f draws=%d mats=%d(%s) img=%dx%d rawRGBA=%.2fMB png=%d emissive=%s sameMap=%s doubleSided=%s uvInside=%s -> %s %s" % (
            f, g["class"], st["tris"], st["verts"], st["kb"], st["draw_calls"], st["materials"],
            st["material_names"][0], st["image_detail"][0]["w"], st["image_detail"][0]["h"],
            st["raw_rgba_mb"], st["img_bytes"], st["emissive"], st["emissive_tex_equals_base_tex"],
            st["double_sided"], uva["all_inside"], "PASS" if g["ok"] else "FAIL",
            "; ".join(g["violations"])))
    # zh/en switch proof: compare sign_panel vs sign_panel_en buffer views
    da, ja, ba = read_glb(os.path.join(OUT, "sign_panel.glb"))
    db, jb, bb = read_glb(os.path.join(OUT, "sign_panel_en.glb"))
    diffs = [i for i in range(min(len(ba), len(bb))) if ba[i] != bb[i]]
    uv_acc = [i for i, a in enumerate(ja["accessors"]) if a["type"] == "VEC2"]
    bvs = ja["bufferViews"]
    diff_bvs = sorted({k for k, bv in enumerate(bvs)
                       if any(bv.get("byteOffset", 0) <= d < bv.get("byteOffset", 0) + bv["byteLength"] for d in diffs)})
    switch = {
        "sign_panel_vs_sign_panel_en": {
            "same_binary_length": len(ba) == len(bb),
            "file_sizes": [len(da), len(db)],
            "differing_bytes": len(diffs),
            "differing_bufferViews": diff_bvs,
            "uv_accessor_bufferViews": [ja["accessors"][i]["bufferView"] for i in uv_acc],
            "only_uv_changed": diff_bvs == [ja["accessors"][i]["bufferView"] for i in uv_acc],
            "index_identical": None,
        }
    }
    idx_a = [i for i, a in enumerate(ja["accessors"]) if a["type"] == "SCALAR"]
    ib = ja["accessors"][idx_a[0]]["bufferView"]
    switch["sign_panel_vs_sign_panel_en"]["index_identical"] = not any(
        bvs[ib].get("byteOffset", 0) <= d < bvs[ib].get("byteOffset", 0) + bvs[ib]["byteLength"] for d in diffs)
    after["zh_en_switch"] = switch
    lines.append("zh/en switch: differ_bytes=%d only_uv_changed=%s index_identical=%s (0 reload proof)" % (
        switch["sign_panel_vs_sign_panel_en"]["differing_bytes"],
        switch["sign_panel_vs_sign_panel_en"]["only_uv_changed"],
        switch["sign_panel_vs_sign_panel_en"]["index_identical"]))
    lines.append("OVERALL %s" % ("PASS" if all_ok else "FAIL"))
    json.dump(after, open(os.path.join(AUD, "after.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(AUD, "audit_summary.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
