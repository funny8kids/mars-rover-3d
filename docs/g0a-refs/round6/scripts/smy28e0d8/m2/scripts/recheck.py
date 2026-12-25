# Refresh snapshot of all <member>/out/*.glb, audit new/changed candidates with visual_audit.py
# and rebuild data/after_compare.md. Only reads other members' out files; writes under m2/.
import os, sys, json, glob, shutil, hashlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
M2 = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(M2, "..", "..", ".."))
D = os.path.join(M2, "data")
AG = os.path.join(D, "after")
GLB = os.path.join(D, "after_glb")
os.makedirs(AG, exist_ok=True); os.makedirs(GLB, exist_ok=True)
assets = set(l.strip() for l in open(os.path.join(D, "assets.txt")))
snapf = os.path.join(D, "after_snapshot.json")
snap = json.load(open(snapf)) if os.path.exists(snapf) else {}

cur = {}
for p in sorted(glob.glob(os.path.join(M2, "..", "*", "out", "*.glb"))):
    a = os.path.basename(p)[:-4]
    if a not in assets:
        continue
    cur[a] = (p, hashlib.sha256(open(p, "rb").read()).hexdigest()[:16], os.path.getmtime(p))

todo = []
for a, (p, h, mt) in sorted(cur.items()):
    if a not in snap or snap[a]["sha16"] != h:
        shutil.copyfile(p, os.path.join(GLB, a + ".glb"))
        snap[a] = {"member": p.split(os.sep)[-3], "src": p, "sha16": h,
                   "bytes": os.path.getsize(p), "mtime": mt}
        todo.append(a)
json.dump(snap, open(snapf, "w"), indent=1)
print("new/changed to audit:", len(todo), todo)

if todo:
    env = dict(os.environ, RSB_REPO=REPO, RSB_ASSET_DIR=GLB, RSB_DATA_DIR=AG,
               PYTHONHASHSEED="0", RSB_M2=M2)
    chunks = [todo[i::4] for i in range(4)]
    procs = []
    for i, ch in enumerate(chunks):
        if not ch:
            continue
        log = open(os.path.join(M2, "logs", "recheck_%d.log" % i), "w")
        procs.append((subprocess.Popen(
            [os.path.join(REPO, ".scratch/blender/squashfs-root/AppRun"), "--background",
             "--python", os.path.join(HERE, "visual_audit.py"), "--"] + ch,
            env=env, stdout=log, stderr=subprocess.STDOUT), log))
    for pr, log in procs:
        pr.wait(); log.close()

# rebuild comparison
rows = ["| asset | member | tris b→a | bnd | nm | deg | inc | inv | copl 可见面积/总 b→a (m²) | float | gap | inter | axis | rightE | zmin,zmax b→a | obj/mat 丢失 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
detail = {}
def load(p):
    return json.load(open(p)) if os.path.exists(p) else None
for a in sorted(snap):
    b = load(os.path.join(D, "audit_%s.json" % a))
    af = load(os.path.join(AG, "audit_%s.json" % a))
    if not b or not af:
        continue
    bt, at = b["totals"], af["totals"]
    bn = set(o["name"] for o in b["objects"]); an = set(o["name"] for o in af["objects"])
    bm = set(m["name"] for m in b["materials"]); am = set(m["name"] for m in af["materials"])
    rows.append(
        f"| {a} | {snap[a]['member']} | {bt['tris']}→{at['tris']} | {bt['boundary_edges']}→{at['boundary_edges']} | "
        f"{bt['nonmanifold_edges']}→{at['nonmanifold_edges']} | {bt['degenerate_faces']}→{at['degenerate_faces']} | "
        f"{bt['inconsistent_edges']}→{at['inconsistent_edges']} | {bt['inverted_closed_shells']}→{at['inverted_closed_shells']} | "
        f"{b.get('coplanar_visible_area',0):.2f}/{b['coplanar_area_total']:.2f}→{af.get('coplanar_visible_area',0):.2f}/{af['coplanar_area_total']:.2f} | "
        f"{b['n_floating']}→{af['n_floating']} | {b['n_loose_gap']}→{af['n_loose_gap']} | "
        f"{b['n_intersecting_object_pairs']}→{af['n_intersecting_object_pairs']} | "
        f"{bt['axis_aligned_area_frac']:.2f}→{at['axis_aligned_area_frac']:.2f} | {bt['right_edges']}→{at['right_edges']} | "
        f"{b['ground']['zmin']:.2f},{b['ground']['zmax']:.2f}→{af['ground']['zmin']:.2f},{af['ground']['zmax']:.2f} | "
        f"-{len(bn-an)}o/-{len(bm-am)}m +{len(an-bn)}o/+{len(am-bm)}m |")
    flags = []
    if af["n_floating"] > 0: flags.append("float=%d" % af["n_floating"])
    if at["degenerate_faces"] > 0: flags.append("deg=%d" % at["degenerate_faces"])
    if at["inverted_closed_shells"] > 0: flags.append("inv=%d" % at["inverted_closed_shells"])
    if at["inconsistent_edges"] > 0: flags.append("inc=%d" % at["inconsistent_edges"])
    if at["nonmanifold_edges"] > bt["nonmanifold_edges"]: flags.append("nm↑")
    if at["boundary_edges"] > bt["boundary_edges"]: flags.append("bnd↑")
    bv = b.get("coplanar_visible_area", 0); av = af.get("coplanar_visible_area", 0)
    if av > bv + 0.05:
        flags.append("copl可见↑%.2f" % av)
    if av > 1.0: flags.append("copl可见=%.1fm²" % av)
    if b["totals"]["tris"] != af["totals"]["tris"]:
        flags.append("tris%+d" % (af["totals"]["tris"] - bt["tris"]))
    if len(bn - an) or len(bm - am): flags.append("lost %do/%dm" % (len(bn - an), len(bm - am)))
    detail[a] = "; ".join(flags) if flags else "clean"
open(os.path.join(D, "after_compare.md"), "w").write("\n".join(rows) + "\n")
print("compared", len(snap), "assets")
for a in sorted(detail):
    print("%-18s %-4s %s" % (a, snap[a]["member"], detail[a]))
# save verdict json
json.dump({"snapshot": snap, "verdict": detail}, open(os.path.join(D, "after_verdict.json"), "w"), indent=1)
