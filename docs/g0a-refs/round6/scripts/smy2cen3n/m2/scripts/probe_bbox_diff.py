import bpy, sys, os
from mathutils import Vector
def bbox(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    bpy.context.view_layer.update()
    mn=Vector((1e9,)*3); mx=Vector((-1e9,)*3)
    per={}
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        omn=Vector((1e9,)*3); omx=Vector((-1e9,)*3)
        for c in o.bound_box:
            w=o.matrix_world@Vector(c)
            for i in range(3):
                mn[i]=min(mn[i],w[i]); mx[i]=max(mx[i],w[i]); omn[i]=min(omn[i],w[i]); omx[i]=max(omx[i],w[i])
        per[o.name]=(omn,omx)
    return mn,mx,per
a=bbox(sys.argv[sys.argv.index('--')+1]); b=bbox(sys.argv[sys.argv.index('--')+2])
print('global bound_box bbox delta min', max(abs(a[0][i]-b[0][i]) for i in range(3)), 'max', max(abs(a[1][i]-b[1][i]) for i in range(3)))
print('in ', [round(x,7) for x in a[0]], [round(x,7) for x in a[1]])
print('out', [round(x,7) for x in b[0]], [round(x,7) for x in b[1]])
for k in sorted(a[2]):
    d=max(max(abs(a[2][k][0][i]-b[2][k][0][i]) for i in range(3)), max(abs(a[2][k][1][i]-b[2][k][1][i]) for i in range(3)))
    if d>0: print(' per-obj %-16s bound_box delta %.3e' % (k,d))
