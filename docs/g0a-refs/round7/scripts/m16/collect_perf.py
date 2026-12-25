#!/usr/bin/env python3
"""collect_perf.py — measure sibling member GLBs and assemble the Round 7 performance model.

Reads whatever exists in  ../m{1..9}/out/<name>.glb  (never fails when files are absent),
writes  audits/perf_measured.json  and  audits/perf_measured.md .
Draw model follows m15's actual megacity.js strategy:
  * static content (landmarks, holo-ads kit, maglev stations) is baked and merged by
    material signature -> 1 draw per distinct signature (texture-bearing materials are
    unique per GLB: mega_windows / mega_ads),
  * maglev_span x38, maglev_pylon x19, airship_a x2, airship_b x2 -> InstancedMesh per
    material of the node -> 1 draw per material of the node.
Deterministic (no timestamps).
"""
import json, os, sys, struct
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from make_plan import read_glb_bboxes, REPO  # noqa: E402

ASSETS = [("mega_spire", "m1"), ("mega_arcology_a", "m2"), ("mega_arcology_b", "m3"),
          ("mega_skyline", "m4"), ("mega_maglev", "m5"), ("mega_holo_ads", "m6"),
          ("mega_airships", "m7"), ("mega_gate", "m8"), ("mega_refinery", "m9")]
LIMITS = dict(tris=25000, verts=30000, kb=3072, res=1024, mats=10, imgMB=6.0)
TEX_KEYS = ("baseColorTexture", "emissiveTexture", "normalTexture", "metallicRoughnessTexture",
            "occlusionTexture", "clearcoatTexture", "transmissionTexture")

def node_prim_stats(path):
    data = open(path, "rb").read()
    clen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + clen].decode("utf8"))
    acc = j.get("accessors", [])
    meshes = j.get("meshes", []); nodes = j.get("nodes", [])
    mats = j.get("materials", [])
    mat_names = [m.get("name", "") for m in mats]
    tex_mats = set()
    for i, m in enumerate(mats):
        tex = any(k in m for k in ("normalTexture", "occlusionTexture", "emissiveTexture"))
        pbr = m.get("pbrMetallicRoughness", {})
        tex = tex or ("baseColorTexture" in pbr) or ("metallicRoughnessTexture" in pbr)
        if tex: tex_mats.add(mat_names[i])
    m_prims = []; m_tris = []; m_mats = []
    for m in meshes:
        p = 0; t = 0; ms = set()
        for pr in m.get("primitives", []):
            p += 1
            if "indices" in pr: t += acc[pr["indices"]]["count"] // 3
            elif "attributes" in pr and "POSITION" in pr["attributes"]:
                t += acc[pr["attributes"]["POSITION"]]["count"] // 3
            if "material" in pr and pr["material"] < len(mat_names):
                ms.add(mat_names[pr["material"]])
        m_prims.append(p); m_tris.append(t); m_mats.append(sorted(ms))
    children = [[] for _ in nodes]
    for i, n in enumerate(nodes):
        for c in n.get("children", []): children[i].append(c)
    memo = {}
    def sub(i):
        if i in memo: return memo[i]
        p = 0; t = 0; ms = set()
        if "mesh" in nodes[i]:
            mi = nodes[i]["mesh"]
            p += m_prims[mi]; t += m_tris[mi]; ms |= set(m_mats[mi])
        for c in children[i]:
            cp, ct, cm = sub(c); p += cp; t += ct; ms |= cm
        memo[i] = (p, t, ms); return memo[i]
    out = {}
    for i, n in enumerate(nodes):
        nm = n.get("name")
        if not nm: continue
        p, t, ms = sub(i)
        if p: out[nm] = dict(prims=p, tris=t, mats=sorted(ms), direct=("mesh" in n))
    return dict(total_prims=sum(m_prims), total_tris=sum(m_tris), nodes=out,
                mats=mat_names, tex_mats=sorted(tex_mats), n_images=len(j.get("images", [])),
                n_meshes=len(meshes))

def glb_quick_stats(path):
    data = open(path, "rb").read()
    clen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + clen].decode("utf8"))
    acc = j.get("accessors", [])
    tris = verts = 0
    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p: tris += acc[p["indices"]]["count"] // 3
            elif pos is not None: tris += acc[pos]["count"] // 3
            if pos is not None: verts += acc[pos]["count"]
    bvs = j.get("bufferViews", []); boff = 20 + clen + 8
    imgs = []
    for im in j.get("images", []):
        w = h = 0
        if "bufferView" in im:
            v = bvs[im["bufferView"]]
            b = data[boff + v.get("byteOffset", 0): boff + v.get("byteOffset", 0) + v["byteLength"]]
            if b[:8] == b"\x89PNG\r\n\x1a\n": w, h = struct.unpack(">II", b[16:24])
            elif b[:2] == b"\xff\xd8":
                i = 2
                while i < len(b) - 9:
                    if b[i] != 0xFF: i += 1; continue
                    mk = b[i + 1]
                    if mk in (0xC0, 0xC1, 0xC2): h, w = struct.unpack(">HH", b[i + 5:i + 9]); break
                    i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
        imgs.append((w, h))
    return dict(bytes=len(data), kb=round(len(data) / 1024.0, 1), tris=tris, verts=verts,
                mats=[m.get("name", "") for m in j.get("materials", [])],
                n_mats=len(j.get("materials", [])), images=len(imgs),
                maxRes=max([max(w, h) for w, h in imgs] + [0]),
                imgMB=round(sum(w * h for w, h in imgs) * 4 / 1e6, 2),
                nodeNames=[n.get("name", "") for n in j.get("nodes", [])])

def find_glbs():
    out = {}
    base = os.path.dirname(HOME)
    for name, mem in ASSETS:
        p = os.path.join(base, mem, "out", name + ".glb")
        if os.path.isfile(p): out[name] = p
    return out

def main():
    plan = json.load(open(os.path.join(HOME, "out", "megacity_plan.json"), encoding="utf8"))
    cnt = Counter((i["asset"], i["node"]) for i in plan["instances"])
    found = find_glbs()
    assets = {}
    for name, mem in ASSETS:
        p = found.get(name)
        if not p:
            assets[name] = dict(member=mem, status="pending", path=None)
            continue
        try:
            st = glb_quick_stats(p)
            ns = node_prim_stats(p)
            bb = read_glb_bboxes(p)
            mn = [min(v["min"][k] for v in bb.values()) for k in range(3)] if bb else [0, 0, 0]
            mx = [max(v["max"][k] for v in bb.values()) for k in range(3)] if bb else [0, 0, 0]
            st.update(status="measured", path=os.path.relpath(p, REPO), member=mem,
                      prims=ns["total_prims"], node_stats=ns["nodes"],
                      tex_mats=ns["tex_mats"],
                      bbox_min=[round(v, 2) for v in mn], bbox_max=[round(v, 2) for v in mx],
                      size=[round(mx[k] - mn[k], 2) for k in range(3)])
            viol = []
            if st["tris"] > LIMITS["tris"]: viol.append("tris>%d" % LIMITS["tris"])
            if st["verts"] > LIMITS["verts"]: viol.append("verts>%d" % LIMITS["verts"])
            if st["kb"] > LIMITS["kb"]: viol.append("kb>%d" % LIMITS["kb"])
            if st["n_mats"] > LIMITS["mats"]: viol.append("mats>%d" % LIMITS["mats"])
            if st["maxRes"] > LIMITS["res"]: viol.append("res>%d" % LIMITS["res"])
            if st["imgMB"] > LIMITS["imgMB"]: viol.append("imgMB>%.0f" % LIMITS["imgMB"])
            st["budget_ok"] = not viol; st["violations"] = viol
            assets[name] = st
        except Exception as e:  # noqa: BLE001
            assets[name] = dict(member=mem, status="error", error=str(e), path=p)

    # ── per-placement rows (scene tris) + naive/cloned draw columns ──
    def node_info(asset, node):
        a = assets.get(asset)
        if not a or a.get("status") != "measured": return None
        ns = a["node_stats"]
        if node is not None and node in ns: return ns[node]
        # landmark / root fallback: whole GLB
        ms = sorted(set(m for v in ns.values() for m in v["mats"]))
        return dict(prims=a["prims"], tris=a["tris"], mats=ms)
    rows = []
    missing = []
    for (asset, node), n in sorted(cnt.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        info = node_info(asset, node)
        if info is None:
            missing.append(asset)
            rows.append(dict(asset=asset, node=node, instances=n, prims=None, tris=None)); continue
        grp = next((i["group"] for i in plan["instances"] if i["asset"] == asset), "?")
        rows.append(dict(asset=asset, node=node, group=grp, instances=n, prims=info["prims"], tris=info["tris"],
                         mats=info["mats"], tris_scene=n * info["tris"], draws_cloned=n * info["prims"],
                         draws_all_instanced=info["prims"]))

    # ── m15 draw model: static merge by material signature + instanced kits ──
    static_sigs = set()
    static_sources = {}
    def sig_of(asset, mat):
        a = assets.get(asset)
        return mat + ("@" + asset if (a and mat in a.get("tex_mats", [])) else "")
    def add_static_mats(asset, mats, why):
        for m in mats:
            s = sig_of(asset, m)
            static_sigs.add(s)
            static_sources.setdefault(s, set()).add(why)
    measured_any = any(a.get("status") == "measured" for a in assets.values())
    for name in ("mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_skyline", "mega_gate", "mega_refinery"):
        a = assets.get(name)
        if a and a.get("status") == "measured":
            add_static_mats(name, sorted(set(m for v in a["node_stats"].values() for m in v["mats"])), "landmark")
    ads = assets.get("mega_holo_ads")
    if ads and ads.get("status") == "measured":
        for nd in ("billboard_a", "billboard_b", "billboard_c", "neon_arch", "light_pylon"):
            if nd in ads["node_stats"]: add_static_mats("mega_holo_ads", ads["node_stats"][nd]["mats"], "ads")
    mg = assets.get("mega_maglev")
    inst_draws = {}
    if mg and mg.get("status") == "measured":
        if "maglev_station" in mg["node_stats"]:
            add_static_mats("mega_maglev", mg["node_stats"]["maglev_station"]["mats"], "station")
        for nd in ("maglev_span", "maglev_pylon"):
            inst_draws[nd] = len(mg["node_stats"].get(nd, {}).get("mats", []))
    air = assets.get("mega_airships")
    if air and air.get("status") == "measured":
        for nd in ("airship_a", "airship_b"):
            inst_draws[nd] = len(air["node_stats"].get(nd, {}).get("mats", []))
    static_draws = len(static_sigs)
    inst_total = sum(inst_draws.values())
    draws_m15_total = static_draws + inst_total

    tot_resident = sum(r.get("tris_scene", 0) for r in rows)
    tot_inst = sum(r["instances"] for r in rows)
    tot_draw_cloned = sum(r.get("draws_cloned", 0) for r in rows)
    # visible-estimate: skyline ring ~30% in frustum; rest ~55% average facing
    vis = 0.0
    for r in rows:
        if r.get("tris_scene") is None: continue
        frac = 0.30 if r["asset"] == "mega_skyline" else (0.5 if r["group"] in ("giant", "prop", "airship") else 0.5)
        vis += r["tris_scene"] * frac
    summary = dict(
        measured_assets=sum(1 for a in assets.values() if a.get("status") == "measured"),
        pending_assets=[k for k, a in assets.items() if a.get("status") != "measured"],
        instances_total=tot_inst, primitives_if_cloned=tot_draw_cloned,
        static_material_signatures=static_draws, static_batches=sorted(static_sigs),
        instanced_draws=inst_draws, instanced_draws_total=inst_total,
        draws_m15_total=draws_m15_total,
        draws_if_all_cloned=tot_draw_cloned,
        resident_tris_all_loaded=tot_resident,
        visible_tris_estimate=round(vis),
        new_draw_budget=80, resident_tris_budget=320000,
        draws_ok=draws_m15_total <= 80, tris_ok_resident=tot_resident <= 320000,
        vram_glb_mb=round(sum(a.get("bytes", 0) for a in assets.values() if a.get("status") == "measured") / 1e6, 2),
        vram_tex_mb=round(sum(a.get("imgMB", 0) for a in assets.values() if a.get("status") == "measured") * 4 / 3, 2),
    )
    data = dict(schema="rsb.perf_measured/v2", limits=LIMITS, assets=assets, scene_rows=rows,
                draw_model=dict(strategy="m15 megacity.js: static merged by material signature + InstancedMesh per material for span/pylon/airship_a/airship_b",
                                static_sigs={k: sorted(v) for k, v in static_sources.items()},
                                instanced_draws=inst_draws),
                summary=summary, plan_counts=plan["counts"])
    os.makedirs(os.path.join(HOME, "audits"), exist_ok=True)
    with open(os.path.join(HOME, "audits", "perf_measured.json"), "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1); f.write("\n")

    # ── markdown ──
    md = []
    md.append("### Measured GLB inventory (%d / 9 present)\n" % summary["measured_assets"])
    md.append("| asset | member | status | tris | verts | KB | mats | img | maxRes px | texMB | prims | bbox W×D×H m | budget |")
    md.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for name, mem in ASSETS:
        a = assets[name]
        if a.get("status") != "measured":
            md.append("| %s | %s | %s | – | – | – | – | – | – | – | – | – | – |" % (name, mem, a.get("status")))
            continue
        md.append("| %s | %s | measured | %d | %d | %.0f | %d | %d | %d | %.1f | %d | %.0f×%.0f×%.0f | %s |" % (
            name, mem, a["tris"], a["verts"], a["kb"], a["n_mats"], a["images"], a["maxRes"], a["imgMB"],
            a["prims"], a["size"][0], a["size"][2], a["size"][1],
            "PASS" if a["budget_ok"] else "FAIL: " + "; ".join(a["violations"])))
    md.append("")
    md.append("### Scene assembly — m15 standard plan (98 instances)\n")
    md.append("| asset | node | n | prims/node | tris/node | tris × n | draws if cloned |")
    md.append("|---|---|---:|---:|---:|---:|---:|")
    for r in rows:
        if r.get("prims") is None:
            md.append("| %s | %s | %d | pending | – | – | – |" % (r["asset"], r["node"], r["instances"]))
            continue
        md.append("| %s | %s | %d | %d | %d | %d | %d |" % (
            r["asset"], r["node"], r["instances"], r["prims"], r["tris"], r["tris_scene"], r["draws_cloned"]))
    md.append("")
    md.append("**m15 draw model (from megacity.js source):** static material batches **%d** %s + instanced kit draws %s = **%d draws** "
              "(budget 80 → %s). If everything were cloned without merging: %d draws." % (
                  static_draws, ("[" + ", ".join(sorted(static_sigs)) + "]") if static_sigs else "",
                  ("[" + ", ".join("%s:%d" % kv for kv in sorted(inst_draws.items())) + "]") if inst_draws else "[]",
                  draws_m15_total, "OK" if draws_m15_total <= 80 else "OVER", tot_draw_cloned))
    md.append("")
    md.append("**Triangles (measured assets only):** resident **%d** / 320 000 → %s · visible estimate (skyline ×0.30, other ×0.5) **%d**." % (
        tot_resident, "OK" if tot_resident <= 320000 else "OVER", summary["visible_tris_estimate"]))
    md.append("")
    md.append("**Dynamic modules (spec ceilings):** neon_life ≤12 draws / ≤30k tris; neon_weather ≤6 draws / ≤6k tris; sky dome 1 draw; "
              "post adds ~8–14 fullscreen quads; no new shadow casters (m15 sets castShadow=false on every megacity mesh).")
    md.append("")
    md.append("**VRAM (measured only):** GLB bytes **%.2f MB** · textures uncompressed RGBA incl. mips **%.2f MB**." % (
        summary["vram_glb_mb"], summary["vram_tex_mb"]))
    with open(os.path.join(HOME, "audits", "perf_measured.md"), "w", encoding="utf8") as f:
        f.write("\n".join(md) + "\n")
    print("wrote audits/perf_measured.json + .md  (measured %d/9, resident tris %d, m15 draws %d (static %d + inst %d), cloned %d, pending %s)" % (
        summary["measured_assets"], tot_resident, draws_m15_total, static_draws, inst_total, tot_draw_cloned,
        ",".join(summary["pending_assets"]) or "-"))
    return 0

if __name__ == "__main__":
    sys.exit(main())
