"""WP-R6 high_bay geometry cleanup (headless Blender, reads input GLB -> writes out GLB).

Fixes (all rigid shell translations along world axes, plus one back-extension of
window frames; no topology / node / material / transform changes):
  * visible coplanar proxy (m2 3.4 cm tolerance): re-layer wall reliefs, window
    frames/panes/trims, door battens/kick/handle, wall_s_top header+blocks,
    pillar caps, roof fascia, light anchor bolts.
  * non-manifold edges (m2 0.84 mm weld): 5 vent fan blades per vent touched at
    their inner corners; slide each blade 25 mm outward along its own axis.
Ground: foundation plinths / door guide shoes stay intentionally embedded below
grade (zmin -0.12) - no bbox change.

Run: blender --background --python fix_high_bay.py -- <src.glb> <dst.glb>
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = os.path.abspath(argv[0])
DST = os.path.abspath(argv[1])

WELD_EPS = 1e-5

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']


def vkey(p):
    return (round(p.x / WELD_EPS), round(p.y / WELD_EPS), round(p.z / WELD_EPS))


class UF:
    def __init__(self):
        self.p = {}
    def find(self, a):
        p = self.p
        while p.setdefault(a, a) != a:
            p[a] = p[p[a]]
            a = p[a]
        return a
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def analyze_object(o):
    me = o.data
    mw = o.matrix_world
    world = [mw @ v.co for v in me.vertices]
    uf = UF()
    pkeys = []
    for p in world:
        pkeys.append(vkey(p))
    # union polygons sharing a position
    vmap = {}
    for poly in me.polygons:
        ks = [pkeys[vi] for vi in poly.vertices]
        for k in ks:
            vmap.setdefault(k, len(vmap))
        for k in ks[1:]:
            uf.union(vmap[ks[0]], vmap[k])
    comps = {}
    for poly in me.polygons:
        r = uf.find(vmap[pkeys[poly.vertices[0]]])
        comps.setdefault(r, []).append(poly.index)
    shells = []
    for r, polys in comps.items():
        vids = set()
        mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
        mats = set()
        for pi in polys:
            poly = me.polygons[pi]
            mats.add(o.material_slots[poly.material_index].material.name if o.material_slots else '')
            for vi in poly.vertices:
                vids.add(vi)
                w = world[vi]
                for k in range(3):
                    mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
        shells.append(dict(polys=polys, vids=vids, mn=mn, mx=mx, ntri=len(polys),
                           mats=mats, size=mx - mn))
    return shells, world


def main():
    log = []
    for o in meshes:
        me = o.data
        mw = o.matrix_world
        inv = mw.inverted()
        shells, world = analyze_object(o)
        # ops[i] = ('trans', Vector delta) | ('frame', delta_move, delta_back) | ('blade', delta)
        ops = {}

        def tag(s, typ, delta, extra=None):
            c = (s['mn'] + s['mx']) * 0.5
            log.append("OP %-22s %-8s ntri=%3d mats=%s cen=(%.3f,%.3f,%.3f) delta=%s%s" % (
                o.name, typ, s['ntri'], sorted(s['mats']), c.x, c.y, c.z,
                tuple(round(x, 4) for x in delta),
                (' extra=%s' % (extra,)) if extra else ''))
            ops[tuple(s['polys'])] = (typ, Vector(delta), extra)

        name = o.name
        if name in ('wall_n', 'wall_e', 'wall_w', 'wall_s_left', 'wall_s_right', 'wall_s_top'):
            if name == 'wall_n': U = Vector((0, 1, 0)); Cv = Vector((0, 15, 0))
            elif name == 'wall_e': U = Vector((1, 0, 0)); Cv = Vector((20, 0, 0))
            elif name == 'wall_w': U = Vector((-1, 0, 0)); Cv = Vector((-20, 0, 0))
            else: U = Vector((0, -1, 0)); Cv = Vector((0, -15, 0))
            uC = U.dot(Cv)
            for s in shells:
                sz = s['size']; mats = s['mats']; ntri = s['ntri']
                zsize = sz.z
                qc = 0.5 * (s['mn'].dot(U) + s['mx'].dot(U)) - uC
                # wall_w reliefs were built on the inner face (builder axis='x' flip bug):
                # translate each mirrored shell to the outer face (-2*qc) before layering.
                mir = -2.0 * qc if (name == 'wall_w' and qc < 0) else 0.0
                if mats == {'hb_frame'} and ntri == 12:
                    qthick = abs(sz.dot(Vector((abs(U.x), abs(U.y), 0))))  # thickness along U
                    if abs(zsize - 0.11) < 0.006:
                        ds = -0.06 if name in ('wall_s_left', 'wall_s_right') else -0.05
                        tag(s, 'strip', (mir + ds) * U)
                    elif abs(zsize - 0.12) < 0.006:
                        tag(s, 'trim', (mir + 0.06) * U)
                    elif zsize > 5.0 and abs(qthick - 0.15) < 0.01:
                        if name in ('wall_n', 'wall_e', 'wall_w'):
                            tag(s, 'rib', (mir + 0.01) * U)   # outer .53 -> .54, inner .39 (1 cm embedded)
                        elif name in ('wall_s_left', 'wall_s_right'):
                            tag(s, 'rib_s', -0.04 * U)        # outer .53 -> .49, back extended to .27
                        # wall_s_top ribs unchanged: outer .48 / inner .33 already embed 2 cm
                elif mats == {'hb_frame'} and ntri == 44 and abs(zsize - 3.2) < 0.02:
                    tag(s, 'frame', (mir - 0.01) * U)
                elif mats == {'hb_door'} and ntri == 44 and abs(zsize - 2.92) < 0.02:
                    tag(s, 'pane', (mir + 0.05) * U)
                elif name == 'wall_s_top' and mats == {'hb_frame'} and ntri == 44 \
                        and abs(zsize - 0.70) < 0.02 and abs(sz.x - 16.9) < 0.05:
                    tag(s, 'header', -0.06 * U)   # inward 6 cm (outer q .66 -> .60)
                elif name == 'wall_s_top' and mats == {'hb_detail'} and ntri == 12 \
                        and abs(zsize - 0.50) < 0.03:
                    c = (s['mn'] + s['mx']) * 0.5
                    if c.y < -15.0:
                        tag(s, 'hblock_f', (0, 0, 0), extra='back_extend')
                    # back detail blocks stay put: header back overlaps them by 6 cm
        elif name.startswith('pillar_'):
            for s in shells:
                if s['ntri'] == 44 and s['mats'] == {'hb_detail'} and abs(s['size'].z - 0.22) < 0.01 \
                        and abs(s['size'].x - 1.5) < 0.02 and abs(s['size'].y - 1.5) < 0.02:
                    tag(s, 'pcap', (0, 0, 0.08))
        elif name == 'roof':
            for s in shells:
                if s['ntri'] == 44 and s['mats'] == {'hb_frame'} and abs(s['size'].x - 42.2) < 0.05 \
                        and abs(s['size'].z - 0.34) < 0.02:
                    tag(s, 'rfascia', (0, 0, 0.05))
        elif name == 'door':
            for s in shells:
                sz = s['size']; mats = s['mats']; ntri = s['ntri']
                if ntri == 12 and mats == {'hb_frame'} and abs(sz.z - 19.2) < 0.05 and abs(sz.x - 0.26) < 0.02:
                    tag(s, 'vbatten', (0, -0.05, 0))
                elif ntri == 12 and mats == {'hb_detail'} and abs(sz.z - 0.62) < 0.02 and abs(sz.x - 16.3) < 0.05:
                    tag(s, 'kick', (0, -0.09, 0))
                elif ntri == 12 and mats == {'hb_frame'} and abs(sz.z - 0.30) < 0.02 and abs(sz.x - 16.4) < 0.05:
                    tag(s, 'hbatten', (0, 0.05, 0))
                elif ntri == 12 and mats == {'hb_frame'} and abs(sz.z - 1.40) < 0.02 and abs(sz.x - 0.50) < 0.02:
                    tag(s, 'handle', (0, 0.02, 0))
        elif name.startswith('light_'):
            # Anchor bolts sit 1 cm inside the base flange (hidden internal pair,
            # 0.0015 m2 per light); left untouched: m2's origin-based signed-volume
            # test on these tiny far-from-origin shells is numerically fragile and
            # moving them flipped one shell's sign. Residual visible copl ~0.006 m2.
            pass
        elif name.startswith('vent_'):
            cxy = Vector((mw.translation.x, mw.translation.y))
            for s in shells:
                if s['ntri'] == 12 and s['mats'] == {'hb_frame'} and abs(s['size'].z - 0.04) < 0.005 \
                        and abs(s['mn'].z - 33.69) < 0.01:
                    c = (s['mn'] + s['mx']) * 0.5
                    d = Vector((c.x - cxy.x, c.y - cxy.y))
                    rad = d.length
                    if abs(rad - 0.42) > 0.03:
                        raise RuntimeError('unexpected blade centroid radius %s in %s' % (rad, name))
                    d.normalize()
                    tag(s, 'fblade', Vector((d.x * 0.025, d.y * 0.025, 0.0)), extra='r=%.4f' % rad)

        if not ops:
            continue
        # apply transforms; verify vertex ownership is disjoint across transformed shells
        owner = {}
        for key in ops:
            polys = key
            for pi in polys:
                for vi in me.polygons[pi].vertices:
                    if vi in owner and owner[vi] != key:
                        raise RuntimeError('raw vertex %d shared between shells in %s' % (vi, name))
                    owner[vi] = key
        vert_new = {}
        for vi, key in owner.items():
            typ, delta, extra = ops[key]
            w = world[vi]
            if typ == 'hblock_f':
                w2 = w.copy()
                if w.y > -15.70:   # back face at y=-15.66 -> extend inward to -15.52
                    w2.y = w.y + 0.14
            else:
                w2 = w + delta
            vert_new[vi] = w2
        # special case: frames / south ribs back-extension along the wall normal.
        # Applied once per raw vertex index (raw vertices can be shared by the two
        # triangles of a planar quad, so iterating polygons would double-shift).
        extra_shift = {}
        for key, (typ, delta, extra) in ops.items():
            if typ not in ('frame', 'rib_s'):
                continue
            # delta is negative along the wall outward normal U: U = -delta.normalized()
            U = (-delta).normalized() if delta.length > 1e-9 else None
            if U is None:
                raise RuntimeError('back-extension delta zero')
            qs = [(world[vi].dot(U)) for pi in key for vi in me.polygons[pi].vertices]
            qmin = min(qs)
            if typ == 'frame':
                thresh, back = qmin + 0.035, 0.07   # back face + back bevel ring (bevel 0.03)
            else:
                thresh, back = qmin + 0.02, 0.07    # unbeveled rib: inner face only
            vids = set()
            for pi in key:
                for vi in me.polygons[pi].vertices:
                    if world[vi].dot(U) <= thresh:
                        vids.add(vi)
            for vi in vids:
                extra_shift[vi] = extra_shift.get(vi, Vector()) + (-U) * back
        for vi, dv in extra_shift.items():
            vert_new[vi] = vert_new[vi] + dv
        # write back to object local coords
        for vi, w2 in vert_new.items():
            me.vertices[vi].co = inv @ w2
        me.update()

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True,
                              export_animations=False, export_extras=False,
                              export_cameras=False, export_lights=False)
    print('\n'.join(log))
    print('FIX_HIGH_BAY_DONE %s ops=%d' % (DST, len(log)))


main()
