"""Basking bank with a ramp, fitted to the water level of a tank (back right or back left corner)."""
import math

from loi.hinh_khoi import box, ellipsoid
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import goc_rong


class BaiPhoiNang:
    """root (origin on the tank floor), plus the surface height so animals can walk on it."""

    def __init__(self, bounds, ben="phai"):
        b, self.s = bounds, 1 if ben == "phai" else -1
        water = b.base_z + (b.water_level or 0.12)
        self.mat_bai = water + 0.018                       # top of the deck, world z
        wall = b.inner_x[1] if self.s > 0 else b.inner_x[0]
        self.x_phai = wall - self.s * 0.012                # deck end at the glass
        self.x_mep = self.x_phai - self.s * 0.252                   # deck / ramp edge
        self.x_chan = self.x_mep - self.s * 0.172                   # foot of the ramp
        self.z_chan = b.floor_z + 0.052
        self.y0, self.y1 = b.inner_y[1] - 0.240, b.inner_y[1] - 0.012
        self.goc = ((self.x_mep + self.x_phai) / 2, (self.y0 + self.y1) / 2)
        self._dung(b.floor_z)

    def do_cao(self, x):
        """World z of the walking surface at x (deck or ramp)."""
        if self.s * (x - self.x_mep) >= 0:
            return self.mat_bai
        u = max(0.0, (x - self.x_chan) / (self.x_mep - self.x_chan))
        return self.z_chan + (self.mat_bai - self.z_chan) * u

    def _dung(self, floor):
        x0, y0 = self.goc
        self.root = root = goc_rong("bai_phoi_nang", (x0, y0, floor))
        top, foot = self.mat_bai - floor, self.z_chan - floor
        thick, stone = 0.036, toon("#C9B79A")
        width = self.y1 - self.y0
        slope = math.atan2(top - foot, abs(self.x_mep - self.x_chan))
        box("mat_bai", (abs(self.x_phai - self.x_mep), width, thick), ((self.x_mep + self.x_phai) / 2 - x0, 0, top - thick / 2),
            stone, 0.008, thickness=0.006, parent=root)
        length = math.hypot(self.x_mep - self.x_chan, top - foot) - 0.012
        ramp = box("doc_bai", (length, width - 0.006, 0.028),
                   ((self.x_chan + self.x_mep) / 2 - x0 + self.s * (0.014 * math.sin(slope) - 0.006 * math.cos(slope)), 0,
                    (foot + top) / 2 - 0.014 * math.cos(slope) - 0.006 * math.sin(slope)), stone, 0.008, thickness=0.006, parent=root)
        ramp.rotation_euler = (0, -self.s * slope, 0)
        half = width / 2
        # grip ridges across the ramp
        for i in range(5):
            u = 0.14 + i * 0.18
            ridge = ellipsoid("go_bam", (0.006, half * 0.86, 0.004),
                              (self.x_chan - x0 + (self.x_mep - self.x_chan) * u, 0, foot + (top - foot) * u + 0.001),
                              toon("#A8937A"), parent=root, outline=False)
            ridge.rotation_euler = (0, -self.s * slope, 0)
        # nosing over the joint between ramp and deck (hides the ink line caught in the corner)
        ellipsoid("go_mep", (0.013, half * 0.985, 0.0055), (self.x_mep - x0, 0, top - 0.0015), toon("#B9A68B"), parent=root, outline=False)
        for part in root.children:                          # tread: bellies and soles are meant to rub over it
            if part.name.startswith(("go_bam", "go_mep")):
                part["go_nham"] = True
        # stones that carry the deck
        for sx, sy, r in ((-0.045, -0.055, 0.048), (0.055, -0.050, 0.050), (-0.035, 0.052, 0.050), (0.058, 0.052, 0.048)):
            ellipsoid("chan_bai", (r, r * 0.95, (top - thick) / 2), (self.s * sx, sy, (top - thick) / 2 + 0.005),
                      toon("#A79C8E"), parent=root, thickness=0.005)
