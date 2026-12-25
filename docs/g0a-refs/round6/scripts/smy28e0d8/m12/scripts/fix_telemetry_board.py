# WP-M10 fix: telemetry_board.glb geometry repair from the shipped input GLB.
# Run: PYTHONHASHSEED=0 blender --background --python scripts/fix_telemetry_board.py -- <in.glb> <out.glb>
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbfix import *
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
clear_scene()
objs = import_glb(src)
density = measure_uv_density(objs.values())
print('DENSITY', {k: round(v, 3) for k, v in density.items()})

def one_comp(name):
    cs = mesh_components(objs[name])
    assert len(cs) == 1, (name, len(cs))
    return objs[name], cs[0]

def show(tag, name, c):
    b = c['bbox']; print('EDIT %-8s %-12s bb=[%.4f,%.4f,%.4f,%.4f,%.4f,%.4f]' % (tag, name, *b))

# 1) P1 floating beacon lens: beacon_lens (r 0.085) started at z=3.765, 2.5 mm above the
#    beacon_base top (z=3.7625). Grow the base boss upward by 15 mm (bottom fixed) so the lens
#    sits 12.5 mm inside it, then add the missing clamp collar ring around the lens foot.
o, c = one_comp('beacon_base')
show('before', 'beacon_base', c)
k = 0.050 / 0.035
scale_comp(o, c, (0, 0, 3.7275), 1.0, 1.0, k)
show('after', 'beacon_base', mesh_components(o)[0])
V, F = gen_torus(0.094, 0.011, maj=28, mino=8)
M = frame_from_z((0.0, -0.02, 3.782), (0, 0, 1), (1, 0, 0))
Vw = xf(M, V)
build_mesh(o, [dict(verts=Vw, faces=F, mat='bar_soot', smooth=True)], density, keep_old=True)
print('APPE N beacon_base collar torus tris', len(F))

# 2) P1 z-fight: the four corner gussets shared their outer X/Z faces with the shell's outer
#    faces (coplanar same-direction, 8 pairs). Inset each gusset 4.5 mm so it reads as a bolted
#    corner pad with a real step instead of a coplanar face.
for nm in ('gusset', 'gusset.001', 'gusset.002', 'gusset.003'):
    o, c = one_comp(nm)
    show('before', nm, c)
    scale_comp(o, c, tuple(c['center']), 0.94, 1.0, 0.94)
    show('after', nm, mesh_components(o)[0])

# 3) P1 z-fight + hard-insert: bezel stiles ran full shell height and overlapped rail_lo/rail_hi
#    in the four corners with coplanar faces (8 pairs). Trim stiles to butt between the rails:
#    z 1.890..3.490 (exactly the aperture band 2.69 +/- 0.80; the aperture is centred on
#    ACZ=2.69, not on the shell's CZ=2.65), rails keep full 3.72 m width.
for nm in ('stile', 'stile.001'):
    o, c = one_comp(nm)
    show('before', nm, c)
    translate_comp(o, c, (0, 0, 2.69 - (c['bbox'][4] + c['bbox'][5]) / 2))
    c = mesh_components(o)[0]
    scale_comp(o, c, (0, 0, 2.69), 1.0, 1.0, 1.60 / 2.16)
    show('after', nm, mesh_components(o)[0])

# 4) P1 lifting eyes: each shackle ring dangled 3 mm under its pad, grazing the pad corners only
#    (buried 0.5). Drop 20 mm so the ring passes through the pad plate by 17 mm.
for nm in ('eye', 'eye.001'):
    o, c = one_comp(nm)
    show('before', nm, c)
    translate_comp(o, c, (0, 0, -0.020))
    show('after', nm, mesh_components(o)[0])

# 5) P2: visor_lip end faces were coplanar with visor end faces at x=+/-1.95 (2 tiny 1.3 cm2
#    pairs). Narrow the folded hem by 10 mm per side so it reads as a hem, not a shared plane.
o, c = one_comp('visor_lip')
show('before', 'visor_lip', c)
scale_comp(o, c, (0, 0, 0), 3.88 / 3.90, 1.0, 1.0)
show('after', 'visor_lip', mesh_components(o)[0])

export_glb(dst)
print('TELEMETRY_BOARD_FIX_DONE')
