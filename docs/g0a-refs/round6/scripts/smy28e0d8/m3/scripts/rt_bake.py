import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixlib as F
argv=sys.argv[sys.argv.index('--')+1:]
F.import_glb(argv[0])
for o in F.mesh_objs(): F.bake_auto_smooth(o, float(argv[2]))
F.export_glb(argv[1])
