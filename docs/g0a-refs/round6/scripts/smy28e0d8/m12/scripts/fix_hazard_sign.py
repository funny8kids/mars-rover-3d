# WP-M10 fix: hazard_sign.glb geometry repair from the shipped input GLB.
# Run: PYTHONHASHSEED=0 blender --background --python scripts/fix_hazard_sign.py -- <in.glb> <out.glb>
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbfix import *
argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
clear_scene()
objs = import_glb(src)

def one_comp(name):
    cs = mesh_components(objs[name])
    assert len(cs) == 1, (name, len(cs))
    return objs[name], cs[0]

def show(tag, name, c):
    b = c['bbox']; print('EDIT %-18s %-12s bb=[%.4f,%.4f,%.4f,%.4f,%.4f,%.4f]' % (tag, name, *b))

# 1) P1 floating drip lip: 3.5 mm air gap under the bottom frame rail -> raise so its top
#    edge welds 1 cm into the rail (rail bottom face at z=0.930).
o, c = one_comp('drip')
show('before', 'drip', c)
translate_comp(o, c, (0, 0, 0.0125))
show('after', 'drip', mesh_components(o)[0])

# 2) P1 z-fight: the printed laminate / panel back faces were exactly coplanar with the folded
#    frame's back face (y=0.045). Seat the panel 6 mm deeper in the channel: recessed 12 mm behind
#    the frame front, 6 mm inside its back -> no shared plane, real shadow line.
for nm in ('body', 'laminate'):
    o, c = one_comp(nm)
    show('before', nm, c)
    translate_comp(o, c, (0, 0.006, 0))
    show('after', nm, mesh_components(o)[0])

# 3) P1 z-fight + hard-insert corners: rails and stiles overlapped in 34 mm square corners with
#    coplanar faces (24 pairs). Tuck both stiles into the rails: z extended 6 mm into rail top
#    and bottom (z 0.958..2.042), 1.5 mm shallower in y and 2 mm narrower in x so the stile is
#    welded inside the rail channel with no shared face and no coincident vertices.
for nm in ('stile', 'stile.001'):
    o, c = one_comp(nm)
    show('before', nm, c)
    cx = c['center'].x
    scale_comp(o, c, (cx, 0.075, 1.5), 0.030 / 0.034, 0.057 / 0.060, 1.084 / 1.140)
    show('after', nm, mesh_components(o)[0])

# 4) P0 floating sun visor: the visor sat 40-50 mm above its two welded tabs (visor_tab top
#    z=2.170; visor underside at the tab y-range z=2.196..2.224). Keep the visor where the
#    runtime sightline expects it (top of bbox preserved) and extend both riser tabs upward to
#    z=2.225 so each tab top slots 1.2-15 mm into the visor underside (the bracket grips the
#    visor's rear edge, as the builder comment intends).
for nm in ('visor_tab', 'visor_tab.001'):
    o, c = one_comp(nm)
    show('before', nm, c)
    scale_comp(o, c, (c['center'].x, c['center'].y, 2.040), 1.0, 1.0, 0.185 / 0.130)
    show('after', nm, mesh_components(o)[0])

# 5) P1 z-fight + hard-insert: the 4 welded heel ribs at each leg crossed each other inside the
#    leg with coplanar overlapping faces (4 pairs left after the frame trim). Trim each rib's
#    inner end to radial 0.058 (5.6 mm into the leg corner) so the four radiate without crossing.
for nm in [o for o in objs if o.startswith('rib')]:
    o = objs[nm]; c = mesh_components(o)[0]
    b = c['bbox']
    sx = -1.0 if b[0] < 0 else 1.0
    cx, cy = c['center'].x, c['center'].y
    u = np.array([cx - sx * 0.62, cy, 0.0]); u /= np.linalg.norm(u)
    C0 = np.array([cx, cy, 0.155])
    C1 = C0 + u * 0.034
    translate_comp(o, c, tuple(C1 - C0))
    k = 0.062 / 0.130
    A = np.eye(3) + (k - 1.0) * np.outer(u, u)
    xform_comp(o, c, A, C1 - A @ C1)
    show('after', nm, mesh_components(o)[0])

export_glb(dst)
print('HAZARD_SIGN_FIX_DONE')
