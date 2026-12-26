"""Airy mesh divider across a tank, and a cuttlebone for calcium."""
import bmesh
from mathutils import Matrix, Vector

from loi.hinh_khoi import ellipsoid
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong, tu_bmesh


def build_vach_ngan(bounds, x, mat_luoi=0.032):
    """Frame + mesh in the plane x = const. Root on the tank floor; slides down between the two long walls."""
    b = bounds
    y0, y1 = b.inner_y[0] + 0.012, b.inner_y[1] - 0.012
    high = b.rim_top_z - b.floor_z - 0.012
    root = goc_rong("vach_ngan_luoi", (x, (y0 + y1) / 2, b.floor_z))
    w, bar = y1 - y0, 0.011

    def blocks(name, items, colour, thickness):
        bm = bmesh.new()
        for size, loc in items:
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((*size, 1)))
        return tu_bmesh(name, bm, [toon(colour)], parent=root, smooth=False, outline=thickness is not None, thickness=thickness)

    blocks("khung_vach", [((bar, bar, high), (0, s * (w - bar) / 2, high / 2 + 0.002)) for s in (-1, 1)]
           + [((bar, w, bar), (0, 0, z)) for z in (bar / 2 + 0.002, high - bar / 2)], "#F4F1E6", 0.0035)
    ny, nz, t = round(w / mat_luoi), round(high / mat_luoi), 0.0028
    blocks("luoi_vach", [((t, t, high), (0, -w / 2 + w * i / ny, high / 2)) for i in range(1, ny)]
           + [((t, w, t), (0, 0, high * i / nz)) for i in range(1, nz)], "#E9E6DA", None).visible_shadow = False
    return root


def build_mai_muc(x, y, z):
    """Cuttlebone: a flat white oval."""
    bone = ellipsoid("mai_muc", (0.036, 0.016, 0.0075), (x, y, z + 0.0075), toon("#FBF8EE"), rot=(0, 0, 0.5), thickness=0.0035)
    ellipsoid("song_mai_muc", (0.026, 0.0035, 0.0030), (0, 0, 0.0062), toon("#DDD8C8"), outline=False, parent=bone)
    return bone
