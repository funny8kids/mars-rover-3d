"""Outer ring landmarks. Rebuild with blender -b -P tools/blender/sol_outposts.py

All dimensions in metres. Local -Y faces the approach, +Z is up.
The four top-level empties are independent kits seated by outposts.js.
"""
from functools import lru_cache
from math import sin, cos, pi, tau
from pathlib import Path
from collections import defaultdict

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

root = Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def coat(label, rgb, rough=.32, metal=.16, lum=0):
    mat = bpy.data.materials.new('post_' + label)
    if not mat.node_tree:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF').inputs
    bsdf['Base Color'].default_value = (*rgb, 1)
    bsdf['Metallic'].default_value = metal
    bsdf['Roughness'].default_value = rough
    if lum:
        bsdf['Emission Color'].default_value = (*rgb, 1)
        bsdf['Emission Strength'].default_value = lum
    return mat


def finish(bm, bevel, segments=1):
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges)+list(bm.verts), offset=bevel,
                        segments=segments, profile=.5, clamp_overlap=True)
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return verts, faces


@lru_cache(None)
def primitive(size, bevel, sides=0, seg=1):
    bm = bmesh.new()
    if sides:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=size[0],
                              radius2=size[1], depth=size[2])
    else:
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=Vector(size), verts=list(bm.verts))
    return finish(bm, bevel, seg)


def link(obj, xyz=(0, 0, 0)):
    scene.collection.objects.link(obj)
    obj.location = xyz
    return obj


class Parts:
    def __init__(self):
        self.sections = defaultdict(lambda: ([], []))

    def geometry(self, shape, mat, loc=(0,0,0), rot=None):
        points, faces = self.sections[mat]
        vertices, polygons = shape
        n = len(points)
        if isinstance(rot, tuple):
            rot = Euler(rot).to_matrix()
        offset = Vector(loc)
        points.extend(offset + (rot@v if rot is not None else v) for v in vertices)
        faces.extend(tuple(n+i for i in f) for f in polygons)

    def box(self, pos, dims, mat, bevel=0, rot=None, seg=1):
        self.geometry(primitive(dims, bevel, seg=seg), mat, pos, rot)

    def bar(self, a, b, width, height, mat, bevel=0):
        v = Vector(b)-Vector(a)
        self.box((Vector(a)+Vector(b))*.5, (width,height,v.length), mat,
                 bevel, v.to_track_quat('Z','Y').to_matrix())

    def rod(self, a, b, r, mat, bevel=0, sides=10, r2=None):
        v = Vector(b)-Vector(a)
        self.geometry(primitive((r,r2 or r,v.length),bevel,sides),
                      mat,(Vector(a)+Vector(b))*.5,v.to_track_quat('Z','Y').to_matrix())

    def shell(self, rings, mat, bevel=.005):
        bm = bmesh.new()
        loops = [[bm.verts.new(Vector(p)) for p in row] for row in rings]
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1][::-1])
        for a,b in zip(loops,loops[1:]):
            for i in range(len(a)):
                bm.faces.new([a[i-1],a[i],b[i],b[i-1]])
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        self.geometry(finish(bm,bevel),mat)

    def panel(self, pts, delta, mat, bevel=.004):
        self.shell([pts,[Vector(p)+Vector(delta) for p in pts]],mat,bevel)

    def mesh(self, name):
        geo = bpy.data.meshes.new(name)
        verts, faces, slots = [], [], []
        for i, (mat, (points, polys)) in enumerate(self.sections.items()):
            geo.materials.append(mat)
            off = len(verts)
            verts.extend(points)
            faces.extend(tuple(off+j for j in face) for face in polys)
            slots.extend([i]*len(polys))
        geo.from_pydata(verts, [], faces)
        geo.polygons.foreach_set('material_index', slots)
        geo.update()
        return geo

    def make(self, name):
        return link(bpy.data.objects.new(name,self.mesh(name)))



chalk = coat('ceramic', (.786,.778,.706), .37, .13)
steel = coat('steel', (.286,.339,.391), .41, .52)
slate = coat('slate', (.082,.118,.154), .52, .33)
ink = coat('graphite', (.021,.031,.045), .55, .12)
glass = coat('glass', (.018,.075,.115), .18, .37)
blue = coat('blue', (.025,.282,.63))
jade = coat('jade', (.014,.427,.292))
gold = coat('amber', (.956,.373,.021))
rescue = coat('vermilion', (.879,.082,.027))
light = coat('room', (.75,.884,1), .22,.08,1.0)
status = coat('power', (.068,.819,.768), .24,.03,1.4)
marker = coat('warning', (1,.091,.017), .3,.03,1.2)
signs = (-1,1)


def mount(name, parent=None, pos=(0,0,0), kit=None):
    node = link(bpy.data.objects.new(name,kit.mesh(name) if kit else None),pos)
    node.parent = parent
    return node


def short(kit):
    return kit.box,kit.bar,kit.rod,kit.panel


def ring(kit, centre, radius, thickness, depth, mat, axis='Z', sides=32):
    # Closed flanged rims with open centres. Both the inner and outer faces
    # are needed when seen obliquely from the road.
    positions, faces = [], []
    for i in range(sides):
        a = i*tau/sides
        j = i*4
        for r,d in ((radius,-depth/2),(radius,depth/2),(radius-thickness,depth/2),(radius-thickness,-depth/2)):
            x,y = r*cos(a),r*sin(a)
            v = (x,y,d) if axis=='Z' else (x,-d,y)
            positions.append(Vector(v))
        for k in range(4):
            faces.append((j+k,(j+4+k)%(sides*4),(j+4+(k+1)%4)%(sides*4),j+(k+1)%4))
    kit.geometry((positions,faces),mat,centre)


def plinth(code, accent):
    station = mount('station_'+code)
    shell = Parts()
    B,L,R,P = short(shell)
    outline = [(-9.55,-5.36),(9.55,-5.36),(10.86,-4.01),(10.86,2.31),
               (7.65,4.62),(-7.65,4.62),(-10.86,2.31),(-10.86,-4.01)]
    for h,depth,scale,mat in ((.21,2.35,.992,ink),(.36,.19,1,steel),(.43,.085,.988,slate)):
        P([(x*scale,y*scale,h) for x,y in outline],(0,0,-depth),mat,.027)
    for i in range(-4,5):
        B((i*2.1,-5.296,.215),(2.01,.148,.252),ink,.023)
        B((i*2.1,-5.381,.262),(1.922,.025,.066),accent)
        B((i*2.1,-5.401,.203),(.668,.022,.055),status)
        B((i*2.1,-4.883,.435),(2.036,.711,.032),steel)
        for j in signs:
            B((i*2.1+j*.897,-4.883,.46),(.053,.49,.022),ink)
    for s in signs:
        B((10.67*s,-.824,.494),(.233,5.914,.166),steel,.014)
        # End-on illuminated ID facing the two directions of ring traffic.
        B((9.83*s,-4.109,1.91),(.464,.482,2.936),ink,.047)
        B((9.83*s,-4.109,2.975),(.622,1.644,1.678),slate,.077)
        B((9.83*s,-4.109,3.847),(.638,1.654,.156),accent,.025)
        B((9.83*s,-4.109,3.964),(.432,1.461,.078),status,.011)
        for j in range(3):
            B((9.83*s,-4.365,.946+j*.313),(.417,.052,.139),accent)
        for y in (-3.544,-.6,1.94):
            B((10.64*s,y,.764),(.263,.342,.694),ink,.031)
            B((10.64*s,y,1.123),(.238,.298,.114),status,.018)
        for i in range(4):
            B((s*(8.72-i*.24),-5.18,.469),(.126,.448,.031),accent,0,(0,0,s*.55))
    return station,shell


def console(kit,x,y,z,w,h,accent):
    # A cast lightbox. The front inset receives the bilingual print at runtime.
    B,L,R,P = short(kit)
    B((x,y+.17,z),(w+.31,.44,h+.32),ink,.077)
    B((x,y-.042,z),(w+.107,.088,h+.099),steel,.025)
    for s in signs:
        B((x+s*(w*.5+.088),y-.07,z),(.108,.133,h*.84),accent,.015)
        B((x+s*w*.427,y-.094,z+h*.5+.113),(.79,.052,.055),status)
        B((x+s*w*.34,y+.621,z),(.231,.883,h*.648),slate,.031)


def access(kit,x,y,z,accent):
    B,L,R,P = short(kit)
    B((x,y,z+1.17),(1.763,.236,2.382),ink,.077)
    for s in signs:
        B((x+.378*s,y-.108,z+1.136),(.722,.145,2.132),steel,.034)
        B((x+.378*s,y-.193,z+1.487),(.537,.028,.642),glass,.012)
        B((x+.378*s,y-.192,z+.415),(.664,.031,.118),accent)
        B((x+.14*s,y-.217,z+.944),(.063,.094,.252),ink,.012)
    B((x,y-.134,z+2.239),(.985,.159,.107),status,.016)
    B((x,y-.275,z+.066),(2.014,.565,.142),slate,.021)


def handrail(kit,a,b,mat):
    A,C = Vector(a),Vector(b)
    count = max(1,int((C-A).length/1.32))
    for i in range(count+1):
        p = A.lerp(C,i/count)
        kit.rod(p,p+Vector((0,0,.984)),.039,mat,0,7)
    for h in (.46,.948):
        u = Vector((0,0,h))
        kit.rod(A+u,C+u,.036,mat,0,7)


def equipment(kit,x,y,w,h,accent):
    B,L,R,P = short(kit)
    B((x,y,.418+h/2),(w,3.12,h),chalk,.168)
    B((x,y,h+.353),(w+.124,3.25,.188),slate,.03)
    B((x,y-1.53,h*.57+.44),(w-.173,.167,h*.72),ink,.039)
    for j in range(7):
        B((x,y-1.642,.448+h*(.281+j*.091)),(w-.354,.147,.086),steel,0,(.28,0,0))
    for s in signs:
        B((x+s*(w*.5-.094),y-1.67,h*.5+.527),(.17,.146,h*.83),accent)
    for j in (-1,0,1):
        B((x+.251*j,y-1.679,h+.173),(.178,.035,.091),status)


def beacon(kit,x,y,z):
    kit.rod((x,y,z),(x,y,z+.43),.137,ink,.012)
    kit.rod((x,y,z+.41),(x,y,z+.681),.135,marker,.024)
    kit.rod((x,y,z+.684),(x,y,z+.739),.12,steel)


def building(kit,x,y,w,d,h,accent,n):
    B,L,R,P = short(kit)
    B((x,y,.43+h*.5),(w,d,h),slate,.214)
    B((x,y,h+.295),(w+.175,d+.2,.31),chalk,.063)
    B((x,y,.712),(w+.104,d+.109,.569),ink,.053)
    front = y-d/2
    for i in range(n):
        px = x+w*((i+.5)/n-.5)
        B((px,front-.021,h*.79+.253),(w/n-.115,.143,h*.296),glass,.025)
        B((px,front-.106,h*.90+.249),(w/n-.207,.099,.048),light)
        B((px,front-.054,1.39),(w/n-.129,.14,.791),steel,.031)
    for side in signs:
        B((x+side*(w/2-.177),front-.17,h*.5+.47),(.31,.37,h*.992),accent,.052)
        B((x+side*w/2,y,h*.704+.269),(.128,d-.358,.901),glass,.046)
        B((x+side*(w/2+.075),y,h*.704+.64),(.063,d-.478,.071),light)


# NORTH | Deep-space aperture array.
N,hull = plinth('N',blue)
B,L,R,P = short(hull)
building(hull,0,-.28,12.7,6.82,3.65,blue,9)
access(hull,0,-3.84,.445,blue)
console(hull,0,-4.61,3.42,9.31,1.27,blue)
for side in signs:
    equipment(hull,side*8.32,-1.623,3.05,2.73,blue)
    handrail(hull,(side*6.13,-3.49,4.103),(side*6.13,2.96,4.103),steel)
    handrail(hull,(side*3.34,-3.49,4.103),(side*6.13,-3.49,4.103),steel)
    for j in range(3):
        x = side*(7.36+j*.91)
        R((x,1.1,.44),(x,1.1,4.18-j*.375),.393,chalk,.046,16)
        for z in (.88,2.83):
            R((x,1.1,z),(x,1.1,z+.13),.418,blue,0,16)
    R((side*5.56,-2.84,4.1),(side*5.56,-2.84,7.265),.093,steel,0,10,.046)
    beacon(hull,side*5.56,-2.84,7.182)
for z,r,h,mat in ((4.073,3.79,.33,ink),(4.41,3.48,.42,blue),(4.81,3.14,.657,chalk),(5.482,3.23,.331,slate)):
    R((0,.963,z),(0,.963,z+h),r,mat,.059,32)
ring(hull,(0,.963,5.423),3.154,.072,.106,status)
mount('N_control',N,kit=hull)
yoke = Parts()
B,L,R,P = short(yoke)
R((0,0,0),(0,0,.653),3.02,steel,.051,32)
for s in signs:
    P([(2.61*s,-1.71,.466),(2.61*s,1.734,.466),(2.61*s,.737,6.167),(2.61*s,-.746,6.167)],
      (-s*.85,0,0),chalk,.067)
    L((2.61*s,-.07,5.514),(2.61*s,-.984,1.123),.182,.246,blue,.025)
    R((1.32*s,0,6.11),(2.92*s,0,6.11),.553,ink,.041,24)
    R((2.90*s,0,6.11),(3.059*s,0,6.11),.636,blue,.033,18)
    R((3.05*s,0,6.11),(3.10*s,0,6.11),.206,status,.012,14)
turntable = mount('N_turn',N,(0,.963,5.806),yoke)

dish = Parts()
B,L,R,P = short(dish)
# 28 independent bays follow a common parabola. Slim dark joints and discrete
# rim plates keep the concave face readable even with direct sun on the aperture.
def bowl(r,a,offset=0):
    return (r*cos(a),-.612-r*r*.046+offset,r*sin(a))
for j in range(28):
    a,b = j*tau/28,(j+1)*tau/28
    for k in range(4):
        r0,r1 = .715+1.489*k,.715+1.489*(k+1)
        mat = blue if k==3 and j%7 in (0,1) else chalk
        P([bowl(r0+.019,a+.003),bowl(r1-.019,a+.003),bowl(r1-.019,b-.003),bowl(r0+.019,b-.003)],
          (0,.148,0),mat,0)
        if j%2==0:
            R(bowl(r0,a,.172),bowl(r1,a,.172),.071,steel,0,7)
    R(bowl(6.69,a,.035),bowl(6.69,b,.035),.107,slate,0,8)
    if j%2==0:
        R((1.21*cos(a),.216,1.21*sin(a)),bowl(5.349,a,.153),.068,steel,0,8)
    if j%7==0:
        R(bowl(6.437,a),(.325*cos(a),-5.871,.325*sin(a)),.063,slate,0,8)
        R(bowl(5.9,a+.41),(.325*cos(a),-5.871,.325*sin(a)),.033,steel,0,6)
        R(bowl(6.69,a),bowl(6.69,b),.115,status,0,10)
R((0,.816,0),(0,-.729,0),1.49,slate,.064,32,.831)
R((0,0,0),(2.236,0,0),.386,steel,.021,16)
R((0,0,0),(-2.236,0,0),.386,steel,.021,16)
R((0,-.721,0),(0,-1.16,0),.688,blue,.027,24,.491)
R((0,-1.132,0),(0,-1.267,0),.451,status,.021,18)
R((0,-5.215,0),(0,-5.832,0),.223,ink,.018,16,.521)
R((0,-5.832,0),(0,-6.167,0),.525,blue,.046,16)
R((0,-6.141,0),(0,-6.284,0),.329,status,.021,16)
mount('N_dish',turntable,(0,0,6.11),dish)

# EAST | High mast and two helical low-altitude harvesters.
E,hull = plinth('E',jade)
B,L,R,P = short(hull)
building(hull,0,-.14,9.85,6.92,3.78,jade,7)
access(hull,0,-3.78,.43,jade)
console(hull,0,-4.61,3.44,9.31,1.27,jade)
R((0,.627,4.15),(0,.627,18.59),1.441,chalk,.044,32,.622)
for z,r,h,mat in ((4.21,1.74,.52,ink),(4.77,1.61,.281,jade),(5.09,1.456,.133,status),
                  (7.22,1.291,.51,jade),(8.00,1.246,.174,jade),(13.8,.956,.204,steel),
                  (17.64,.92,.132,jade),(17.84,.95,.86,slate)):
    R((0,.627,z),(0,.627,z+h),r,mat,.017,24)
B((0,.292,18.728),(1.991,4.218,1.744),chalk,.329,seg=2)
B((0,.721,19.58),(1.812,2.841,.323),jade,.147)
for side in signs:
    x = side*7.83
    B((.981*side,.9,18.739),(.088,1.62,.609),ink,.089)
    for j in range(5):
        B((1.029*side,.277+j*.29,18.77),(.071,.141,.466),steel)
    equipment(hull,x,-1.947,4.154,2.614,jade)
    B((x,.119,2.769),(4.756,5.644,.34),slate,.062)
    for j in signs:
        R((x+1.708*j,2.135,.44),(x+1.708*j,2.135,2.764),.177,steel)
    handrail(hull,(x-2.247,-2.589,2.96),(x+2.247,-2.589,2.96),steel)
    R((x,.155,2.92),(x,.155,9.99),.142,ink,.011,12)
    R((x,.155,2.933),(x,.155,3.617),.631,jade,.069,18)
    beacon(hull,x,.155,9.962)
    helix = Parts()
    for level in (0,6.116):
        ring(helix,(0,0,level),1.543,.093,.138,slate,'Z',24)
        for j in range(3):
            a = j*tau/3
            helix.rod((0,0,level),(1.489*cos(a),1.489*sin(a),level),.063,steel,0,8)
    for j in range(3):
        def rim(i,r,extra):
            a = j*tau/3+i*.14+extra
            return (r*cos(a),r*sin(a),6.116*i/15)
        blade = [[rim(i,r,u) for r,u in ((1.376,-.205),(1.478,.237),(1.354,.158),(1.272,-.159))] for i in range(16)]
        helix.shell(blade,jade if j==1 else chalk,0)
    mount('E_helix_left' if side<0 else 'E_helix_right',E,(x,.155,3.719),helix)
    # Battery racks with charge strips and a pair of insulated DC trunks.
    for j in range(3):
        px = side*(1.714+1.24*j)
        B((px,-3.686,1.483),(1.123,.272,1.423),ink,.039)
        for k in range(3):
            B((px,-3.811,1.032+.448*k),(1.024,.083,.358),steel,.027)
            B((px+.294*side,-3.862,1.069+.448*k),(.278,.035,.073),status,.006)
    for y in (-3.71,-3.97):
        R((side*4.462,y,.614),(side*6.052,y,.614),.086,jade,.009,9)
beacon(hull,0,1.523,19.742)
mount('E_control',E,kit=hull)
rotor = Parts()
B,L,R,P = short(rotor)
for j in range(3):
    a = tau*j/3
    def blade_profile(r,width,sweep,twist):
        pts = []
        for t,b in ((-.50,.0),(-.33,.112),(-.06,.137),(.241,.079),(.50,0),(.07,-.044),(-.37,-.05)):
            lateral = sweep+width*(cos(twist)*t-sin(twist)*b)
            depth = width*(cos(twist)*b+sin(twist)*t)
            pts.append((r*sin(a)+lateral*cos(a),depth,r*cos(a)-lateral*sin(a)))
        return pts
    airfoil = [
        (.52,.59,0,.507), (1.63,.829,.051,.403), (3.19,1.38,.088,.264),
        (5.62,1.026,.087,.171), (7.87,.83,-.104,.091),
        (8.56,.742,-.151,.061), (8.91,.684,-.188,.038), (10.21,.457,-.342,.017),
        (10.83,.171,-.657,.005)]
    rings = [blade_profile(*p) for p in airfoil]
    for lo,hi,mat in ((0,1,slate),(1,4,chalk),(4,5,jade),(5,6,chalk),(6,8,jade)):
        rotor.shell(rings[lo:hi+1],mat,0)
    R((.379*sin(a),0,.379*cos(a)),(1.56*sin(a),0,1.56*cos(a)),.391,steel,.024,18,.326)
R((0,.463,0),(0,-.364,0),1.129,jade,.056,24,.946)
R((0,-.349,0),(0,-.501,0),.958,status,.026,24)
R((0,-.499,0),(0,-1.645,0),.936,chalk,.091,24,.198)
mount('E_rotor',E,(0,-2.01,18.708),rotor)

# SOUTH | Twin powered sheaves, working hoist, elevated ore chute.
S,hull = plinth('S',gold)
B,L,R,P = short(hull)
for s in signs:
    for j in signs:
        a = (s*4.443,1.01+j*2.814,.521)
        b = (s*2.996,.215+j*1.359,15.671)
        B((a[0],a[1],.893),(1.078,1.003,1.01),slate,.108)
        L(a,b,.478,.39,gold,.028)
        at = lambda k: Vector(a).lerp(Vector(b),k/6)
        for k in range(6):
            p = at(k)
            B(p,(.593,.526,.293),ink,.011)
            end = at(k+1)
            end.y = 2*(1.01+(.215-1.01)*(k+1)/6)-end.y
            L(p,end,.173,.156,steel,.016)
    for k in range(1,7):
        x = s*(4.443-1.447*k/6)
        y = 1.01-.795*k/6
        r = 2.814-1.455*k/6
        L((x,y-r,.521+k*2.525),(x,y+r,.521+k*2.525),.218,.218,gold)
    B((s*2.261,-1.422,7.057),(.251,.377,13.26),ink,.034)
    B((s*2.259,-1.636,7.057),(.117,.076,13.217),steel,.012)
    for k in range(5):
        z = 1.24+k*2.447
        L((s*2.26,-1.43,z),(s*(4.44-.229*k),-1.58+.128*k,z),.177,.189,slate)
        B((s*2.259,-1.7,z),(.148,.085,.548),status)
    B((s*2.982,-2.302,13.698),(.673,.774,1.785),slate,.063)
    R((s*2.003,-2.723,15.294),(s*2.003,.382,15.294),.339,steel,.027,16)
    L((s*.632,-.542,13.114),(s*2.003,-1.18,15.294),.245,.462,gold)
    L((s*3.3,-.542,13.114),(s*2.003,-1.18,15.294),.245,.462,gold)
    beacon(hull,s*3.586,-1.436,13.732)
    wheel = Parts()
    ring(wheel,(0,0,0),1.654,.242,.508,ink,'Y',32)
    for edge in signs:
        ring(wheel,(0,edge*.261,0),1.743,.161,.107,gold,'Y',32)
    for j in range(8):
        a = tau*j/8
        wheel.bar((0,0,0),(1.588*cos(a),0,1.588*sin(a)),.178,.184,gold)
    wheel.rod((0,-.387,0),(0,.262,0),.399,slate,.021,16)
    wheel.rod((0,-.408,0),(0,-.385,0),.268,status,0,14)
    mount('S_wheel_left' if s<0 else 'S_wheel_right',S,(s*2.003,-2.218,15.294),wheel)

B((0,.046,13.184),(8.169,3.049,.59),slate,.051)
B((0,-1.543,13.142),(8.216,.141,.382),gold,.041)
for z in (3.285,7.644,11.94):
    B((0,2.088,z),(8.16,.372,.358),steel)
    for s in signs:
        L((0,2.088,z),(s*3.472,2.251,z-3.024),.243,.176,slate)
for x in (-3.082,-2.489):
    R((x,-2.089,.442),(x,-2.089,12.851),.064,steel)
for i in range(34):
    R((-3.082,-2.089,.642+i*.358),(-2.489,-2.089,.642+i*.358),.047,steel,0,7)
for i in range(5):
    ring(hull,(-2.785,-2.13,2.61+i*2.15),.461,.048,.063,gold,'Z',14)
# Sign cantilever and ore reception bay.
for s in signs:
    L((s*3.22,-1.138,11.524),(s*3.22,-4.111,11.524),.277,.318,slate)
    L((s*3.22,-1.138,12.96),(s*3.22,-4.111,11.524),.161,.192,gold)
console(hull,0,-4.266,11.526,9.31,1.27,gold)
building(hull,-7.451,-.276,5.313,6.094,3.51,gold,4)
access(hull,-7.467,-3.446,.44,gold)
R((-7.441,.833,3.855),(-7.441,.833,6.911),1.784,gold,.066,16,1.546)
for z in (4.23,5.474,6.673):
    ring(hull,(-7.441,.833,z),1.858-.08*(z-4.23),.167,.173,slate,'Z',16)
B((7.441,0,1.321),(5.453,5.72,1.766),slate,.133)
for s in signs:
    P([(4.832,-2.719*s,2.164),(9.829,-2.719*s,2.164),(10.083,-2.719*s,4.674),
       (4.721,-2.719*s,4.674)],(0,s*.468,0),gold,.041)
    B((7.433,-2.721*s,4.649),(5.431,.628,.273),ink,.015)
    for j in range(5):
        B((5.431+j,-2.888*s,3.218),(.384,.148,1.273),slate,.024,(0,.36,0))
for j in range(3):
    for k in range(4):
        z = 4.307+.229*sin(j*8+k)
        R((5.438+j*1.59,k*1.061-1.627,z-.229),(5.164+j*1.571,k*1.039-1.611,z+.581),.976,ink,0,6,.507)
L((7.319,1.48,4.988),(1.162,1.48,9.003),1.718,.446,steel,.022)
for y in (.603,2.341):
    L((7.319,y,5.207),(1.162,y,9.222),.236,.435,gold)
B((0,-2.131,.484),(4.424,3.73,.133),ink,.023)
mount('S_headframe',S,kit=hull)
cage = Parts()
B,L,R,P = short(cage)
for z in (.126,2.83):
    B((0,0,z),(4.335,2.656,.256),gold,.052)
    B((0,0,z+.111),(4.061,2.631,.081),steel,.031)
for s in signs:
    for t in signs:
        B((s*1.889,t*1.168,1.57),(.252,.298,2.656),ink,.023)
        B((s*1.734,t*1.169,1.57),(.142,.221,2.656),gold,.015)
    L((s*1.897,-1.166,.21),(s*1.897,1.166,2.718),.173,.14,steel)
    L((s*1.897,1.166,.21),(s*1.897,-1.166,2.718),.177,.134,steel)
B((0,-1.202,.82),(3.552,.163,.987),gold,.018)
for j in range(-4,5):
    B((j*.357,-1.298,.813),(.179,.028,.905),ink,.005,(0,.396,0))
for j in range(-5,6):
    B((j*.285,-1.194,1.997),(.068,.098,1.544),slate)
B((0,-1.323,2.792),(3.88,.071,.144),light)
B((0,.196,.892),(2.694,1.505,1.049),slate,.083)
B((0,.196,1.428),(2.881,1.687,.145),steel,.041)
mount('S_cage',S,(0,-2.195,.65),cage)
cable = Parts()
for s in signs:
    cable.rod((s*.362,0,0),(s*.362,0,-1),.071,ink,0,8)
mount('S_lines',S,(0,-2.195,15.294),cable)

# WEST | Rescue squadron. Open span canopy and a lift-fan medevac shuttle.
W,hull = plinth('W',rescue)
B,L,R,P = short(hull)
B((0,3.415,3.436),(17.63,.462,5.98),slate,.153)
B((0,3.396,6.788),(11.23,.432,1.256),ink,.064)
for j in range(7):
    B(((j-3)*1.48,3.096,6.626),(1.337,.18,.591),glass,.031)
    B(((j-3)*1.48,2.999,6.857),(1.191,.04,.061),light)
B((0,3.144,3.101),(11.94,.194,5.623),ink,.037)
for j in range(11):
    B((0,2.996,.678+.477*j),(11.434,.173,.397),slate,.029)
B((0,-.668,.491),(13.434,8.859,.11),steel,.032)
for s in signs:
    # Red folded side portals, brace ties and segmented light strips.
    building(hull,8.547*s,-.171,3.306,5.858,4.079,rescue,3)
    access(hull,8.604*s,-3.216,.434,rescue)
    for y in (-3.518,.264,3.278):
        coords = [(s*7.185,y,.497),(s*7.185,y,4.711),(s*5.502,y,6.677),(s*2.633,y,7.442),(0,y,7.442)]
        for i,(a,b) in enumerate(zip(coords,coords[1:])):
            L(a,b,.526,.529,rescue if y<0 else slate,.037)
            if y<0 and i<3:
                L((a[0]*.986,a[1]-.273,a[2]),(b[0]*.986,b[1]-.273,b[2]),.139,.094,light,.014)
    P([(s*10.24,-3.197,4.722),(s*7.749,-3.197,4.722),(s*5.581,-3.197,7.196),
       (s*10.24,-3.197,6.475)],(0,5.672,0),chalk,.094)
    B((s*8.672,-3.218,5.638),(2.742,.23,1.245),ink,.089)
    for k in range(4):
        B(((7.655+k*.682)*s,-3.361,5.636),(.568,.125,.924),glass,.021)
        B(((7.655+k*.682)*s,-3.422,6.018),(.493,.036,.093),light)
    L((s*2.45,-3.261,7.442),(s*10.373,-3.261,6.713),.365,.371,rescue,.054)
    B((s*7.76,-.257,6.995),(5.158,6.21,.293),chalk,.051,(0,s*.094,0))
    beacon(hull,s*9.843,-2.491,6.957)
    for j in range(4):
        y = -3.366+j*1.75
        L((s*6.628,y,.567),(s*6.628,y+1.072,.567),.112,.044,status)
        L((s*4.648,y+.077,.567),(s*4.648,y+.771,.567),.112,.044,chalk)
    for j in range(5):
        B((s*(1.836+j*.914),-4.394,.56),(.462,.112,.046),chalk,0,(0,0,.601*s))
    B((s*5.453,-.172,6.681),(.184,6.036,.091),light,.022)
# Crown and roll-up door trim. A short leading edge leaves the parked nose in sunlight.
B((0,.008,7.482),(5.397,6.743,.318),chalk,.074)
for side in signs:
    B((side*4.087,-.061,7.093),(3.202,6.586,.241),steel,.039,(0,.251*side,0))
    for i in range(4):
        B((side*(3.009+.704*i),-.066,7.533-.185*i),(.109,6.566,.154),slate,.015)
    L((side*3.109,-3.421,7.333),(side*3.109,-3.888,6.704),.32,.178,slate)
console(hull,0,-3.871,6.893,9.31,1.27,rescue)
mount('W_hangar',W,kit=hull)

air = Parts()
B,L,R,P = short(air)

def keel(y,w,lo,hi):
    h = hi-lo
    return [(-w*.651,y,lo),(w*.651,y,lo),(w,y,lo+.25*h),(w,y,lo+.66*h),
            (w*.659,y,hi),(-w*.659,y,hi),(-w,y,lo+.66*h),(-w,y,lo+.25*h)]
air.shell([keel(-4.663,.456,.875,1.471),keel(-3.794,1.187,.506,1.743),
           keel(-2.016,1.489,.419,1.984),keel(.291,1.381,.558,2.229),
           keel(2.691,.524,1.212,1.842)],chalk,.056)
air.shell([keel(-4.71,.513,1.113,1.429),keel(-3.728,1.224,.959,1.476),
           keel(-2.059,1.526,.866,1.631),keel(.807,1.251,1.078,1.629)],rescue,.018)
air.shell([keel(-3.917,.772,1.539,1.76),keel(-2.147,1.191,1.591,2.774),
           keel(-.537,1.183,1.69,2.852),keel(.701,.81,1.947,2.439)],glass,.031)
air.shell([keel(-2.221,.831,2.706,2.821),keel(-.439,.91,2.723,2.906),
           keel(.837,.754,2.321,2.51)],rescue,.027)
L((0,-3.907,1.776),(0,-2.145,2.827),.069,.087,ink,.011)
B((0,-4.679,1.237),(.693,.182,.289),slate,.038)
B((0,-4.776,1.253),(.482,.049,.074),light,.016)
B((0,-4.364,.898),(.446,.372,.227),ink,.061)
R((0,-4.527,.89),(0,-4.632,.89),.086,status,.01,12)
for j in range(4):
    B(((j-1.5)*.093,-4.782,1.167),(.049,.027,.046),steel,.006)
L((0,-4.644,1.467),(0,-3.886,1.726),.043,.035,steel,.006)
for s in signs:
    L((.785*s,-3.473,1.849),(.788*s,-2.123,2.788),.082,.086,chalk,.009)
    L((1.205*s,-2.096,1.688),(1.205*s,-2.096,2.445),.084,.087,ink,.011)
    L((1.205*s,-2.096,2.445),(.796*s,-2.096,2.773),.077,.106,ink,.011)
    L((1.177*s,-.624,1.931),(1.073*s,-.624,2.588),.119,.143,chalk,.016)
    B((1.457*s,-2.091,1.381),(.178,.372,.224),ink,.044)
    B((1.548*s,-2.09,1.394),(.037,.241,.079),status)
    for j in range(3):
        B((1.46*s,-1.672+.249*j,1.309),(.134,.132,.316),slate,.009,(.294,0,0))
    B((s*.905,-3.981,1.333),(.351,.103,.131),light,.022,(0,0,.533*s))
    # Twin raised tail booms with swept fins.
    L((s*1.121,-.403,1.646),(s*2.186,2.856,1.837),.401,.44,slate,.071)
    P([(s*2.085,1.393,1.684),(s*2.085,2.317,3.513),(s*2.085,3.011,3.434),
       (s*2.085,2.947,1.663)],(s*.255,0,0),rescue,.027)
    L((s*2.229,2.279,3.519),(s*2.229,3.022,3.436),.284,.153,chalk,.022)
    B((s*2.213,2.543,3.648),(.18,.21,.164),marker,.043)
    # Multi-link landing legs and paired tyres.
    for y,x in ((-2.742,1.207),(.625,1.842)):
        L((s*x*.762,y-.389,.922),(s*x,y,.247),.179,.189,steel,.024)
        R((s*x*.66,y+.328,.787),(s*x,y,.276),.069,ink)
        R((s*(x-.128),y,.262),(s*(x+.127),y,.262),.264,ink,.032,18)
        R((s*(x+.12),y,.262),(s*(x+.146),y,.262),.136,steel,.01,14)
    # Swept strake and ducted fan with double-wall intake.
    P([(s*1.007,-1.875,1.356),(s*3.404,-1.615,1.371),
       (s*3.042,.631,1.404),(s*.823,1.112,1.589)],(0,0,.348),chalk,.048)
    L((s*1.296,-1.89,1.539),(s*3.112,-1.706,1.569),.201,.207,rescue,.035)
    hub = (s*4.604,-.516,1.678)
    ring(air,hub,2.041,.297,.627,rescue,'Z',32)
    ring(air,(hub[0],hub[1],1.996),2.063,.363,.125,chalk,'Z',32)
    ring(air,(hub[0],hub[1],1.483),2.078,.373,.126,ink,'Z',32)
    ring(air,(hub[0],hub[1],1.797),2.075,.076,.074,status,'Z',32)
    for j in range(7):
        a = j*tau/7
        B((hub[0]+2.039*sin(a),hub[1]-2.039*cos(a),1.671),(.103,.088,.541),ink,.009,(0,0,a))
        L((hub[0]+.273*sin(a),hub[1]-.273*cos(a),2.041),
          (hub[0]+1.762*sin(a),hub[1]-1.762*cos(a),2.041),.044,.041,steel,.004)
    B((s*6.64,-.549,1.761),(.268,.374,.148),marker,.047)
    turbine = Parts()
    for i in range(10):
        a = i*tau/10
        def blade(r,b,z):
            return (r*cos(a+b),r*sin(a+b),z)
        turbine.panel([blade(.278,-.17,-.04),blade(.279,.27,.096),
                       blade(1.674,.48,.117),blade(1.674,.203,-.076)],(0,0,.068),slate,0)
    turbine.rod((0,0,-.317),(0,0,.268),.438,ink,.02,16,.273)
    turbine.rod((0,0,.249),(0,0,.387),.266,steel,.02,16,.097)
    if s<0:
        port = turbine
    else:
        starboard = turbine
B((0,2.411,1.741),(4.453,.754,.189),chalk,.044)
shuttle = mount('W_aircraft',W,(0,0,.546),air)
mount('W_fan_left',shuttle,(-4.604,-.516,1.678),port)
mount('W_fan_right',shuttle,(4.604,-.516,1.678),starboard)

scene.view_layers[0].update()
path = root/'public'/'assets'/'sol_outposts.glb'
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,
                          export_animations=False,export_texcoords=False)
print('OUTPOSTS',path,path.stat().st_size,'bytes')

