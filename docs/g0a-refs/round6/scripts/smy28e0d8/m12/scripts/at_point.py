import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsbfix import *
argv = sys.argv[sys.argv.index('--') + 1:]
clear_scene(); objs = import_glb(argv[0])
pts = [tuple(map(float, p.split(','))) for p in argv[1:]]
for name, o in objs.items():
    comps = mesh_components(o)
    for pt in pts:
        for c in comps:
            b = c['bbox']
            if b[0]-0.002 <= pt[0] <= b[1]+0.002 and b[2]-0.002 <= pt[1] <= b[3]+0.002 and b[4]-0.002 <= pt[2] <= b[5]+0.002:
                print('AT %s %s -> tris=%d bb=[%.3f,%.3f,%.3f,%.3f,%.3f,%.3f]' % (name, pt, c['ntris'], *b))
