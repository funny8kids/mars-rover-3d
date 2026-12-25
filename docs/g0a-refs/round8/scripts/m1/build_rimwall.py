#!/usr/bin/env python3
"""Blender builder for mega_rimwall.glb (m1 / R8).

Run:
  .scratch/blender/squashfs-root/AppRun --background --python scripts/build_rimwall.py
  (or with `-- /abs/path/out.glb`)

Creates two nodes `rimwall_a` and `rimwall_b` (two straight-chord plateau-city wall
modules), each geometry centred on its own origin (base ground y=0, +Y up, +Z inward
toward the pit), spread apart by G.OFFSET_B so the multi-node kit does not overlap.
The coordinator extracts each node by name and zeroes its translation.
"""
import bpy, os, sys, math, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import rimwall_geo as G

OUT_DEFAULT = os.path.normpath(os.path.join(HERE, '..', 'out', 'mega_rimwall.glb'))
TEX_PATH = os.path.join(HERE, 'tex', 'mega_windows.png')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else OUT_DEFAULT

# shared R7 palette (10 materials; no mega_ads / mega_glass)
PBR = {
    'mega_dark':  ((0.015, 0.016, 0.022), 0.35, 0.55),
    'mega_steel': ((0.075, 0.085, 0.110), 0.85, 0.32),
    'mega_hull':  ((0.160, 0.170, 0.200), 0.25, 0.68),
    'mega_rust':  ((0.210, 0.100, 0.055), 0.40, 0.80),
    'mega_trim':  ((0.300, 0.320, 0.360), 0.70, 0.40),
}
EMIT = {
    'neon_cyan':    ((0.05, 0.92, 1.00), 5.0),
    'neon_magenta': ((1.00, 0.08, 0.62), 5.0),
    'neon_amber':   ((1.00, 0.42, 0.05), 4.5),
    'neon_red':     ((1.00, 0.05, 0.03), 6.0),
}
WIN_BASE = (0.010, 0.012, 0.018)
WIN_EMIT_STRENGTH = 2.6


def make_materials():
    mats = {}
    for name in G.MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = True          # -> glTF doubleSided:false (closed shells)
        nt = m.node_tree
        b = nt.nodes.get('Principled BSDF')
        def setin(k, v):
            if k in b.inputs:
                b.inputs[k].default_value = v
        if name in PBR:
            col, met, rough = PBR[name]
            setin('Base Color', (*col, 1.0))
            setin('Metallic', met)
            setin('Roughness', rough)
            m.diffuse_color = (*col, 1.0)
        elif name in EMIT:
            col, st = EMIT[name]
            setin('Base Color', (0.010, 0.012, 0.016, 1.0))
            setin('Metallic', 0.0)
            setin('Roughness', 0.42)
            setin('Emission Color', (*col, 1.0))
            setin('Emission Strength', st)
            m.diffuse_color = (*col, 1.0)
        elif name == 'mega_windows':
            setin('Base Color', (*WIN_BASE, 1.0))
            setin('Metallic', 0.15)
            setin('Roughness', 0.55)
            img = bpy.data.images.load(TEX_PATH)
            img.name = 'mega_windows_atlas'
            img.colorspace_settings.name = 'sRGB'
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img
            tex.interpolation = 'Linear'
            tex.extension = 'REPEAT'
            tex.location = (-420, 220)
            nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
            setin('Emission Strength', WIN_EMIT_STRENGTH)
            m.diffuse_color = (*WIN_BASE, 1.0)
        else:
            raise ValueError(name)
        mats[name] = m
    return mats


def tag_hash(tag):
    h = 0
    for i, ch in enumerate(tag):
        h = (h * 131 + ord(ch) * (i + 3)) % 1000003
    return h


def build_mesh_object(mb, mats, location=(0.0, 0.0, 0.0)):
    me = bpy.data.meshes.new(mb.name)
    me.from_pydata(mb.verts, [], mb.faces)
    me.update()
    used = [n for n in G.MATS if n in set(G.MATS[i] for i in mb.fmat)]
    slot = {}
    for i, mn in enumerate(used):
        me.materials.append(mats[mn])
        slot[mn] = i
    assert len(me.polygons) == len(mb.faces)
    for i, p in enumerate(me.polygons):
        p.material_index = slot[G.MATS[mb.fmat[i]]]
        p.use_smooth = bool(mb.fsmooth[i])
    me.update()
    # UV: planar box projection in metres; S=64 for mega_windows, 24 otherwise; per-tag offset
    uv = me.uv_layers.new(name='UVMap')
    uvd = uv.data
    verts = mb.verts
    for i, p in enumerate(me.polygons):
        mat = G.MATS[mb.fmat[i]]
        S = 64.0 if mat == 'mega_windows' else 24.0
        h = tag_hash(mb.ftag[i])
        off_u = (h % 53) / 53.0
        off_v = ((h // 53) % 37) / 37.0
        n = p.normal
        if abs(n.z) < 0.85:
            tx, ty = -n.y, n.x
            L = math.hypot(tx, ty)
            if L < 1e-9:
                tx, ty, L = 1.0, 0.0, 1.0
            tx /= L; ty /= L
            for li in p.loop_indices:
                v = verts[me.loops[li].vertex_index]
                uvd[li].uv = ((v[0] * tx + v[1] * ty) / S + off_u, v[2] / S + off_v)
        else:
            for li in p.loop_indices:
                v = verts[me.loops[li].vertex_index]
                uvd[li].uv = (v[0] / S + off_u, v[1] / S + off_v)
    ob = bpy.data.objects.new(mb.name, me)
    ob.location = location
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main():
    t0 = time.time()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if not os.path.exists(TEX_PATH):
        raise SystemExit('missing texture %s — run make_window_tex.py first' % TEX_PATH)
    a, va = G.build_module('a')
    b, vb = G.build_module('b')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    oa = build_mesh_object(a, mats, location=(0.0, 0.0, 0.0))
    ob = build_mesh_object(b, mats, location=(G.OFFSET_B, 0.0, 0.0))
    bpy.context.view_layer.update()

    for mb, ob_ in ((a, oa), (b, ob)):
        tris = sum(len(p.vertices) - 2 for p in ob_.data.polygons)
        verts = len(ob_.data.vertices)
        mats_used = [s.material.name for s in ob_.material_slots]
        print('OBJECT %-12s verts=%5d tris=%5d parts=%d mats=%s loc=%s' % (
            ob_.name, verts, tris, mb.parts, ','.join(mats_used), tuple(ob_.location)))
    total_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (oa, ob))
    print('TOTAL tris=%d verts(pre-export)=%d materials=%d' % (
        total_tris, len(a.verts) + len(b.verts), len(mats)))

    if os.path.exists(OUT):
        os.remove(OUT)
    bpy.ops.object.select_all(action='DESELECT')
    oa.select_set(True); ob.select_set(True)
    bpy.context.view_layer.objects.active = oa
    rc = bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True,
                                   export_yup=True, export_apply=True, export_cameras=False,
                                   export_lights=False, export_extras=False)
    size = os.path.getsize(OUT) if os.path.exists(OUT) else -1
    print('EXPORTED %s bytes=%d rc=%s' % (OUT, size, sorted(rc) if hasattr(rc, '__iter__') else rc))
    if size <= 0:
        raise SystemExit('export failed')
    print('BUILD_DONE %.2fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
