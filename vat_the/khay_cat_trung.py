"""Nesting box: 20 cm of damp sand, open to the front glass so the hole, the eggs and the filling are seen in section."""
import math
import random

import bmesh
import bpy

from loi.canh_co_ban import key
from loi.hinh_khoi import box, ellipsoid, polygon
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong, tu_bmesh

CAT_SAU = 0.200


class KhayCat:
    """Footprint x0..x1, y0 (front glass side)..y1, sand surface at world z = mat_cat."""

    def __init__(self, x0, x1, y0, y1, mat_cat, x_ho=None):
        self.mat_cat, self.y0 = mat_cat, y0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.x_ho = cx if x_ho is None else x_ho
        self.day_ho = mat_cat - 0.098                       # lowest point of the finished hole
        w, d = x1 - x0, y1 - y0
        base = mat_cat - CAT_SAU
        root = self.root = goc_rong("khay_cat", (cx, cy, base))
        side, t = toon("#5E7F78"), 0.007
        lip = CAT_SAU + 0.010
        for name, size, loc in (("thanh_trai", (t, d, lip), (-(w - t) / 2, 0, lip / 2)), ("thanh_phai", (t, d, lip), ((w - t) / 2, 0, lip / 2)),
                                ("day_khay", (w, d, 0.010), (0, 0, -0.005))):
            box(name, size, loc, side, 0.002, thickness=0.004, parent=root)

        # sand block: a height field with a front skirt; shape keys move the surface
        nx, ny, rows = 56, 18, 12
        x = [-(w / 2 - t) + (w - 2 * t) * i / nx for i in range(nx + 1)]
        y = [-d / 2 + 0.002 + (d - 0.004) * (j / ny) ** 1.25 for j in range(ny + 1)]
        hx, front = self.x_ho - cx, y[0]
        rng = random.Random(2)
        rough = [[rng.uniform(-0.0016, 0.0016) for _ in range(ny + 1)] for _ in range(nx + 1)]

        def hole(px, py):
            q = math.hypot((px - hx) / 0.047, (py - front) / 0.058)
            rim = 0.0045 * math.exp(-((q - 1.32) / 0.24) ** 2)
            return rim - (0.098 * (1 - q ** 2.6) if q < 1 else 0.0)

        def mound(px, py):
            q = math.hypot((px - hx) / 0.062, (py - front) / 0.066)
            return 0.013 * math.exp(-q * q)

        bm = bmesh.new()
        top = [[bm.verts.new((x[i], y[j], CAT_SAU + rough[i][j])) for j in range(ny + 1)] for i in range(nx + 1)]
        skirt = [[top[i][0]] + [bm.verts.new((x[i], front, (CAT_SAU + rough[i][0]) * (1 - k / rows))) for k in range(1, rows + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            for k in range(rows):
                f = bm.faces.new((skirt[i][k], skirt[i][k + 1], skirt[i + 1][k + 1], skirt[i + 1][k]))
                f.material_index = 1 if k < rows * 0.42 else 2
        bm.verts.index_update()
        order = [("top", i, j) for i in range(nx + 1) for j in range(ny + 1)] + [("skirt", i, k) for i in range(nx + 1) for k in range(1, rows + 1)]
        self.cat = tu_bmesh("cat_am", bm, [toon("#D9B679"), toon("#C79E62"), toon("#A67C4B")], parent=root, smooth=True, outline=False)
        self.cat.shape_key_add(name="phang")
        self.khoa = {}
        for name, fn in (("ho", hole), ("mo_cat", mound)):
            shape = self.cat.shape_key_add(name=name)
            for v, (kind, i, k) in zip(shape.data, order):
                h = fn(x[i], front if kind == "skirt" else y[k])
                v.co.z += h if kind == "top" else h * (1 - k / rows)
            shape.value = 0.0
            self.khoa[name] = shape

        # dark lining, so the open hole reads against the sand; grows with the digging
        back = front + 0.026
        n = 28
        span = 0.047 * math.sqrt(1 - (0.026 / 0.058) ** 2)
        lining = [(hx - span + 2 * span * i / n, 0.0, hole(hx - span + 2 * span * i / n, back)) for i in range(n + 1)]
        self.long_ho = polygon("long_ho", [(px, 0, min(-0.0005, pz)) for px, _, pz in lining], toon("#6E4B2C"), (0, back, CAT_SAU - 0.001), root)
        self.long_ho.scale.z = 0.0

        # roof: a quiet corner, open to the front
        roof = self.mai_che = goc_rong("tam_che", (cx, y1 - 0.052, mat_cat))
        for s in (-1, 1):
            box("chan_che", (0.012, 0.012, 0.128), (s * (w / 2 - 0.022), 0.028, 0.064), toon("#8E6240"), 0.002, thickness=0.004, parent=roof)
        board = box("mai_che", (w - 0.012, 0.118, 0.012), (0, -0.012, 0.134), toon("#B4875C"), 0.004, thickness=0.005, parent=roof)
        board.rotation_euler = (math.radians(9), 0, 0)
        for i in range(5):
            leaf = ellipsoid("la_che", (0.030, 0.011, 0.004), (-w / 2 + 0.040 + i * (w - 0.08) / 4, -0.072, 0.120), toon("#6FA35A" if i % 2 else "#8DBB66"),
                             thickness=0.003, parent=roof)
            leaf.rotation_euler = (math.radians(-50), 0, math.radians(90 + 12 * (i - 2)))

    def dao(self, *keys):
        """Depth of the hole: (frame, 0..1), ..."""
        for f, v in keys:
            self.khoa["ho"].value = v
            self.khoa["ho"].keyframe_insert("value", frame=f)
            key(self.long_ho, "scale", f, max(v, 0.0), index=2)

    def vun(self, *keys):
        """Loose mound on top after filling: (frame, 0..1), ..."""
        for f, v in keys:
            self.khoa["mo_cat"].value = v
            self.khoa["mo_cat"].keyframe_insert("value", frame=f)

    def trung(self, frames, tu):
        """One white egg per frame, dropped from the world point `tu` into the hole."""
        spots = ((-0.017, 0.010, 0.012), (0.015, 0.009, 0.012), (-0.001, 0.013, 0.029), (-0.019, 0.013, 0.034), (0.018, 0.012, 0.033))
        first = bpy.context.scene.frame_start
        eggs = []
        for f, (dx, dy, dz) in zip(frames, spots):
            egg = ellipsoid("trung", (0.0125, 0.0100, 0.0100), tu, toon("#FFFDF4"), rot=(0, 0.25 * (1 if dx > 0 else -1), 0.3), thickness=0.003)
            end = (self.x_ho + dx, self.y0 + 0.006 + dy, self.day_ho + dz)
            for k in range(8):
                u = k / 7
                key(egg, "location", f + k, tuple(a + (b - a) * (u if i < 2 else u * u) for i, (a, b) in enumerate(zip(tu, end))))
            for fr, size in ((first, 0.0), (f - 1, 0.0), (f + 2, 1.0)):
                key(egg, "scale", fr, (size,) * 3)
            eggs.append(egg)
        return eggs


def hat_vang(x, y, z, f0, f1, nhip=12, mau="#C79E62", so=12, ve=-1):
    """Grains kicked up by digging feet between f0 and f1 (ve = -1: towards the viewer)."""
    rng, first = random.Random(int(x * 1000) + f0), bpy.context.scene.frame_start
    for i in range(so):
        grain = ellipsoid("hat_cat", (0.0042, 0.0042, 0.0036), (x, y, z), toon(mau), outline=False)
        key(grain, "scale", first, (0, 0, 0))
        for start in range(f0 + (i * nhip) // so + (i % 3) * 2, f1 - 10, nhip * 2):
            a, r, top = rng.uniform(-1.2, 1.2), rng.uniform(0.02, 0.055), rng.uniform(0.012, 0.035)
            for k in range(6):
                u = k / 5
                key(grain, "location", start + k * 2, (x + math.sin(a) * r * u, y + ve * math.cos(a) * r * 0.5 * u, z + 4 * top * u * (1 - u)))
            for fr, size in ((start - 1, 0.0), (start, 1.0), (start + 9, 1.0), (start + 11, 0.0)):
                key(grain, "scale", fr, (size,) * 3)
