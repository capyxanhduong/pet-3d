"""White ceramic wash basin on a small vanity: chrome tap, running water, drain. Stands in its own tiled corner."""
import math

import bmesh

from loi.hinh_khoi import box, disc, ellipsoid
from loi.vat_lieu_toon import flat, toon, toon_wood
from vat_the.khoi_phu_tro import goc_rong, khoa_gia_tri, ong, tron_xoay, tu_bmesh, vat_lieu_mo

RX, RY, CAO = 0.200, 0.152, 0.155       # outer half axes, height
SAN = 0.016                             # inner floor above the counter


def long_chau(h):
    """Inner half axes (x, y) at height h above the counter."""
    u = min(1.0, max(0.0, (h - SAN) / (CAO - SAN)))
    k = 0.66 + 0.27 * math.sin(u * math.pi / 2)
    return RX * k, RY * k


class Lavabo:
    """root at (x, y, z) = middle of the basin on the counter top."""

    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z
        root = self.root = goc_rong("lavabo", (x, y, z))
        white, steel = toon("#FBFAF5"), toon("#B9C4CC")
        # vanity and tiles
        box("tu_lavabo", (0.86, 0.52, z - 0.10), (0, 0.02, -0.05 - (z - 0.10) / 2), toon("#8FB3AE"), 0.010, parent=root)
        box("mat_lavabo", (0.94, 0.58, 0.045), (0, 0.02, -0.0225), toon_wood("#B98A5C", "#6A4226", scale=12.0, strength=0.09), 0.008, parent=root)
        for s in (-1, 1):
            box("canh_lavabo", (0.38, 0.014, 0.44), (s * 0.20, -0.247, -0.32), toon("#9CC0BA"), 0.006, thickness=0.004, parent=root)
            ellipsoid("num_lavabo", (0.013, 0.012, 0.013), (s * 0.045, -0.262, -0.26), toon("#E8C77A"), thickness=0.0035, parent=root)
        wall_y = 0.36
        box("tuong_gach", (2.6, 0.05, 3.4), (0, wall_y + 0.025, 0.95 - z / 2), toon("#CFE3DC"), 0, outline=False, parent=root)
        bm = bmesh.new()
        for i in range(-8, 9):
            for size, loc in (((0.007, 0.004, 3.4), (i * 0.16, wall_y - 0.001, 0.95 - z / 2)), ((2.6, 0.004, 0.007), (0, wall_y - 0.001, i * 0.16 + 0.30))):
                bmesh.ops.create_cube(bm, size=1.0, matrix=_dat(size, loc))
        tu_bmesh("mach_gach", bm, [toon("#EDF6F1")], parent=root, smooth=False, outline=False)

        # basin: one closed oval shell
        inner = [(long_chau(SAN + (CAO - SAN) * i / 8), SAN + (CAO - SAN) * i / 8) for i in range(8, -1, -1)]
        outer = [((RX * 0.60, RY * 0.60), 0.0), ((RX * 0.80, RY * 0.80), 0.035), ((RX * 0.95, RY * 0.95), 0.100), ((RX, RY), CAO - 0.010),
                 ((RX * 0.985, RY * 0.98), CAO + 0.004), ((RX * 0.955, RY * 0.94), CAO + 0.004)]
        self._vo("bon_su", outer + inner + [((0.03, 0.03), SAN)], white, root)
        disc("nut_xa", 0.020, 0.004, (0, 0.0, SAN + 0.003), steel, axis="Z", thickness=0.0025, parent=root)
        disc("lo_xa", 0.012, 0.002, (0, 0.0, SAN + 0.0055), toon("#59636B"), axis="Z", outline=False, parent=root)

        # tap: swan neck from behind the basin
        ty, self.voi = 0.198, (0.0, 0.045)
        disc("de_voi", 0.030, 0.018, (0, ty, 0.009), steel, axis="Z", thickness=0.004, parent=root)
        ong("co_voi", [(0, ty, 0.01), (0, ty, 0.20), (0, ty - 0.035, 0.295), (0, 0.090, 0.300), (0, 0.045, 0.262)], 0.0135, steel, parent=root, sides=14)
        ong("tay_voi", [(0.0, ty, 0.055), (0.062, ty, 0.080)], 0.0085, steel, parent=root)
        self.day_voi = 0.255
        mat, self.dong = vat_lieu_mo("tia_nuoc", "#BDE9F5", 0.75)
        stream = tron_xoay("tia_nuoc", [(0.0105, 0.0), (0.0085, 1.0)], mat, (0, self.voi[1], SAN), root, 14, outline=False)
        stream.scale = (1, 1, self.day_voi - SAN)
        stream.visible_shadow = False
        self.tia = stream
        # water: a unit oval sheet, scaled to the basin at its level
        mat2, self.do_trong = vat_lieu_mo("nuoc_lavabo", "#6FC3DA", 0.42)
        self.nuoc = tron_xoay("nuoc_lavabo", [(1.0, 0.0), (0.001, 0.0)], mat2, parent=root, outline=False)
        self.nuoc.visible_shadow = False

    @staticmethod
    def _vo(name, rings, mat, root, n=64):
        bm = bmesh.new()
        loops = [[bm.verts.new((rx * math.cos(a), ry * math.sin(a), h)) for a in (i / n * math.tau for i in range(n))] for (rx, ry), h in rings]
        for r0, r1 in zip(loops, loops[1:]):
            for i in range(n):
                k = (i + 1) % n
                bm.faces.new((r0[i], r0[k], r1[k], r1[i]))
        bm.faces.new(loops[0][::-1])
        bm.faces.new(loops[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return tu_bmesh(name, bm, [mat], parent=root, thickness=0.006)

    def muc_nuoc(self, *keys):
        """Water level: (frame, height above the counter), ..."""
        for i, (f, h) in enumerate(keys):
            steps = [(f, h)]
            if i:                       # follow the curved wall between the two levels
                f0, h0 = keys[i - 1]
                steps = [(round(f0 + (f - f0) * k / 8), h0 + (h - h0) * k / 8) for k in range(1, 9)] if h != h0 else steps
            for fr, height in steps:
                rx, ry = long_chau(height)
                self.nuoc.location.z = height
                self.nuoc.scale = (rx * 0.995, ry * 0.995, 1)
                self.nuoc.keyframe_insert("location", index=2, frame=fr)
                self.nuoc.keyframe_insert("scale", frame=fr)

    def chay(self, *keys):
        """Running water: (frame, strength), ...  1 = a normal jet, 2 = full blast."""
        khoa_gia_tri(self.dong.outputs[0], *((f, 0.80 * min(v, 1.0)) for f, v in keys))
        for f, v in keys:                       # strength above 1 = a thicker jet
            self.tia.scale[0] = self.tia.scale[1] = max(v, 0.05)
            self.tia.keyframe_insert("scale", frame=f)


def _dat(size, loc):
    from mathutils import Matrix, Vector
    return Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((*size, 1))
