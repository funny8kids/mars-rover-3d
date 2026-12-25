# WP-R14 portable_generator.glb hygiene fix (run inside headless Blender):
#   * drop the 2 real zero-area collinear sliver triangles of the CC0 main mesh
#     (area 2.69e-10 m^2 each; the only faces m2 counts as degenerate / gate as tiny-area)
#   * compact away the 2 raw vertices that become unreferenced (bit-exact copy of
#     every surviving POSITION / NORMAL / TEXCOORD_0 value; images/node/material
#     JSON untouched; the glass primitive and all other meshes keep their accessors)
# Does NOT touch normals / UV values / textures / node names / transforms.
# Run: PYTHONHASHSEED=0 blender --background --python fix_portable_generator.py -- <in.glb> <out.glb>
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbpatch_m14 as GP

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
J, BIN = GP.read_glb(SRC)
node = [i for i, n in enumerate(J['nodes']) if n.get('name') == 'portable_generator'][0]
mi = J['nodes'][node]['mesh']
prims = J['meshes'][mi]['primitives']
matnames = [J['materials'][p['material']]['name'] for p in prims]
main_idx = matnames.index('portable_generator')
p = prims[main_idx]
pos = GP.accessor_array(J, BIN, p['attributes']['POSITION'])
nrm = GP.accessor_array(J, BIN, p['attributes']['NORMAL'])
uv = GP.accessor_array(J, BIN, p['attributes']['TEXCOORD_0'])
idx = GP.accessor_array(J, BIN, p['indices']).astype(np.int64).reshape(-1, 3)
assert abs(float(J['nodes'][node].get('translation', [0, 0, 0])[0])) < 1e-12 and 'rotation' not in J['nodes'][node] and 'scale' not in J['nodes'][node]

# local frame triangle areas (node is identity -> local == world scale)
tri = pos[idx].astype(np.float64)
area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
bad = np.where(area < 1e-9)[0]
assert len(bad) == 2, 'expected exactly 2 zero-area slivers, got %d: %s' % (len(bad), bad.tolist())
print('PG drop sliver tris', bad.tolist(), 'areas', [float(a) for a in area[bad]],
      'pts', [tri[t].tolist() for t in bad])
keep_tris = np.delete(idx, bad, axis=0)
used = np.unique(keep_tris)
remap = -np.ones(len(pos), np.int64)
remap[used] = np.arange(len(used))
new_idx = remap[keep_tris]
dropped_v = sorted(set(range(len(pos))) - set(int(v) for v in used))
print('PG compacted verts %d -> %d, dropped raw verts %s' % (len(pos), len(used), dropped_v))
assert len(dropped_v) == 2
new_prim = GP.append_prim(J, BIN, p['material'], pos[used], nrm[used], uv[used], new_idx.reshape(-1),
                          mode=p.get('mode', 4), extra={k: p[k] for k in ('extras',) if k in p})
prims[main_idx] = new_prim
J, BIN = GP.compact(J, BIN)
GP.write_glb(OUT, J, BIN)
print('PGFIX tris', sum(J['accessors'][q['indices']]['count'] // 3 for m in J['meshes'] for q in m['primitives']),
      'bytes', os.path.getsize(OUT))
