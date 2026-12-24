"""Mesh helpers for the two flight-scene assets.

Blender world metres. The glTF exporter changes (x,y,z) to (x,z,-y).
Geometry is batched by material *inside* each moving assembly.
"""
import os
from math import tau, sin, cos
from pathlib import Path
import bpy
from mathutils import Vector


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS.clear()


MATERIALS = {}
# Linear albedos. Silver, ashen tiles and dark maraging steel stay separate in dust.
PALETTE = {
    'aft_steel': ((.425,.459,.475), .78,.35),
    'inox': ((.59,.631,.654), .78,.30),
    'cryo': ((.688,.719,.73), .39,.45),
    'ship_lip': ((.251,.285,.31), .74,.45),
    'weld': ((.242,.268,.279), .66,.49),
    'wire': ((.049,.057,.067), .58,.49),
    'ablator': ((.031,.032,.037), .16,.73),
    'wing_carbon': ((.041,.044,.05), .21,.66),
    'inconel': ((.184,.171,.145), .78,.45),
    'copper': ((.46,.204,.097), .67,.44),
    'ceramic': ((.73,.729,.712), .14,.55),
    'oxide': ((.417,.123,.044), .30,.60),
    'alloy': ((.372,.403,.427), .59,.4),
    'bare': ((.118,.148,.174), .56,.46),
    'safety': ((.82,.401,.042), .20,.42),
    'concrete': ((.293,.269,.249), .02,.8),
    'light_flood': ((.84,.916,.98), .12,.27),
    'light_red': ((.90,.045,.021), .14,.39),
    'light_deck': ((.96,.69,.36), .13,.42),
}


def material(tag):
    if tag in MATERIALS:
        return MATERIALS[tag]
    color, metal, rough = PALETTE[tag]
    obj = bpy.data.materials.new(tag if tag.startswith('light_') else 'sol_' + tag)
    if not obj.use_nodes:
        obj.use_nodes = True
    p = obj.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color,1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if tag.startswith("light"):
        p.inputs["Emission Color"].default_value = (*color,1)
        p.inputs["Emission Strength"].default_value = .6
    MATERIALS[tag] = obj
    return obj


def group(tag, parent=None, xyz=(0,0,0)):
    obj = bpy.data.objects.new(tag, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = xyz
    return obj


class Batch:
    # ── A6 rework: budget policy ────────────────────────────────────────────
    # Station / seam layout, material split and every part position are
    # byte-identical to the shipped builder. Only circumferential segment
    # counts on lathes and round beams are scaled so the stack lands inside
    # the m14 landmark gate (<=45k tris / <=70k verts).
    LATHE_SCALE = float(os.environ.get('RSB_STAR_LATHE', '0.58'))
    BEAM_SCALE = float(os.environ.get('RSB_STAR_BEAM', '0.52'))
    DROP_RECT_BEVEL = int(os.environ.get('RSB_STAR_DROP_RECT_BEVEL', '0'))

    def __init__(self, parent):
        self.parent = parent
        self.data = {}

    def add(self, m, verts, faces, smooth=False, name=None):
        key = (m, name)
        v, f, normals = self.data.setdefault(key, ([], [], []))
        count = len(v)
        v.extend(verts)
        f.extend(tuple(count+j for j in tri) for tri in faces)
        normals.extend([smooth]*len(faces))

    def beam(self, m, start, end, w, d=None, n=8, bevel=0):
        """Round sections use a radius. Rectangles use full widths."""
        p,q = Vector(start),Vector(end)
        axis = (q-p).normalized()
        basis = Vector((0,1,0)) if abs(axis.z)>.96 else Vector((0,0,1))
        r = basis.cross(axis).normalized()
        t = axis.cross(r)
        if d is None:
            n = max(6, int(round(n * self.BEAM_SCALE)))
            loop = [r*(w*cos(i*tau/n))+t*(w*sin(i*tau/n)) for i in range(n)]
        else:
            a,b = w/2,d/2
            f = min(a*.49,b*.49,bevel)
            if self.DROP_RECT_BEVEL:
                f = 0
            corners = [(a,b),(-a,b),(-a,-b),(a,-b)] if f==0 else [
                (a-f,b),(-a+f,b),(-a,b-f),(-a,-b+f),(-a+f,-b),(a-f,-b),(a,-b+f),(a,b-f)]
            loop = [r*x+t*y for x,y in corners]
        n = len(loop)
        verts = [tuple(c+x) for c in (p,q) for x in loop]
        faces = [tuple(reversed(range(n))), tuple(range(n,n*2))]
        for a in range(n):
            b=(a+1)%n
            faces.append((a,b,b+n,a+n))
        self.add(m,verts,faces)

    def box(self, m, x, y, z, w, d, h, bevel=0):
        self.beam(m,(x,y,z-h*.5),(x,y,z+h*.5),w,d,bevel=bevel)

    def radial(self, m, angle, radius, z, dr, width, h, bevel=0):
        # Vertical prism in a polar coordinate frame.
        p, q = cos(angle), sin(angle)
        a,b = dr*.5,width*.5
        f = min(a*.6,b*.6,bevel)
        corners = [(a,b),(-a,b),(-a,-b),(a,-b)] if f==0 else [
            (a-f,b),(-a+f,b),(-a,b-f),(-a,-b+f),(-a+f,-b),(a-f,-b),(a,-b+f),(a,b-f)]
        n = len(corners)
        v = [((radius+r)*p-s*q,(radius+r)*q+s*p,y) for y in (z-h/2,z+h/2) for r,s in corners]
        f = [tuple(reversed(range(n))), tuple(range(n,n*2))]
        for i in range(n):
            j=(i+1)%n
            f.append((i,j,j+n,i+n))
        self.add(m,v,f)

    def lathe(self, m, profile, n=64, origin=(0,0), arc=tau, a0=0, name=None, smooth=True):
        """Counterclockwise cross-section points given as (height, radius)."""
        # Keep small details readable; only scale the big circumferential runs.
        n = max(8, int(round(n * self.LATHE_SCALE)))
        full = abs(arc-tau)<1e-6
        stride = n if full else n+1
        xy = [(cos(a0+i*arc/n),sin(a0+i*arc/n)) for i in range(stride)]
        v = [(origin[0]+c*r,origin[1]+s*r,y) for y,r in profile for c,s in xy]
        f = []
        for i in range(len(profile)-1):
            for j in range(n):
                k,l = stride*i+j,stride*i+(j+1)%stride
                f.append((k,l,l+stride,k+stride))
        self.add(m,v,f,smooth=smooth,name=name)

    def ring(self, m, z, r, h, w, n=64, origin=(0,0)):
        p = z-h/2
        self.lathe(m,[(p,r),(p+h,r),(p+h,r-w),(p,r-w),(p,r)],n,origin,smooth=False)

    def bridge(self,m,p,q,n,colour='safety',h=.85):
        for i in range(n+1):
            a = Vector(p).lerp(Vector(q),i/n)
            self.beam(m,a,a+Vector((0,0,h)),.03,.03)
        for dz in (.42*h,h):
            off = Vector((0,0,dz))
            self.beam(colour,Vector(p)+off,Vector(q)+off,.043,.043)

    def finish(self):
        for (tag,name),(v,f,smooth) in self.data.items():
            key = name or self.parent.name+'_'+tag
            mesh = bpy.data.meshes.new(key)
            mesh.from_pydata(v, [], f)
            mesh.polygons.foreach_set('use_smooth',smooth)
            mesh.validate()
            mesh.update()
            obj = bpy.data.objects.new(key, mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.parent = self.parent
            mesh.materials.append(material(tag))


def export(name):
    target = Path(os.getenv('RSB_OUT', Path(__file__).resolve().parents[2] / 'public/assets'))
    target.mkdir(parents=True, exist_ok=True)
    out = target / (name+'.glb')
    tris = sum(len(f.vertices)-2 for mesh in bpy.data.meshes for f in mesh.polygons)
    rc = bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_yup=True,
        export_texcoords=False, export_animations=False, export_extras=True, export_cameras=False)
    if 'FINISHED' not in rc:
        raise RuntimeError('glTF export failed')
    print(name, out.stat().st_size, 'bytes', tris, 'triangles')
