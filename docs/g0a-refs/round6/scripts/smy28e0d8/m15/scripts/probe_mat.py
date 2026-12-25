import bpy, sys, os
sys.path.insert(0,'scripts')
from glbtool import Part, part_box, import_glb
objs = import_glb('../../../public/assets/spaceport_gate.glb')
print('after import materials:', [(m.name, m.users) for m in bpy.data.materials])
o = objs['rung1_0']
print('rung slots', [s.material.name if s.material else None for s in o.material_slots], 'mesh mats', [m.name if m else None for m in o.data.materials])
p = Part(); p.add(part_box((0.5,0.03,0.035),(9.45,1.31,1.28),bevel=0.007,segs=1)); p.bake(o)
print('after bake rung slots', [s.material.name if s.material else None for s in o.material_slots], 'mesh mats', [m.name if m else None for m in o.data.materials], 'poly mat idx', set(pl.material_index for pl in o.data.polygons))
print('materials now:', [(m.name, m.users) for m in bpy.data.materials])
