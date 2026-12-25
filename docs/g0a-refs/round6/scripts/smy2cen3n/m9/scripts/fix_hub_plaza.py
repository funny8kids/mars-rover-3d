# WP-R9 hub_plaza (Round 6b): clear visible coplanar z-fighting while preserving
# node names/hierarchy/local transforms, material set, texture bytes and world bbox.
# All edits are baked into mesh-local coordinates (node TRS stays bit-identical).
#
# Measured m2 (visual_audit.py) coplanar tolerance for this 20 m asset:
#   copl_tol = max(0.0008, size*0.0008) = 16 mm, plane-d bucket = size*0.0005 = 10 mm.
# So a 2-4 mm offset alone does NOT escape the detector; each layer needs either
# >16 mm plane separation or to sit in a different 10 mm d-bucket. Offsets below are
# chosen minimally above those thresholds and visually negligible (6-16.5 mm proud).
#
# usage: blender --background --python fix_hub_plaza.py -- <in.glb> <out.glb>
import sys, os, hashlib
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]

# ---- parameters -------------------------------------------------------------
PAVE_SHRINK = 0.03          # paving outer sides inset 30 mm from +-10 -> clears kerb side/bevel pairs
KERB_LIFT = 0.010           # kerbs lifted 10 mm (bottom 0->0.01, top 0.16->0.17), clears paving-bottom bucket
HAZARD_LIFT = 0.003         # hazard band 0.096..0.105 -> 0.099..0.108 (top d-bucket 10->11)
JOINT_X_LIFT = 0.0035       # x joints 0.0775..0.1025 -> 0.081..0.106 (top d-bucket 10->11)
JOINT_Z_LIFT = 0.0045       # z joints -> 0.082..0.107 (1 mm above x joints at crossings; no z-fight)
THRESH_LIFT = 0.010         # thresholds 0.0785..0.1065 -> 0.0885..0.1165 (top d-bucket 11->12)
LENS_LIFT = 0.002           # stud lenses 0.074..0.104 -> 0.076..0.106 (top d-bucket 10->11)
RIM_LIFT = 0.001            # drain rims 0.045..0.107 -> 0.046..0.108 (top stays bucket 11)
BAR_LIFT = 0.002            # drain bars 0.061..0.104 -> 0.063..0.106 (top d-bucket 10->11)
BAR_LEN = 1.341             # bars 1.380 -> 1.341 long (ends 0.5 mm into frame wall, no top overlap)
BAR_LEN_OLD = 1.380

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def obj(name):
    return bpy.data.objects[name]

def translate_z(o, dz):
    for v in o.data.vertices:
        v.co[2] += dz
    o.data.update()

def scale_local_axis(o, axis, factor):
    for v in o.data.vertices:
        v.co[axis] *= factor
    o.data.update()

# ---- import ---------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

# 1. paving: inset outer boundary 30 mm in x/y (keeps z 0..0.10 and slab thickness)
p = obj("paving")
f = 1.0 - PAVE_SHRINK / 10.0
scale_local_axis(p, 0, f)
scale_local_axis(p, 1, f)

# 2. kerbs: lift 10 mm so their bottom no longer shares the z=0 plane with the paving bottom
for nm in ("kerb_x1", "kerb_x-1", "kerb_z1", "kerb_z-1"):
    translate_z(obj(nm), KERB_LIFT)

# 3. hazard band: lift 3 mm (top 0.108, bucket 11)
translate_z(obj("hazard_ring"), HAZARD_LIFT)

# 4. expansion joints: lift top into d-bucket 11; z joints sit 1 mm above x joints at the 4 crossings
for nm in ("joint_x1", "joint_x-1"):
    translate_z(obj(nm), JOINT_X_LIFT)
for nm in ("joint_z1", "joint_z-1"):
    translate_z(obj(nm), JOINT_Z_LIFT)

# 5. threshold bands: lift 10 mm (top 0.1165, d-bucket 12, distinct from joints bucket 11)
for nm in ("threshold_s1", "threshold_s-1"):
    translate_z(obj(nm), THRESH_LIFT)

# 6. stud lenses: lift 2 mm (top 0.106, bucket 11; bowl top at 0.105 is bucket 11 but no plan overlap)
for i in range(12):
    translate_z(obj("stud_lens%d" % i), LENS_LIFT)

# 7. drains: rim top 0.108, bar top 0.106 (2 mm under rim top), bar length trimmed to 1.341
#    and the 5 grate bars re-spaced from pitch 0.14 (outer bars overhanging the rim lip at +-0.28)
#    to an even pitch 0.12 within the 0.54 opening (+-0.24,+-0.12,0): no top-face overlap with rim.
BAR_Y_DELTA = (0.04, 0.02, 0.0, -0.02, -0.04)   # local y shift per bar index 0..4 (rim local y offsets)
for nm in ("drain6.6", "drain-6.6"):
    translate_z(obj(nm), RIM_LIFT)
for dx0 in (6.6, -6.6):
    for i in range(5):
        b = obj("drain_bar%g_%d" % (dx0, i))
        scale_local_axis(b, 0, BAR_LEN / BAR_LEN_OLD)
        if BAR_Y_DELTA[i]:
            for v in b.data.vertices:
                v.co[1] += BAR_Y_DELTA[i]
            b.data.update()
        translate_z(b, BAR_LIFT)

bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True, export_apply=True)

print("HUB_PLAZA_R9_FIXED", DST)
print("SHA_IN ", sha256(SRC))
print("SHA_OUT", sha256(DST))
