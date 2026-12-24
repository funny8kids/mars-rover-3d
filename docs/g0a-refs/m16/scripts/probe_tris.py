import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'blender'))
from rsbkit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
def nt(o):
    return sum(len(p.vertices)-2 for p in o.data.polygons)
m=mat('x',(0.5,0.5,0.5))
tests=[]
for segs in (1,2,3):
    for br in (0.0,0.01):
        o=rbox('b',1.0,0.5,0.3,(0,0,0),m,bevel_r=br,segs=segs); tests.append(('rbox br=%s segs=%d'%(br,segs),nt(o))); purge()
for v in (8,12,16,20,24,32):
    o=cyl('c',0.2,1.0,(0,0,0),m,verts=v,br=0.0); tests.append(('cyl v=%d br=0'%v,nt(o))); purge()
    o=cyl('c',0.2,1.0,(0,0,0),m,verts=v,br=0.02,bsegs=1); tests.append(('cyl v=%d br=.02 s1'%v,nt(o))); purge()
for v in (12,20):
    o=cyl('c',0.2,1.0,(0,0,0),m,verts=v,br=0.02,bsegs=2); tests.append(('cyl v=%d br=.02 s2'%v,nt(o))); purge()
for maj,mino in ((16,6),(20,6),(24,8)):
    o=torus('t',(0,0,0),(0,0,1),(1,0,0),0.4,0.05,m,maj,mino); tests.append(('torus %d/%d'%(maj,mino),nt(o))); purge()
for segs in (12,16,24):
    o=ball('s',0.3,(0,0,0),m,segs=segs); tests.append(('ball s=%d'%segs,nt(o))); purge()
for t,n in tests: print('TRIS %-28s %d'%(t,n))
