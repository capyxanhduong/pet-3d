"""Phong Nuoi Thu Duong Zoo (V2): the room shared by every episode.

Calm layout: the main tank carries the picture, everything else steps back.
  1. two-tier keeper's bench on a rug (top surface at TOP_Z)
  2. one big plant, back left; tank rack and live aquarium wait on the left and right, outside the
     front view, for shots that turn to them
  3. plain striped wall at WALL_Y, window right of centre (CUA_TAM), clock on the free wall
  4. the garden outside; animate_lighting() turns its sky together with the room
Lines are Grease Pencil Line Art (loi/vien_muc.py). Colours and lines fade with depth (dat_suong_xa),
which keeps the background quiet. The sun falls in from the window side, a shadowless light fills the front.
Everything of one colour is merged into one mesh where possible, to keep the depsgraph small.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from .canh_co_ban import key
from .hinh_khoi import box, disc, ellipsoid
from .vat_lieu_toon import dat_suong_xa, flat, glass, lin, new_material, sac_phong, toon, toon_wood
from .vien_muc import TEN_MUC, add_outline, bat_line_art, mau_net, net_giao, skip_outline, vat_canh

WALL, WOOD, FLOOR = "#EFE2C6", "#8A5A38", "#C37542"
SAN_GO = ("#DDA877", "#BE8353")                 # floor boards: base, grain
STEEL = "#2A272E"
SUN_COLOR, SUN_STRENGTH = "#FFF9EE", 2.7
HUONG_NANG = (0.34, -0.50, -0.80)               # from the window (back left) down into the room
GOC_NANG = 10.0                                 # degrees: soft edge of the cast shadows
DEN_TRUOC = 1.9                                 # shadowless front light, keeps the faces towards the viewer clean
NANG = (0.34, 0.42, 0.0)                        # sunlight patch on the floor: day, dusk, night
WORLD_COLOR, WORLD_STRENGTH = "#EEF2F5", 0.62

TOP_Z = 0.75                                    # bench top: animals and tanks stand here
BAN_RONG, BAN_SAU = 1.60, 0.70                  # bench top size
WALL_Y = 2.10                                   # 1.75 m of air behind the bench
CUA_X, CUA_Z0, CUA_Z1 = 0.675, 1.05, 2.20       # window opening: half width, sill, head
CUA_TAM = 0.66                                  # window centre
KE_X, KE_Y = -1.30, 1.15                        # where the rack is modelled; build_room() carries it to KE_CHO
CA_X, CA_Y = 1.30, 1.15                         # same for the aquarium
KE_CHO, CA_CHO = (-1.55, 0.70), (1.55, 0.95)
SUONG_XA = 0.34


# ------------------------------------------------------------------------------------- merged meshes
def _mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def _xong(name, bm, mat, outline, thickness, smooth, loc=(0, 0, 0), shadow=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.visible_shadow = shadow
    if outline:
        add_outline(obj, thickness)
    else:
        skip_outline(obj)
    return obj


def _hop(name, items, mat, bevel=0.004, outline=True, thickness=0.005, loc=(0, 0, 0), shadow=True):
    """Many boxes, one mesh. items = [(size, centre) or (size, centre, euler), ...]"""
    bm = bmesh.new()
    for size, centre, *rot in items:
        turn = Euler(rot[0]).to_matrix().to_4x4() if rot else Matrix.Identity(4)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(Vector(centre)) @ turn @ Matrix.Diagonal((*size, 1)))
    bevel = vat_canh(bevel)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=0.5, affect="EDGES")
    return _xong(name, bm, mat, outline, thickness, False, loc, shadow)


def _khoi_tron(name, items, mat, outline=True, thickness=0.004, loc=(0, 0, 0), shadow=True, u=16, v=10):
    """Many ellipsoids, one mesh. items = [(radii, centre) or (radii, centre, euler), ...]"""
    bm = bmesh.new()
    for radii, centre, *rot in items:
        turn = Euler(rot[0]).to_matrix().to_4x4() if rot else Matrix.Identity(4)
        bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0,
                                  matrix=Matrix.Translation(Vector(centre)) @ turn @ Matrix.Diagonal((*radii, 1)))
    return _xong(name, bm, mat, outline, thickness, True, loc, shadow)


def _mat_phang(name, faces, mat, y=0.0):
    """Flat unoutlined decals in one mesh."""
    verts, polys = [], []
    for pts in faces:
        polys.append(list(range(len(verts), len(verts) + len(pts))))
        verts.extend(pts)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], polys)
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = (0, y, 0)
    obj.visible_shadow = False
    return skip_outline(obj)


def _tuong_lo(name, x0, x1, z0, z1, lo, y, mat):
    """Wall in one piece (no seams for Line Art) facing the viewer, with an opening lo = (x0, x1, z0, z1)."""
    xs, zs = (x0, lo[0], lo[1], x1), (z0, lo[2], lo[3], z1)
    verts = [(x, 0, z) for z in zs for x in xs]
    faces = [(4 * j + i, 4 * j + i + 1, 4 * j + i + 5, 4 * j + i + 4) for j in range(3) for i in range(3) if (i, j) != (1, 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location.y = y
    obj.visible_shadow = False
    return net_giao(obj)


def _vet_nang(goc, chieu, san=0.0055, cat=None, ten="vet_nang"):
    """Sunlight through a window on the floor. goc = window panes [(x0, x1, z0, z1), ...] at y; chieu = the sun's way.

    cat = (x0, x1, y0, y1): clip to this part of the floor. animate_lighting() fades it out at night.
    """
    y, panes = goc
    drop = lambda x, z: (x + chieu[0] * (z - san) / -chieu[2], y + chieu[1] * (z - san) / -chieu[2])
    faces = []
    for x0, x1, z0, z1 in panes:
        pts = [drop(x0, z0), drop(x1, z0), drop(x1, z1), drop(x0, z1)]
        for axis, bound, keep in () if cat is None else ((0, cat[0], 1), (0, cat[1], -1), (1, cat[2], 1), (1, cat[3], -1)):
            out = []
            for p, q in zip(pts, pts[1:] + pts[:1]):            # Sutherland-Hodgman
                a, b = keep * (p[axis] - bound), keep * (q[axis] - bound)
                if a >= 0:
                    out.append(p)
                if a * b < 0:
                    t = a / (a - b)
                    out.append(tuple(u + (v - u) * t for u, v in zip(p, q)))
            pts = out
        if len(pts) > 2:
            faces.append([(px, py, san) for px, py in pts])
    return _mat_phang(ten, faces, bpy.data.materials.get("vet_nang") or _mo("vet_nang", "#FFF6D8", NANG[0]))


def _oval(cx, cz, rx, rz, n=28):
    return [(cx + rx * math.cos(i / n * math.tau), 0, cz + rz * math.sin(i / n * math.tau)) for i in range(n)]


def _mo(name, hex_color, alpha, tron=None):
    """See-through flat colour with an animatable strength. tron = (rx, rz): fade out to an ellipse."""
    mat = new_material(name)
    n, ln = mat.node_tree.nodes, mat.node_tree.links
    level = n.new("ShaderNodeValue")
    level.outputs[0].default_value = alpha
    fac = level.outputs[0]
    if tron:
        coord, scale = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = (1 / tron[0], 0, 1 / tron[1])
        size, fall, mul = n.new("ShaderNodeVectorMath"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
        size.operation, mul.operation, fall.interpolation_type = "LENGTH", "MULTIPLY", "SMOOTHSTEP"
        fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 1.0, 0.0
        ln.new(coord.outputs["Object"], scale.inputs[0])
        ln.new(scale.outputs[0], size.inputs[0])
        ln.new(size.outputs["Value"], fall.inputs["Value"])
        ln.new(fall.outputs[0], mul.inputs[0])
        ln.new(fac, mul.inputs[1])
        fac = mul.outputs[0]
    clear, emit = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin(hex_color)
    mix, out = n.new("ShaderNodeMixShader"), n.new("ShaderNodeOutputMaterial")
    ln.new(fac, mix.inputs[0])
    ln.new(clear.outputs[0], mix.inputs[1])
    ln.new(emit.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat


# ------------------------------------------------------------------------------------- layer 1: bench
def _tham(x, y, rx, ry, mau="#D9A183", vien="#F0D9BF"):
    """Oval rug: anchors the bench and opens the floor."""
    for name, k, tone, z in (("vien_tham", 1.0, vien, 0.004), ("tham", 0.90, mau, 0.008)):
        rug = disc(name, 1.0, 0.006, (x, y, z), toon(tone), axis="Z", segments=72, outline=False)
        rug.scale = (rx * k, ry * k, 1)
        net_giao(rug)


def _ke_chinh():
    steel = toon(STEEL)
    box("mat_ban", (BAN_RONG, BAN_SAU, 0.048), (0, 0, TOP_Z - 0.024), toon_wood("#B47C50", "#8E5A36", scale=16.0),
        bevel=0.012)
    lx, ly, t = BAN_RONG / 2 - 0.06, BAN_SAU / 2 - 0.06, 0.046
    top = TOP_Z - 0.048
    bars = [((t, t, top), (sx * lx, sy * ly, top / 2)) for sx in (-1, 1) for sy in (-1, 1)]
    for z in (top - t / 2, 0.175):
        bars += [((2 * lx, t * 0.8, t * 0.8), (0, sy * ly, z)) for sy in (-1, 1)]
        bars += [((t * 0.8, 2 * ly, t * 0.8), (sx * lx, 0, z)) for sx in (-1, 1)]
    _hop("khung_ban", bars, steel, 0.004, thickness=0.006)
    box("ke_duoi", (2 * lx - 0.01, 2 * ly + 0.02, 0.024), (0, 0, 0.208), toon_wood("#C48E60", "#A06E44", scale=16.0), 0.005)

    z = 0.220       # shelf surface
    # canister filter with its hoses
    disc("loc_thung", 0.092, 0.215, (-0.50, -0.06, z + 0.108), toon("#5E6B78"), axis="Z", thickness=0.005)
    disc("nap_loc_thung", 0.098, 0.050, (-0.50, -0.06, z + 0.238), toon("#33383F"), axis="Z", radius_top=0.080, thickness=0.005)
    _hop("chi_tiet_loc", [((0.020, 0.020, 0.075), (-0.535, -0.06, z + 0.295)), ((0.020, 0.020, 0.075), (-0.465, -0.06, z + 0.295)),
                          ((0.110, 0.012, 0.040), (-0.50, -0.153, z + 0.110))], toon("#6FB7D6"), 0.004, thickness=0.004)
    # food jars
    for x, body, lid in ((-0.205, "#F1DFB4", "#E07A3E"), (-0.035, "#E5EAD0", "#5FA05A")):
        disc("hu_thuc_an", 0.066, 0.135, (x, -0.08, z + 0.068), toon(body), axis="Z", thickness=0.0045)
        disc("nap_hu", 0.071, 0.036, (x, -0.08, z + 0.152), toon(lid), axis="Z", thickness=0.0045)
        box("nhan_hu", (0.074, 0.006, 0.054), (x, -0.146, z + 0.066), toon("#FFFDF7"), 0.002, thickness=0.003)


# ------------------------------------------------------------------------------------- layer 2: both sides
def _khung_be(name, x, y, z, size, bar=0.012):
    """Small background tank: frame + panes, two objects."""
    w, d, h = size
    items = []
    for zz in (bar / 2, h - bar / 2):
        items += [((w, bar, bar), (0, s * (d - bar) / 2, zz)) for s in (-1, 1)]
        items += [((bar, d - 2 * bar, bar), (s * (w - bar) / 2, 0, zz)) for s in (-1, 1)]
    items += [((bar, bar, h - 2 * bar), (sx * (w - bar) / 2, sy * (d - bar) / 2, h / 2)) for sx in (-1, 1) for sy in (-1, 1)]
    _hop(name, items, toon(STEEL), 0.002, thickness=0.0035, loc=(x, y, z))
    a, b = (w - bar) / 2, (d - bar) / 2
    me = bpy.data.meshes.new(name + "_kinh")
    v = [(-a, -b, bar), (a, -b, bar), (a, b, bar), (-a, b, bar), (-a, -b, h - bar), (a, -b, h - bar), (a, b, h - bar), (-a, b, h - bar)]
    me.from_pydata(v, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(glass())
    pane = bpy.data.objects.new(name + "_kinh", me)
    bpy.context.collection.objects.link(pane)
    pane.location = (x, y, z)
    pane.visible_shadow = False
    skip_outline(pane)


def _ke_be_xep_chong():
    x0, y0, w, d, tall = KE_X, KE_Y, 0.92, 0.42, 1.36
    shelves = (0.30, 0.83, 1.33)
    lx, ly = w / 2 - 0.018, d / 2 - 0.018
    _hop("khung_ke", [((0.036, 0.036, tall), (sx * lx, sy * ly, tall / 2)) for sx in (-1, 1) for sy in (-1, 1)]
         + [((w, 0.026, 0.034), (0, sy * ly, z - 0.022)) for z in shelves for sy in (-1, 1)], toon("#3A3C44"), 0.003,
         thickness=0.005, loc=(x0, y0, 0))
    _hop("tam_ke", [((w - 0.02, d - 0.02, 0.018), (0, 0, z - 0.009)) for z in shelves], toon("#B98A5C"), 0.003, thickness=0.004,
         loc=(x0, y0, 0))

    # spare tanks: a big one with a small one stacked on it, another on the middle shelf
    _khung_be("be_trong_lon", x0 + 0.02, y0, shelves[2], (0.78, 0.36, 0.34))
    _khung_be("be_trong_nho", x0 + 0.10, y0, shelves[2] + 0.342, (0.46, 0.27, 0.23))
    _khung_be("be_trong_giua", x0 - 0.24, y0, shelves[1], (0.36, 0.30, 0.28))

    # mini tank with moss and a snail (middle shelf, inner side: visible from the front)
    sx, sz = x0 + 0.215, shelves[1]
    _khung_be("be_oc_sen", sx, y0, sz, (0.44, 0.34, 0.33))
    _hop("dat_be_nho", [((0.41, 0.31, 0.045), (sx, y0, sz + 0.036)), ((0.76, 0.33, 0.050), (x0 + 0.03, y0, shelves[0] + 0.039))],
         toon("#8A5F3C"), 0.004, outline=False)
    _khoi_tron("reu", [((0.085, 0.070, 0.034), (sx + 0.100, y0 - 0.06, sz + 0.066)), ((0.060, 0.055, 0.028), (sx - 0.125, y0 + 0.08, sz + 0.062)),
                       ((0.10, 0.075, 0.032), (x0 + 0.14, y0 - 0.05, shelves[0] + 0.070)), ((0.07, 0.06, 0.03), (x0 + 0.33, y0 - 0.06, shelves[0] + 0.068))],
               toon("#7FA650"), thickness=0.0035)
    _khoi_tron("da_be_nho", [((0.052, 0.045, 0.036), (sx + 0.055, y0 + 0.075, sz + 0.080)), ((0.055, 0.05, 0.036), (x0 + 0.20, y0 + 0.07, shelves[0] + 0.082))],
               toon("#A9A49B"), thickness=0.0035)
    ellipsoid("vo_oc", (0.042, 0.026, 0.040), (sx - 0.100, y0 - 0.075, sz + 0.107), toon("#D98A4E"), thickness=0.0035)
    _mat_phang("xoan_oc", [_oval(sx - 0.100, sz + 0.109, 0.022, 0.021)], toon("#B96A35"), y0 - 0.102)
    _khoi_tron("than_oc", [((0.062, 0.018, 0.014), (sx - 0.082, y0 - 0.075, sz + 0.072)), ((0.017, 0.015, 0.022), (sx - 0.028, y0 - 0.075, sz + 0.090)),
                           ((0.004, 0.004, 0.018), (sx - 0.023, y0 - 0.083, sz + 0.120)), ((0.004, 0.004, 0.018), (sx - 0.023, y0 - 0.067, sz + 0.120))],
               toon("#EBCB95"), thickness=0.003)

    # wide mini tank with a branch and a little gecko (bottom shelf)
    gz = shelves[0]
    _khung_be("be_tac_ke", x0 + 0.03, y0, gz, (0.80, 0.36, 0.36))
    _khoi_tron("khuc_go", [((0.200, 0.026, 0.026), (x0 - 0.10, y0 - 0.02, gz + 0.150), (0, math.radians(-17), 0)),
                           ((0.075, 0.016, 0.016), (x0 - 0.01, y0 - 0.02, gz + 0.225), (0, math.radians(-62), 0))], toon("#9A6A42"), thickness=0.004)
    tilt = (0, math.radians(-17), 0)
    up = lambda s, h: (x0 - 0.10 + s * 0.956 - h * 0.292, y0 - 0.02, gz + 0.150 + s * 0.292 + h * 0.956)
    _khoi_tron("tac_ke", [((0.062, 0.021, 0.018), up(0.02, 0.040), tilt), ((0.030, 0.024, 0.018), up(0.100, 0.046), tilt),
                          ((0.060, 0.008, 0.008), up(-0.090, 0.034), tilt)]
               + [((0.008, 0.026, 0.008), (px, y0 - 0.02 + s * 0.022, pz), (s * 0.7, 0, 0)) for px, _, pz in (up(0.055, 0.030), up(-0.020, 0.030)) for s in (-1, 1)],
               toon("#E7C04F"), thickness=0.0035)
    ex, _, ez = up(0.112, 0.056)
    _khoi_tron("mat_tac_ke", [((0.006, 0.005, 0.007), (ex, y0 - 0.02 + s * 0.021, ez)) for s in (-1, 1)], flat("#17131A"), outline=False)


def _cay_lon(x, y, cao=1.05):
    """Tall floor plant: stems from one pot, broad drooping leaves."""
    disc("chau_lon", 0.13, 0.26, (x, y, 0.13), toon("#D98A5F"), axis="Z", radius_top=0.17, thickness=0.006)
    disc("vanh_chau_lon", 0.178, 0.045, (x, y, 0.255), toon("#E59A6E"), axis="Z", thickness=0.006)
    disc("dat_chau_lon", 0.155, 0.01, (x, y, 0.276), toon("#4A3226"), axis="Z", outline=False)
    rng, root = random.Random(8), Vector((x, y, 0.27))
    for tone, count, turn in (("#558A52", 8, 0.0), ("#7DB262", 7, 0.4)):
        leaves, stems = [], []
        for i in range(count):
            a, lean = i / count * math.tau + turn, rng.uniform(0.18, 0.72)
            size = cao * rng.uniform(0.38, 0.88)
            out = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)))
            droop = Vector((math.cos(a), math.sin(a), 0.55)).normalized()
            leaves.append(((0.125, 0.014, 0.23), root + out * size + droop * 0.10, droop.to_track_quat("Z", "Y").to_euler()))
            stems.append(((0.011, 0.011, size / 2), root + out * size / 2, out.to_track_quat("Z", "Y").to_euler()))
        _khoi_tron("la_lon", leaves, toon(tone), thickness=0.006)
        _khoi_tron("cuong_la", stems, toon("#6B9A55"), thickness=0.004)


def _ca(name, colour, belly):
    """One little fish, nose along +X."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0, matrix=Matrix.Diagonal((0.036, 0.013, 0.021, 1)))
    for pts in ([(-0.028, 0), (-0.062, 0.024), (-0.054, 0.0), (-0.062, -0.024)], [(0.010, 0.018), (-0.016, 0.036), (-0.022, 0.014)]):
        front, back = ([bm.verts.new((x, s * 0.0022, z)) for x, z in pts] for s in (-1, 1))
        bm.faces.new(front)
        bm.faces.new(back[::-1])
        for i in range(len(pts)):
            k = (i + 1) % len(pts)
            bm.faces.new((front[k], front[i], back[i], back[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fish = _xong(name, bm, toon(colour, theo_phong=False), True, 0.003, True)
    for s in (-1, 1):
        eye = ellipsoid("mat_ca", (0.0048, 0.0026, 0.0048), (0.020, s * 0.0105, 0.005), flat("#17131A"), outline=False, parent=fish)
        eye.visible_shadow = False
    band = ellipsoid("van_ca", (0.0075, 0.0136, 0.0205), (0.002, 0, 0), toon(belly, theo_phong=False), outline=False, parent=fish)
    band.visible_shadow = False
    return fish


def boi_ca(fish, centre, radius, height, period, phase, frames):
    """Slow oval lap around `centre`, keyed every 8 frames; the heading follows the path."""
    first, last = frames
    steps = [first] if last <= first else [*range(first, last, 8), last]
    for f in steps:
        a = math.tau * (f / period + phase)
        s = 1 if period > 0 else -1
        x, y = centre[0] + radius[0] * math.cos(a), centre[1] + radius[1] * math.sin(a)
        key(fish, "location", f, (x, y, centre[2] + height * math.sin(a * 2 + phase * 9)))
        # unwrapped heading: never spins back at the end of a lap
        turn = math.atan2(radius[1] * math.cos(a), -radius[0] * math.sin(a))
        lap = a + s * math.pi / 2
        key(fish, "rotation_euler", f, (0, 0, lap + (turn + (0 if s > 0 else math.pi) - lap + math.pi) % math.tau - math.pi))


def _be_ca(frames):
    x0, y0 = CA_X, CA_Y
    w, d, h, base = 0.94, 0.40, 0.52, 0.64
    # low stand: wooden body with a door gap, steel feet
    box("ke_be_ca", (w + 0.06, d + 0.06, base - 0.10), (x0, y0, 0.10 + (base - 0.10) / 2), toon(WOOD), 0.010)
    box("mat_ke_be_ca", (w + 0.10, d + 0.09, 0.030), (x0, y0, base - 0.012), toon("#8E5C3A"), 0.008)
    front = y0 - (d + 0.06) / 2
    _hop("canh_ke_be_ca", [((w / 2 - 0.02, 0.014, base - 0.17), (x0 + s * (w / 4 + 0.002), front - 0.007, 0.35)) for s in (-1, 1)], toon("#91603D"),
         0.005, thickness=0.004)
    _khoi_tron("num_ke_be_ca", [((0.014, 0.012, 0.014), (x0 + s * 0.045, front - 0.022, 0.40)) for s in (-1, 1)], toon("#E8C77A"), thickness=0.0035)
    _hop("chan_ke_be_ca", [((0.05, 0.05, 0.10), (x0 + sx * w / 2.2, y0 + sy * d / 2.4, 0.05)) for sx in (-1, 1) for sy in (-1, 1)], toon(STEEL), 0.003)

    z = base + 0.004
    lit = lambda c: toon(c, theo_phong=False)        # everything under the LED keeps its colour at night
    _khung_be("be_ca", x0, y0, z, (w, d, h), 0.014)
    surface = z + h - 0.055
    _hop("cat_be_ca", [((w - 0.034, d - 0.034, 0.048), (x0, y0, z + 0.038))], lit("#E3C78E"), 0.004, outline=False)
    _khoi_tron("soi_be_ca", [((r, r * 0.9, r * 0.7), (x0 + x, y0 + y, z + 0.062 + r * 0.4)) for x, y, r in
                             ((-0.34, -0.10, 0.034), (-0.27, -0.13, 0.022), (0.10, -0.12, 0.030), (0.16, -0.08, 0.042), (0.36, -0.10, 0.026))],
               lit("#8E9AA3"), thickness=0.0035)
    rng = random.Random(5)
    for tone, spots in (("#4F9A58", ((-0.37, 0.06, 0.30), (-0.12, 0.10, 0.36), (0.37, 0.07, 0.33))), ("#86BE5C", ((-0.27, 0.09, 0.20), (0.02, 0.08, 0.23), (0.27, 0.09, 0.26)))):
        blades = []
        for px, py, tall in spots:
            for i in range(6):
                a, lean = i / 6 * math.tau + rng.uniform(-0.3, 0.3), rng.uniform(0.10, 0.34)
                size = tall * rng.uniform(0.70, 1.0) / 2
                blades.append(((0.013, 0.005, size), (x0 + px + math.cos(a) * (0.012 + size * math.sin(lean)), y0 + py + math.sin(a) * 0.5 * (0.012 + size * math.sin(lean)),
                                                      z + 0.055 + size * math.cos(lean)), (0, lean * math.cos(a), a * 0.2)))
        _khoi_tron("cay_thuy_sinh", blades, lit(tone), thickness=0.003, u=8, v=8)
    _mat_phang("phong_be_ca", [[(x0 - w / 2 + 0.018, 0, z + 0.014), (x0 + w / 2 - 0.018, 0, z + 0.014), (x0 + w / 2 - 0.018, 0, surface),
                                (x0 - w / 2 + 0.018, 0, surface)]], flat("#8AD0E4"), y0 + d / 2 - 0.018)
    water = _hop("nuoc_be_ca", [((w - 0.032, d - 0.032, surface - z - 0.016), (x0, y0, (surface + z + 0.016) / 2))], _mo("nuoc_be_ca", "#58B9DA", 0.14), 0,
                 outline=False, shadow=False)
    water.data.materials[0].use_backface_culling = True
    _hop("den_led", [((w * 0.86, 0.085, 0.020), (x0, y0, z + h + 0.022)), ((0.02, 0.05, 0.014), (x0 - w * 0.38, y0, z + h + 0.007)),
                     ((0.02, 0.05, 0.014), (x0 + w * 0.38, y0, z + h + 0.007))], toon("#3A3C44"), 0.004, thickness=0.004)
    _hop("day_led", [((w * 0.80, 0.060, 0.004), (x0, y0, z + h + 0.010))], flat("#F2FCFF"), 0, outline=False, shadow=False)
    # soft halo on the wall side: invisible by day, animate_lighting() raises it at night
    halo = _mat_phang("quang_be_ca", [[(-1.0, 0, -0.85), (1.0, 0, -0.85), (1.0, 0, 0.85), (-1.0, 0, 0.85)]], _mo("quang_be_ca", "#7FD4F2", 0.0, (0.98, 0.82)))
    halo.location = (x0, y0 + d / 2 + 0.06, z + h * 0.55)

    mid = z + h * 0.52
    for i, (colour, band, dx, rx, ry, dz, period, phase) in enumerate((("#F28A2E", "#FFF1DC", -0.16, 0.19, 0.07, 0.07, 250, 0.10), ("#F6C445", "#F9E6A8", 0.12, 0.24, 0.06, -0.05, -310, 0.45),
                                                                       ("#EF6F3A", "#FFD9A8", 0.18, 0.16, 0.08, 0.10, 220, 0.75), ("#F6C445", "#F28A2E", -0.10, 0.25, 0.07, -0.10, -280, 0.95))):
        boi_ca(_ca(f"ca_{i}", colour, band), (x0 + dx, y0 - 0.02, mid + dz), (rx, ry), 0.018, period, phase, frames)


# ------------------------------------------------------------------------------------- layer 3: wall, window, floor
def _tuong(cx=0.0, hoa=True):
    """cx: centre of the window opening. hoa=False leaves the wallpaper with stripes only."""
    wall = toon(WALL)
    half, x0, z0, z1 = 7.0, CUA_X, CUA_Z0, CUA_Z1
    _tuong_lo("tuong", cx - half, cx + half, -0.03, 5.0, (cx - x0, cx + x0, z0, z1), WALL_Y, wall)
    keep = x0 + 0.13        # clear of the window frame
    clear = lambda x, z, r: abs(x - cx) > keep + r or z < z0 - 0.12 - r or z > z1 + 0.12 + r

    stripes = []
    for i in range(-16, 16):
        x = i * 0.42 + 0.21
        spans = [(0.1, 4.0)] if abs(x - cx) > keep + 0.035 else [(0.1, z0 - 0.10), (z1 + 0.10, 4.0)]
        stripes += [[(x - 0.035, 0, a), (x + 0.035, 0, a), (x + 0.035, 0, b), (x - 0.035, 0, b)] for a, b in spans]
    _mat_phang("wall_stripes", stripes, toon(_mix(WALL, "#B08A50", 0.09), "wall_stripe"), WALL_Y - 0.0005)
    rng, petals, hearts, step = random.Random(7), [], [], 0.21
    for row in range(1, 17):
        for col in range(-21, 22):
            x = col * step + (row % 2) * step / 2 + rng.uniform(-0.012, 0.012)
            z, spin = row * step + rng.uniform(-0.012, 0.012), rng.uniform(0, math.tau)
            if not clear(x, z, 0.036):
                continue
            petals.append([(x + r * math.cos(a), 0, z + r * math.sin(a)) for a, r in
                           ((spin + i / 30 * math.tau, 0.036 * (0.62 + 0.38 * abs(math.cos(2.5 * i / 30 * math.tau)))) for i in range(30))])
            hearts.append(_oval(x, z, 0.009, 0.009, 10))
    if not hoa:
        petals, hearts = petals[:0], hearts[:0]
    _mat_phang("wall_flowers_petal", petals, toon(_mix(WALL, "#B5586A", 0.15), "flower_petal"), WALL_Y - 0.001)
    _mat_phang("wall_flowers_heart", hearts, toon(_mix(WALL, "#8A6A2A", 0.15), "flower_heart"), WALL_Y - 0.002)
    _hop("phao_chan_tuong", [((13.0, 0.022, 0.130), (0, WALL_Y - 0.011, 0.065)), ((13.0, 0.032, 0.018), (0, WALL_Y - 0.016, 0.136))], toon("#8E5C3A"), 0.004)


def _cua_so(khung="#8E5C3A", canh="#B07A4C", rem="#C9D8B6", buoc="#E0A458", be=("#B98A5C", "#8E5C3A")):
    """khung / canh: frame and casements; rem / buoc: curtains and ties; be: sill wood (base, grain)."""
    wood, light = toon(khung), toon(canh)
    x0, z0, z1, y = CUA_X, CUA_Z0, CUA_Z1, WALL_Y
    mid, tall, t = (z0 + z1) / 2, z1 - z0, 0.075
    _hop("khung_cua_so", [((t, 0.090, tall + 2 * t), (s * (x0 + t / 2 - 0.01), y - 0.012, mid)) for s in (-1, 1)]
         + [((2 * x0 + 2 * t, 0.090, t), (0, y - 0.012, z1 + t / 2 - 0.01))], wood, 0.007, thickness=0.006)
    # two casements, each with a cross bar
    leaf, b = x0 - 0.012, 0.038
    items = []
    for s in (-1, 1):
        cx = s * x0 / 2
        items += [((b, 0.034, tall - 0.01), (cx + e * (leaf / 2 - b / 2), y + 0.020, mid)) for e in (-1, 1)]
        items += [((leaf, 0.034, b), (cx, y + 0.020, zz)) for zz in (z0 + b / 2 + 0.004, z1 - b / 2 - 0.004)]
        items += [((leaf - b, 0.020, 0.020), (cx, y + 0.022, z0 + tall * 0.60)), ((0.020, 0.020, tall - b), (cx, y + 0.022, mid))]
    _hop("canh_cua_so", items, light, 0.003, thickness=0.004)
    _khoi_tron("tay_nam_cua", [((0.008, 0.012, 0.026), (s * 0.030, y - 0.006, z0 + tall * 0.42)) for s in (-1, 1)], toon("#E8C77A"), thickness=0.003)
    box("be_cua_so", (2 * x0 + 0.30, 0.190, 0.040), (0, y - 0.075, z0 - 0.018), toon_wood(*be, scale=16.0), 0.008)
    # small pots on the sill
    for i, (px, tone, leafs) in enumerate(((-0.46, "#D98A5F", "#6FA35A"), (0.45, "#7FB0CC", "#8DBB66"))):
        py, pz = y - 0.085, z0 + 0.002
        disc("chau_cua_so", 0.040, 0.075, (px, py, pz + 0.038), toon(tone), axis="Z", radius_top=0.052, thickness=0.004)
        rng, blades = random.Random(20 + i), []
        for k in range(9):
            a, lean, size = k / 9 * math.tau, rng.uniform(0.15, 0.75), rng.uniform(0.045, 0.075)
            v = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)))
            blades.append(((0.017, 0.007, size), Vector((px, py, pz + 0.078)) + v * size * 0.85, v.to_track_quat("Z", "Y").to_euler()))
        _khoi_tron("la_cua_so", blades, toon(leafs), thickness=0.003, u=10, v=8)
    # curtains: two gathered panels on a rail
    rail = z1 + 0.150
    disc_rail = _hop("thanh_rem", [((2 * x0 + 0.62, 0.020, 0.020), (0, y - 0.105, rail))], wood, 0.005, thickness=0.004)
    disc_rail.visible_shadow = False
    bm, n = bmesh.new(), 26
    for s in (-1, 1):
        rows = []
        for z, inner, amp in ((rail - 0.006, 0.60, 0.018), (rail - 0.62, 0.66, 0.020), (rail - 0.78, 0.735, 0.012), (rail - 0.95, 0.70, 0.020), (z0 - 0.20, 0.665, 0.024)):
            outer = x0 + 0.265 - (0.06 if amp == 0.012 else 0)
            rows.append([bm.verts.new((s * (inner + (outer - inner) * i / n), y - 0.105 + amp * math.sin(i / n * math.tau * 4), z)) for i in range(n + 1)])
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(n):
                quad = (r0[i], r1[i], r1[i + 1], r0[i + 1])
                bm.faces.new(quad if s > 0 else quad[::-1])
    _xong("rem_cua", bm, toon(rem), True, 0.004, True, shadow=False)
    _hop("day_buoc_rem", [((0.150, 0.050, 0.026), (s * 0.808, y - 0.105, rail - 0.78)) for s in (-1, 1)], toon(buoc), 0.006, thickness=0.004, shadow=False)


def _dong_ho(x, z):
    y, ink = WALL_Y - 0.022, toon("#2A272E")
    disc("clock_rim", 0.125, 0.038, (x, y, z), toon("#8A5A38"))
    disc("clock_face", 0.102, 0.008, (x, y - 0.022, z), toon("#FFF8E8"), outline=False)
    ticks = [_oval(x + 0.082 * math.sin(a), z + 0.082 * math.cos(a), 0.006, 0.006, 10) for a in (i / 12 * math.tau for i in range(12))]
    _mat_phang("clock_ticks", [*ticks, _oval(x, z, 0.010, 0.010, 14)], ink, y - 0.029)
    _hop("clock_hands", [((width, 0.003, length), (x + math.sin(a) * length / 2, y - 0.031, z + math.cos(a) * length / 2), (0, a, 0))
                         for length, width, a in ((0.055, 0.012, math.radians(-60)), (0.078, 0.008, math.radians(60)))], ink, 0, outline=False)


def _san():
    """Warm boards with wavy grain, running towards the back wall."""
    long, wide = WALL_Y + 5.4, 13.2
    floor = box("floor_base", (long, wide, 0.05), (0, WALL_Y + 0.01 - long / 2, -0.025), toon_wood(*SAN_GO, scale=17.0, strength=0.60, van=(1.30, 0.17)), bevel=0, outline=False)
    floor.rotation_euler.z = math.pi / 2                # grain and boards follow the object's X axis
    floor.visible_shadow = False
    net_giao(floor)


# ------------------------------------------------------------------------------------- layer 4: garden
def _san_vuon():
    sky = _mat_phang("bau_troi_ngoai", [[(-5, 0, -1), (5, 0, -1), (5, 0, 5), (-5, 0, 5)]], flat("#A6D6DA", "bau_troi_ngoai"), 3.60)
    sky.visible_shadow = False
    stars = random.Random(9)
    _mat_phang("sao_dem", [_oval(stars.uniform(-1.7, 1.7), stars.uniform(1.55, 2.5), r, r, 8) for r in (stars.uniform(0.009, 0.019) for _ in range(60))],
               _mo("sao_dem", "#FFF6CF", 0.0), 3.57)
    _mat_phang("quang_trang", [_oval(0.60, 2.03, 0.19, 0.19, 40)], _mo("quang_trang", "#F6E6A6", 0.0), 3.565)
    _mat_phang("mat_trang", [_oval(0.60, 2.03, 0.115, 0.115, 40)], _mo("mat_trang", "#FBEFB9", 0.0), 3.56)
    clouds = []
    for cx, cz, s in ((-0.12, 2.17, 0.62), (1.02, 1.98, 0.62), (-1.9, 2.05, 0.9), (1.95, 2.4, 1.1), (-3.0, 2.3, 1.0), (3.1, 2.0, 0.9)):
        clouds += [_oval(cx + dx * s, cz + dz * s, rx * s, rz * s) for dx, dz, rx, rz in ((-0.17, 0, 0.14, 0.075), (0.0, 0.045, 0.15, 0.11), (0.17, 0.005, 0.15, 0.08))]
    _mat_phang("may_troi", clouds, _mo("may_troi", "#FFFFFF", 1.0), 3.50)

    # layered trees (far = paler), hedge, picket fence, lawn
    _khoi_tron("tan_cay_xa", [((0.62, 0.25, 0.46), (-1.05, 3.20, 1.42)), ((0.50, 0.25, 0.36), (-0.10, 3.25, 1.22)), ((0.66, 0.25, 0.50), (1.02, 3.22, 1.38)),
                              ((0.70, 0.25, 0.55), (-2.4, 3.2, 1.5)), ((0.70, 0.25, 0.50), (2.4, 3.2, 1.45))], toon("#A9CB8C"), thickness=0.008, shadow=False, u=24, v=14)
    _hop("than_cay_gan", [((0.075, 0.075, 1.1), (x, 2.72, 0.95)) for x in (-0.66, 1.62, -2.3)], toon("#8A5A38"), 0.01, thickness=0.007, shadow=False)
    _khoi_tron("tan_cay_gan", [((0.33, 0.22, 0.30), (-0.66, 2.70, 1.72)), ((0.23, 0.20, 0.21), (-0.90, 2.66, 1.56)), ((0.22, 0.20, 0.21), (-0.42, 2.64, 1.58)),
                               ((0.38, 0.22, 0.34), (1.62, 2.70, 1.70)), ((0.40, 0.22, 0.36), (-2.3, 2.70, 1.72))], toon("#6FA35A"), thickness=0.008, shadow=False, u=24, v=14)
    _khoi_tron("bui_cay", [((0.27, 0.18, 0.21), (x, 2.42, 1.02 + 0.03 * math.sin(x * 9))) for x in (-2.7, -2.1, -1.5, -0.98, 0.42, 0.86, 1.32, 1.9, 2.5)], toon("#558A52"),
               thickness=0.007, shadow=False, u=20, v=12)
    pickets = [((0.085, 0.022, 0.46), (i * 0.125, 2.12, 0.98)) for i in range(-26, 27)]
    _hop("hang_rao", pickets + [((6.7, 0.020, 0.045), (0, 2.14, z)) for z in (0.88, 1.10)], toon("#F1E4C8"), 0.008, thickness=0.006, shadow=False)
    _hop("bai_co", [((10, 2.2, 0.10), (0, 2.55, 0.76))], toon("#9CC56F"), 0, outline=False, shadow=False)


# ------------------------------------------------------------------------------------- light
# sun colour, sun energy, world colour, world strength, room tint, sky, cloud colour, clouds, moon + stars, aquarium halo
MOODS = {
    "day": (SUN_COLOR, SUN_STRENGTH, WORLD_COLOR, WORLD_STRENGTH, (1.0, 1.0, 1.0), "#A6D6DA", "#FFFFFF", 1.0, 0.0, 0.0),
    "dusk": ("#FFD2A0", 2.25, "#E0C0A6", 0.56, (1.0, 0.80, 0.64), "#E89B72", "#FBD3B4", 0.9, 0.0, 0.10),
    "night": ("#A9BCE8", 1.9, "#8C97C0", 0.60, (0.26, 0.31, 0.56), "#1F2A44", "#39476B", 0.55, 1.0, 0.42),
}


def _nut(mat_name, kind):
    return next(n for n in bpy.data.materials[mat_name].node_tree.nodes if n.bl_idname == kind)


def animate_lighting(sun, bg, f0, f1, mood="day"):
    """Blend room, sky and garden from whatever they are at f0 to `mood` at f1."""
    sun_col, sun_e, sky_col, sky_e, tint, sky, cloud, clouds, stars, halo = MOODS[mood]
    k = {"day": 0, "dusk": 1, "night": 2}[mood]
    goals = [(sun.data, "color", lin(sun_col)[:3]), (sun.data, "energy", sun_e),
             (bg.inputs["Color"], "default_value", lin(sky_col)), (bg.inputs["Strength"], "default_value", sky_e),
             (sac_phong(), "default_value", (*tint, 1.0)),
             (_nut("bau_troi_ngoai", "ShaderNodeEmission").inputs["Color"], "default_value", lin(sky)),
             (_nut("may_troi", "ShaderNodeEmission").inputs["Color"], "default_value", lin(cloud)),
             (_nut("may_troi", "ShaderNodeValue").outputs[0], "default_value", clouds),
             (_nut("sao_dem", "ShaderNodeValue").outputs[0], "default_value", stars),
             (_nut("mat_trang", "ShaderNodeValue").outputs[0], "default_value", stars),
             (_nut("quang_trang", "ShaderNodeValue").outputs[0], "default_value", stars * 0.22),
             (_nut("quang_be_ca", "ShaderNodeValue").outputs[0], "default_value", halo)]
    if "vet_nang" in bpy.data.materials:
        goals.append((_nut("vet_nang", "ShaderNodeValue").outputs[0], "default_value", NANG[k]))
    if TEN_MUC in bpy.data.materials:                   # Line Art ink softens with the room
        goals.append((bpy.data.materials[TEN_MUC].grease_pencil, "color", mau_net(tint)))
    fill = bpy.data.objects.get("den_truoc")
    if fill:
        goals.append((fill.data, "energy", DEN_TRUOC * sun_e / SUN_STRENGTH))
        goals.append((fill.data, "color", lin(sun_col)[:3]))
    for owner, path, value in goals:
        owner.keyframe_insert(path, frame=f0)
        setattr(owner, path, value)
        owner.keyframe_insert(path, frame=f1)


def _lights(scene):
    def den(name, energy, way, angle, shadow):
        data = bpy.data.lights.new(name, "SUN")
        data.energy, data.color, data.angle, data.use_shadow = energy, lin(SUN_COLOR)[:3], math.radians(angle), shadow
        ob = bpy.data.objects.new(name, data)
        scene.collection.objects.link(ob)
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (-Vector(way)).to_track_quat("Z", "Y")
        return ob

    sun = den("sun", SUN_STRENGTH, HUONG_NANG, GOC_NANG, True)
    # almost level: lights the faces that look at the viewer and leaves the shadows on the floor alone
    den("den_truoc", DEN_TRUOC, (0.30, 0.95, -0.06), 5.0, False)
    world = bpy.data.worlds.new("room_world")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = lin(WORLD_COLOR)
    bg.inputs["Strength"].default_value = WORLD_STRENGTH
    return sun, bg


def _dat_nhom(scene, build, tu=(0.0, 0.0), den=(0.0, 0.0), xoay=0.0):
    """Build a group, then carry it from `tu` to `den` (x, y), turned by `xoay` degrees."""
    before = set(scene.objects)
    build()
    pivot = bpy.data.objects.new("nhom_" + build.__name__.strip("_<>"), None)
    for ob in set(scene.objects) - before:
        if ob.parent is None:
            ob.parent = pivot
    scene.collection.objects.link(pivot)
    pivot.matrix_world = (Matrix.Translation((*den, 0)) @ Matrix.Rotation(math.radians(xoay), 4, "Z")
                          @ Matrix.Translation((-tu[0], -tu[1], 0)))


def build_room(scene):
    """Build the whole set. Returns (sun_object, world_background_node)."""
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    dat_suong_xa(SUONG_XA)
    bat_line_art(scene, 3.0)                            # first: everything built from here on is inked by Line Art

    def be_ca():
        _be_ca((scene.frame_start, scene.frame_end))

    _dat_nhom(scene, _san_vuon, den=(CUA_TAM, WALL_Y - 1.35))       # modelled for a wall at y = 1.35
    _tuong(CUA_TAM, hoa=False)
    _dat_nhom(scene, _cua_so, den=(CUA_TAM, 0.0))
    _dong_ho(-0.62, 2.02)
    _san()
    _tham(0.0, -0.15, 1.45, 0.85)
    _cay_lon(-0.92, WALL_Y - 0.50)
    _dat_nhom(scene, _ke_be_xep_chong, (KE_X, KE_Y), KE_CHO, 90)
    _dat_nhom(scene, be_ca, (CA_X, CA_Y), CA_CHO, -90)
    _ke_chinh()
    panes = [(CUA_TAM + a, CUA_TAM + b, CUA_Z0 + 0.03, CUA_Z1 - 0.03) for a, b in ((-0.62, -0.04), (0.04, 0.62))]
    _vet_nang((WALL_Y, panes), HUONG_NANG)
    for ob in scene.objects:                            # the window is open to the sky: no bar shadows across the set
        if ob.name.startswith(("khung_cua_so", "canh_cua_so", "be_cua_so", "chau_cua_so", "la_cua_so")):
            ob.visible_shadow = False
    return _lights(scene)
