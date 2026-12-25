import bpy, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('.scratch/latest/gantry_service.glb'))
o = [x for x in bpy.data.objects if x.type=='MESH'][0]
me = o.data
def mat(p): return me.materials[p.material_index].name
boxes = [(x0-0.071, x0+0.071, sy*1.94-0.071, sy*1.94+0.071, 6.283, 6.487) for x0 in (-5.0,0.0,5.0) for sy in (-1.0,1.0)]
sel=[]
for p in me.polygons:
    if mat(p)!='struct': continue
    for b in boxes:
        if all(b[0]<=me.vertices[i].co.x<=b[1] and b[2]<=me.vertices[i].co.y<=b[3] and b[4]<=me.vertices[i].co.z<=b[5] for i in p.vertices):
            sel.append(p.index); break
print('SEL', len(sel))
from collections import Counter
c=Counter()
for pi in sel:
    p=me.polygons[pi]
    co=[me.vertices[i].co for i in p.vertices]
    b=(round(min(v.x for v in co),3), round(max(v.x for v in co),3), round(min(v.y for v in co),3), round(max(v.y for v in co),3), round(min(v.z for v in co),3), round(max(v.z for v in co),3))
    c[b]+=1
for k,v in sorted(c.items()): print('  bbox',k,'n',v)
sv=set()
for pi in sel: sv.update(me.polygons[pi].vertices)
out=[]
for p in me.polygons:
    if p.index in set(sel): continue
    if any(v in sv for v in p.vertices):
        out.append(p.index)
print('OUTSIDE sharing', len(out))
oc=Counter()
for pi in out[:200]:
    p=me.polygons[pi]; co=[me.vertices[i].co for i in p.vertices]
    key=(mat(p), round(min(v.x for v in co),2), round(max(v.x for v in co),2), round(min(v.y for v in co),2), round(max(v.y for v in co),2), round(min(v.z for v in co),2), round(max(v.z for v in co),2))
    oc[key]+=1
for k,v in oc.most_common(12): print('  out',k,v)
