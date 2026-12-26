"""Big gnarled piece of driftwood that breaks the line of sight across a tank."""
import math
import random

from loi.hinh_khoi import ellipsoid
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong, ong


def build_khuc_lua(x, y, z, cao=0.34, dai=0.24):
    """Stands on z at (x, y), lying diagonally; `cao` = top height, `dai` = half diagonal reach."""
    root = goc_rong("khuc_lua", (x, y, z))
    bark, dark, pale = toon("#8E6240"), toon("#744D31"), toon("#B4875C")
    k, d = cao / 0.34, dai / 0.24
    ong("than_lua", [(-0.12 * d, -0.10 * d, 0.035), (-0.06 * d, -0.045 * d, 0.110 * k), (-0.005, 0.01, 0.170 * k), (0.03 * d, 0.055 * d, 0.255 * k),
                     (0.025 * d, 0.085 * d, 0.325 * k)], 0.034, bark, parent=root, sides=12, thickness=0.005)
    ong("nhanh_lua_1", [(0.0, 0.01, 0.16 * k), (0.045 * d, -0.030 * d, 0.195 * k), (0.070 * d, -0.055 * d, 0.260 * k)], 0.020, bark, parent=root, sides=10, thickness=0.005)
    ong("nhanh_lua_2", [(-0.05 * d, -0.035 * d, 0.115 * k), (-0.085 * d, 0.030 * d, 0.185 * k), (-0.095 * d, 0.055 * d, 0.275 * k)], 0.018, dark, parent=root, sides=10, thickness=0.005)
    ong("re_lua", [(-0.02, 0.0, 0.14 * k), (0.045 * d, 0.045 * d, 0.080 * k), (0.070 * d, 0.095 * d, 0.022)], 0.026, dark, parent=root, sides=10, thickness=0.005)
    rng = random.Random(6)
    for i in range(9):
        t = rng.uniform(0.1, 0.9)
        px, py, pz = (-0.12 + 0.15 * t) * d, (-0.10 + 0.17 * t) * d, (0.045 + 0.24 * t) * k
        a = rng.uniform(0, math.tau)
        ellipsoid("mat_go", (0.012, 0.012, 0.009), (px + 0.030 * math.cos(a), py + 0.030 * math.sin(a), pz + 0.012), pale if i % 2 else dark,
                  parent=root, outline=False)
    return root
