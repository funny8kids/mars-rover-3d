import bpy, sys, os, math, json, struct
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
blib.reset(); blib.import_glb(os.path.abspath(sys.argv[sys.argv.index('--')+1]))
bpy.context.view_layer.update()
def exp(tag):
    bpy.ops.object.select_all(action='SELECT')
    p='/tmp/y_%s.glb'%tag
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_materials='EXPORT')
    b=open(p,'rb').read(); c,_=struct.unpack('<II',b[12:20]); j=json.loads(b[20:20+c])
    print(tag, 'mats', [m['name'] for m in j['materials']])
# stage: rods
for name in ('rod0','rod1','rod2'):
    o=blib.obj_by_name(name)
    blib.xform_verts(o, range(len(o.data.vertices)), lambda p: Vector((p.x,p.y,1.55+(p.z-1.75)*(0.67/0.46))))
exp('rods')
# keys
for i in range(8):
    o=blib.obj_by_name('key%d'%i)
    tx,ty=o.location.x,o.location.y; L=math.hypot(tx,ty); ux,uy=tx/L,ty/L
    def f(p,ux=ux,uy=uy):
        r=p.x*ux+p.y*uy; a=p.x-r*ux; b=p.y-r*uy; rn=1.42-(1.49-r)*(0.25/0.14)
        return Vector((rn*ux+a,rn*uy+b,p.z))
    blib.xform_verts(o, range(len(o.data.vertices)), f)
exp('keys')
# drum
o=blib.obj_by_name('drum'); bm=blib.bm_begin(o); mi=blib.mat_slot(o,'tap_iron')
blib.add_cyl_w(o,bm,0.74,0.66,0.09,(0,0,0.435),seg=24,mat_index=mi,smooth=True); blib.bm_end(o,bm,autosmooth=40)
exp('drum')
# cage
for i in range(4):
    o=blib.obj_by_name('cage%d'%i)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=(1,0,0,0); bpy.context.view_layer.update()
    bm=__import__('bmesh').new(); bmesh=__import__('bmesh')
    res=bmesh.ops.create_cube(bm,size=1.0)
    bmesh.ops.transform(bm,matrix=Matrix.Translation((0,0,5.7)) @ Matrix.Diagonal((0.055,0.055,1.767,1.0)), verts=res['verts'])
    for f in bm.faces: f.material_index=0; f.smooth=False
    bm.to_mesh(o.data); bm.free(); blib.rebake(o,40)
    break
exp('cage1')
o=blib.obj_by_name('cage_hoop'); bm=__import__('bmesh').new()
blib.add_torus_w(o,bm,0.72,0.035,(0,0,6.42),axis='z',maj=24,mino=8,mat_index=0,smooth=True)
bm.to_mesh(o.data); bm.free(); o.data.update()
exp('hoop')
o=blib.obj_by_name('guard_post0'); bm=__import__('bmesh').new()
blib.add_cyl_w(o,bm,0.028,0.028,0.46,(o.location.x,o.location.y,5.02),seg=12,mat_index=0,smooth=True)
bm.to_mesh(o.data); bm.free(); o.data.update(); blib.rebake(o,40)
exp('guard')
