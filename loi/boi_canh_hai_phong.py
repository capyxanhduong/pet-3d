"""Nha 2 Phong Mat Cat: a doll's house cut open at the front, for pets that live in the home (no tank).

    sun, bg, phong = build_hai_phong(scene)
    phong.cua.mo(1, 0); phong.cua.mo(40, 0); phong.cua.mo(60, 85)     # hinged door, opens into the bedroom
    phong.lap(phong.khung_chan, 90)                                   # barrier, third tray: absent until fitted
    phong.lap(phong.khay_cat[2], 200)
    phong.luu(scene)                                                  # surfaces and blockers for kiem_tra.py
    animate_lighting(sun, bg, f0, f1, "dusk")

A  living room  x -2.40..-0.05   sofa with a 28 cm gap behind it, bowls, tray 1 (and 3)
B  partition    x -0.05..+0.05   doorway y -0.45..+0.35, 2.5 cm under the closed door
C  bedroom      x +0.05..+2.40   bed with 28 cm of clear space under it, cardboard box, bowls, tray 2
Depth y -0.90 (open front) .. +1.20 (back wall); floor z = 0, walls 2.45 m.
"""
import math

import bpy
from mathutils import Vector

from .be_kinh import LABEL_TEXT, TankBounds
from .boi_canh_phong import (FLOOR, WALL, _cua_so, _dat_nhom, _hop, _lights, _mat_phang, _mix, _mo, _san_vuon,
                             animate_lighting)
from .canh_co_ban import key
from .chuong_nuoi import add_prop
from .hinh_khoi import box, ellipsoid, polygon
from .khong_gian_be import MAI_SAU, KhongGianBe
from .vat_lieu_toon import contact_shadow, dat_suong_xa, flat, lin, new_material, sac_phong, toon, toon_wood
from .vien_muc import skip_outline

__all__ = ["build_hai_phong", "animate_lighting", "Phong", "Cua"]

X0, X1, Y0, Y1, CAO = -2.40, 2.40, -0.90, 1.20, 2.45
DAY_VACH, DAY_TUONG = 0.05, 0.06                 # half the partition, outer walls
CUA_Y0, CUA_Y1, CUA_CAO, KHE_CUA = -0.45, 0.35, 1.95, 0.025
CUA_SO_X = -1.40                                 # window centre, living room
SOFA = (-1.75, -0.75, 0.42, 0.92)
GIUONG = (1.15, 2.25, 0.15, 1.05)
MAT_SOFA, MAT_GIUONG, GAM_GIUONG = 0.42, 0.48, 0.28
HOP, HOP_CO, HOP_XOAY = (0.62, 0.65), (0.42, 0.36, 0.34), 30.0
KHAY = ((-0.42, 0.85), (0.95, -0.48), (-1.95, -0.45))
TUONG_NGU = "#EBCDB0"
NEN = "#B99E82"                                  # plain studio colour around the house


def _nen_phang(hex_color):
    """Unlit colour that still dims with the room."""
    mat = new_material("nen_quanh_nha")
    n, ln = mat.node_tree.nodes, mat.node_tree.links
    sac_phong()
    room, mul = n.new("ShaderNodeGroup"), n.new("ShaderNodeVectorMath")
    room.node_tree = bpy.data.node_groups["sac_phong"]
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = lin(hex_color)[:3]
    emit, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    ln.new(room.outputs[0], mul.inputs[0])
    ln.new(mul.outputs[0], emit.inputs["Color"])
    ln.new(emit.outputs[0], out.inputs["Surface"])
    return mat


# ------------------------------------------------------------------------------------- shell
def _tam_co_lo(name, x0, x1, z0, z1, lo, y, day, mat, outline=False):
    """Wall panel in the plane y with one opening lo = (x0, x1, z0, z1)."""
    a, b, c, d = lo
    items = [((a - x0, day, z1 - z0), ((x0 + a) / 2, y, (z0 + z1) / 2)), ((x1 - b, day, z1 - z0), ((b + x1) / 2, y, (z0 + z1) / 2)),
             ((b - a, day, c - z0), ((a + b) / 2, y, (z0 + c) / 2)), ((b - a, day, z1 - d), ((a + b) / 2, y, (d + z1) / 2))]
    return _hop(name, items, mat, 0, outline=outline, shadow=False)


def _san():
    """Two wood floors on one slab; boards run left to right."""
    for ten, a, b, tone, line in (("khach", X0, 0.0, FLOOR, 0.30), ("ngu", 0.0, X1, _mix(FLOOR, "#EBC08E", 0.42), 0.24)):
        box(f"san_{ten}", (b - a, Y1 - Y0, 0.05), ((a + b) / 2, (Y0 + Y1) / 2, -0.025), toon_wood(tone, "#7A4526", scale=34.0, strength=0.07), 0, outline=False)
        seams, n = [], 15
        for i in range(n):
            y = Y0 + (Y1 - Y0) * i / n
            if i:
                seams.append([(a, y - 0.0016, 0.0008), (b, y - 0.0016, 0.0008), (b, y + 0.0016, 0.0008), (a, y + 0.0016, 0.0008)])
            for k in range(3):
                x = a + ((i * 0.37 + k * 0.92) % (b - a))
                seams.append([(x - 0.0016, y, 0.0008), (x + 0.0016, y, 0.0008), (x + 0.0016, y + (Y1 - Y0) / n, 0.0008), (x - 0.0016, y + (Y1 - Y0) / n, 0.0008)])
        _mat_phang(f"khe_san_{ten}", seams, toon(_mix(tone, "#5C3418", line + 0.2)))


def _tuong_nha():
    lo = (CUA_SO_X - 0.675, CUA_SO_X + 0.675, 1.05, 2.20)
    _tam_co_lo("tuong_khach", X0, 0.0, 0.0, CAO, lo, Y1 + DAY_TUONG / 2, DAY_TUONG, toon(WALL))
    _hop("tuong_ngu", [((X1, DAY_TUONG, CAO), (X1 / 2, Y1 + DAY_TUONG / 2, CAO / 2))], toon(TUONG_NGU), 0, outline=False, shadow=False)
    stripes = [[(x - 0.045, 0, 0.14), (x + 0.045, 0, 0.14), (x + 0.045, 0, CAO), (x - 0.045, 0, CAO)] for x in (0.20 + 0.26 * i for i in range(9))]
    _mat_phang("soc_phong_ngu", stripes, toon(_mix(TUONG_NGU, "#FFF3E0", 0.42)), Y1 - 0.0008)
    # side walls, only their inner face matters
    for ten, s, tone in (("trai", -1, WALL), ("phai", 1, TUONG_NGU)):
        _hop(f"tuong_{ten}", [((DAY_TUONG, Y1 - Y0 + DAY_TUONG, CAO), (s * (X1 + DAY_TUONG / 2), (Y0 + Y1 + DAY_TUONG) / 2, CAO / 2))], toon(_mix(tone, "#C9A97C", 0.16)), 0,
             outline=False, shadow=False)
    go = toon("#8E5C3A")
    _hop("phao_chan_nha", [((-DAY_VACH - X0, 0.018, 0.095), ((X0 - DAY_VACH) / 2, Y1 - 0.009, 0.0475)), ((X1 - DAY_VACH, 0.018, 0.095), ((X1 + DAY_VACH) / 2, Y1 - 0.009, 0.0475)),
                           ((0.018, Y1 - Y0, 0.095), (X0 + 0.009, (Y0 + Y1) / 2, 0.0475)), ((0.018, Y1 - Y0, 0.095), (X1 - 0.009, (Y0 + Y1) / 2, 0.0475))],
         go, 0.003, thickness=0.004, shadow=False)
    # the cut: one dark line along the top and front edges of the shell
    t = 0.028
    _hop("vien_cat", [((X1 - X0 + 2 * DAY_TUONG, DAY_TUONG + 0.012, t), (0, Y1 + DAY_TUONG / 2, CAO + t / 2)),
                      *[((DAY_TUONG + 0.012, Y1 - Y0 + DAY_TUONG, t), (s * (X1 + DAY_TUONG / 2), (Y0 + Y1 + DAY_TUONG) / 2, CAO + t / 2)) for s in (-1, 1)],
                      *[((DAY_TUONG + 0.012, 0.020, CAO + t), (s * (X1 + DAY_TUONG / 2), Y0 - 0.010, (CAO + t) / 2)) for s in (-1, 1)]],
         toon("#7D5032"), 0.003, thickness=0.005, shadow=False)


def _nen_quanh():
    """Studio colour all round the house, with a hole where the window looks out on the garden."""
    mat = _nen_phang(NEN)
    lo = (CUA_SO_X - 0.70, CUA_SO_X + 0.70, 1.03, 2.22)
    y = Y1 + DAY_TUONG + 0.012
    big, (a, b, c, d) = 16.0, lo
    faces = [[(-big, 0, -9), (a, 0, -9), (a, 0, big), (-big, 0, big)], [(b, 0, -9), (big, 0, -9), (big, 0, big), (b, 0, big)],
             [(a, 0, -9), (b, 0, -9), (b, 0, c), (a, 0, c)], [(a, 0, d), (b, 0, d), (b, 0, big), (a, 0, big)]]
    _mat_phang("nen_sau_nha", faces, mat, y)
    z = -0.141
    polygon("nen_duoi_nha", [(-big, -16, z), (big, -16, z), (big, y, z), (-big, y, z)], mat).visible_shadow = False
    hx, hy = (X1 - X0) / 2 + 0.16, (Y1 - Y0) / 2 + 0.14
    polygon("bong_nha", [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], contact_shadow(hx, hy, strength=0.40, fade=0.12, name="bong_nha"),
            (0, (Y0 + Y1) / 2, z + 0.002)).visible_shadow = False


def _nep_truoc():
    """Front trim with the @DuongZoo tag: the object kiem_tra.py treats as the enclosure."""
    root = bpy.data.objects.new("nha_hai_phong", None)
    bpy.context.collection.objects.link(root)
    root.location = (0, (Y0 + Y1) / 2, 0)
    y = Y0 - 0.012 - root.location.y
    box("nep_truoc", (X1 - X0 + 2 * DAY_TUONG + 0.02, 0.024, 0.140), (0, y, -0.070), toon("#7D5032"), 0.004, thickness=0.006, parent=root)
    w, h = 0.36, 0.080
    x, z = X1 - w / 2 - 0.03, -0.070
    box("label", (w, 0.004, h), (x, y - 0.0145, z), flat("#FDFCF7"), 0.001, outline=False, parent=root)
    curve = bpy.data.curves.new("label_text", "FONT")
    curve.body, curve.align_x, curve.align_y, curve.size, curve.offset = LABEL_TEXT, "CENTER", "CENTER", 0.060, 0.0007
    text = bpy.data.objects.new("label_text", curve)
    bpy.context.collection.objects.link(text)
    text.parent = root
    text.location, text.rotation_euler = (x, y - 0.0175, z), (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    if text.dimensions.x > w * 0.9:
        curve.size *= w * 0.9 / text.dimensions.x
    curve.materials.append(flat("#17161A"))
    skip_outline(text)
    root["role"] = "tank"
    root["bounds"] = [X0, X1, Y0 - root.location.y, Y1 - root.location.y, 0.0, CAO, DAY_TUONG]
    return root


def _vach_ngan():
    """Partition with the doorway. The part in front of the door is cut down to a kerb."""
    root = bpy.data.objects.new("vach_ngan", None)
    bpy.context.collection.objects.link(root)
    t, go = 2 * DAY_VACH, toon("#8E5C3A")
    full = _hop("than_vach", [((t, Y1 - CUA_Y1 - 0.045, CAO), (0, (Y1 + CUA_Y1 + 0.045) / 2, CAO / 2)),
                              ((t, CUA_Y1 - CUA_Y0 + 0.09, CAO - CUA_CAO - 0.045), (0, (CUA_Y0 + CUA_Y1) / 2, (CAO + CUA_CAO + 0.045) / 2))], toon(_mix(WALL, "#C9A97C", 0.22)), 0,
                outline=False, shadow=False)
    kerb = _hop("vach_cat_thap", [((t, CUA_Y0 - 0.045 - Y0, 0.10), (0, (Y0 + CUA_Y0 - 0.045) / 2, 0.05))], toon(_mix(WALL, "#C9A97C", 0.22)), 0.002, thickness=0.004, shadow=False)
    frame = _hop("khung_cua", [((t + 0.024, 0.045, CUA_CAO + 0.045), (0, y, (CUA_CAO + 0.045) / 2)) for y in (CUA_Y0 - 0.0225, CUA_Y1 + 0.0225)]
                 + [((t + 0.024, CUA_Y1 - CUA_Y0, 0.045), (0, (CUA_Y0 + CUA_Y1) / 2, CUA_CAO + 0.0225))], go, 0.003, thickness=0.005, shadow=False)
    cut = _hop("vien_cat_vach", [((t + 0.012, Y1 - CUA_Y0 + 0.045, 0.028), (0, (Y1 + CUA_Y0 - 0.045) / 2, CAO + 0.014)),
                                 ((t + 0.012, CUA_Y0 - 0.045 - Y0, 0.016), (0, (Y0 + CUA_Y0 - 0.045) / 2, 0.108)),
                                 ((t + 0.012, 0.014, CAO - CUA_CAO - 0.045), (0, CUA_Y0 - 0.052, (CAO + CUA_CAO + 0.045) / 2))], toon("#7D5032"), 0.003, thickness=0.004, shadow=False)
    base = _hop("phao_vach", [((0.014, Y1 - CUA_Y1 - 0.045, 0.095), (s * (DAY_VACH + 0.007), (Y1 + CUA_Y1 + 0.045) / 2, 0.0475)) for s in (-1, 1)], go, 0.003, thickness=0.004, shadow=False)
    # pale threshold: the 2.5 cm gap under the shut door reads as a bright line
    sill = _hop("nguong_cua", [((t + 0.024, CUA_Y1 - CUA_Y0, 0.004), (0, (CUA_Y0 + CUA_Y1) / 2, 0.002))], toon("#F0D3A2"), 0, outline=False, shadow=False)
    for ob in (full, kerb, frame, cut, base, sill):
        ob.parent = root
    return root


# ------------------------------------------------------------------------------------- moving parts
class Cua:
    """Wooden door on hinges at the back jamb. 0 = shut (2.5 cm gap below), 85 = open into the bedroom."""

    TOI_DA = 88.0

    def __init__(self, kg):
        self.kg, self.moc = kg, []
        self.root = root = bpy.data.objects.new("canh_cua", None)
        bpy.context.collection.objects.link(root)
        root.location = (0.030, CUA_Y1 - 0.003, 0)
        self.rong = w = CUA_Y1 - CUA_Y0 - 0.006
        z0, z1, t = KHE_CUA, CUA_CAO - 0.006, 0.036
        parts = [box("than_cua", (t, w, z1 - z0), (0, -w / 2, (z0 + z1) / 2), toon("#BC8C5D"), 0.003, thickness=0.005, parent=root)]
        for s in (-1, 1):
            for za, zb in ((0.20, 0.86), (1.00, 1.76)):
                parts.append(box("o_cua", (0.010, w - 0.24, zb - za), (s * (t / 2 + 0.002), -w / 2, (za + zb) / 2), toon("#A8754A"), 0.004, thickness=0.004, parent=root))
            parts.append(ellipsoid("num_cua", (0.022, 0.026, 0.026), (s * (t / 2 + 0.030), -w + 0.075, 0.93), toon("#E8C77A"), thickness=0.004, parent=root))
        for ob in parts:
            ob.visible_shadow = False
        root["solid"] = True
        self.mo(bpy.context.scene.frame_start, 0)

    def mo(self, frame, goc_do):
        """Key the door at `goc_do` degrees. Key the old angle first to hold it until a swing starts."""
        if not 0 <= goc_do <= self.TOI_DA:
            raise ValueError(f"goc_do must be 0..{self.TOI_DA:.0f}")
        key(self.root, "rotation_euler", frame, math.radians(goc_do), index=2)
        self.moc = sorted([m for m in self.moc if m[0] != frame] + [(frame, float(goc_do))])
        self._vat_can()

    def goc(self, frame):
        """Angle at a frame (linear between the keys, close enough for blockers)."""
        before = [m for m in self.moc if m[0] <= frame] or self.moc[:1]
        after = [m for m in self.moc if m[0] > frame]
        (f0, a0), (f1, a1) = before[-1], after[0] if after else before[-1]
        return a0 if f1 == f0 else a0 + (a1 - a0) * (frame - f0) / (f1 - f0)

    def hop_bao(self, *goc):
        """(x0, x1, y0, y1) that contains the leaf at all the given angles."""
        hx, hy = self.root.location.x, self.root.location.y
        xs, ys = [], []
        for g in goc:
            c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
            for u, v in ((-0.05, 0), (0.05, 0), (-0.05, -self.rong), (0.05, -self.rong)):
                xs.append(hx + u * c - v * s)
                ys.append(hy + u * s + v * c)
        return min(xs), max(xs), min(ys), max(ys)

    def _vat_can(self):
        self.kg.vat_can = [v for v in self.kg.vat_can if v["ten"] != "canh_cua"]
        first = bpy.context.scene.frame_start
        keys = [(min(first, self.moc[0][0]), self.moc[0][1]), *self.moc[1:], (MAI_SAU, self.moc[-1][1])]
        for i, ((f0, a0), (f1, a1)) in enumerate(zip(keys, keys[1:])):
            steps = [a0 + (a1 - a0) * k / 4 for k in range(5)]
            last = f1 if i == len(keys) - 2 else f1 - 1
            self.kg.dang_ky_vat_can("canh_cua", *self.hop_bao(*steps), KHE_CUA, CUA_CAO, tu_frame=f0, den_frame=max(f0, last))


class Phong:
    """Everything an episode needs: bounds, cua, khung_chan, hop_carton, khay_cat, khong_gian."""

    def __init__(self, bounds, khong_gian):
        self.bounds, self.khong_gian = bounds, khong_gian
        self.cua = self.khung_chan = self.hop_carton = self.sofa = self.giuong = self.vach = None
        self.khay_cat, self.bat = [], {}
        self._cho = {}                          # pieces that are not in the house yet -> their entries

    def _cat_di(self, vat, *entries):
        """Take a piece out of the picture until lap()."""
        vat.scale = (0, 0, 0)
        self._cho[vat.name] = entries
        for e in entries:
            e["tu"] = MAI_SAU
        if "solid" in vat:
            del vat["solid"]

    def lap(self, vat, frame, enter="truot_khop", **k):
        """Fit a waiting piece (khung_chan, khay_cat[2]) at `frame`; enter and options as in add_prop()."""
        if vat.name not in self._cho:
            raise ValueError(f"{vat.name} is already in the house")
        vat.scale = (1, 1, 1)
        add_prop(vat, frame, enter, **k)
        vat["solid"] = True
        for e in self._cho.pop(vat.name):
            e["tu"] = frame

    def thao(self, vat, frame, duration=16, height=1.4):
        """Lift a fitted piece out again."""
        rest = vat.location.copy()
        for i in range(duration + 1):
            key(vat, "location", frame + i, rest + Vector((0, 0, height * (i / duration) ** 2)))
        key(vat, "scale", frame + duration, (1, 1, 1))
        key(vat, "scale", frame + duration + 1, (0, 0, 0))
        for e in (*self.khong_gian.mat, *self.khong_gian.vat_can):
            if e.get("vat") == vat.name or e["ten"] == vat.name:
                e["den"] = frame + duration

    def luu(self, scene):
        self.khong_gian.luu(scene)


# ------------------------------------------------------------------------------------- assembly
def build_hai_phong(scene):
    """Build the house. Returns (sun, world background node, Phong)."""
    from vat_the import noi_that_hai_phong as nt

    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    dat_suong_xa(0.36)
    _dat_nhom(scene, _san_vuon, den=(CUA_SO_X, Y1 - 1.35))              # modelled for a wall at y = 1.35
    _dat_nhom(scene, _cua_so, den=(CUA_SO_X, Y1 - 2.10))                # modelled for a wall at y = 2.10
    if "quang_be_ca" not in bpy.data.materials:                         # animate_lighting() also dims an aquarium
        _mo("quang_be_ca", "#8FD8E8", 0.0).use_fake_user = True
    _san()
    _tuong_nha()
    _nen_quanh()
    root = _nep_truoc()

    bounds = TankBounds((X0, X1), (Y0, Y1), 0.0, CAO, DAY_TUONG, 0.0, (0.0, (Y0 + Y1) / 2), (X1 - X0, Y1 - Y0, CAO), 0.0, 0.0)
    kg = KhongGianBe(bounds)
    p = Phong(bounds, kg)
    p.root = root
    p.vach = _vach_ngan()
    p.cua = Cua(kg)

    # A. living room
    nt.build_tham("tham_khach", -1.25, 0.10, 1.62, 0.78, 0.36, "#EBD2B4", "#F8ECD8")
    p.sofa = nt.build_sofa(*SOFA, mat_ngoi=MAT_SOFA)
    nt.build_ban_tra(-2.05, -0.02)
    nt.build_tranh(-0.235, Y1, 1.62)
    p.bat["cu_an"] = nt.build_bat("bat_an_cu", -0.55, 0.15, "#E07A5F")
    p.bat["cu_nuoc"] = nt.build_bat("bat_nuoc_cu", -0.72, 0.15, "#F3EBDD", nuoc=True)
    # C. bedroom. Bowls: outside the swing of the door (radius 0.80 m round the back jamb)
    nt.build_tham("tham_ngu", 1.72, -0.33, 0.98, 0.72, 0.10, "#EFE3CF", "#FBF5E9")
    p.giuong = nt.build_giuong(*GIUONG, MAT_GIUONG, GAM_GIUONG)
    p.hop_carton = nt.build_hop_carton(*HOP, *HOP_CO, HOP_XOAY)
    p.bat["moi_an"] = nt.build_bat("bat_an_moi", 0.52, -0.385, "#6FA3C4")
    p.bat["moi_nuoc"] = nt.build_bat("bat_nuoc_moi", 0.52, -0.555, "#F3EBDD", nuoc=True)
    p.khay_cat = [nt.build_khay_cat("khay_cat_1", *KHAY[0], "#7FA7B5"), nt.build_khay_cat("khay_cat_2", *KHAY[1], "#C98B7B"),
                  nt.build_khay_cat("khay_cat_3", *KHAY[2], "#8FAE7E", ben_xeng=-1)]
    p.khung_chan = nt.build_khung_chan(-0.022, CUA_Y0 + 0.002, CUA_Y1 - 0.002)

    # surfaces
    kg.dang_ky_mat("san_khach", X0, 0.0, Y0, Y1, 0.0)
    kg.dang_ky_mat("san_ngu", 0.0, X1, Y0, Y1, 0.0)
    kg.dang_ky_mat("mat_sofa", SOFA[0] + 0.11, SOFA[1] - 0.11, SOFA[2], SOFA[3] - 0.24, MAT_SOFA, vat=p.sofa)
    kg.dang_ky_mat("mat_giuong", *GIUONG, MAT_GIUONG, vat=p.giuong)
    r = 0.13                                                            # square that fits inside the turned box
    kg.dang_ky_mat("day_hop", HOP[0] - r, HOP[0] + r, HOP[1] - r, HOP[1] + r, 0.009, vat=p.hop_carton)
    for i, (x, y) in enumerate(KHAY):
        kg.dang_ky_mat(f"cat_khay_{i + 1}", x - nt.KHAY_W / 2 + 0.03, x + nt.KHAY_W / 2 - 0.03, y - nt.KHAY_D / 2 + 0.03, y + nt.KHAY_D / 2 - 0.03, nt.MAT_CAT + 0.004, vat=p.khay_cat[i])
    # blockers. The bed is only its frame and legs: the space under it is free
    kg.dang_ky_vat_can("sofa", *SOFA, 0.0, 0.78)
    for ten, a, b, z0, z1 in (("vach_sau", CUA_Y1, Y1, 0.0, CAO), ("vach_truoc", Y0, CUA_Y0, 0.0, 0.12), ("vach_tren", CUA_Y0, CUA_Y1, CUA_CAO, CAO)):
        kg.dang_ky_vat_can(ten, -DAY_VACH, DAY_VACH, a, b, z0, z1)
    kg.dang_ky_vat_can("giuong", *GIUONG, GAM_GIUONG, MAT_GIUONG)
    for i, (sx, sy) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        cx, cy = GIUONG[sx] + (0.045 if sx == 0 else -0.045), GIUONG[2 + sy] + (0.045 if sy == 0 else -0.045)
        kg.dang_ky_vat_can(f"chan_giuong_{i}", cx - 0.035, cx + 0.035, cy - 0.035, cy + 0.035, 0.0, GAM_GIUONG)
    c, s = math.cos(math.radians(HOP_XOAY)), math.sin(math.radians(HOP_XOAY))
    hx, hy = (HOP_CO[0] * c + HOP_CO[1] * s) / 2, (HOP_CO[0] * s + HOP_CO[1] * c) / 2
    kg.dang_ky_vat_can("hop_carton", HOP[0] - hx, HOP[0] + hx, HOP[1] - hy, HOP[1] + hy, 0.0, HOP_CO[2])
    kg.dang_ky_vat_can("khung_chan", -DAY_VACH, DAY_VACH, CUA_Y0, CUA_Y1, 0.0, 1.25)

    for ob in (p.sofa, p.giuong, p.hop_carton, p.vach, *p.khay_cat, p.khung_chan):
        ob["solid"] = True
    p._cat_di(p.khung_chan, kg.vat_can[-1])
    p._cat_di(p.khay_cat[2], next(m for m in kg.mat if m["ten"] == "cat_khay_3"))
    p.luu(scene)
    sun, bg = _lights(scene)
    return sun, bg, p
