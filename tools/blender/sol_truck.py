"""T-8 expedition pickup. Rebuild with blender -b -P tools/blender/sol_truck.py

Metres. Blender -Y points toward the nose (+Z in glTF). The cab, bed,
removable field case and four wheel pivots are modelled on the same datum.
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
    mat = bpy.data.materials.new('sol_' + label)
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


steel = coat('ivory', (.656, .698, .735), .31, .49)
flank = coat('orange', (.139, .191, .246), .31, .45)
metal = coat('alloy', (.43, .468, .486), .34, .72)
ink = coat('graphite', (.034, .045, .061), .36, .31)
bed = coat('cell', (.065, .093, .122), .48, .24)
seal = coat('seal', (.006, .010, .014), .67, .025)
tyre = coat('tyre', (.033, .038, .044), .83, .01)
glass = coat('glass', (.013, .039, .066), .16, .38)
head = coat('lamp', (.83, .966, 1), .20, .04, 2.2)
cyan = coat('link', (.066, .784, 1), .23, .025, 1.28)
tail = coat('brake', (1, .012, .003), .24, .03, 1.1)
amber = coat('nav', (1, .198, .006), .19, .09, 1.2)
power = coat('boost', (.043, .76, 1), .17, .10, .35)
burnt = coat('case', (1, .17, .013), .37, .15)
stripe = coat('stripe', (.873, .816, .662), .49, .10)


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

    def box(self, pos, dims, mat, bevel=.007, rot=None, seg=1):
        self.geometry(primitive(dims, bevel, seg=seg), mat, pos, rot)

    def bar(self, a, b, width, height, mat, bevel=.004):
        v = Vector(b)-Vector(a)
        self.box((Vector(a)+Vector(b))*.5, (width,height,v.length), mat,
                 bevel, v.to_track_quat('Z','Y').to_matrix())

    def rod(self, a, b, r, mat, bevel=.002, sides=20, r2=None):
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


hull = Parts()
B,R,P,S,L = hull.box,hull.rod,hull.panel,hull.shell,hull.bar
signs = (-1, 1)

# Central battery keel, wheel wells and recuperative-drive subframes.
B((0,0,.505),(1.15,4.24,.348),ink,.087,seg=2)
B((0,0,.39),(1.65,1.64,.105),seal,.042)
B((0,0,.672),(1.87,1.65,.61),ink,.06)
B((0,-1.34,1.023),(1.712,1.687,.113),seal,.024)
B((0,1.38,.943),(1.61,1.735,.149),seal,.029)
for y in (-1.49,1.49):
    B((0,y,.56),(1.24,.66,.444),ink,.078)
    R((-.855,y,.46),(.855,y,.46),.094,metal,.008,16)
    for s in signs:
        B((.584*s,y,.753),(.069,1.164,.605),seal,.027)
        for j in signs:
            B((.803*s,y+.559*j,.718),(.406,.036,.612),seal,.013)
        for j in signs:
            R((.48*s,y+.26*j,.438),(.87*s,y,.426),.044,ink,.005,10)
        R((.725*s,y,.455),(.65*s,y,.895),.059,flank,.004,12)

# Faceted outer skins between the cut-outs. The lower return is darker to
# keep the long diagonal fold visible even under near-uniform diffuse light.
def flank_sheet(s, profile, mat=steel, inset=.194, bevel=.005):
    pts = [(s*x,y,z) for y,z,x in profile]
    P(pts, (-s*inset,0,0), mat, bevel)

def face_x(z):
    return 1.049-(z-.807)*.151

for s in signs:
    flank_sheet(s, [(-.916,.82,1.042),(.916,.82,1.042),(.856,.385,.943),(-.856,.385,.943)],flank)
    outline = [(-.941,.807),(.941,.807),(1.126,1.116),(.881,1.331),(-1.278,1.273),(-1.116,1.099)]
    flank_sheet(s, [(y,z,face_x(z)) for y,z in outline])
    # Genuine openings around both axles and tapered clam-shell skirts.
    for y in (-1.49,1.49):
        front = y<0
        cap = 1.273 if front else 1.324
        cover = [(-.643,.773),(-.361,1.066),(.361,1.066),(.643,.773),
                 (.653,1.09),(.58,cap if front else 1.252),(-.58,1.131 if front else cap),
                 (-.653,1.078)]
        flank_sheet(s, [(y+u,h,face_x(h)-.007) for u,h in cover],steel,.256)
        # Octagonal wheel arch flares with a raised cap, an inner liner and fasteners.
        inside = [(-.581,.395),(-.57,.728),(-.335,1.026),(.335,1.026),(.57,.728),(.581,.395)]
        outside = [(-.682,.398),(-.681,.771),(-.391,1.133),(.391,1.133),(.681,.771),(.682,.398)]
        for j in range(5):
            def arch(c, x):
                return (s*x,y+c[0],c[1])
            section = [arch(inside[j],1.141),arch(inside[j+1],1.141),
                       arch(outside[j+1],1.094),arch(outside[j],1.094)]
            P(section,(-.336*s,0,0),ink,.008)
            a,b = (arch(k,1.091) for k in outside[j:j+2])
            L(a,b,.033,.025,flank,.005)
            if j != 2:
                u = (Vector(section[0])+Vector(section[1])+Vector(section[2])+Vector(section[3]))*.25
                R(u,u+Vector((s*.011,0,0)),.017,metal,.002,6)
        B((.979*s,y+.605,.39),(.316,.047,.303),seal,.012,(-.115,0,0))
    # Slender sill and four flush door cuts.
    B((1.006*s,0,.39),(.137,1.735,.155),ink,.023)
    B((1.058*s,0,.397),(.065,1.58,.051),metal,.009)
    for j in range(9):
        B((1.084*s,(j-4)*.162,.429),(.042,.074,.014),seal,.002)
    for y in (-.792,-.051,.787):
        z = 1.303+.026*y
        L(((face_x(z)+.003)*s,y,z), (1.052*s,y,.811), .014,.011,seal,.002)
        L((1.047*s,y,.811),(.956*s,y,.453),.014,.013,seal,.003)
    L((1.051*s,-.835,.807),(1.051*s,.835,.807),.011,.013,ink,.003)
    for y in (-.254,.555):
        B((.995*s,y,1.162),(.022,.222,.039),seal,.007,(0,-s*.14,0))
        B((1.008*s,y,1.164),(.008,.158,.016),metal,.003)
    # Sensor fairing and amber side markers.
    B((1.096*s,-2.016,.952),(.044,.139,.039),amber,.006,(.87,0,0))
    B((1.096*s,2.016,.952),(.044,.139,.039),tail,.006,(-.87,0,0))

# Nose: three-part steel bonnet and a wrap-around ice-white light blade.
def cross(y, w, low, hi, wtop=None):
    t = wtop or w
    return [(-w,y,low),(w,y,low),(t,y,hi),(-t,y,hi)]

S([cross(-2.335,.877,.491,1.051,.871),
   cross(-2.173,1.029,.412,1.117,.986),
   cross(-2.058,1.015,.406,1.127,.971)],steel,.014)
S([cross(-2.354,.849,.374,.649,.909),
   cross(-2.17,1.044,.34,.685,1.061),
   cross(-2.08,1.009,.365,.688,1.025)],ink,.014)
S([cross(-2.322,.864,1.008,1.073,.824),cross(-2.048,.983,1.086,1.129,.936),
    cross(-1.277,1.004,1.191,1.288,.948)],steel,.007)
P([(-.716,-2.295,1.091),(.716,-2.295,1.091),(.793,-1.279,1.298),
   (-.793,-1.279,1.298)],(0,0,-.043),steel,.006)
B((0,-2.336,.989),(1.813,.053,.151),seal,.021)
B((0,-2.365,1.005),(1.718,.013,.055),head,.005)
B((0,-2.361,.781),(1.217,.028,.072),ink,.01)
B((0,-2.377,.781),(.135,.017,.052),glass,.006)
B((0,-2.354,.503),(1.283,.042,.198),seal,.013)
B((0,-2.353,.359),(1.295,.111,.067),metal,.016)
for k in range(-9,10):
    B((k*.062,-2.375,.509),(.022,.023,.162),bed,.003,(0,.27,0))
for s in signs:
    L((.849*s,-2.361,.991),(.992*s,-2.189,1.01),.093,.111,seal,.007)
    L((.865*s,-2.392,1.008),(1.03*s,-2.221,1.025),.054,.052,head,.006)
    B((s*.776,-2.359,.744),(.264,.038,.141),seal,.017)
    for j in (-1,0,1):
        B((s*(.779+.071*j),-2.38,.75),(.057,.016,.057),head,.005)
    B((.807*s,-2.359,.494),(.172,.043,.108),flank,.014)
    L((.714*s,-2.265,1.099),(.792*s,-1.291,1.298),.011,.009,ink,.002)

# Panoramic cabin. The A-pillar rises into a single forward crest. Tinted
# quarter windows, door glass, roof and rear light occupy distinct facets.
S([cross(-1.336,.967,1.235,1.268,.949),
   cross(-.148,.967,1.245,1.907,.808),
   cross(.775,.965,1.258,1.715,.824)],ink,.006)
P([(-.895,-1.338,1.282),(.895,-1.338,1.282),
   (.748,-.169,1.906),(-.748,-.169,1.906)],(0,.024,-.035),glass,.006)
P([(-.744,-.129,1.915),(.744,-.129,1.915),(.761,.678,1.75),
   (-.761,.678,1.75)],(0,0,-.046),glass,.007)
P([(-.759,.788,1.318),(.759,.788,1.318),(.715,.788,1.686),
   (-.715,.788,1.686)],(0,-.036,0),glass,.007)
B((0,.793,1.674),(.654,.025,.033),tail,.006)
B((0,-1.273,1.33),(1.595,.041,.019),seal,.004,(.49,0,0))
L((-.702,-1.259,1.341),(.225,-1.174,1.389),.019,.018,ink,.003)
L((.681,-1.259,1.341),(.107,-1.202,1.375),.016,.017,ink,.003)
B((0,-.201,1.889),(.219,.106,.048),ink,.009,(.49,0,0))
for x in (-.062,0,.062):
    R((x,-.237,1.889),(x,-.259,1.881),.014,glass,.002,10)
for s in signs:
    def cabin(points,mat):
        pts = [(s*(.981-(z-1.27)*.229),y,z) for y,z in points]
        P(pts,(-s*.033,0,0),mat,.003)
    cabin([(-1.219,1.302),(-.102,1.325),(-.102,1.858),(-.156,1.87)],glass)
    cabin([(-.047,1.325),(.686,1.347),(.67,1.69),(-.047,1.843)],glass)
    cabin([(-.102,1.316),(-.047,1.319),(-.047,1.863),(-.102,1.872)],seal)
    L((.952*s,-1.347,1.268),(.812*s,-.145,1.913),.062,.044,steel,.006)
    L((.812*s,-.145,1.913),(.861*s,.815,1.711),.061,.049,steel,.006)
    L((.975*s,-1.318,1.28),(.977*s,.833,1.335),.032,.025,seal,.003)
    L((.95*s,-.864,1.345),(1.123*s,-.842,1.397),.04,.056,ink,.006)
    B((1.158*s,-.843,1.435),(.232,.154,.106),flank,.026,(0,0,s*.19),2)
    B((1.16*s,-.775,1.439),(.19,.028,.081),glass,.013,(0,0,s*.19))
    B((1.186*s,-.919,1.433),(.129,.012,.019),amber,.003,(0,0,s*.19))

# Open load box, recessed tie-downs, ribbed rubber bed and sloping sail posts.
B((0,1.475,.961),(1.74,1.506,.146),bed,.022)
B((0,1.49,1.034),(1.564,1.418,.034),seal,.009)
for i in range(-8,9):
    B((i*.088,1.49,1.057),(.051,1.349,.026),bed,.005)
B((0,.788,1.173),(1.71,.082,.283),ink,.019)
for s in signs:
    flank_sheet(s,[(.712,1.329,.968),(.693,1.73,.865),(.914,1.689,.87),
                  (2.239,1.282,.952),(2.252,1.071,1.021)],steel,.151,.008)
    # Tapered rail and scuff strip along the exposed liner.
    L((.835*s,.806,1.719),(.898*s,2.244,1.291),.119,.053,ink,.008)
    L((.835*s,.844,1.742),(.885*s,2.17,1.344),.038,.017,metal,.003)
    L((.709*s,.819,1.60),(.771*s,2.179,1.184),.048,.092,bed,.006)
    B((.755*s,1.47,1.108),(.076,1.41,.094),metal,.012)
    B((.727*s,1.47,1.159),(.047,1.381,.021),seal,.005)
    for y in (.923,1.283,1.696,2.028):
        B((.751*s,y,1.17),(.066,.068,.038),ink,.006)
        R((.75*s,y,1.184),(.75*s,y,1.202),.017,steel,.001,6)
    B((.588*s,.855,1.242),(.127,.024,.042),head,.005)
    B((.757*s,.801,1.404),(.074,.156,.357),ink,.009,(-.16,0,0))
    for j in range(3):
        B((.776*s,.899,1.36+j*.062),(.057,.014,.021),flank,.002)
    for j in range(4):
        L((.963*s,.912+j*.064,1.335),(.94*s,.969+j*.064,1.47),.015,.024,ink,.002)
    # Recessed charging door and its narrow state strip.
    if s > 0:
        B((.982,1.526,1.224),(.024,.23,.126),ink,.012,(0,-.149,0))
        B((.992,1.526,1.224),(.022,.211,.106),flank,.009,(0,-.149,0))
        B((1.008,1.526,1.205),(.011,.101,.013),cyan,.002)

# Tailgate surround, full width brake light and bypass ducts under the bumper.
S([cross(2.055,1.012,.437,1.189,.983),
   cross(2.206,1.021,.426,1.265,.974),
   cross(2.29,.962,.524,1.245,.933)],flank,.012)
B((0,2.247,1.139),(1.602,.147,.258),ink,.018)
B((0,2.319,.936),(1.73,.084,.506),steel,.023)
B((0,2.317,1.233),(1.868,.081,.148),seal,.014)
B((0,2.364,1.245),(1.783,.017,.048),tail,.006)
B((0,2.305,1.321),(1.818,.085,.045),ink,.009)
B((0,2.345,.571),(1.958,.148,.256),ink,.049,seg=2)
B((0,2.388,.455),(1.106,.124,.106),flank,.015)
B((0,2.415,.579),(.891,.049,.179),seal,.014)
for i in range(-4,5):
    B((.079*i,2.446,.587),(.062,.024,.061),power,.006)
B((0,2.361,1.092),(.419,.032,.073),ink,.01)
B((0,2.378,1.097),(.241,.021,.024),seal,.004)
R((0,2.391,1.098),(0,2.397,1.098),.014,glass,.001,12)
# Small raised fleet number and rear hatch inset.
B((0,2.365,.893),(.538,.027,.208),ink,.013)
B((0,2.379,.893),(.476,.013,.172),bed,.007)
B((.082,2.391,.952),(.121,.012,.021),stripe,.002)
B((.082,2.391,.893),(.022,.012,.135),stripe,.002)
B((0,2.391,.893),(.035,.012,.018),stripe,.002)
for z in (.835,.893,.951):
    B((-.091,2.391,z),(.092,.012,.018),stripe,.002)
for x in (-.133,-.049):
    B((x,2.391,.893),(.017,.012,.127),stripe,.002)
for s in signs:
    B((.902*s,2.321,1.079),(.124,.072,.389),seal,.017)
    B((.922*s,2.363,1.144),(.045,.02,.242),tail,.005)
    B((.901*s,2.364,.969),(.069,.023,.032),head,.003)
    B((.909*s,2.354,.788),(.095,.037,.156),ink,.011)
    B((.705*s,2.416,.56),(.294,.037,.139),seal,.012)
    for j in (-1,0,1):
        B((s*(.705+.085*j),2.437,.559),(.032,.018,.094),metal,.002,(0,s*.35,0))
    B((.552*s,2.341,.424),(.058,.091,.152),burnt,.011)
    B((.706*s,2.341,.424),(.058,.091,.152),burnt,.011)
    B((.629*s,2.342,.365),(.193,.093,.054),burnt,.014)
    B((.52*s,2.365,.757),(.527,.016,.029),flank,.004)
    B((.654*s,2.367,1.113),(.295,.014,.025),flank,.003)
    for j in range(4):
        B(((.365+.081*j)*s,2.366,.919),(.045,.015,.102),flank,.003,(0,s*.403,0))
    B((.222*s,2.391,.895),(.017,.015,.088),cyan,.002)
    B((.878*s,2.421,.579),(.123,.018,.046),tail,.004)
hull.make('T8_shell')

# Removable pressure case with four armoured corners and two tension belts.
case = Parts()
B,P,L,R = case.box,case.panel,case.bar,case.rod
B((0,1.488,1.371),(1.204,.934,.578),burnt,.057,seg=2)
B((0,1.488,1.574),(1.214,.95,.049),seal,.013)
B((0,1.488,1.648),(1.239,.967,.128),burnt,.033)
B((0,1.488,1.711),(.72,.682,.033),ink,.016)
B((0,1.488,1.728),(.573,.553,.019),bed,.012)
for s in signs:
    for j in signs:
        B((.557*s,1.488+.415*j,1.354),(.146,.148,.59),ink,.026)
        B((.556*s,1.488+.426*j,1.65),(.174,.169,.15),metal,.02)
        R((.556*s,1.488+.426*j,1.715),(.556*s,1.488+.426*j,1.738),.037,seal,.002,6)
        B((.41*s,1.488+.481*j,1.391),(.091,.049,.632),stripe,.008)
        B((.408*s,1.488+.506*j,1.53),(.142,.059,.126),ink,.011)
        B((.409*s,1.488+.535*j,1.533),(.091,.012,.043),metal,.006)
        B((.409*s,1.488+.482*j,1.727),(.092,.053,.047),stripe,.006)
    B((.41*s,1.488,1.727),(.092,.979,.044),stripe,.005)
    L((-.222*s,1.273,1.75),(.222*s,1.703,1.75),.046,.021,metal,.003)
    B((0,1.488+.478*s,1.427),(.517,.048,.203),ink,.012)
    for i in range(4):
        B((-.164+i*.109,1.488+.505*s,1.426),(.067,.016,.088),cyan,.005,(0,.297,0))
case.make('field_case')

# The shared wheel mesh uses through-openings between its six radial spokes.
# Rounded shoulder treads keep a narrow dirt channel between opposing blocks.
w = Parts()
B,R,P = w.box,w.rod,w.panel
R((-.184,0,0),(.184,0,0),.416,seal,.038,40)
R((.154,0,0),(.196,0,0),.378,tyre,.012,40)
R((.193,0,0),(.203,0,0),.312,seal,.006,40)
R((.197,0,0),(.211,0,0),.288,metal,.005,36)
R((.204,0,0),(.216,0,0),.266,ink,.005,36)
R((.213,0,0),(.217,0,0),.231,seal,.002,36)
for i in range(26):
    a = tau * i / 26
    turn = Matrix.Rotation(a,3,'X')
    for s in signs:
        B(turn@Vector((s*.089,0,.431)),(.181,.075,.053),tyre,.008,
          turn@Matrix.Rotation(.297*s,3,'Z'))
        B(turn@Vector((s*.159,-.016,.398)),(.066,.074,.088),tyre,.009,
          turn@Matrix.Rotation(.16*s,3,'Y'))
    B(turn@Vector((.197,0,.34)),(.022,.035,.077),seal,.004,
      turn@Matrix.Rotation(.242,3,'X'))

def polar(x,r,a):
    return (x,-r*sin(a),r*cos(a))
for j in range(6):
    a = j*tau/6
    loop = [polar(.225,r,a+b) for r,b in ((.091,-.19),(.209,-.113),(.264,-.316),
            (.266,-.145),(.238,.023),(.26,.171),(.265,.299),(.176,.103),(.089,.241))]
    P(loop,(-.019,0,0),flank,.004)
    # Thin hexagonal cells over the black brake backing.
    origin = Vector(polar(.23,.159,a+pi/6))
    for k in range(6):
        b = a+k*tau/6
        c = b+tau/6
        P([origin+Vector(polar(0,r,p)) for r,p in ((.067,b),(.067,c),(.053,c),(.053,b))],
          (-.018,0,0),metal,.002)
    R(polar(.226,.258,a),polar(.235,.258,a),.011,metal,.001,6)
R((.217,0,0),(.242,0,0),.106,metal,.006,6)
R((.233,0,0),(.248,0,0),.091,ink,.003,6)
R((.242,0,0),(.261,0,0),.046,flank,.005,6)
for i in range(6):
    a = i*tau/6
    R(polar(.247,.068,a),polar(.261,.068,a),.013,metal,.001,6)
wheel = w.mesh('T8_wheel')
for i in range(4):
    s = -1 if i%2 == 0 else 1
    pivot = link(bpy.data.objects.new(f'wheelpivot_{i}',None),
                 (s*.97, -1.49 if i<2 else 1.49, .46))
    mesh = link(bpy.data.objects.new(f'T8_tread_{i}',wheel))
    mesh.parent = pivot
    if s<0:
        mesh.rotation_euler.z = pi

scene.view_layers[0].update()
path = root/'public'/'assets'/'sol_truck.glb'
bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True,
                          export_animations=False, export_texcoords=False)
print('T-8', path, path.stat().st_size, 'bytes')

