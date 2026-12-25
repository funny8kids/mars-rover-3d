"""Write audit-only copy of reactor_tap.glb with alignLaunchFurniture('reactor_tap')
leg_* stretch applied (position.y=2.625, scale.y=(4.85-0.4)/2.8). Not a deliverable."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbpatch import Glb
src, dst = sys.argv[1], sys.argv[2]
g = Glb(src)
for nd in g.j['nodes']:
    if nd.get('name', '').startswith('leg_'):
        assert 'rotation' not in nd and 'scale' not in nd
        t = nd.get('translation', [0, 0, 0])
        nd['translation'] = [t[0], (4.85 + 0.4) * 0.5, t[2]]
        nd['scale'] = [1.0, (4.85 - 0.4) / 2.8, 1.0]
js = json.dumps(g.j, separators=(',', ':')).encode('utf-8')
js += b' ' * ((4 - len(js) % 4) % 4)
binb = bytes(g.bin)
if len(binb) % 4:
    binb += b'\x00' * (4 - len(binb) % 4)
out = struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(binb))
out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + binb
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'wb').write(out)
print('TAP_RUNTIME_SIM_WRITTEN', dst, len(out))
