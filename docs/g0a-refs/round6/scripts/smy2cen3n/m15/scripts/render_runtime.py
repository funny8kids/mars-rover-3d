# Render a lander GLB in its exact props.js runtime pose (Z-up Blender, three Y-up math converted).
# Usage: blender -b --python render_runtime.py -- <glb> <out_prefix> <terrain_json>
import bpy, sys, json, os, math
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--')+1:]
GLB, OUT, TJ = argv[0], argv[1], argv[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
# top-level root empty(s)
roots = [o for o in bpy.data.objects if o.parent is None]
print('roots', [(o.name, o.type) for o in roots], 'meshes', len(meshes))

# --- collect world coords of all mesh vertices and emulate three-space recentre ---
world_pts = []
for o in meshes:
    mw = o.matrix_world
    for v in o.data.vertices:
        q = mw @ v.co
        world_pts.append((q.x, q.z, -q.y))   # three coords
P = np.array(world_pts)
dx = (P[:,0].min() + P[:,0].max()) / 2
dz = (P[:,2].min() + P[:,2].max()) / 2
print('three local bbox min', P.min(0), 'max', P.max(0), 'recentre dx,dz', dx, dz)
# props.js placement
yx, yz = -60.0, 0.0
heightAt = -0.11697273321065012   # heightAt(-60,0) from src/world/height.js (verified by runtime_world_check)
pos = np.array([yx, heightAt + 0.45, yz])
# rotation R = Rx(0.25) Ry(0.6) Rz(1.45) (three Euler XYZ)
def Rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1]])
def Ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1]])
def Rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1]])
R = Rx(0.25) @ Ry(0.6) @ Rz(1.45)
S = np.diag([1.15,1.15,1.15,1.0])
M3 = np.eye(4); M3[:3,:3] = R[:3,:3] * 1.15
# three -> blender C(x,y,z)=(x,-z,y)
C = np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]], dtype=float)
Cinv = np.linalg.inv(C)
r4 = np.array([dx, 0.0, dz, 1.0])
Mb = C @ M3 @ Cinv
tb = C @ np.append(pos,1.0) - Mb @ (C @ r4)
Mb[:3,3] = tb[:3]
# sanity: expected world bbox in blender
Q = (P - r4[:3]) @ (R[:3,:3].T * 1.15) + pos
Qb = (C[:3,:3] @ Q.T).T
print('expected runtime blender bbox min', Qb.min(0), 'max', Qb.max(0))
Mbl = Matrix(Mb.tolist())
for o in roots:
    o.matrix_world = Mbl @ o.matrix_world
bpy.context.view_layer.update()

# --- terrain mesh from dumped heightAt grid ---
d = json.load(open(TJ))
x0, z0, step, nx, nz, hs = d['x0'], d['z0'], d['step'], d['nx'], d['nz'], d['heights']
verts = []
for j in range(nz):
    for i in range(nx):
        x = x0 + i*step; z = z0 + j*step; h = hs[j*nx+i]
        verts.append((x, -z, h))   # blender (x, -z_three, y_three)
faces = []
for j in range(nz-1):
    for i in range(nx-1):
        a = j*nx+i; b = a+1; c = a+nx; e = c+1
        faces.append((a,b,c)); faces.append((b,e,c))
me = bpy.data.meshes.new('terrain_patch'); me.from_pydata(verts, [], faces); me.update()
ob = bpy.data.objects.new('terrain_patch', me); bpy.context.scene.collection.objects.link(ob)
mat = bpy.data.materials.new('sand'); mat.use_nodes = True
bsdf = mat.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (0.42, 0.16, 0.07, 1)
bsdf.inputs['Roughness'].default_value = 0.95
me.materials.append(mat)
for poly in me.polygons: poly.use_smooth = True

# --- lighting + camera + render ---
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.samples = 12
scn.cycles.use_denoising = True
scn.render.resolution_x = 960; scn.render.resolution_y = 640
scn.render.film_transparent = False
world = bpy.data.worlds.new('W'); scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.22, 0.13, 0.10, 1); bg.inputs['Strength'].default_value = 0.6
sun_data = bpy.data.lights.new('sun', 'SUN'); sun_data.energy = 3.5; sun_data.angle = math.radians(2)
sun = bpy.data.objects.new('sun', sun_data); scn.collection.objects.link(sun)
sun.rotation_euler = (math.radians(55), 0, math.radians(35))

def cam_at(name, loc_three, look_three, lens=45):
    cam_data = bpy.data.cameras.new(name); cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data); scn.collection.objects.link(cam)
    l = Vector((loc_three[0], -loc_three[2], loc_three[1]))
    t = Vector((look_three[0], -look_three[2], look_three[1]))
    cam.location = l
    dirv = t - l
    cam.rotation_euler = dirv.to_track_quat('-Z', 'Y').to_euler()
    return cam

def shot(name, loc, look, lens=45):
    scn.camera = cam_at('cam_'+name, loc, look, lens)
    scn.render.filepath = OUT + '_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', scn.render.filepath)

# three-space camera positions (y up)
shot('threeq', (-51.0, 5.5, 10.0), (-63.6, 0.2, 1.5), 42)
shot('side', (-63.6, 0.5, 17.0), (-63.6, 0.3, 0.2), 50)
