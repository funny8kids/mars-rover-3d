#!/usr/bin/env python3
"""test_a3.py — self-tests / regression for the A3 signage package (rc=0 on pass).

Covers: atlas page geometry + determinism, manifest<->source parity, GLB contract
(1 mesh / 1 primitive / 1 material `sign_panel` / 1 page / emissive==base map /
doubleSided false), budget gates, UV-to-atlas-rect coverage, face orientation,
zh->en UV-only switch, and preview gates (700x860, non-blank, night clip<=0.5%).

Run: python3 test_a3.py   (cwd = this directory)
"""
import hashlib
import json
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ATLAS = os.path.join(HERE, "atlas")
OUT = os.path.join(HERE, "out")
PREV = os.path.join(HERE, "previews")
AUD = os.path.join(HERE, "audit")

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print("%s %-58s %s" % ("PASS" if cond else "FAIL", name, detail))


def read_glb(path):
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack("<III", data[:12])
    clen, ctype = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    off = 20 + clen
    blen, btype = struct.unpack("<II", data[off:off + 8])
    return data, j, data[off + 8:off + 8 + blen]


CT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def acc(j, b, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    fmt, size = CT[a["componentType"]]
    n = NC[a["type"]]
    stride = bv.get("byteStride") or size * n
    base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    out = []
    for i in range(a["count"]):
        v = struct.unpack_from("<" + fmt * n, b, base + i * stride)
        out.append(v[0] if n == 1 else v)
    return out


def main():
    man = json.load(open(os.path.join(ATLAS, "signs_atlas_manifest.json"), encoding="utf-8"))
    page = man["page"]

    # ── 1. atlas page ──────────────────────────────────────────────────────────
    png = os.path.join(ATLAS, page["file"])
    raw = open(png, "rb").read()
    w, h = struct.unpack(">II", raw[16:24])
    check("atlas_png_2048x2048", (w, h) == (2048, 2048), "%dx%d" % (w, h))
    check("atlas_png_rgb8", raw[24] == 8 and raw[25] == 2, "bitdepth=%d colortype=%d" % (raw[24], raw[25]))
    check("atlas_sha256_matches_manifest", hashlib.sha256(raw).hexdigest() == page["sha256"], page["sha256"][:16])
    check("atlas_png_bytes_recorded", len(raw) == page["png_bytes"], "%d bytes" % len(raw))
    check("atlas_bc7_equiv_4MB", page["bc7_bytes"] == 2048 * 2048, "%d" % page["bc7_bytes"])

    entries = man["entries"]
    dist = [e for e in entries if e["family"] == "district"]
    storm = [e for e in entries if e["family"] == "storm"]
    check("entries_6_district_3_storm", len(dist) == 6 and len(storm) == 3, "%d + %d" % (len(dist), len(storm)))
    check("storm_levels_1_2_3", [e["level"] for e in storm] == [1, 2, 3])

    # manifest <-> runtime FRONTAGES parity
    djs = open(os.path.join(REPO, "src/world/districts.js"), encoding="utf-8").read()
    block = re.search(r"export const FRONTAGES = \[(.*?)\n\];", djs, re.S).group(1)
    frags = re.findall(r"name:'([^']+)'.*?label:'([^']+)'.*?sub:'([^']+)'.*?color:'(#[0-9a-f]+)'", block)
    check("frontages_parsed_6", len(frags) == 6, str([f[0] for f in frags]))
    for i, (name, label, sub, color) in enumerate(frags):
        e = dist[i]
        check("district_%d_matches_FRONTAGES" % i,
              e["id"] == "district_" + name and e["label_en"] == label and e["label_zh"] == sub
              and e["accent"].lower() == color.lower(),
              "%s/%s/%s/%s" % (name, label, sub, color))
    for e in dist:
        check("district_%s_matches_runtime_slot" % e["id"], e["panel_m"] == [7.831, 1.069],
              str(e["panel_m"]))
    for e in storm:
        check("storm_%s_panel_1.2x0.6" % e["id"], e["panel_m"] == [1.2, 0.6])

    # rect layout: inside page, non-overlapping, full coverage, zh/en same size V offset only
    rects = []
    for e in entries:
        for lang in ("zh", "en"):
            x, y, ww, hh = e[lang]["rect_px"]
            u0, v0, u1, v1 = e[lang]["uv"]
            gu0, gv0, gu1, gv1 = e[lang]["gltf_uv"]
            ok_uv = (abs(u0 - x / 2048) < 1e-6 and abs(v0 - (1 - (y + hh) / 2048)) < 1e-6
                     and abs(u1 - (x + ww) / 2048) < 1e-6 and abs(v1 - (1 - y / 2048)) < 1e-6)
            ok_g = (abs(gu0 - x / 2048) < 1e-6 and abs(gv0 - y / 2048) < 1e-6
                    and abs(gu1 - (x + ww) / 2048) < 1e-6 and abs(gv1 - (y + hh) / 2048) < 1e-6)
            check("rect_%s_%s_uv_consistent" % (e["id"], lang), ok_uv and ok_g)
            check("rect_%s_%s_inside" % (e["id"], lang), 0 <= x and 0 <= y and x + ww <= 2048 and y + hh <= 2048)
            rects.append((e["id"] + ":" + lang, (x, y, ww, hh)))
        zh, en = e["zh"]["rect_px"], e["en"]["rect_px"]
        check("strip_%s_zh_en_same_size_v_offset" % e["id"],
              zh[2:] == en[2:] and en[0] == zh[0] and en[1] == zh[1] + zh[3],
              "%s -> %s" % (zh, en))
    for k, hw in man["hardware"].items():
        x, y, ww, hh = hw["rect_px"]
        check("hw_%s_inside" % k, 0 <= x and 0 <= y and x + ww <= 2048 and y + hh <= 2048)
        check("hw_%s_emissive_dark" % k, max(hw["avg_srgb"]) <= 120, str(hw["avg_srgb"]))
        rects.append(("hw:" + k, (x, y, ww, hh)))
    area = sum(r[1][2] * r[1][3] for r in rects)
    check("atlas_rects_tile_full_page_no_gap", area == 2048 * 2048, "area=%d" % area)
    overlap = False
    for i in range(len(rects)):
        for k in range(i + 1, len(rects)):
            x1, y1, w1, h1 = rects[i][1]
            x2, y2, w2, h2 = rects[k][1]
            if x1 < x2 + w2 and x2 < x1 + w1 and y1 < y2 + h2 and y2 < y1 + h1:
                overlap = True
                print("  overlap:", rects[i][0], rects[k][0])
    check("atlas_rects_no_overlap", not overlap)

    # atlas determinism: rebuilding the page reproduces byte-identical output
    subprocess.run([sys.executable, os.path.join(HERE, "build_sign_atlas.py")],
                   cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    check("atlas_rebuild_deterministic",
          hashlib.sha256(open(png, "rb").read()).hexdigest() == page["sha256"])

    # ── 2. GLB contract ────────────────────────────────────────────────────────
    budgets = json.load(open(os.path.join(HERE, "budgets_a3.json")))
    expected_face = {
        "sign_panel.glb": {"district_cargo:zh": 4},
        "sign_panel_en.glb": {"district_cargo:en": 4},
        "storm_panel.glb": {"storm_l3:zh": 4},
        "signs_kit.glb": {**{("district_%s:zh" % n): 4 for n in
                             ("cargo", "ice", "farm", "hab", "arcade", "atrium")},
                          **{("storm_l%d:zh" % l): 4 for l in (1, 2, 3)}},
    }
    glow = [("district_%s:%s" % (n, l)) for n in ("cargo", "ice", "farm", "hab", "arcade", "atrium")
            for l in ("zh", "en")] + [("storm_l%d:%s" % (k, l)) for k in (1, 2, 3) for l in ("zh", "en")]
    glow_rects = {}
    for e in entries:
        for lang in ("zh", "en"):
            glow_rects[e["id"] + ":" + lang] = e[lang]["gltf_uv"]
    hw_rects = {("hw:" + k): v["gltf_uv"] for k, v in man["hardware"].items()}
    all_rects = {**glow_rects, **hw_rects}

    for fn in ("sign_panel.glb", "sign_panel_en.glb", "storm_panel.glb", "signs_kit.glb"):
        p = os.path.join(OUT, fn)
        check("glb_exists_" + fn, os.path.isfile(p) and os.path.getsize(p) > 0)
        data, j, b = read_glb(p)
        meshes = j.get("meshes", [])
        prims = [pr for m in meshes for pr in m["primitives"]]
        check(fn + "_one_mesh_one_primitive", len(meshes) == 1 and len(prims) == 1)
        check(fn + "_one_material_sign_panel",
              len(j["materials"]) == 1 and j["materials"][0].get("name") == "sign_panel")
        m0 = j["materials"][0]
        check(fn + "_doubleSided_false", not bool(m0.get("doubleSided", False)))
        tex = j["textures"]
        bct = m0["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        emt = m0["emissiveTexture"]["index"]
        check(fn + "_emissive_is_same_atlas_image", tex[bct]["source"] == tex[emt]["source"] == 0)
        check(fn + "_one_2048_png", len(j["images"]) == 1)
        # image dims
        bv = j["bufferViews"][j["images"][0]["bufferView"]]
        blob = b[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        iw, ih = struct.unpack(">II", blob[16:24])
        check(fn + "_image_2048x2048_png", (iw, ih) == (2048, 2048) and blob[:8] == b"\x89PNG\r\n\x1a\n")
        # stats vs budget
        accs = j["accessors"]
        tris = sum(accs[pr["indices"]]["count"] // 3 for pr in prims)
        verts = sum(accs[pr["attributes"]["POSITION"]]["count"] for pr in prims)
        cls = "sign_kit" if fn == "signs_kit.glb" else "sign_prefab"
        bud = budgets[cls]
        kb = len(data) / 1024.0
        check(fn + "_within_budget", tris <= bud["maxTris"] and verts <= bud["maxVerts"] and kb <= bud["maxKB"]
              and len(m0) <= 10,
              "tris=%d verts=%d KB=%.1f" % (tris, verts, kb))
        # UV coverage vs manifest gltf_uv
        uv = acc(j, b, prims[0]["attributes"]["TEXCOORD_0"])
        pos = acc(j, b, prims[0]["attributes"]["POSITION"])
        nor = acc(j, b, prims[0]["attributes"]["NORMAL"])
        idx = acc(j, b, prims[0]["indices"])
        hits = {}
        bad = 0
        eps = 2e-5
        for u, v in uv:
            cands = []
            for name, (u0, v0, u1, v1) in all_rects.items():
                if u0 - eps <= u <= u1 + eps and v0 - eps <= v <= v1 + eps:
                    du = abs(u - (u0 + u1) / 2) / ((u1 - u0) / 2)
                    dv = abs(v - (v0 + v1) / 2) / ((v1 - v0) / 2)
                    cands.append((du * du + dv * dv, name))
            if cands:
                n = min(cands)[1]
                hits[n] = hits.get(n, 0) + 1
            else:
                bad += 1
        check(fn + "_all_loops_inside_manifest_rects", bad == 0, "bad=%d of %d" % (bad, len(uv)))
        face_hits = {k: v for k, v in hits.items() if not k.startswith("hw:")}
        check(fn + "_face_hits_expected", face_hits == expected_face[fn], str(face_hits))
        check(fn + "_uv_01_range", all(0 <= u <= 1 and 0 <= v <= 1 for u, v in uv))
        check(fn + "_no_nan", all(all(x == x for x in p) for p in pos + nor + uv))
        # normals unit length within 1e-3
        unit = all(abs((x * x + y * y + z * z) ** 0.5 - 1.0) < 2e-3 for x, y, z in nor)
        check(fn + "_normals_unit", unit)
        check(fn + "_indices_in_range", max(idx) < len(pos) and len(idx) % 3 == 0)
        # glTF axes: y up (Blender z), z = -Blender y -> the +Y face exports toward -Z
        xs = [p[0] for p in pos]
        ys = [p[1] for p in pos]
        zs = [p[2] for p in pos]
        check(fn + "_x_symmetric", abs(min(xs) + max(xs)) < 2e-3, "x=[%.3f,%.3f]" % (min(xs), max(xs)))
        # the face strip loops (the 4 corners of each lit face) must have normals pointing
        # glTF -Z (= Blender +Y, the repo convention) and sit at the authored height
        lab = []
        for u, v in uv:
            cands = []
            for name, (u0, v0, u1, v1) in all_rects.items():
                if u0 - eps <= u <= u1 + eps and v0 - eps <= v <= v1 + eps:
                    du = abs(u - (u0 + u1) / 2) / ((u1 - u0) / 2)
                    dv = abs(v - (v0 + v1) / 2) / ((v1 - v0) / 2)
                    cands.append((du * du + dv * dv, name))
            lab.append(min(cands)[1] if cands else None)
        face_ids = [i for i, l in enumerate(lab) if l in expected_face[fn]]
        fz = [nor[i][2] for i in face_ids]
        check(fn + "_face_normals_point_minus_Z", len(face_ids) == 4 * len(expected_face[fn]) and all(z < -0.99 for z in fz),
              "n=%d nz=[%.3f,%.3f]" % (len(face_ids), min(fz), max(fz)))
        if fn == "signs_kit.glb":
            centers = {"district_cargo:zh": 2.6975, "district_ice:zh": 4.0925, "district_farm:zh": 5.4875,
                       "district_hab:zh": 6.8825, "district_arcade:zh": 8.2775, "district_atrium:zh": 9.6725,
                       "storm_l1:zh": 1.28, "storm_l2:zh": 1.28, "storm_l3:zh": 1.28}
            bad = []
            for strip, cz in centers.items():
                ys_s = [pos[i][1] for i in face_ids if lab[i] == strip]
                if len(ys_s) != 4 or abs(sum(ys_s) / len(ys_s) - cz) > 2e-3:
                    bad.append((strip, round(sum(ys_s) / len(ys_s), 4) if ys_s else None, cz))
            check(fn + "_9_face_strips_at_authored_row_centres", not bad, str(bad))
        else:
            fy = [pos[i][1] for i in face_ids]
            face_half = 0.30 if fn == "storm_panel.glb" else 0.5345
            check(fn + "_face_vertical_centred_on_origin",
                  abs(min(fy) + face_half) < 2e-3 and abs(max(fy) - face_half) < 2e-3,
                  "face y=[%.4f,%.4f] (strips=%d)" % (min(fy), max(fy), len(expected_face[fn])))
        if fn == "signs_kit.glb":
            check(fn + "_kit_stands_on_z0", min(ys) >= -1e-4, "gltf y(up)=[%.3f,%.3f]" % (min(ys), max(ys)))
        else:
            # wall-mounted prefab: origin on the wall plane (glTF z max = 0) and the body centred on z
            check(fn + "_origin_on_wall_plane", abs(max(zs)) < 1e-4 and min(zs) < -0.2,
                  "gltf z=[%.3f,%.3f]" % (min(zs), max(zs)))

    # ── 3. zh -> en UV-only switch proof ───────────────────────────────────────
    da, ja, ba = read_glb(os.path.join(OUT, "sign_panel.glb"))
    db, jb, bb = read_glb(os.path.join(OUT, "sign_panel_en.glb"))
    check("switch_same_binary_length", len(ba) == len(bb), "%d vs %d" % (len(ba), len(bb)))
    pa, pb = ja["meshes"][0]["primitives"][0], jb["meshes"][0]["primitives"][0]
    for attr in ("POSITION", "NORMAL"):
        check("switch_%s_identical" % attr,
              acc(ja, ba, pa["attributes"][attr]) == acc(jb, bb, pb["attributes"][attr]))
    check("switch_indices_identical", acc(ja, ba, pa["indices"]) == acc(jb, bb, pb["indices"]))
    uva, uvb = acc(ja, ba, pa["attributes"]["TEXCOORD_0"]), acc(jb, bb, pb["attributes"]["TEXCOORD_0"])
    diffs = [(i, uva[i], uvb[i]) for i in range(len(uva)) if uva[i] != uvb[i]]
    check("switch_only_4_uv_loops_differ", len(diffs) == 4, "n=%d" % len(diffs))
    zh = [e for e in entries if e["id"] == "district_cargo"][0]["zh"]["gltf_uv"]
    en = [e for e in entries if e["id"] == "district_cargo"][0]["en"]["gltf_uv"]
    ok = True
    for i, a, b2 in diffs:
        if abs(a[0] - b2[0]) > 1e-7:
            ok = False
        if not (abs(a[1] - zh[1]) < 1e-4 or abs(a[1] - zh[3]) < 1e-4):
            ok = False
        if not (abs(b2[1] - en[1]) < 1e-4 or abs(b2[1] - en[3]) < 1e-4):
            ok = False
    check("switch_diff_is_V_offset_zh_to_en", ok, str([(i, round(a[1], 4), round(b2[1], 4)) for i, a, b2 in diffs]))

    # ── 4. audit artefacts + preview gates ─────────────────────────────────────
    for f in ("before.json", "after.json", "preview_checks.json", "repro_pair_sign_panel.txt"):
        check("audit_artifact_" + f, os.path.isfile(os.path.join(AUD, f)))
    aft = json.load(open(os.path.join(AUD, "after.json")))
    check("audit_after_overall_pass", all(g["ok"] for g in aft["gates"].values()),
          str({k: g["ok"] for k, g in aft["gates"].items()}))
    bef = json.load(open(os.path.join(AUD, "before.json")))
    check("audit_before_matches_source",
          bef["frontage_count"] == 6 and bef["sign_textures"] == 12 and bef["sign_meshes_draw_calls"] == 18
          and bef["sign_materials"] == 12 and abs(bef["raw_rgba_mb"] - 4.915) < 0.01)
    pv = json.load(open(os.path.join(AUD, "preview_checks.json")))
    g = pv["_gates"]
    check("previews_700x860", g["all_700x860"])
    check("previews_non_blank", g["all_non_blank"])
    check("previews_night_clip_le_0.5pct", g["night_clip_le_0_5"], "max=%.3f%%" % g["night_clip250_max_pct"])
    check("previews_face_orientation", g["orientation_ok"])
    check("previews_count_ge_2", sum(1 for k in pv if not k.startswith("_")) >= 2,
          "%d PNGs" % sum(1 for k in pv if not k.startswith("_")))
    repro = open(os.path.join(AUD, "repro_pair_sign_panel.txt")).read()
    check("glb_repro_pair_identical", "REPRO_PAIR_IDENTICAL" in repro)

    # ── 5. zero-notdef / zero-tofu glyph audit + report crops ───────────────────
    ga = json.load(open(os.path.join(ATLAS, "glyph_audit.json"), encoding="utf-8"))
    check("glyph_audit_zero_notdef", ga["zero_notdef"] is True)
    check("glyph_audit_no_missing_cmap", ga["missing"] == [], "missing=%d" % len(ga["missing"]))
    check("glyph_audit_no_notdef_bitmap_collisions", ga["notdef_collisions"] == [])
    check("glyph_audit_negative_probe_raises", ga["negative_probe_unassigned_codepoint_raises"] is True)
    gchars = {c["char"]: c for c in ga["chars"]}
    for ch, label in (("·", "middot"), ("0", "digit0"), ("4", "digit4"), (" ", "space"),
                      ("↗", "arrow"), ("◎", "ring")):
        ok = ch in gchars and (gchars[ch]["kind"] == "vector" or gchars[ch]["cmap_hit"])
        check("glyph_covered_" + label, ok, str(gchars.get(ch, {}).get("glyph_name")))
    for ch in "自动物流港冰矿提炼厂预内抵达红色警报":
        check("glyph_covered_cjk_" + ch, ch in gchars and gchars[ch]["cmap_hit"]
              and gchars[ch]["font"] == "DroidSansFallbackFull.ttf")
    check("glyph_vector_backups_in_dejavu", ga["vector_glyphs_backup_in_dejavu"] is True)
    mixed = {s["text"]: s for s in ga["strings"]}
    check("glyph_storm_l1_digits_use_latin_fallback",
          "4" in mixed["预计 40 分钟内抵达"]["fallback_chars"] and "0" in mixed["预计 40 分钟内抵达"]["fallback_chars"]
          and "Lato-Semibold.ttf" in mixed["预计 40 分钟内抵达"]["fonts"])
    check("glyph_subtitle_middot_uses_latin_fallback",
          "·" in mixed["货运 · 仓储 · 装卸"]["fallback_chars"])
    check("glyph_chinese_microlabel_uses_cjk_not_lato",
          "赤星基地 · 导视" in mixed and "DroidSansFallbackFull.ttf" in mixed["赤星基地 · 导视"]["fonts"]
          and "·" in mixed["赤星基地 · 导视"]["fallback_chars"])
    check("glyph_storm_top_zh_uses_cjk",
          "气象台 · 沙尘预警" in mixed and "DroidSansFallbackFull.ttf" in mixed["气象台 · 沙尘预警"]["fonts"])
    crops = json.load(open(os.path.join(AUD, "crops", "crops.json"), encoding="utf-8"))
    check("report_crops_exist", len(crops["crops"]) >= 3
          and all(os.path.isfile(os.path.join(AUD, "crops", c["file"])) for c in crops["crops"]),
          "%d crops" % len(crops["crops"]))

    fails = [r for r in RESULTS if not r[1]]
    print("\nSUMMARY checks=%d pass=%d fail=%d" % (len(RESULTS), len(RESULTS) - len(fails), len(fails)))
    if fails:
        for n, _, d in fails:
            print("  FAILED:", n, d)
        sys.exit(1)
    print("A3_TESTS_PASS")
    sys.exit(0)


if __name__ == "__main__":
    main()
