import bpy, bmesh, sys
from mathutils import Vector
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
print('matrix_world identity?', all(abs(mw[i][j]-(1 if i==j else 0))<1e-6 for i in range(4) for j in range(4)))
print('verts', len(me.vertices), 'polys', len(me.polygons))
# welded analysis to find shells
bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5.363*2e-5)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
nm=[e for e in bm.edges if len(e.link_faces)>2]
print('nm edges', len(nm))
nm_positions=set()
for e in nm: nm_positions.update((round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)) for v in e.verts)
print('nm vertex coords', sorted(nm_positions))
# build cut-components in welded bm
seed=nm[0].link_faces[0]
def comp_from(seed):
    seen={seed.index}; stack=[seed]; out=[]
    while stack:
        cur=stack.pop(); out.append(cur)
        for e in cur.edges:
            if len(e.link_faces)>2: continue
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); stack.append(nf)
    return out
# find the full 88 comp without cutting
seen={seed.index}; stack=[seed]; full=[]
while stack:
    cur=stack.pop(); full.append(cur)
    for e in cur.edges:
        for nf in e.link_faces:
            if nf.index not in seen: seen.add(nf.index); stack.append(nf)
print('full comp faces', len(full))
# shells within full: cut NM edges
rem=set(f.index for f in full); shells=[]
while rem:
    idx=next(iter(rem)); f=bm.faces[idx]
    seen={f.index}; stack=[f]; sub=[]
    while stack:
        cur=stack.pop(); sub.append(cur)
        for e in cur.edges:
            if len(e.link_faces)>2: continue
            for nf in e.link_faces:
                if nf.index not in seen: seen.add(nf.index); stack.append(nf)
    for x in sub: rem.discard(x.index)
    shells.append(sub)
print('shells', len(shells), [len(s) for s in shells])
shell_of_face={}
for si,sub in enumerate(shells):
    for f in sub: shell_of_face[f.index]=si
# map welded faces back to raw polygons by matching vertex coordinates set (polygon vertex set)
# build raw lookup: rounded coord -> raw vert indices used by raw polygons
from collections import defaultdict
raw_at=defaultdict(list)
for v in me.vertices:
    q=mw @ v.co
    raw_at[(round(q.x,5),round(q.y,5),round(q.z,5))].append(v.index)
print('raw vertex multiplicity at NM coords:')
for pos in sorted(nm_positions):
    vids=raw_at[pos]
    # which shells use raw polygons containing these raw verts
    shells_using=defaultdict(int)
    for poly in me.polygons:
        if any(vi in vids for vi in poly.vertices):
            # find welded face by centroid match? use coords set
            pcs=[mw @ me.vertices[vi].co for vi in poly.vertices]
            # locate bm face by matching rounded vertex coordinate sets
            key=tuple(sorted((round(c.x,5),round(c.y,5),round(c.z,5)) for c in pcs))
            # build lookup below
            pass
    print(' pos',pos,'raw vids',len(vids))
# build welded face key -> shell
fkey={}
for f in bm.faces:
    key=tuple(sorted((round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)) for v in f.verts))
    fkey.setdefault(key,[]).append(f.index)
stats=defaultdict(int)
for pos in sorted(nm_positions):
    vids=raw_at[pos]
    use=defaultdict(set)
    for poly in me.polygons:
        if any(vi in vids for vi in poly.vertices):
            pcs=[mw @ me.vertices[vi].co for vi in poly.vertices]
            key=tuple(sorted((round(c.x,5),round(c.y,5),round(c.z,5)) for c in pcs))
            fl=fkey.get(key,[])
            for fi in fl:
                if fi in shell_of_face: use[tuple(vids) if len(vids)<=1 else ('multi',)].add(shell_of_face[fi])
    print(' pos',pos,'raw vids',len(vids), 'shell usage', {k:sorted(v) for k,v in use.items()})
# detail: for each pos, list raw vertex ids and shells of polygons using each raw vid
for pos in sorted(nm_positions):
    vids=raw_at[pos]
    for vid in vids:
        shs=set()
        for poly in me.polygons:
            if vid in poly.vertices:
                pcs=[mw @ me.vertices[vi].co for vi in poly.vertices]
                key=tuple(sorted((round(c.x,5),round(c.y,5),round(c.z,5)) for c in pcs))
                for fi in fkey.get(key,[]):
                    if fi in shell_of_face: shs.add(shell_of_face[fi])
        print('  pos',pos,'raw vid',vid,'shells',sorted(shs))
