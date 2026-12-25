import bpy, os
from collections import Counter
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('.scratch/latest/gantry_service.glb'))
o=[x for x in bpy.data.objects if x.type=='MESH'][0]; me=o.data
OFF = {0: (-0.035, 0.0), 1: (-0.02475, 0.02475), 2: (0.0, 0.035), 3: (0.02475, 0.02475),
       4: (0.035, 0.0), 5: (0.02475, -0.02475), 6: (0.0, -0.035), 7: (-0.02475, -0.02475)}
for (cx, cy) in ((-6.2, 2.1), (-6.2, -2.1)):
    for zcap in (8.755, 9.805):
        cnt=Counter(); areas=[]
        for p in me.polygons:
            if me.materials[p.material_index].name!='struct': continue
            co=[me.vertices[k].co for k in p.vertices]
            if not all(abs(c.z-zcap)<2e-4 and abs(c.x-cx)<0.036 and abs(c.y-cy)<0.036 for c in co): continue
            ids=[]
            for c in co:
                dx,dy=c.x-cx,c.y-cy
                hit=[i for i,(ox,oy) in OFF.items() if abs(dx-ox)<2e-3 and abs(dy-oy)<2e-3]
                ids.append(hit[0] if hit else -1)
            cnt[tuple(sorted(ids))]+=1
        print((cx,cy,zcap), len(cnt), sorted(cnt.items()))
