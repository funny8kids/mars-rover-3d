from mathutils.kdtree import KDTree
from mathutils import Vector
kd=KDTree(5)
for i,p in enumerate([(0,0,0),(1,0,0),(5,0,0),(0.2,0,0),(10,0,0)]):
    kd.insert(p,i)
kd.balance()
print(kd.find_n(Vector((0.1,0,0)), 5))
