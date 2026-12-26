"""Furniture and cat gear of the two-room house (loi/boi_canh_hai_phong.py). Everything stands on z = 0.

Every builder returns the root empty of the piece; animate or hide the root, never the parts.
"""
import math

import bmesh
from mathutils import Matrix, Vector

from loi.boi_canh_phong import _hop, _khoi_tron
from loi.hinh_khoi import box, disc, ellipsoid, polygon
from loi.vat_lieu_toon import contact_shadow, glass, toon, toon_wood
from loi.vien_muc import net_giao
from vat_the.khoi_phu_tro import goc_rong, ong, tron_xoay, tu_bmesh

GO, GO_SANG = "#A9764A", "#D9B384"
BIA, BIA_TOI, BIA_SANG = "#C99E67", "#A97F4C", "#DDB985"
CAT = "#E9D3A0"


def _con(root, *parts):
    for p in parts:
        p.parent = root
    return root


def _bong(root, w, d, x=0.0, y=0.0, manh=0.26):
    """Soft contact shadow under a piece, 3 cm wider than its footprint."""
    hx, hy = w / 2 + 0.03, d / 2 + 0.03
    quad = polygon("bong_" + root.name, [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)],
                   contact_shadow(hx, hy, strength=manh, name=f"bong_{w:.2f}x{d:.2f}"), (x, y, 0.0066), root)
    quad.visible_shadow = False


def _vien_tron(w, d, r, n=7):
    """Rounded rectangle, counter-clockwise."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return out


def _vo(name, rings, mat, root, thickness=0.005, day=True):
    """Skin over a stack of same-length outlines [(points, z), ...]; closed at both ends."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, y in pts] for pts, z in rings]
    for a, b in zip(loops, loops[1:]):
        for i in range(len(a)):
            k = (i + 1) % len(a)
            bm.faces.new((a[i], a[k], b[k], b[i]))
    if day:
        bm.faces.new(loops[0][::-1])
        bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return tu_bmesh(name, bm, [mat], parent=root, smooth=False, outline=thickness is not None, thickness=thickness)


# ------------------------------------------------------------------------------------- living room
def build_tham(ten, x, y, w, d, r, mau, vien):
    """Flat rug with a pale border, corners of radius r (r = d / 2 gives a pill shape)."""
    root = goc_rong(ten, (x, y, 0))
    for name, k, tone, z in (("vien", 0.0, vien, 0.0030), ("mat", 0.035, mau, 0.0045)):
        pts = _vien_tron(w - 2 * k, d - 2 * k, max(0.01, r - k), 12)
        rug = polygon(f"{ten}_{name}", [(px, py, 0) for px, py in pts], toon(tone), (0, 0, z), root)
        if name == "vien":
            net_giao(rug)                               # the outer edge is inked, feet stand on it
    return root


def build_sofa(x0, x1, y0, y1, mau="#9FBFA9", mat_ngoi=0.42):
    """Two-seater; back rest along y1. Seat surface at z = mat_ngoi."""
    w, d = x1 - x0, y1 - y0
    root = goc_rong("sofa", ((x0 + x1) / 2, (y0 + y1) / 2, 0))
    vai, nem, dam = toon(mau), toon("#B4D0BC"), toon("#8DAE98")
    tay = 0.11
    box("than_sofa", (w - 0.02, d - 0.02, 0.17), (0, 0, 0.165), dam, 0.020, parent=root)
    box("lung_sofa", (w - 0.04, 0.15, 0.62), (0, d / 2 - 0.075, 0.46), vai, 0.045, parent=root)
    for s in (-1, 1):
        box("tay_sofa", (tay, d - 0.01, 0.47), (s * (w - tay) / 2, -0.002, 0.325), vai, 0.040, parent=root)
        inner = (w - 2 * tay) / 2
        box("nem_ngoi", (inner - 0.006, d - 0.16, mat_ngoi - 0.25), (s * inner / 2, -0.075, (mat_ngoi + 0.25) / 2), nem, 0.030, parent=root)
        box("nem_lung", (inner - 0.012, 0.10, 0.27), (s * inner / 2, d / 2 - 0.185, mat_ngoi + 0.145), nem, 0.040, parent=root).rotation_euler.x = -0.16
        for t in (-1, 1):
            box("chan_sofa", (0.045, 0.045, 0.085), (s * (w / 2 - 0.07), t * (d / 2 - 0.06), 0.0425), toon(GO), 0.004, parent=root)
    # three cushions: mustard, cream, soft green
    for tone, x, lean, size in (("#E2BE5B", -w / 2 + tay + 0.120, 0.13, 0.215), ("#F5F1E6", -w / 2 + tay + 0.285, -0.16, 0.190), ("#6C9A6E", w / 2 - tay - 0.120, -0.12, 0.205)):
        goi = box("goi_tua", (size, 0.072, size), (x, d / 2 - 0.295 - (0.035 if size < 0.2 else 0), mat_ngoi + size / 2 + 0.002), toon(tone), 0.030, parent=root)
        goi.rotation_euler = (-0.28, lean, 0.4 * lean)
    _bong(root, w, d)
    return root


def build_ban_tra(x, y, r=0.19, cao=0.32):
    root = goc_rong("ban_tra", (x, y, 0))
    disc("mat_ban_tra", r, 0.028, (0, 0, cao - 0.014), toon_wood("#D9B384", "#BE9464", scale=16.0), axis="Z", parent=root)
    for i in range(3):
        a = math.radians(90 + i * 120)
        ong("chan_ban_tra", [(0.10 * math.cos(a), 0.10 * math.sin(a), cao - 0.03), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.0)], 0.013, toon(GO), parent=root)
    disc("chau_nho", 0.034, 0.060, (0.02, 0.02, cao + 0.030), toon("#D98A5F"), axis="Z", radius_top=0.045, thickness=0.004, parent=root)
    leaves = []
    for k in range(8):
        a, lean, size = k / 8 * math.tau, 0.25 + 0.35 * (k % 2), 0.055 + 0.012 * (k % 3)
        v = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)))
        leaves.append(((0.015, 0.006, size), Vector((0.02, 0.02, cao + 0.062)) + v * size * 0.85, v.to_track_quat("Z", "Y").to_euler()))
    _con(root, _khoi_tron("la_chau_nho", leaves, toon("#6FA35A"), thickness=0.003, u=10, v=8))
    _bong(root, 2 * r - 0.06, 2 * r - 0.06, manh=0.20)
    return root


def build_tranh(x, y_tuong, z, w=0.27, h=0.34):
    """Quiet framed picture: hill and sun."""
    root = goc_rong("tranh_tuong", (x, y_tuong, z))
    box("khung_tranh", (w, 0.020, h), (0, -0.011, 0), toon("#D9B384"), 0.004, thickness=0.004, parent=root)
    a, b, y = w / 2 - 0.022, h / 2 - 0.022, -0.0225
    polygon("nen_tranh", [(-a, y, -b), (a, y, -b), (a, y, b), (-a, y, b)], toon("#F6E9CF"), parent=root)
    polygon("mat_troi_tranh", [(0.03 + 0.030 * math.cos(t), y - 0.0006, 0.045 + 0.030 * math.sin(t)) for t in (i / 24 * math.tau for i in range(24))], toon("#E9A35B"), parent=root)
    hill = [(-a + 2 * a * i / 20, y - 0.0012, -0.035 + 0.030 * math.sin(i / 20 * math.pi * 1.3 + 0.3)) for i in range(21)]
    polygon("doi_tranh", [(-a, y - 0.0012, -b), (a, y - 0.0012, -b), *hill[::-1]], toon("#9DB98A"), parent=root)
    return root


# ------------------------------------------------------------------------------------- cat gear
def build_bat(ten, x, y, mau, nuoc=False, r=0.070, cao=0.045):
    """Food bowl (kibble) or water bowl."""
    root = goc_rong(ten, (x, y, 0))
    tron_xoay("vo_bat", [(0.001, 0.003), (r * 0.92, 0.003), (r, 0.010), (r * 0.90, cao), (r * 0.80, cao), (r * 0.62, 0.016), (0.001, 0.014)],
              toon(mau), parent=root, thickness=0.004, segments=36)
    if nuoc:
        disc("nuoc_bat", r * 0.755, 0.002, (0, 0, cao - 0.010), toon("#8FD0E3"), axis="Z", outline=False, parent=root)
    else:
        disc("nen_hat", r * 0.72, 0.010, (0, 0, cao - 0.020), toon("#8A5730"), axis="Z", outline=False, parent=root)
        bits = [((0.0085, 0.0085, 0.0060), (0.047 * math.sqrt(i / 22) * math.cos(i * 2.4), 0.047 * math.sqrt(i / 22) * math.sin(i * 2.4), cao - 0.011 + 0.005 * (1 - i / 22)))
                for i in range(23)]
        for name, tone, part in (("hat_a", "#B87840", bits[::2]), ("hat_b", "#A0622F", bits[1::2])):
            _con(root, _khoi_tron(name, part, toon(tone), outline=False, u=8, v=6))
    _bong(root, 2 * r - 0.03, 2 * r - 0.03, manh=0.20)
    return root


KHAY_W, KHAY_D, KHAY_CAO, MAT_CAT = 0.42, 0.32, 0.115, 0.052


def build_khay_cat(ten, x, y, mau="#7FA7B5", xoay=0.0, ben_xeng=1):
    """Litter tray with a rolled rim, pale sand at z = MAT_CAT, and a scoop leaning on the edge."""
    root = goc_rong(ten, (x, y, 0))
    root.rotation_euler.z = math.radians(xoay)
    ring = lambda k, r: _vien_tron(KHAY_W - 2 * k, KHAY_D - 2 * k, r)
    _vo("vo_khay", [(ring(0.035, 0.045), 0.0), (ring(0.014, 0.058), KHAY_CAO - 0.016), (ring(0.0, 0.070), KHAY_CAO - 0.014), (ring(0.0, 0.070), KHAY_CAO),
                    (ring(0.022, 0.052), KHAY_CAO), (ring(0.038, 0.042), 0.014)], toon(mau), root)
    bm = bmesh.new()
    outline = ring(0.030, 0.045)
    rows = [[bm.verts.new((px * k, py * k, MAT_CAT + 0.004 * math.sin(px * k * 31) * math.cos(py * k * 27) * (k < 1))) for px, py in outline] for k in (1.0, 0.72, 0.44, 0.18)]
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rows[-1])
    tu_bmesh("cat_khay", bm, [toon(CAT)], parent=root, outline=False)
    grains = [((0.0055, 0.0055, 0.004), (0.15 * math.cos(i * 2.4) * math.sqrt(i / 26), 0.10 * math.sin(i * 2.4) * math.sqrt(i / 26), MAT_CAT + 0.003)) for i in range(26)]
    _con(root, _khoi_tron("hat_cat_khay", grains, toon("#D3B67C"), outline=False, u=8, v=6))
    # scoop: blade in the sand, handle over the rim
    sx = ben_xeng * (KHAY_W / 2 - 0.085)
    scoop = goc_rong("xeng_cat", (sx, 0.045, MAT_CAT + 0.012), root)
    scoop.rotation_euler = (0, -ben_xeng * 0.62, 0.25)
    box("luoi_xeng", (0.070, 0.056, 0.010), (0, 0, 0), toon("#E0A458"), 0.003, thickness=0.003, parent=scoop)
    box("can_xeng", (0.115, 0.015, 0.012), (ben_xeng * 0.090, 0, 0.002), toon("#E0A458"), 0.004, thickness=0.003, parent=scoop)
    _bong(root, KHAY_W - 0.05, KHAY_D - 0.05, manh=0.22)
    return root


def build_hop_carton(x, y, w=0.42, d=0.36, h=0.34, xoay=20.0):
    """Cardboard box lying open towards its local -X, turned by `xoay` degrees. Flaps folded outwards."""
    root = goc_rong("hop_carton", (x, y, 0))
    root.rotation_euler.z = math.radians(xoay)
    bia, toi, sang, t = toon(BIA), toon(BIA_TOI), toon(BIA_SANG), 0.008
    for name, size, loc, mat in (("day_hop", (w, d, t), (0, 0, t / 2 + 0.001), sang), ("nap_tren", (w, d, t), (0, 0, h - t / 2), bia),
                                 ("lung_hop", (t, d - 2 * t, h - 2 * t), (w / 2 - t / 2, 0, h / 2), toi),
                                 ("hong_hop", (w, t, h - 2 * t), (0, -d / 2 + t / 2, h / 2), bia), ("hong_hop", (w, t, h - 2 * t), (0, d / 2 - t / 2, h / 2), bia)):
        box(name, size, loc, mat, 0.0015, thickness=0.004, parent=root)
    f = 0.085
    for name, size, hinge, turn in (("canh_tren", (f, d - 0.012, 0.006), (-w / 2, 0, h - 0.004), (0, 0.55, 0)), ("canh_duoi", (f, d - 0.03, 0.005), (-w / 2, 0, 0.0045), (0, 0, 0)),
                                    ("canh_truoc", (0.050, 0.006, h - 0.05), (-w / 2, -d / 2 + 0.004, h / 2), (0, 0, 0.12)),
                                    ("canh_sau", (f, 0.006, h - 0.05), (-w / 2, d / 2 - 0.004, h / 2), (0, 0, -0.75))):
        piv = goc_rong("ban_le_hop", hinge, root)
        piv.rotation_euler = turn
        box(name, size, (-size[0] / 2, 0, 0), sang, 0.0015, thickness=0.0035, parent=piv)
    box("bang_keo", (w - 0.004, 0.045, 0.002), (0, 0, h + 0.0012), toon("#E8CFA0"), 0, outline=False, parent=root)
    _bong(root, w, d)
    return root


def build_khung_chan(x, y0, y1, cao=1.944, o_nhin=(0.08, 0.48, 0.44)):
    """Barrier that fills the doorway in the plane x: a tall cardboard sheet with one clear window at cat height.

    o_nhin = (z0, z1, width): two cats, one on each side, see each other's face through it and cannot touch.
    """
    w, (z0, z1, rong) = y1 - y0, o_nhin
    root = goc_rong("khung_chan", (x, (y0 + y1) / 2, 0))
    bia, dam, sang, t, h = toon(BIA), toon(BIA_TOI), toon(BIA_SANG), 0.026, rong / 2
    # one sheet with a hole, so Line Art inks the opening and no seams
    bm = bmesh.new()
    ys, zs = (-w / 2, -h, h, w / 2), (0.001, z0, z1, cao)
    grid = {(s, i, j): bm.verts.new((s * t / 2, ys[i], zs[j])) for s in (-1, 1) for i in range(4) for j in range(4)}
    cells = [(i, j) for i in range(3) for j in range(3) if (i, j) != (1, 1)]
    for i, j in cells:
        for s in (-1, 1):
            bm.faces.new([grid[s, a, b] for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
        for (a, b), (c, d), (ni, nj) in (((i, j), (i + 1, j), (i, j - 1)), ((i, j + 1), (i + 1, j + 1), (i, j + 1)), ((i, j), (i, j + 1), (i - 1, j)), ((i + 1, j), (i + 1, j + 1), (i + 1, j))):
            if (ni, nj) not in cells:
                bm.faces.new([grid[-1, a, b], grid[1, a, b], grid[1, c, d], grid[-1, c, d]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tu_bmesh("tam_bia", bm, [bia], parent=root, smooth=False, thickness=0.004)
    # raised cardboard rim round the window, fold lines and parcel tape
    rim, d = 0.034, t + 0.014
    for name, size, loc in (("vien_o", (d, rong + 2 * rim, rim), (0, 0, z1 + rim / 2)), ("vien_o", (d, rong + 2 * rim, rim), (0, 0, z0 - rim / 2)),
                            ("vien_o", (d, rim, z1 - z0), (0, h + rim / 2, (z0 + z1) / 2)), ("vien_o", (d, rim, z1 - z0), (0, -h - rim / 2, (z0 + z1) / 2))):
        box(name, size, loc, sang, 0, thickness=0.0035, parent=root)
    for z in (0.86, 1.40):
        box("nep_gap", (t + 0.002, w - 0.004, 0.006), (0, 0, z), dam, 0, outline=False, parent=root)
    box("bang_keo_chan", (t + 0.003, 0.055, cao - 0.62), (0, 0, (cao + 0.62) / 2 - 0.002), toon("#EBD3A6"), 0, outline=False, parent=root)
    for s in (-1, 1):
        for z in (0.70, 1.72):
            box("bang_dinh", (t + 0.004, 0.075, 0.040), (0, s * (w / 2 - 0.036), z), toon("#FBF5E9"), 0, outline=False, parent=root)
    clear = glass("nhua_trong", base_alpha=0.05, streak_alpha=0.16)
    a = h + 0.002
    for s in (-1, 1):                                   # one pane facing each room
        pts = [(s * 0.004, -s * a, z0), (s * 0.004, s * a, z0), (s * 0.004, s * a, z1), (s * 0.004, -s * a, z1)]
        polygon("tam_nhua", pts, clear, parent=root)
    for part in root.children:                          # part of the wall line, like the door
        part.visible_shadow = False
    return root


# ------------------------------------------------------------------------------------- bedroom
def build_giuong(x0, x1, y0, y1, mat_dem=0.48, gam=0.28):
    """Low bed on four legs, `gam` metres of clear space underneath. Head end at x1."""
    w, d = x1 - x0, y1 - y0
    root = goc_rong("giuong", ((x0 + x1) / 2, (y0 + y1) / 2, 0))
    go = toon_wood("#D9B384", "#BE9464", scale=16.0)
    box("vat_giuong", (w, d, 0.075), (0, 0, gam + 0.0375), go, 0.008, parent=root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("chan_giuong", (0.070, 0.070, gam), (sx * (w / 2 - 0.045), sy * (d / 2 - 0.045), gam / 2), toon(GO), 0.006, parent=root)
    box("dau_giuong", (0.050, d, 0.62), (w / 2 + 0.028, 0, gam + 0.31), toon("#D9B384"), 0.020, parent=root)
    top = gam + 0.075
    box("dem_giuong", (w - 0.03, d - 0.03, mat_dem - top), (-0.005, 0, (mat_dem + top) / 2), toon("#FBF4E6"), 0.028, parent=root)
    box("chan_dap", (w * 0.60, d - 0.004, mat_dem - top + 0.012), (-w * 0.19, 0, (mat_dem + top) / 2 + 0.008), toon("#E7A98B"), 0.026, parent=root)
    box("mep_chan", (0.085, d + 0.002, mat_dem - top + 0.020), (w * 0.115, 0, (mat_dem + top) / 2 + 0.010), toon("#FBF1DC"), 0.026, parent=root)
    goi = ellipsoid("goi_ngu", (0.115, 0.270, 0.060), (w / 2 - 0.155, 0, mat_dem + 0.040), toon("#FFFDF6"), parent=root)
    goi.rotation_euler.y = -0.18
    _bong(root, w, d, manh=0.30)
    return root
