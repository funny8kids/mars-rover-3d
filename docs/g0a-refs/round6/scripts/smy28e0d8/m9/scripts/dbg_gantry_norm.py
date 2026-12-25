import bpy, sys, os, math, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
mode=sys.argv[sys.argv.index('--')+2]; out=sys.argv[sys.argv.index('--')+3]
blib.reset(); blib.import_glb(os.path.abspath(sys.argv[sys.argv.index('--')+1]))
o=blib.obj_by_name('gantry_service')
if mode=='clear':
    blib.clear_custom_normals(o)
elif mode=='bmround':
    bm=blib.bm_begin(o); blib.bm_end(o,bm)
elif mode=='autosmooth':
    blib.clear_custom_normals(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40)); o.select_set(False)
blib.export_glb(out)
