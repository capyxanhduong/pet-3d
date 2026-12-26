"""Red-eared water turtle, a rig of separate parts driven by per-frame channels.

    rua = RuaNuoc(so_khung)                                  # or gioi_tinh="duc" / "cai", ti_le=0.62
    rua.dat_vi_tri(1, (x, y, z), huong=-35)
    rua.boi(100, 200, [(x, y, z), ...]); rua.rut_co(...); ...
    rua.ghi()                                  # bake everything onto the objects

Local axes: +X nose, +Z up, origin at the middle of the shell. Standing on a floor means z = floor + DUNG.
Every acting function only writes into its frame range; values then hold until the next one.
"""
import math

import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

from loi.dien_xuat_thu import bieu_cam
from loi.hinh_khoi import ellipsoid
from loi.vat_lieu_toon import flat, lin, toon
from vat_the.khoi_phu_tro import ghi_mang, goc_rong, nut, ong, tu_bmesh

A, B, H = 0.085, 0.068, 0.054          # shell half length / half width / height
DUNG = 0.040                           # shell centre above the ground when standing
CO = 0.060                             # neck pivot, in front of the shell centre
DAU = (0.031, 0.026, 0.024)            # head radii

MAU = {"mai_nen": "#2C4F36", "mai_van": "#6F9E57", "mai_vien": "#8FB069", "yem": "#F3DFA2",
       "da": "#7FB069", "da_dam": "#5F9152"}
MAU_XIN = {"mai_nen": "#4A524A", "mai_van": "#8A9180", "mai_vien": "#9CA08F", "yem": "#D3CBB2",
           "da": "#94A08A", "da_dam": "#76826F"}

# male: slimmer, fresher moss green, long front claws, long tail. female: rounder, warmer olive.
MAU_CAI = {"mai_nen": "#4A4A28", "mai_van": "#9A9A52", "mai_vien": "#B9B06E", "yem": "#F6E3AE", "da": "#A3AE62", "da_dam": "#85904E"}
GIOI_TINH = {None: (MAU, (1.0, 1.0, 1.0)), "duc": (MAU, (1.0, 0.94, 0.96)), "cai": (MAU_CAI, (1.0, 1.07, 1.10))}

CHANS = {"tt": (0.052, 1, 48, 1), "tp": (0.052, -1, 48, 1), "st": (-0.055, 1, 132, 0.85), "sp": (-0.055, -1, 132, 0.85)}


def _muot(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def _loc(values, sigma):
    """Gaussian smoothing with held ends."""
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    return np.convolve(np.pad(values, r, "edge"), k / k.sum(), "valid")


def _duong_cong(points, n):
    """n points at even spacing along a centripetal-ish Catmull-Rom curve."""
    p = np.array(points, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]]
    if len(p) == 1:
        return np.repeat(p, n, 0)
    e = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(e) - 2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        p0, p1, p2, p3 = e[i - 1:i + 3]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                          + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    c = np.vstack(out + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    return c, s


def _mai(root, mats):
    """Dome with raised hexagon scutes and a paler rim, one mesh, three materials."""
    bm = bmesh.new()

    def dome(x, y, k=1.0):
        q = max(0.0, 1 - (x / A) ** 2 - (y / B) ** 2)
        return bm.verts.new((x * k, y * k, H * math.sqrt(q) * k))

    n, rings = 32, 9
    levels = [[dome(A * math.sin(t) * math.cos(a), B * math.sin(t) * math.sin(a))
               for a in (j / n * math.tau for j in range(n))]
              for t in (i / rings * math.pi / 2 for i in range(1, rings + 1))]
    top = dome(0, 0)
    for j in range(n):
        bm.faces.new((top, levels[0][j], levels[0][(j + 1) % n]))
        for r0, r1 in zip(levels, levels[1:]):
            bm.faces.new((r0[j], r1[j], r1[(j + 1) % n], r0[(j + 1) % n]))

    # hexagons: planned from above, wrapped onto a slightly larger dome
    size = 0.0222
    for cx, cy in [(-0.047, 0), (0, 0), (0.047, 0)] + [(x, y) for y in (-0.0385, 0.0385) for x in (-0.0235, 0.0235)]:
        rows = []
        for k, lift in ((0.5, 1.05), (0.92, 1.05), (1.0, 1.0)):
            row = []
            for i in range(24):
                corner, frac = divmod(i, 4)
                a0, a1 = (math.radians(60 * c + 30) for c in (corner, corner + 1))
                px = (math.cos(a0) * (4 - frac) + math.cos(a1) * frac) / 4 * size * k + cx
                py = (math.sin(a0) * (4 - frac) + math.sin(a1) * frac) / 4 * size * k + cy
                reach = math.hypot(px / A, py / B)
                if reach > 0.95:
                    px, py = px * 0.95 / reach, py * 0.95 / reach
                row.append(dome(px, py, lift))
            rows.append(row)
        middle = dome(cx, cy, 1.05)
        faces = [bm.faces.new((middle, rows[0][i], rows[0][(i + 1) % 24])) for i in range(24)]
        for r0, r1 in zip(rows, rows[1:]):
            faces += [bm.faces.new((r0[i], r1[i], r1[(i + 1) % 24], r0[(i + 1) % 24])) for i in range(24)]
        for f in faces:
            f.material_index = 1

    rim = [[bm.verts.new((A * k * math.cos(a), B * k * math.sin(a), z)) for a in (j / n * math.tau for j in range(n))]
           for k, z in ((0.95, 0.010), (1.07, 0.001), (1.08, -0.006), (0.95, -0.012))]
    for r0, r1 in zip(rim, rim[1:]):
        for j in range(n):
            bm.faces.new((r0[j], r1[j], r1[(j + 1) % n], r0[(j + 1) % n])).material_index = 2
    return tu_bmesh("mai_rua", bm, mats, parent=root, thickness=0.0045)


class RuaNuoc:
    KENH = ("x", "y", "z", "huong", "nga", "nghieng", "co", "co_ngang", "co_doc", "mieng", "mi", "xin", "thu",
            "cuoi", "mo_to") + tuple(
        f"{c}_{k}" for c in CHANS for k in ("quet", "nhac"))

    def __init__(self, so_khung, gioi_tinh=None, ti_le=1.0, ten="rua_nuoc"):
        self.n, self.s, self.ten, self.gioi_tinh = so_khung, ti_le, ten, gioi_tinh
        self.mau, self.dang = GIOI_TINH[gioi_tinh]
        self.dung = DUNG * ti_le                                     # root height when standing
        self.a = {k: np.zeros(so_khung + 2) for k in self.KENH}      # index = Blender frame
        self.b = {k: np.zeros(so_khung + 2) for k in self.KENH}      # oscillations added on top
        self.a["co"][:] = 1.0
        tag = "rua" if gioi_tinh in (None, "duc") else "rua_cai"
        self.mat = {k: toon(self.mau[k], f"{tag}_{k}") for k in self.mau}
        self._dung()

    # ------------------------------------------------------------------ geometry
    def _dung(self):
        m = self.mat
        self.root = goc_rong(self.ten)
        self.root.scale = (self.s,) * 3
        shell = _mai(self.root, [m["mai_nen"], m["mai_van"], m["mai_vien"]])
        shell.scale = self.dang
        ellipsoid("yem_rua", (0.078, 0.060 * self.dang[1], 0.020), (0, 0, -0.012), m["yem"], parent=self.root, thickness=0.004)
        ellipsoid("duoi_rua", *(((0.034, 0.0085, 0.0075), (-0.102, 0, -0.010)) if self.gioi_tinh == "duc" else ((0.022, 0.007, 0.006), (-0.092, 0, -0.010))), m["da_dam"], parent=self.root, thickness=0.003)
        self.khop_co = goc_rong("khop_co", (CO, 0, 0.002), self.root)
        self.co_mesh = ellipsoid("co_rua", (0.034, 0.016, 0.015), (0.02, 0, 0), m["da_dam"], parent=self.khop_co,
                                 thickness=0.003)
        self.dau = ellipsoid("dau_rua", DAU, (0.055, 0, 0.004), m["da"], parent=self.khop_co, thickness=0.004)
        self.root["role"], self.root["head_obj"] = "pet", self.dau.name
        self.khop_ham = goc_rong("khop_ham", (-0.008, 0, -0.010), self.dau)
        ellipsoid("ham_rua", (0.021, 0.019, 0.0085), (0.017, 0, -0.003), m["da"], parent=self.khop_ham, thickness=0.003)
        ellipsoid("mieng_rua", (0.019, 0.015, 0.0045), (0.010, 0, -0.0125), flat("#B8434F"), outline=False,
                  parent=self.dau)
        black, white, red = flat("#17131A"), flat("#FFFFFF"), toon("#E0533F", "rua_ma_do")
        self.mi, self.mat_thu = [], []
        for s in (1, -1):
            eye = Vector((0.0125, s * 0.0185, 0.0085))
            ball = ellipsoid("mat_rua", (0.0092, 0.0088, 0.0092), eye, black, outline=False, parent=self.dau)
            glint = ellipsoid("dom_mat", (0.0031,) * 3, eye + Vector((0.0035, s * 0.0068, 0.0038)), white, outline=False,
                              parent=self.dau)
            # wide eye: a white ball around a small pupil. happy eye: a "^" stroke. Both sit at scale 0.
            wide = ellipsoid("mat_trang_rua", (0.0112, 0.0095, 0.0118), eye + Vector((0, s * 0.0006, 0)), white,
                             thickness=0.0018, parent=self.dau)
            pupil = ellipsoid("con_nguoi", (0.0046, 0.0024, 0.0052), eye + Vector((0.0012, s * 0.0099, 0)), black,
                              outline=False, parent=self.dau)
            grin = ong("mat_cuoi", [(-0.0085, 0, -0.0030), (0, 0, 0.0052), (0.0085, 0, -0.0030)], 0.0021, black,
                       loc=eye + Vector((0, s * 0.0092, 0)), parent=self.dau, sides=8, outline=False)
            self.mat_thu.append((ball, glint, wide, pupil, grin))
            ellipsoid("ma_rua", (0.0115, 0.0045, 0.0042), (-0.012, s * 0.0212, 0.002), red, outline=False,
                      parent=self.dau)
            # eyelid: half a sphere hinged along the nose axis, tucked into the skull while open
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.0118)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0),
                                   plane_no=(0, s, 0), clear_inner=True)
            lid = tu_bmesh("mi_mat", bm, [m["da_dam"]], eye, self.dau, outline=False)
            # closed-eye line, on the outside of the lid
            ellipsoid("net_mi", (0.0088, 0.0014, 0.0014), (0, s * 0.0114, -0.0026), black, outline=False, parent=lid)
            self.mi.append((lid, s))
        self.chan, claw = {}, toon("#FFF6DF", "mong_rua")
        for name, (x, s, base, size) in CHANS.items():
            joint = goc_rong(f"khop_chan_{name}", (x, s * 0.047, -0.012), self.root)
            ellipsoid(f"chan_{name}", (0.040 * size, 0.018 * size, 0.0105), (0.032 * size, 0, 0), m["da"],
                      parent=joint, thickness=0.0035)
            ellipsoid(f"ban_chan_{name}", (0.017 * size, 0.0215 * size, 0.0075), (0.060 * size, 0, 0), m["da_dam"],
                      parent=joint, thickness=0.003)
            if self.gioi_tinh == "duc" and name in ("tt", "tp"):
                for k in (-1, 0, 1):
                    ellipsoid("mong_dai", (0.0165, 0.0027, 0.0027), (0.088, k * 0.0105, 0.001), claw, rot=(0, 0, k * 0.16),
                              outline=False, parent=joint)
            self.chan[name] = joint

    # ------------------------------------------------------------------ channels
    def den(self, kenh, f0, f1, gia_tri):
        """Ease a channel from what it is at f0 to gia_tri at f1, then hold."""
        a = self.a[kenh]
        start = a[f0]
        a[f0:f1 + 1] = start + (gia_tri - start) * _muot(np.arange(f1 - f0 + 1) / max(1, f1 - f0))
        a[f1:] = gia_tri

    def rung(self, kenh, f0, f1, bien, chu_ky, pha=0.0, vao=6):
        """Add a sine between f0 and f1, faded at both ends."""
        t = np.arange(f1 - f0 + 1)
        fade = np.minimum(1, np.minimum(t, t[::-1]) / max(1, vao))
        self.b[kenh][f0:f1 + 1] += bien * fade * np.sin(math.tau * (t / chu_ky + pha))

    def dat_vi_tri(self, f, vi_tri, huong=0.0):
        for k, v in zip("xyz", vi_tri):
            self.a[k][f - 1 if f == 1 else f:] = v
        self.a["huong"][f - 1 if f == 1 else f:] = huong

    def vi_tri(self, f):
        return tuple(self.a[k][f] for k in "xyz")

    def quay(self, f0, f1, huong):
        now = self.a["huong"][f0]
        self.den("huong", f0, f1, now + (huong - now + 180) % 360 - 180)

    def di(self, f0, f1, diem, quay_theo=True, nga_theo=0.7, deu=False, huong_cuoi=None):
        """Move along a curve from the current place through `diem`; the nose follows the path."""
        n = f1 - f0 + 1
        c, s = _duong_cong([self.vi_tri(f0), *diem], n)
        u = np.arange(n) / (n - 1)
        u = 0.5 * u + 0.5 * _muot(u) if deu else _muot(u)
        p = np.stack([np.interp(u * s[-1], s, c[:, i]) for i in range(3)], 1)
        for i, k in enumerate("xyz"):
            self.a[k][f0:f1 + 1], self.a[k][f1:] = p[:, i], p[-1, i]
        d = np.stack([np.interp(np.clip(u * s[-1] + e, 0, s[-1]), s, c[:, i]) - np.interp(
            np.clip(u * s[-1] - e, 0, s[-1]), s, c[:, i]) for e in (0.02,) for i in range(3)], 1)
        flat_len = np.hypot(d[:, 0], d[:, 1])
        start = self.a["huong"][f0]
        if quay_theo:
            raw = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
            raw = np.degrees(np.unwrap(np.radians(raw)))
            raw += 360 * round((start - raw[0]) / 360)
            blend = _muot(np.arange(n) / min(18, n))
            yaw = _loc(start + (raw - start) * blend, 4)
            if huong_cuoi is not None:
                goal = yaw[-1] + (huong_cuoi - yaw[-1] + 180) % 360 - 180
                yaw = yaw + (goal - yaw) * _muot((np.arange(n) - n * 0.6) / (n * 0.4))
            self.a["huong"][f0:f1 + 1], self.a["huong"][f1:] = yaw, yaw[-1]
        pitch = np.clip(np.degrees(np.arctan2(d[:, 2], np.maximum(flat_len, 1e-6))) * nga_theo, -50, 50)
        fade = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 8)
        base = self.a["nga"][f0] * (1 - _muot(np.arange(n) / min(14, n)))
        self.a["nga"][f0:f1 + 1], self.a["nga"][f1:] = base + _loc(pitch, 4) * fade, 0.0

    # ------------------------------------------------------------------ acting
    def bieu_cam(self, ten, f0, f1=None, tu_the=True):
        """One of the six shared faces (loi/dien_xuat_thu.py), from f0 to f1."""
        bieu_cam(self, ten, f0, f1, tu_the=tu_the)

    def _dap_chan(self, f0, f1, nhip, manh):
        for name, phase in (("tt", 0), ("tp", 0.5), ("st", 0.5), ("sp", 0)):
            self.rung(f"{name}_quet", f0, f1, 34 * manh, nhip, phase)
            self.rung(f"{name}_nhac", f0, f1, 20 * manh, nhip, phase + 0.25)

    def boi(self, f0, f1, diem, nhip=16, manh=1.0, huong_cuoi=None):
        """Swim through the points, paddling."""
        self.di(f0, f1, diem, deu=True, huong_cuoi=huong_cuoi)
        self._dap_chan(f0, f1, nhip, manh)
        self.rung("nghieng", f0, f1, 7 * manh, nhip * 2)
        self.rung("z", f0, f1, 0.004 * manh, nhip)

    def bo(self, f0, f1, diem, nhip=12, huong_cuoi=None, nga_theo=1.0):
        """Crawl on a surface."""
        self.di(f0, f1, diem, deu=True, huong_cuoi=huong_cuoi, nga_theo=nga_theo)
        for name, phase in (("tt", 0), ("tp", 0.5), ("st", 0.5), ("sp", 0)):
            self.rung(f"{name}_quet", f0, f1, 30, nhip, phase)
            self.rung(f"{name}_nhac", f0, f1, 9, nhip, phase + 0.25)
        self.rung("nghieng", f0, f1, 5, nhip)
        self.rung("co_ngang", f0, f1, 7, nhip * 2)

    leo_doc = bo

    def cao_thanh(self, f0, f1, vi_tri, huong, nga=48, truot=(), nhip=9, tut=0.028):
        """Rear up against a wall and scrabble; at every frame in `truot` it slides down and climbs again."""
        lead = min(14, (f1 - f0) // 3)
        for k, v in zip("xyz", vi_tri):
            self.den(k, f0, f0 + lead, v)
        self.quay(f0, f0 + lead, huong)
        self.den("nga", f0, f0 + lead, nga)
        self.den("co", f0, f0 + lead, 1.35)
        for name, phase in (("tt", 0), ("tp", 0.5)):
            self.rung(f"{name}_quet", f0 + 4, f1, 30, nhip, phase)
            self.rung(f"{name}_nhac", f0 + 4, f1, 34, nhip, phase + 0.2)
        for name, phase in (("st", 0), ("sp", 0.5)):
            self.rung(f"{name}_quet", f0 + 4, f1, 18, nhip * 1.5, phase)
        self.rung("nghieng", f0 + 4, f1, 6, nhip * 2)
        self.rung("co_ngang", f0 + 4, f1, 10, nhip * 3)
        for s in truot:
            for k, drop in (("z", tut), ("nga", 20)):
                v = self.a[k][s]
                self.den(k, s, s + 6, v - drop)
                self.den(k, s + 10, s + 24, v)

    def rut_co(self, f0, f1, run_den=None):
        """Pull head and legs into the shell; optionally shiver until run_den."""
        self.den("co", f0, f1, 0.0)
        self.den("thu", f0, f1, 1.0)
        self.den("co_doc", f0, f1, 0.0)
        if run_den:
            self.rung("nghieng", f1, run_den, 1.6, 4)
            self.rung("huong", f1, run_den, 1.3, 5)

    def tho_dau(self, f0, f1, co=1.0):
        self.den("co", f0, f1, co)
        self.den("thu", f0, f1, 0.0)

    def duoi_chan_phoi_nang(self, f0, f1):
        """Superman basking: both hind legs straight back, neck out, eyes half shut."""
        for name in ("st", "sp"):
            self.den(f"{name}_quet", f0, f1, -44)
            self.den(f"{name}_nhac", f0, f1, 14)
        for name in ("tt", "tp"):
            self.den(f"{name}_quet", f0, f1, -28)
        self.den("co", f0, f1, 1.45)
        self.den("co_doc", f0, f1, 14)
        self.den("mi", f0, f1, 0.55)

    def thu_chan(self, f0, f1):
        """Back to the normal stance."""
        for name in CHANS:
            for k in ("quet", "nhac"):
                self.den(f"{name}_{k}", f0, f1, 0.0)
        self.den("co_doc", f0, f1, 0.0)
        self.den("mi", f0, f1, 0.0)

    def lac_dau_nha_thuc_an(self, f0, f1):
        """Shake the head hard, mouth working, then open wide to spit."""
        self.rung("co_ngang", f0, f1 - 6, 34, 9)
        self.rung("nghieng", f0, f1 - 6, 6, 9)
        self.rung("mieng", f0, f1 - 6, 5, 6)
        self.den("mieng", f0, f0 + 4, 9)
        self.den("mieng", f1 - 8, f1 - 3, 30)
        self.den("mieng", f1 + 4, f1 + 10, 0)

    def nhay_xuong_nuoc(self, f0, f1, dich, cao=0.10):
        """Leap in an arc and dive."""
        p0, n = np.array(self.vi_tri(f0)), f1 - f0 + 1
        u = np.arange(n) / (n - 1)
        for i, k in enumerate("xyz"):
            v = p0[i] + (dich[i] - p0[i]) * u + (4 * cao * u * (1 - u) if k == "z" else 0)
            self.a[k][f0:f1 + 1], self.a[k][f1:] = v, dich[i]
        start = self.a["nga"][f0]
        self.a["nga"][f0:f1 + 1] = start * (1 - _muot(u * 3)) + 25 * np.sin(np.pi * np.clip(u * 2, 0, 1)) - 40 * _muot(u * 2 - 1)
        self.a["nga"][f1:] = self.a["nga"][f1]
        self.den("nga", f1, f1 + 16, 0)
        for name in CHANS:
            self.rung(f"{name}_nhac", f0, f1 + 8, 30, 10, 0.2)

    def treo_vuot_me(self, f0, f_len, f1, x_trong, y, z_dau, z_me, ben_ngoai):
        """Climb a hanging cord on the right wall (f0..f_len), then vault over the rim and drop at f1."""
        self.quay(f0, f0 + 10, 0)
        self.den("nga", f0, f0 + 12, 84)
        self.den("co", f0, f0 + 12, 1.3)
        self.den("x", f0, f0 + 12, x_trong)
        self.den("y", f0, f0 + 12, y)
        self.den("z", f0, f0 + 12, z_dau)
        self.den("z", f0 + 12, f_len, z_me + 0.075)
        for name, phase in (("tt", 0), ("tp", 0.5), ("st", 0.5), ("sp", 0)):
            self.rung(f"{name}_quet", f0 + 6, f_len + 4, 32, 14, phase)
        self.rung("nghieng", f0 + 6, f_len, 5, 28)
        start = np.array(self.vi_tri(f_len))
        path = np.array([start, (x_trong + 0.055, y, z_me + 0.175), (x_trong + 0.17, (y + ben_ngoai[1]) / 2, z_me + 0.10),
                         ben_ngoai])
        n = f1 - f_len + 1
        c, s = _duong_cong(path, n)
        u = (np.arange(n) / (n - 1)) ** 1.25
        for i, k in enumerate("xyz"):
            v = np.interp(u * s[-1], s, c[:, i])
            self.a[k][f_len:f1 + 1], self.a[k][f1:] = v, ben_ngoai[i]
        w = np.arange(n) / (n - 1)
        self.a["nga"][f_len:f1 + 1] = np.interp(w, [0, 0.35, 0.6, 0.88, 1], [84, 28, -28, -24, 0])
        self.a["nga"][f1:] = 0
        for name in CHANS:
            self.rung(f"{name}_nhac", f_len + 4, f1, 34, 9, 0.1)

    def boi_cung_thanh(self, f0, f_cung, f1, dich, lui=0.022):
        """Swim straight into something hard: contact at f_cung, head knocked back, a dazed look round."""
        self.di(f0, f_cung, [dich], huong_cuoi=None)
        self._dap_chan(f0, f_cung, 9, 1.0)
        yaw = math.radians(self.a["huong"][f_cung])
        for k, d in (("x", -math.cos(yaw) * lui), ("y", -math.sin(yaw) * lui)):
            self.den(k, f_cung, f_cung + 7, self.a[k][f_cung] + d)
        self.den("co", f_cung - 1, f_cung + 3, 0.45)
        self.den("co", f_cung + 6, f_cung + 18, 1.0)
        self.den("nga", f_cung, f_cung + 4, 14)
        self.den("nga", f_cung + 5, f_cung + 16, 0)
        self.rung("co_ngang", f_cung + 6, f1, 16, 13)
        self.den("mi", f_cung + 2, f_cung + 6, 0.8)
        self.den("mi", f_cung + 12, f_cung + 20, 0.0)

    def bam_kinh_truot(self, f0, f1, vi_tri, huong, lan_truot=(), tut=0.03):
        """Scrabble at the glass with both front feet, sliding down at every frame in lan_truot."""
        self.cao_thanh(f0, f1, vi_tri, huong, 54, truot=lan_truot, nhip=9, tut=tut)
        self.den("co_doc", f0, f0 + 14, -30)

    def rung_mong_tan_tinh(self, f0, f1, duoi=12):
        """Courtship: both front legs straight out beside the other's face, claws fluttering at 9 Hz."""
        for name, phase in (("tt", 0.0), ("tp", 0.5)):
            self.den(f"{name}_quet", f0, f0 + duoi, 41)
            self.den(f"{name}_nhac", f0, f0 + duoi, 7)
            t = f0 + duoi
            while t < f1 - 10:                              # bursts of about a second with a short breath
                stop = min(t + 34, f1 - 4)
                self.rung(f"{name}_quet", t, stop, 9, 10 / 3, phase, vao=4)
                self.rung(f"{name}_nhac", t, stop, 10, 10 / 3, phase + 0.25, vao=4)
                t = stop + 7
            self.den(f"{name}_quet", f1 - 4, f1 + 10, 0)
            self.den(f"{name}_nhac", f1 - 4, f1 + 10, 0)
        self.den("co", f0, f0 + duoi, 0.55)
        self.den("co", f1, f1 + 10, 1.0)
        for name, phase in (("st", 0), ("sp", 0.5)):
            self.rung(f"{name}_quet", f0, f1, 16, 26, phase)

    def treo_de_lung(self, f0, f1, ban, lech=0.012):
        """Walk up behind `ban`, hop higher than its shell, then slide in over the middle and settle.

        Returns (first, last) frame of the hop: nothing carries it there.
        """
        yaw = ban.a["huong"][f1]
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        x, y, z = ban.vi_tri(f1)
        top = z + (H * ban.dang[2] + 0.004) * ban.s + 0.031 * self.s
        back, mid = 0.292 * ban.s, f1 - 14
        self.den("co", f0, f0 + 6, 0.6)
        self.di(f0, mid, [(x - c * back, y - s * back, z - ban.dung + self.dung + 0.003)], huong_cuoi=yaw)
        self.den("nga", mid, mid + 4, 20)
        self.den("z", mid, mid + 6, top + 0.014)
        self.den("x", mid + 4, mid + 11, x - c * lech)
        self.den("y", mid + 4, mid + 11, y - s * lech)
        self.den("z", mid + 8, mid + 13, top)
        self.den("nga", mid + 7, mid + 13, 5)
        for name, phase in (("tt", 0), ("tp", 0.5), ("st", 0.5), ("sp", 0)):
            self.rung(f"{name}_quet", f0, f1 + 2, 30, 9, phase)
        for name in CHANS:                                  # legs hang down around the other shell
            self.den(f"{name}_nhac", f1 - 4, f1 + 8, -24)
        return mid + 1, mid + 11

    def boi_dap_kinh(self, f0, f1, x0, x1, y_kinh, z, nhip=22, lui=0.055, goc=62):
        """Restless: dash along the front glass, knocking into it again and again."""
        self.quay(f0, f0 + 8, -goc if x1 > x0 else goc - 180)
        self.den("x", f0, f1, x1)
        self.den("z", f0, f0 + 10, z)
        self.den("y", f0, f0 + 10, y_kinh)
        self._dap_chan(f0, f1, 7, 1.2)
        for t in range(f0 + 10, f1 - 8, nhip):
            self.den("y", t, t + 9, y_kinh + lui)
            self.den("y", t + 10, t + 17, y_kinh)
            self.den("co", t + 15, t + 18, 0.6)
            self.den("co", t + 19, t + 21, 1.1)
        self.rung("nghieng", f0, f1, 12, nhip)
        self.rung("nga", f0, f1, 10, nhip * 1.3)

    def cao_da(self, f0, f1, nhip=11, manh=1.0):
        """Hind feet scrape at the ground, one after the other; the body rocks and strains."""
        for name, phase in (("st", 0.0), ("sp", 0.5)):
            self.den(f"{name}_nhac", f0, f0 + 8, -10)
            self.rung(f"{name}_quet", f0 + 4, f1, 36 * manh, nhip, phase)
            self.rung(f"{name}_nhac", f0 + 4, f1, 17 * manh, nhip, phase + 0.25)
            self.den(f"{name}_nhac", f1, f1 + 10, 0)
        self.rung("nghieng", f0 + 4, f1, 7 * manh, nhip)
        self.rung("nga", f0 + 4, f1, 3.5, nhip * 2)
        self.rung("co_ngang", f0 + 10, f1, 22, 58, vao=14)

    def dao_ho_de_trung(self, f_dao, f_de, f1, qua):
        """Dig with the hind feet from f_dao, then strain once for every frame in `qua` (eggs)."""
        self.cao_da(f_dao, f_de - 2, nhip=12)
        self.den("nga", f_dao, f_dao + 14, 9)
        for t in qua:
            self.den("nga", t - 5, t, 14)
            self.den("nga", t + 1, t + 5, 9)
            self.den("co", t - 5, t, 0.7)
            self.den("co", t + 1, t + 5, 1.0)
        self.den("mi", f_de - 4, f_de + 4, 0.55)
        self.den("mi", f1 - 6, f1, 0.0)

    def lap_cat(self, f0, f1):
        """Sweep the sand back with wide hind strokes and pat it down."""
        mid = f0 + int((f1 - f0) * 0.7)
        for name, phase in (("st", 0.0), ("sp", 0.5)):
            self.rung(f"{name}_quet", f0, mid, 30, 15, phase)
            self.rung(f"{name}_nhac", f0, mid, 12, 15, phase + 0.5)
            self.rung(f"{name}_nhac", mid, f1, 22, 8, phase)
        self.rung("nghieng", f0, f1, 5, 15)
        self.den("nga", mid, f1, 0)

    def ngu_kho(self, f0, f1):
        """Asleep: eyes shut, slow breathing."""
        self.den("mi", f0, f0 + 14, 1.0)
        self.den("co_doc", f0, f0 + 20, -10)
        self.rung("z", f0, f1, 0.0022, 62, vao=30)
        self.rung("co_doc", f0, f1, 3.0, 62, vao=30)

    def ha_mieng_tho(self, f0, f1):
        """Open-mouthed panting."""
        self.den("mieng", f0, f0 + 8, 13)
        self.rung("mieng", f0 + 4, f1, 9, 22)
        self.den("mieng", f1 - 6, f1 + 4, 0)

    # ------------------------------------------------------------------ read back
    def kenh(self, k):
        return self.a[k] + self.b[k]

    def _dau_x(self, co):
        return -0.010 + 0.065 * co

    def ma_tran_dau(self, f):
        """World matrix of the head at a frame (for food in the mouth, camera, overlays)."""
        g = {k: self.a[k][f] + self.b[k][f] for k in ("x", "y", "z", "huong", "nga", "nghieng", "co", "co_ngang", "co_doc")}
        rot = [math.radians(g[k]) for k in ("nghieng", "nga", "huong", "co_doc", "co_ngang")]
        root = (Matrix.Translation((g["x"], g["y"], g["z"])) @ Euler((rot[0], -rot[1], rot[2])).to_matrix().to_4x4()
                @ Matrix.Scale(self.s, 4))
        neck = Matrix.Translation((CO, 0, 0.002)) @ Euler((0, -rot[3], rot[4])).to_matrix().to_4x4()
        return root @ neck @ Matrix.Translation((self._dau_x(g["co"]), 0, 0.004))

    def vi_tri_dau(self, f):
        return self.ma_tran_dau(f).translation

    def vi_tri_mieng(self, f):
        return self.ma_tran_dau(f) @ Vector((0.031, 0, -0.011))

    # ------------------------------------------------------------------ stay inside the glass
    def _diem_bao(self, f0, f1):
        """(frames, points, 3) world points that wrap the whole turtle, from the same joints as the rig."""
        g = {k: self.a[k][f0:f1 + 1] + self.b[k][f0:f1 + 1] for k in self.KENH}
        n = f1 - f0 + 1

        def turn(roll, pitch, yaw):
            r, p, y = np.radians(roll), -np.radians(pitch), np.radians(yaw)
            cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
            return np.stack([np.stack([cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr], -1),
                             np.stack([sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr], -1),
                             np.stack([-sp, cp * sr, cp * cr], -1)], 1)

        ball = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float)
        ball /= np.linalg.norm(ball, axis=1)[:, None]
        ring = np.radians(np.arange(0, 360, 15))
        shell = np.concatenate([np.stack([1.10 * A * np.cos(ring), 1.10 * B * np.sin(ring), 0 * ring], 1),
                                ball * (0.082, 0.064, 0.024) + (0, 0, -0.012), [(-0.138 if self.gioi_tinh == "duc" else -0.118, 0, -0.010), (0, 0, H * 1.10)]])
        out = [np.repeat(shell[None], n, 0)]
        zero = np.zeros(n)
        neck = turn(zero, g["co_doc"], g["co_ngang"])
        head = ball * (0.036, 0.031, 0.029) + (0, 0, 0.004)
        reach = np.stack([self._dau_x(g["co"]), zero, zero], 1)
        out.append(np.einsum("nij,nkj->nki", neck, head[None] + reach[:, None]) + (CO, 0, 0.002))
        fold = 1 - 0.5 * np.clip(g["thu"], 0, 1)
        for name, (x, s, base, size) in CHANS.items():
            r = turn(zero, g[f"{name}_nhac"], s * (base - g[f"{name}_quet"]))
            leg = np.concatenate([ball * (0.021 * size, 0.026 * size, 0.012) + (0.060 * size, 0, 0),
                                  ball * (0.030 * size, 0.022 * size, 0.014) + (0.030 * size, 0, 0)])
            if self.gioi_tinh == "duc" and name in ("tt", "tp"):        # his long claws reach further
                leg = np.concatenate([leg, [(0.106, k * 0.014, 0.001) for k in (-1, 0, 1)]])
            out.append(np.einsum("nij,nkj->nki", r, leg[None] * fold[:, None, None]) + (x, s * 0.047, -0.012))
        local = np.concatenate(out, 1) * self.s
        root = turn(g["nghieng"], g["nga"], g["huong"])
        return np.einsum("nij,nkj->nki", root, local) + np.stack([g["x"], g["y"], g["z"]], 1)[:, None]

    def diem_bung(self, f0, f1):
        """(belly, whole animal) points per frame, for KhongGianBe.bam_mat."""
        p = self._diem_bao(f0, f1)
        return p[:, 24:50], p

    def giu_trong(self, f0, f1, bounds, ho=0.007, lan=4):
        """Push the path away from the glass and the floor wherever any part would touch, smoothly."""
        rim = bounds.rim_top_z + 0.006
        walls = (("x", 0, bounds.inner_x), ("y", 1, bounds.inner_y))
        for _ in range(lan):
            p = self._diem_bao(f0, f1)
            low = p[:, :, 2] < rim
            fixes = [(k, np.where(low, lo + ho - p[:, :, i], -9).max(1), np.where(low, p[:, :, i] - hi + ho, -9).max(1))
                     for k, i, (lo, hi) in walls]
            fixes.append(("z", bounds.floor_z + 0.001 - p[:, :, 2].min(1), np.full(len(p), -9.0)))
            worst = 0
            for k, up, down in fixes:
                for amount, sign in ((up, 1), (down, -1)):
                    amount = np.maximum(amount, 0)
                    worst = max(worst, amount.max())
                    if amount.max() > 0:
                        wide = np.max([np.roll(np.pad(amount, 16), s) for s in range(-10, 11)], 0)[16:-16]
                        self.a[k][f0:f1 + 1] += sign * np.maximum(_loc(wide, 4), amount)
            if worst < 5e-4:
                break
        return worst

    def giu_trong_chau(self, f0, f1, tam, rx, ry, day):
        """Same idea for an oval basin: centre, inner half axes, floor height."""
        for _ in range(6):
            p = self._diem_bao(f0, f1)
            q = np.sqrt(((p[:, :, 0] - tam[0]) / rx) ** 2 + ((p[:, :, 1] - tam[1]) / ry) ** 2)
            i = q.argmax(1)
            worst, rows = q.max(1), np.arange(len(p))
            over = np.maximum(worst - 1, 0) / np.maximum(worst, 1e-6)
            under = np.maximum(day + 0.001 - p[:, :, 2].min(1), 0)
            if over.max() < 2e-3 and under.max() < 5e-4:
                break
            for k, axis, shift in (("x", 0, -(p[rows, i, 0] - tam[0]) * over), ("y", 1, -(p[rows, i, 1] - tam[1]) * over), ("z", 2, under)):
                self.a[k][f0:f1 + 1] += _loc(shift, 2.0) * 1.15
        return over.max()

    # ------------------------------------------------------------------ bake
    def ghi(self):
        k = {name: self.kenh(name)[1:self.n + 1] for name in self.KENH}
        rad = np.radians
        zero = np.zeros(self.n)
        ghi_mang(self.root, "location", np.stack([k["x"], k["y"], k["z"]], 1))
        ghi_mang(self.root, "rotation_euler", np.stack([rad(k["nghieng"]), -rad(k["nga"]), rad(k["huong"])], 1))
        ghi_mang(self.khop_co, "rotation_euler", np.stack([zero, -rad(k["co_doc"]), rad(k["co_ngang"])], 1))
        head = self._dau_x(k["co"])
        ghi_mang(self.dau, "location", np.stack([head, zero, zero + 0.004], 1))
        ghi_mang(self.co_mesh, "location", np.stack([head / 2 - 0.004, zero, zero], 1))
        ghi_mang(self.co_mesh, "scale", np.stack([np.maximum(0.35, (head + 0.02) / 0.068), zero + 1, zero + 1], 1))
        ghi_mang(self.khop_ham, "rotation_euler", np.stack([zero, rad(np.maximum(0, k["mieng"])), zero], 1))
        lid = np.clip(k["mi"], 0, 1)
        for ob, s in self.mi:
            ghi_mang(ob, "rotation_euler", np.stack([s * rad(165 * (1 - lid)), zero, zero], 1))
        happy, wide_k = np.clip(k["cuoi"], 0, 1), np.clip(k["mo_to"], 0, 1)
        for ball, glint, wide, pupil, grin in self.mat_thu:
            for ob, size in ((ball, (1 - happy) * (1 - wide_k)), (glint, 1 - happy), (wide, wide_k * (1 - happy)),
                             (pupil, wide_k * (1 - happy)), (grin, happy)):
                ghi_mang(ob, "scale", np.repeat(size[:, None], 3, 1))
        for name, (_, s, base, _) in CHANS.items():
            fold = np.clip(k["thu"], 0, 1)
            ghi_mang(self.chan[name], "rotation_euler",
                     np.stack([zero, -rad(k[f"{name}_nhac"]), s * rad(base - k[f"{name}_quet"])], 1))
            ghi_mang(self.chan[name], "scale", np.repeat((1 - 0.5 * fold)[:, None], 3, 1))
        dull = np.clip(k["xin"], 0, 1)
        if np.ptp(dull) > 0:
            frames = [f for f in range(self.n) if f % 6 == 0 and (dull[max(0, f - 6)] != dull[min(self.n - 1, f + 6)])]
            for part, mat in self.mat.items():
                a, b = np.array(lin(self.mau[part])), np.array(lin(MAU_XIN[part]))
                sock = nut(mat, "ShaderNodeRGB").outputs[0]
                for f in [0, *frames]:
                    sock.default_value = a + (b - a) * dull[f]
                    sock.keyframe_insert("default_value", frame=f + 1)
