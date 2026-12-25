"""Minimal pure-python GLB reader/writer for sol_tower diagnostics (no Blender)."""
import json, struct
import numpy as np

COMP = {5120: ('b',1), 5121: ('B',1), 5122: ('h',2), 5123: ('H',2), 5125: ('I',4), 5126: ('f',4)}
NCOMP = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}

def load(path):
    b = open(path,'rb').read()
    magic, ver, length = struct.unpack('<III', b[:12])
    assert magic == 0x46546c67
    off = 12; chunks = []
    while off < len(b):
        clen, ctype = struct.unpack('<II', b[off:off+8]); off += 8
        chunks.append((ctype, b[off:off+clen])); off += clen
    j = json.loads(chunks[0][1])
    bin_ = chunks[1][1] if len(chunks) > 1 else b''
    return j, bin_

def acc(j, bin_, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    fmt, sz = COMP[a['componentType']]
    nc = NCOMP[a['type']]
    start = bv.get('byteOffset',0) + a.get('byteOffset',0)
    stride = bv.get('byteStride', sz*nc)
    n = a['count']
    if stride == sz*nc:
        arr = np.frombuffer(bin_, dtype=np.dtype(fmt), count=n*nc, offset=start).reshape(n, nc).astype(np.float64 if fmt=='f' else np.int64)
    else:
        arr = np.empty((n, nc), dtype=np.float64 if fmt=='f' else np.int64)
        for i in range(n):
            arr[i] = np.frombuffer(bin_, dtype=np.dtype(fmt), count=nc, offset=start+i*stride)
    if nc == 1: arr = arr[:,0]
    return arr

def node_world(j, bin_):
    """Return list of (name, mesh_index, 4x4 world matrix) for mesh nodes."""
    nodes = j['nodes']
    import math
    def local(n):
        M = np.eye(4)
        if 'matrix' in n:
            return np.array(n['matrix'], dtype=float).reshape(4,4).T
        if 'translation' in n:
            M[:3,3] = n['translation']
        if 'rotation' in n:
            x,y,z,w = n['rotation']
            R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                          [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                          [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
            M[:3,:3] = R
        if 'scale' in n:
            M[:3,:3] = M[:3,:3] @ np.diag(n['scale'])
        return M
    world = {}
    def walk(i, P):
        M = P @ local(nodes[i])
        world[i] = M
        for c in nodes[i].get('children', []):
            walk(c, M)
    for ri in j['scenes'][j.get('scene',0)]['nodes']:
        walk(ri, np.eye(4))
    out = []
    for i, n in enumerate(nodes):
        if 'mesh' in n:
            out.append((n.get('name', 'node%d'%i), n['mesh'], world[i]))
    return out

def mesh_tris(j, bin_, mesh_i, M):
    """Return (tris Nx3x3 world float, normals Nx3, mat_index N, polygon_index N) for a mesh node."""
    m = j['meshes'][mesh_i]
    allv = []; allf = []; allmat = []; allpi = []
    base = 0
    for p in m['primitives']:
        pos = acc(j, bin_, p['attributes']['POSITION'])
        idx = acc(j, bin_, p['indices']).astype(np.int64)
        R = M[:3,:3]; t = M[:3,3]
        w = pos @ R.T + t
        f = idx.reshape(-1, 3) + base
        base += len(pos)
        allv.append(w); allf.append(f)
        allmat.append(np.full(len(f), p.get('material', -1), dtype=np.int64))
        allpi.append(np.arange(len(f), dtype=np.int64))
    v = np.concatenate(allv); f = np.concatenate(allf)
    tris = v[f]
    e1 = tris[:,1] - tris[:,0]; e2 = tris[:,2] - tris[:,0]
    n = np.cross(e1, e2)
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    n[ok] /= ln[ok][:,None]
    return tris, n, np.concatenate(allmat), np.concatenate(allpi)

C_GLTF2BLENDER = np.array([[1.0,0,0,0],[0,0,-1.0,0],[0,1.0,0,0],[0,0,0,1.0]])

def load_asset(path):
    """World-space triangles in Blender coords (glTF Y-up -> Blender Z-up), matching visual_audit.py."""
    j, bin_ = load(path)
    objs = []
    for name, mi, M0 in node_world(j, bin_):
        M = C_GLTF2BLENDER @ M0
        tris, n, mat, pi = mesh_tris(j, bin_, mi, M)
        objs.append({'name': name, 'mesh': mi, 'M': M, 'tris': tris, 'normals': n, 'mat': mat, 'pi': pi})
    return j, bin_, objs
