# List welded connected components (blib.components weld 1e-4) intersecting a bbox
import bpy, sys, os
sys.path.insert(0, os.path.join(os.getcwd(), '.ultramath/smy28e0d8/m9/scripts'))
import blib
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0]); x0,x1,y0,y1,z0,z1 = [float(t) for t in argv[1].split(',')]
blib.reset(); blib.import_glb(glb)
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]
comps = blib.components(o)
print("total comps", len(comps))
for c in sorted(comps, key=lambda c:(c['mn'].z, c['mn'].y, c['mn'].x)):
    mn, mx = c['mn'], c['mx']
    if mx.x < x0 or mn.x > x1 or mx.y < y0 or mn.y > y1 or mx.z < z0 or mn.z > z1: continue
    print("C nf=%-4d tris=%-4d mat=%-11s bb=(%6.3f,%6.3f,%6.3f)-(%6.3f,%6.3f,%6.3f) ctr=(%6.3f,%6.3f,%6.3f) size=(%5.3f,%5.3f,%5.3f) polys=%d" % (
        len(c['polys']), c['tris'], ','.join(sorted(c['mats'])), mn.x,mn.y,mn.z, mx.x,mx.y,mx.z, c['ctr'].x,c['ctr'].y,c['ctr'].z, c['size'].x,c['size'].y,c['size'].z, len(c['polys'])))
