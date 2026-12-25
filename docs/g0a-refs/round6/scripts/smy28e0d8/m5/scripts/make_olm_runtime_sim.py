"""Write a preview/audit copy of an olm GLB with src/world/assets.js
alignLaunchFurniture('olm') applied to the node transforms (textures-free GLB:
only the JSON chunk changes, BIN is copied verbatim).  NOT a deliverable: the
deliverable keeps the legacy pre-remap frame that the runtime expects."""
import json, struct, sys, math, os

src, dst = sys.argv[1], sys.argv[2]
d = open(src, 'rb').read()
clen, ctype = struct.unpack('<II', d[12:20])
j = json.loads(d[20:20 + clen])
rest = d[20 + clen:]
nodes = j['nodes']

def rot_y(a):
    return [0.0, math.sin(a / 2.0), 0.0, math.cos(a / 2.0)]

for n in nodes:
    name = n.get('name', '')
    t = n.get('translation', [0.0, 0.0, 0.0])
    p = [t[0], -t[2], t[1]]
    if name.startswith('clamp_') and name[6:].isdigit():
        a = -math.atan2(p[2], p[0])
        n['rotation'] = rot_y(a)
        p[0] *= 1.43
        p[2] *= 1.43
    elif name.startswith('clamp_base'):
        p = [0.0, 0.75, 0.0]
        s = math.sqrt(0.5)
        n['rotation'] = [s, 0.0, 0.0, s]
    elif name.startswith('clamp_arm'):
        p = [-1.5, 1.8, 0.0]
        n.pop('rotation', None)
    elif name.startswith('clamp_hyd'):
        p = [0.0, 1.0, 0.0]
    elif name.startswith('nozzle_'):
        p[1] = 2.65
    n['translation'] = p

# drop water_ring_* nodes
drop = {i for i, n in enumerate(nodes) if n.get('name', '').startswith('water_ring_')}
remap = {}
keep = [i for i in range(len(nodes)) if i not in drop]
for k, i in enumerate(keep):
    remap[i] = k
new_nodes = [nodes[i] for i in keep]
for n in new_nodes:
    if 'children' in n:
        n['children'] = [remap[c] for c in n['children'] if c in remap]
j['nodes'] = new_nodes
for sc in j.get('scenes', []):
    sc['nodes'] = [remap[c] for c in sc['nodes'] if c in remap]
# (meshes/materials/accessors unchanged)
js = json.dumps(j, separators=(',', ':')).encode('utf-8')
js += b' ' * ((4 - len(js) % 4) % 4)
out = bytearray()
out += struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest))
out += struct.pack('<II', len(js), 0x4E4F534A) + js + rest
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'wb').write(bytes(out))
print('OLM_RUNTIME_SIM_WRITTEN', dst, len(out))
