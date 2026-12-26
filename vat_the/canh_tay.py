"""A cartoon arm that comes down from above the frame, puts something in place and leaves."""
import bpy

from loi.canh_co_ban import key
from loi.hinh_khoi import ellipsoid
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong, ong

_dem = [0]


def _muot(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class CanhTay:
    """root = the pinch point under the palm; the sleeve runs up out of the picture."""

    def __init__(self, co=1.0):
        _dem[0] += 1
        root = self.root = goc_rong(f"canh_tay_{_dem[0]}")
        skin, cuff = toon("#F2C49B"), toon("#5C86B8")
        ellipsoid("long_ban_tay", (0.052, 0.034, 0.040), (0.012, 0.0, 0.085), skin, thickness=0.005, parent=root)
        for i, x in enumerate((-0.022, 0.010, 0.042)):
            ong(f"ngon_tay_{i}", [(x, -0.012, 0.080), (x, -0.046, 0.055), (x, -0.050, 0.012)], 0.0125, skin, parent=root,
                thickness=0.0045)
        ong("ngon_cai", [(-0.018, 0.016, 0.078), (-0.022, 0.048, 0.048), (-0.014, 0.048, 0.012)], 0.0145, skin, parent=root,
            thickness=0.0045)
        ong("co_tay", [(0.012, 0.0, 0.105), (0.04, 0.0, 0.24), (0.11, 0.0, 0.55)], 0.031, skin, parent=root, thickness=0.005)
        ong("tay_ao", [(0.085, 0.0, 0.44), (0.20, 0.0, 0.95), (0.42, 0.0, 2.10)], 0.050, cuff, parent=root, sides=12,
            thickness=0.006)
        root.scale = (co,) * 3
        self.co = co

    def dat(self, dich, f0, cao=0.9, xuong=11, giu=2, rut=14):
        """Come down from dich + cao (starting at f0), hold `giu` frames, leave upwards.

        Returns {frame: (x, y, z)} of the pinch point, for whatever is being carried.
        """
        first = bpy.context.scene.frame_start
        x, y, z = dich
        path, scale = {}, (self.co,) * 3
        for f in sorted({first, f0 - 1}):
            if first <= f < f0:
                key(self.root, "scale", f, (0, 0, 0))
        key(self.root, "scale", f0, scale)
        for i in range(xuong + 1):
            path[f0 + i] = (x, y, z + cao * (1 - _muot(i / xuong)))
            key(self.root, "location", f0 + i, path[f0 + i])
        let = f0 + xuong + giu
        key(self.root, "location", let, (x, y, z))
        for i in range(1, rut + 1):
            key(self.root, "location", let + i, (x, y + 0.0, z + 2.0 * (i / rut) ** 2))
        key(self.root, "scale", let + rut, scale)
        key(self.root, "scale", let + rut + 1, (0, 0, 0))
        return path

    def rut_len(self, dich, f0, rut=10):
        """Already holding something at `dich` on frame f0: let go and leave upwards."""
        x, y, z = dich
        for i in range(rut + 1):
            key(self.root, "location", f0 + i, (x, y, z + 1.4 * (i / rut) ** 2))
        for f, k in ((f0, self.co), (f0 + rut, self.co), (f0 + rut + 1, 0.0)):
            key(self.root, "scale", f, (k,) * 3)
