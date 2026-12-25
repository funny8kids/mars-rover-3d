import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
blib.reset(); blib.import_glb(os.path.abspath(sys.argv[sys.argv.index('--')+1]))
mode=sys.argv[sys.argv.index('--')+2]
def exp(tag):
    bpy.ops.object.select_all(action='SELECT')
    p='/tmp/x_%s.glb'%tag
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
    import json,struct
    b=open(p,'rb').read(); c,_=struct.unpack('<II',b[12:20]); j=json.loads(b[20:20+c])
    print(tag, 'mats', [m['name'] for m in j['materials']], 'nodes', len(j['nodes']))
exp('import')
if mode in ('mod','mod+bm'):
    o=blib.obj_by_name('drum')
    if mode=='mod+bm':
        bm=blib.bm_begin(o); blib.add_cyl_w(o,bm,0.74,0.66,0.09,(0,0,0.435),seg=24,mat_index=0,smooth=True); blib.bm_end(o,bm,autosmooth=40)
    else:
        blib.rebake(o,40)
    exp(mode)
