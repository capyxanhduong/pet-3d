"""Hang-on filter for the left wall, its power cord along the back rim, and big river stones."""
from loi.hinh_khoi import box, ellipsoid
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong, ong


class MayLoc:
    """The cord dips over the right rim at y = y_day: that loop is what an animal can climb."""

    def __init__(self, bounds, y_day=-0.095, vong_day=True):
        """vong_day=False: the cord just drops behind the tank, no loop over the right rim."""
        b = bounds
        rim, left, right = b.rim_top_z, b.inner_x[0], b.inner_x[1]
        t = b.wall_t
        cx, cy = b.center
        self.root = root = goc_rong("may_loc", (cx, cy, rim))
        lx, rx, back = left - cx, right - cx, b.inner_y[1] + t - cy
        shell, dark, blue = toon("#3C4654"), toon("#272C35"), toon("#6FB7D6")
        out = lx - t - 0.014
        box("than_loc", (0.074, 0.150, 0.215), (out - 0.037, 0.0, -0.092), shell, 0.012, thickness=0.006, parent=root)
        box("nap_loc", (0.080, 0.156, 0.022), (out - 0.037, 0.0, 0.024), dark, 0.006, thickness=0.005, parent=root)
        box("den_bao", (0.004, 0.030, 0.012), (out - 0.035, -0.078, -0.03), blue, 0.001, outline=False, parent=root)
        box("den_bao_2", (0.030, 0.004, 0.012), (out - 0.037, -0.0775, -0.03), blue, 0.001, outline=False, parent=root)
        box("cau_loc", (0.120, 0.096, 0.015), (lx - 0.012, 0.0, 0.0165), dark, 0.004, thickness=0.004, parent=root)
        box("moi_nuoc", (0.022, 0.090, 0.050), (lx + 0.030, 0.0, -0.006), dark, 0.005, thickness=0.004, parent=root)
        depth = b.floor_z + 0.055 - rim
        ong("ong_hut", [(lx + 0.034, 0.030, 0.005), (lx + 0.034, 0.030, depth * 0.5), (lx + 0.034, 0.030, depth)], 0.0085,
            shell, parent=root)
        ong("dau_hut", [(lx + 0.034, 0.030, depth + 0.045), (lx + 0.034, 0.030, depth - 0.004)], 0.0135, dark, parent=root)
        # cord: behind the tank, over the right rim, a loop inside, back over and down to the cabinet
        self.x_day, self.y_day = right - 0.024, y_day
        rx_in, mid, outside = rx - 0.024, rx + t / 2, rx + t + 0.022
        top, table = 0.021, b.base_z - rim + 0.017
        if not vong_day:
            ong("day_loc", [(out - 0.03, 0.06, 0.036), (out + 0.01, back + 0.010, 0.020), (out + 0.05, back + 0.040, -0.10),
                            (out + 0.10, back + 0.045, table + 0.04), (out + 0.22, back + 0.05, table), (0.0, back + 0.06, table)],
                0.0062, dark, parent=root, outline=False)
            return
        ong("day_loc", [(out - 0.03, 0.06, 0.036), (out + 0.02, back + 0.030, 0.024), (0.0, back + 0.034, 0.020),
                        (rx, back + 0.032, 0.022), (outside + 0.01, back - 0.07, 0.024), (outside, y_day + 0.050, 0.023),
                        (mid, y_day + 0.032, top), (rx_in, y_day + 0.022, 0.014), (rx_in - 0.002, y_day + 0.014, -0.060),
                        (rx_in, y_day + 0.004, -0.128), (rx_in, y_day - 0.006, -0.128), (rx_in - 0.002, y_day - 0.014, -0.060),
                        (rx_in, y_day - 0.022, 0.014), (mid, y_day - 0.032, top), (outside, y_day - 0.040, 0.012),
                        (outside + 0.004, y_day - 0.036, -0.18), (outside + 0.010, y_day - 0.020, table + 0.05),
                        (outside + 0.035, y_day + 0.03, table), (outside + 0.05, y_day + 0.16, table), (outside + 0.03, y_day + 0.32, table)], 0.0062, dark, parent=root,
           outline=False)


def build_da_cuoi(positions):
    """River stones, each clearly bigger than a turtle's head. positions = [(x, y, floor_z, radius), ...]"""
    tones = [toon(c) for c in ("#9AA3A8", "#B7A893", "#7F8C94", "#C6BBA8")]
    out = []
    for i, (x, y, z, r) in enumerate(positions):
        rz = r * 0.68
        stone = ellipsoid(f"da_cuoi_{i}", (r, r * 0.86, rz), (x, y, z + rz - 0.001), tones[i % 4],
                          rot=(0, 0, i * 1.1), thickness=0.005)
        out.append(stone)
    return out
