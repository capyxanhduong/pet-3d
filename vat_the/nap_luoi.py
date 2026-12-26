"""Black mesh lid that sits on the rim of any tank."""
import bmesh
from mathutils import Matrix, Vector

from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong, tu_bmesh

NANG = 0.010      # gap above the rim


def build_nap_luoi(bounds, mat_luoi=0.045):
    """Returns the lid root (origin at the rim, centre of the tank)."""
    b = bounds
    w, d, _ = b.outer_size
    root = goc_rong("nap_luoi", (*b.center, b.rim_top_z))
    bar, tall = 0.022, 0.030

    def blocks(name, items, thickness, bevel):
        bm = bmesh.new()
        for size, loc in items:
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((*size, 1)))
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=0.5, affect="EDGES")
        return tu_bmesh(name, bm, [toon("#26242B")], parent=root, smooth=False, outline=thickness is not None,
                        thickness=thickness)

    z = NANG + tall / 2
    blocks("khung_nap", [((w, bar, tall), (0, s * (d - bar) / 2, z)) for s in (-1, 1)]
           + [((bar, d - 2 * bar, tall), (s * (w - bar) / 2, 0, z)) for s in (-1, 1)], 0.004, 0.003).visible_shadow = False
    wire, inner = 0.0026, NANG + 0.016
    nx, ny = round((w - 2 * bar) / mat_luoi), round((d - 2 * bar) / mat_luoi)
    items = [((wire, d - 2 * bar, wire), (-w / 2 + bar + (w - 2 * bar) * i / nx, 0, inner)) for i in range(1, nx)]
    items += [((w - 2 * bar, wire, wire), (0, -d / 2 + bar + (d - 2 * bar) * i / ny, inner)) for i in range(1, ny)]
    blocks("mat_luoi", items, None, 0).visible_shadow = False
    return root
