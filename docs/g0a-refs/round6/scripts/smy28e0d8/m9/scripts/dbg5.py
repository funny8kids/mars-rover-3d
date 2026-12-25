import bpy, sys, os, math, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
from mathutils import Matrix, Vector
mode=sys.argv[sys.argv.index('--')+2]
blib.reset(); blib.import_glb(os.path.abspath(sys.argv[sys.argv.index('--')+1]))
o=blib.obj_by_name('guard_post0')
if mode=='fresh':
    bm=__import__('bmesh').new()
    blib.add_cyl_w(o,bm,0.028,0.028,0.46,(o.location.x,o.location.y,5.02),seg=12,mat_index=0,smooth=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
elif mode=='fresh_norebake':
    bm=__import__('bmesh').new()
    blib.add_cyl_w(o,bm,0.028,0.028,0.46,(o.location.x,o.location.y,5.02),seg=12,mat_index=0,smooth=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
elif mode=='from_del':
    bm=blib.bm_begin(o)
    __import__('bmesh').ops.delete(bm, geom=bm.verts[:], context='VERTS')
    blib.add_cyl_w(o,bm,0.028,0.028,0.46,(o.location.x,o.location.y,5.02),seg=12,mat_index=0,smooth=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
elif mode=='fresh_norebake2':
    bm=__import__('bmesh').new()
    blib.add_cyl_w(o,bm,0.028,0.028,0.46,(o.location.x,o.location.y,5.02),seg=12,mat_index=0,smooth=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
if mode in ('fresh','from_del'):
    blib.rebake(o,40)
bpy.ops.object.select_all(action='SELECT')
p='/tmp/z.glb'
bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
b=open(p,'rb').read(); c,_=struct.unpack('<II',b[12:20]); j=json.loads(b[20:20+c])
print(mode, 'mats', [m['name'] for m in j['materials']])
print('  obj mats', [m.name for m in o.data.materials], 'users', [(m.name,m.users) for m in bpy.data.materials])
