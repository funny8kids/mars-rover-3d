#!/usr/bin/env python3
"""mega_arcology_a.glb builder (BLENDER side).

Run:
  .scratch/blender/squashfs-root/AppRun --background --python \
      .ultramath/smy2g33zh/m2/scripts/build_mega_arcology_a.py

Creates one closed-solid mesh object `arcology_assembly` at the origin (layout
center, base y=0 in glTF / z=0 in Blender), 10 shared-named materials, one
1024x1024 emissive `mega_windows` atlas, box/arc-length UVs for every loop,
auto-smooth normals (35 deg crease), and exports a GLB (Y-up).
"""
import os, sys, math, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import arc_geo as G

import bpy, bmesh
from mathutils import Vector

OUT_DIR = os.path.normpath(os.path.join(HERE, '..', 'out'))
TEX_PATH = os.path.join(OUT_DIR, 'tex', 'mega_windows.png')
GLB_PATH = os.path.join(OUT_DIR, 'mega_arcology_a.glb')

# shared palette values from the round-7 iron rules
PBR = {
    'mega_dark':  ((0.015, 0.016, 0.022), 0.35, 0.55),
    'mega_steel': ((0.075, 0.085, 0.110), 0.85, 0.32),
    'mega_hull':  ((0.160, 0.170, 0.200), 0.25, 0.68),
    'mega_rust':  ((0.210, 0.100, 0.055), 0.40, 0.80),
    'mega_glass': ((0.010, 0.020, 0.045), 0.10, 0.12),
    'mega_trim':  ((0.300, 0.320, 0.360), 0.70, 0.40),
}
EMIT = {
    'neon_cyan':  ((0.05, 0.92, 1.00), 5.0),
    'neon_amber': ((1.00, 0.42, 0.05), 4.5),
    'neon_red':   ((1.00, 0.05, 0.03), 6.0),
}
WIN_BASE = (0.008, 0.009, 0.013)
WIN_EMIT_STRENGTH = 2.6


def make_materials():
    mats = []
    for name in G.MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = True            # -> glTF doubleSided: false (closed solids)
        nt = m.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        if name in PBR:
            base, met, rough = PBR[name]
            bsdf.inputs['Base Color'].default_value = (base[0], base[1], base[2], 1.0)
            bsdf.inputs['Metallic'].default_value = met
            bsdf.inputs['Roughness'].default_value = rough
        elif name in EMIT:
            col, st = EMIT[name]
            bsdf.inputs['Base Color'].default_value = (0.010, 0.012, 0.018, 1.0)
            bsdf.inputs['Metallic'].default_value = 0.0
            bsdf.inputs['Roughness'].default_value = 0.45
            bsdf.inputs['Emission Color'].default_value = (col[0], col[1], col[2], 1.0)
            bsdf.inputs['Emission Strength'].default_value = st
        elif name == 'mega_windows':
            bsdf.inputs['Base Color'].default_value = (WIN_BASE[0], WIN_BASE[1], WIN_BASE[2], 1.0)
            bsdf.inputs['Metallic'].default_value = 0.15
            bsdf.inputs['Roughness'].default_value = 0.55
            img = bpy.data.images.load(TEX_PATH)
            img.name = 'mega_windows_atlas'
            img.colorspace_settings.name = 'sRGB'
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img
            tex.interpolation = 'Linear'
            tex.extension = 'REPEAT'
            tex.location = (-420, 220)
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
            bsdf.inputs['Emission Strength'].default_value = WIN_EMIT_STRENGTH
        else:
            raise ValueError(name)
        mats.append(m)
    return mats


def tag_hash(tag):
    h = 0
    for i, ch in enumerate(tag):
        h = (h * 131 + ord(ch) * (i + 3)) % 1000003
    return h


def build_mesh(mb, mats):
    me = bpy.data.meshes.new('arcology_assembly')
    me.from_pydata(mb.verts, [], mb.faces)
    me.update()
    for m in mats:
        me.materials.append(m)
    n_poly = len(me.polygons)
    assert n_poly == len(mb.faces)
    max_angle = math.radians(35.0)

    # per-polygon material / smooth flag
    for i, p in enumerate(me.polygons):
        p.material_index = mb.fmat[i]
        p.use_smooth = (mb.fsmooth[i] != 'flat')
    me.update()

    # UVs: box projection for floors, arc-length/tangent projection for walls
    uv = me.uv_layers.new(name='UVMap')
    verts = mb.verts
    uvs = uv.data
    for i, p in enumerate(me.polygons):
        mat = G.MATS[mb.fmat[i]]
        S = 64.0 if mat == 'mega_windows' else 24.0
        h = tag_hash(mb.ftag[i])
        off_u = (h % 53) / 53.0
        off_v = (h % 37) / 37.0
        n = p.normal
        if abs(n.z) < 0.85:
            tx, ty = -n.y, n.x
            L = math.hypot(tx, ty)
            if L < 1e-9:
                tx, ty, L = 1.0, 0.0, 1.0
            tx /= L; ty /= L
            for li in p.loop_indices:
                v = verts[me.loops[li].vertex_index]
                uvs[li].uv = ((v[0] * tx + v[1] * ty) / S + off_u, v[2] / S + off_v)
        else:
            for li in p.loop_indices:
                v = verts[me.loops[li].vertex_index]
                uvs[li].uv = (v[0] / S + off_u, v[1] / S + off_v)

    # crease edges: 'auto' parts smooth except edges with face angle > 35 deg;
    # 'organic' parts fully smooth; 'flat' faces stay flat (use_smooth False).
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) != 2:
            e.smooth = False
            continue
        i0, i1 = lf[0].index, lf[1].index
        m0, m1 = mb.fsmooth[i0], mb.fsmooth[i1]
        if m0 == 'organic' and m1 == 'organic':
            e.smooth = True
        elif m0 == 'flat' and m1 == 'flat':
            e.smooth = False
        else:
            try:
                ang = e.calc_face_angle(0.0)
            except Exception:
                ang = 0.0
            e.smooth = (ang <= max_angle)
    bm.to_mesh(me)
    bm.free()
    me.update()

    # validation: zero-area polys, signed volume
    deg = 0
    vol = 0.0
    for p in me.polygons:
        if p.area < 1e-6:
            deg += 1
        vs = [me.vertices[vi].co for vi in p.vertices]
        a = vs[0]
        for k in range(1, len(vs) - 1):
            b = vs[k]; c = vs[k + 1]
            vol += a.dot(b.cross(c)) / 6.0
    print('MESH_CHECK polys=%d verts=%d degenerate=%d signed_volume=%.1f' % (
        len(me.polygons), len(me.vertices), deg, vol))
    if deg:
        raise SystemExit('DEGENERATE_FACES_%d' % deg)
    if vol <= 0:
        raise SystemExit('NON_POSITIVE_VOLUME_%.1f' % vol)

    ob = bpy.data.objects.new('arcology_assembly', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    return ob


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    assert os.path.exists(TEX_PATH), 'missing texture: ' + TEX_PATH
    G.check_tier_fit(G.MB())
    mb = G.build_all()
    G.report(mb)
    pairs, _ = G.coplanar_selfcheck(mb, verbose=False)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    ob = build_mesh(mb, mats)

    if os.path.exists(GLB_PATH):
        os.remove(GLB_PATH)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    rc = bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format='GLB',
                                   use_selection=True, export_yup=True, export_apply=True)
    size = os.path.getsize(GLB_PATH) if os.path.exists(GLB_PATH) else -1
    print('EXPORTED %s bytes=%d rc=%s' % (GLB_PATH, size, sorted(rc)))
    if rc != {'FINISHED'} or size <= 0:
        raise SystemExit(1)
    print('BUILD_DONE %.1fs dry_cop_pairs=%d' % (time.time() - t0, pairs))


if __name__ == '__main__':
    main()
