# WP-R13 rework (feeder_pillar): clear the 15 residual visible coplanar pairs (0.0028 m2) on the
# door / door-rail / door-stile joint.  Minimal 1.2 mm (m2 bucket width 0.656 mm) separations:
#   - door: shrink x/z half-extents by 1.2 mm (z faces separate from top/bottom rails at z=0.18/0.82)
#   - door_stile(.001): translate +1.2 mm in world Y (y faces separate from rails at y=0.25/0.27)
# Node names / hierarchy / local TRS, materials, textures/UV, tris (3,684) and world bbox unchanged.
# Run: PYTHONHASHSEED=0 RSB_OUT=<abs out dir> blender --background --python rework_feeder_pillar.py -- <in.glb>
import bpy, sys, os, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rsb_lib

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'feeder_pillar.glb')
EDIT_LOG = os.environ.get('RSB_EDIT_LOG')

rsb_lib.reset()
rsb_lib.import_glb(IN)
objs = {o.name: o for o in rsb_lib.meshes()}
log = []

def world_bbox(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx

# --- door: shrink x/z half-extents 1.2 mm about its world bbox centre ---
o = objs['door']
mn, mx = world_bbox(o)
ctr = (mn + mx) * 0.5
sx = (mx.x - mn.x - 0.0024) / (mx.x - mn.x)
sz = (mx.z - mn.z - 0.0024) / (mx.z - mn.z)
assert abs(mx.x - mn.x - 0.58) < 0.002 and abs(mx.z - mn.z - 0.64) < 0.002, (mn, mx)
def f(p, ctr=ctr, sx=sx, sz=sz):
    return Vector((ctr.x + (p.x - ctr.x) * sx, p.y, ctr.z + (p.z - ctr.z) * sz))
rsb_lib.xform_verts(o, range(len(o.data.vertices)), f)
log.append(dict(tag='F1', obj='door', note='shrink x/z half-extents 1.2 mm (faces x=±0.29, z=0.18/0.82 separate from rails/stiles)'))
print('F1 door verts:', len(o.data.vertices))

# --- door_stile / door_stile.001: shift +1.2 mm world Y ---
for name in ('door_stile', 'door_stile.001'):
    o = objs[name]
    rsb_lib.translate_verts(o, range(len(o.data.vertices)), (0.0, 0.0012, 0.0))
    log.append(dict(tag='F2', obj=name, note='shift +1.2 mm world Y (y faces 0.25/0.27 separate from rails)'))
    print('F2 shift', name)

if EDIT_LOG:
    os.makedirs(os.path.dirname(os.path.abspath(EDIT_LOG)), exist_ok=True)
    json.dump(log, open(EDIT_LOG, 'w'), indent=1)

def copy_input_nodes(in_path, out_path):
    """Re-write the exported GLB JSON so the node array matches the input GLB bit-for-bit
    (Blender re-encodes some node rotation quaternions with 1e-9 float32 jitter).
    Node names / hierarchy / mesh refs are verified identical first; BIN chunk untouched."""
    import struct
    def read_glb(path):
        data = open(path, 'rb').read()
        magic, ver, length = struct.unpack_from('<4sII', data, 0)
        assert magic == b'glTF' and ver == 2 and length == len(data)
        off = 12
        chunks = []
        while off + 8 <= len(data):
            clen, ctype = struct.unpack_from('<II', data, off)
            chunks.append([ctype, data[off + 8:off + 8 + clen]])
            off += 8 + clen
            if off % 4: off += 4 - off % 4
        return json.loads(chunks[0][1]), chunks[1][1]
    ji, bi = read_glb(in_path)
    jo, bo = read_glb(out_path)
    ni, no = ji['nodes'], jo['nodes']
    assert len(ni) == len(no)
    for a, b in zip(ni, no):
        assert a.get('name') == b.get('name') and a.get('mesh') == b.get('mesh') and a.get('children') == b.get('children')
    jo['nodes'] = ni
    jb = json.dumps(jo, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    while len(jb) % 4: jb += b' '
    bb = bo
    while len(bb) % 4: bb += b'\x00'
    total = 12 + 8 + len(jb) + 8 + len(bb)
    out = bytearray()
    out += struct.pack('<4sII', b'glTF', 2, total)
    out += struct.pack('<II', len(jb), 0x4E4F534A) + jb
    out += struct.pack('<II', len(bb), 0x004E4942) + bb
    open(out_path, 'wb').write(bytes(out))
    print('NODES_PATCHED', out_path, len(out))

rsb_lib.export_glb(OUT)
copy_input_nodes(IN, OUT)
print('FEEDER_PILLAR_REWORK_DONE edits=%d' % len(log))
