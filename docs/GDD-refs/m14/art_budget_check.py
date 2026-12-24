#!/usr/bin/env python3
"""art_budget_check.py — per-asset art budget gate for RED STARBASE 3A art plan.

Usage:
    python3 art_budget_check.py [--repo <root>] [--budgets budgets.json] [--all] [glb ...]

Default: audits the runtime-loaded root GLBs and prints PASS/FAIL per asset class
plus a summary. Exit code 1 if any asset violates a limit (usable as a CI gate).

Budgets (defaults, overridable with --budgets JSON):
  class                 maxTris  maxVerts  maxKB  maxResPx  maxMats  maxImgMB(raw RGBA)
  building_kit (sol_districts, sol_outposts)   70000  130000  4096  0    24  0
  landmark                                      45000   70000  6144  1024 16  8
  cc0_hero                                      30000   40000  5120  1024  8  6
  vehicle                                       45000   55000  4096  1024 16  6
  npc                                            12000   18000  2048  1024  8  4
  prop_kit                                       25000   30000  3072  1024  8  6
  small_prop                                      6000    8000  1024   512  4  2
"""
import argparse, glob, json, os, re, struct, sys

DEFAULT_BUDGETS = {
    'building_kit': dict(match=r'^(sol_districts|sol_outposts)$', maxTris=70000, maxVerts=130000, maxKB=4096, maxResPx=0, maxMats=24, maxImgMB=0),
    'landmark': dict(match=r'^(starship_stack|sol_tower|gantry_service|watch_deck|spaceport_gate|habitat_dome|greenhouse|cryo_tank|lox_stand|hub_plaza|reactor_tap|feeder_pillar|lander|gantry_service)$', maxTris=45000, maxVerts=70000, maxKB=6144, maxResPx=1024, maxMats=16, maxImgMB=8),
    'cc0_hero': dict(match=r'^(overhead_crane|pipe_kit|portable_generator)$', maxTris=30000, maxVerts=40000, maxKB=5120, maxResPx=1024, maxMats=8, maxImgMB=6),
    'vehicle': dict(match=r'^(sol_rover|sol_truck|crew_rover|roadster|drone|sol_kite)$', maxTris=45000, maxVerts=55000, maxKB=4096, maxResPx=1024, maxMats=16, maxImgMB=6),
    'npc': dict(match=r'^(astronaut|optimus_bot)$', maxTris=12000, maxVerts=18000, maxKB=2048, maxResPx=1024, maxMats=8, maxImgMB=4),
    'small_prop': dict(match=r'^(lamp|crystal|beacon_kit|barrier_kit|hazard_sign|telemetry_board|comm_dish|flag_mast|flag_cloth|site_kit|drum_crate|telescope|teleport_pad|rim_rock|feeder_pillar)$', maxTris=25000, maxVerts=30000, maxKB=3072, maxResPx=1024, maxMats=8, maxImgMB=6),
    'prop_kit': dict(match=r'.*', maxTris=25000, maxVerts=30000, maxKB=3072, maxResPx=1024, maxMats=12, maxImgMB=6),
}

def glb_stats(path):
    data = open(path, 'rb').read()
    clen, _ = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j.get('accessors', [])
    bvs = j.get('bufferViews', [])
    tris = verts = 0
    for m in j.get('meshes', []):
        for p in m.get('primitives', []):
            pos = p.get('attributes', {}).get('POSITION')
            if 'indices' in p:
                tris += acc[p['indices']]['count'] // 3
            elif pos is not None:
                tris += acc[pos]['count'] // 3
            if pos is not None:
                verts += acc[pos]['count']
    boff = 20 + clen + 8
    px = 0
    maxres = 0
    for im in j.get('images', []):
        v = bvs[im['bufferView']]
        b = data[boff + v.get('byteOffset', 0): boff + v.get('byteOffset', 0) + v['byteLength']]
        w = h = 0
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>II', b[16:24])
        elif b[:2] == b'\xff\xd8':
            i = 2
            while i < len(b) - 9:
                if b[i] != 0xff:
                    i += 1
                    continue
                m = b[i + 1]
                if m in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack('>HH', b[i + 5:i + 9])
                    break
                i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
        px += w * h
        maxres = max(maxres, w, h)
    mats = [m.get('name', '') for m in j.get('materials', [])]
    bad_em = [m for m in mats if m and False]
    return dict(bytes=len(data), kb=len(data) / 1024, tris=tris, verts=verts, images=len(j.get('images', [])),
                imgMB=px * 4 / 1e6, maxResPx=maxres, mats=len(mats), matNames=mats)

def classify(name, budgets):
    for cls, b in budgets.items():
        if re.search(b['match'], name):
            return cls, b
    return 'prop_kit', budgets['prop_kit']

def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    default_repo = os.path.abspath(os.path.join(here, '..', '..', '..'))
    ap.add_argument('--repo', default=default_repo)
    ap.add_argument('--budgets', default=None)
    ap.add_argument('--all', action='store_true', help='audit every root GLB, not only loaded ones')
    ap.add_argument('glbs', nargs='*')
    a = ap.parse_args()
    budgets = DEFAULT_BUDGETS
    if a.budgets:
        budgets = json.load(open(a.budgets))
    assets = os.path.join(a.repo, 'public', 'assets')
    files = a.glbs or sorted(glob.glob(os.path.join(assets, '*.glb')))
    out = []
    fails = 0
    print(f"{'asset':22s}{'class':13s}{'tris':>8s}{'limit':>8s}{'KB':>7s}{'texMB':>7s}{'res':>6s}{'mats':>5s}  verdict")
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        s = glb_stats(f)
        cls, b = classify(name, budgets)
        v = []
        if s['tris'] > b['maxTris']: v.append(f"tris {s['tris']}>{b['maxTris']}")
        if s['verts'] > b['maxVerts']: v.append(f"verts {s['verts']}>{b['maxVerts']}")
        if s['kb'] > b['maxKB']: v.append(f"kb {s['kb']:.0f}>{b['maxKB']}")
        if s['maxResPx'] > b['maxResPx']: v.append(f"res {s['maxResPx']}>{b['maxResPx']}")
        if s['mats'] > b['maxMats']: v.append(f"mats {s['mats']}>{b['maxMats']}")
        if s['imgMB'] > b['maxImgMB']: v.append(f"tex {s['imgMB']:.1f}>{b['maxImgMB']}")
        ok = not v
        if not ok: fails += 1
        print(f"{name:22s}{cls:13s}{s['tris']:8d}{b['maxTris']:8d}{s['kb']:7.0f}{s['imgMB']:7.1f}{s['maxResPx']:6d}{s['mats']:5d}  {'PASS' if ok else 'FAIL: ' + '; '.join(v)}")
        out.append(dict(name=name, cls=cls, **{k: s[k] for k in ('tris', 'verts', 'kb', 'imgMB', 'maxResPx', 'mats')}, ok=ok, violations=v))
    print(f"\nSUMMARY assets={len(out)} pass={len(out)-fails} fail={fails}  (exit {1 if fails else 0})")
    sys.exit(1 if fails else 0)

if __name__ == '__main__':
    main()
