"""Floating pellets, and the splash rings for anything that drops into the water."""
import math
import random

import bpy

from loi.canh_co_ban import key
from loi.hinh_khoi import ellipsoid
from loi.vat_lieu_toon import toon
from vat_the.khoi_phu_tro import khoa_gia_tri, tron_xoay, vat_lieu_mo


def build_vien(positions):
    """One pellet per (x, y, z)."""
    tones = [toon("#C0703A"), toon("#A85B2E")]
    return [ellipsoid(f"vien_{i}", (0.0092, 0.0092, 0.0075), p, tones[i % 2], thickness=0.0032)
            for i, p in enumerate(positions)]


_dem = [0]


def gon_song(x, y, z, frame, manh=1.0, vong=3, giot=7, trong=None, bung=None):
    """Rings spreading on the surface from `frame`, plus a few drops thrown up.

    trong = (x0, x1, y0, y1): rings never grow past these walls.
    bung: big splash, the drops fly this many times further (over the walls) and are bigger.
    """
    _dem[0] += 1
    limit = 0.16 * manh
    if trong:
        limit = min(limit, x - trong[0], trong[1] - x, y - trong[2], trong[3] - y) - 0.004
    first = bpy.context.scene.frame_start
    for i in range(vong):
        mat, level = vat_lieu_mo(f"gon_song_{_dem[0]}_{i}", "#F4FDFF", 0.0)
        ring = tron_xoay("vong_song", [(0.90, 0.0), (1.0, 0.0)], mat, (x, y, z + 0.0015 + i * 0.0004), outline=False)
        ring.visible_shadow = False
        f = frame + i * 7
        for fr, size in ((first, 0.0), (f - 1, 0.0), (f, 0.02), (f + 34, max(0.03, limit))):
            if fr != first or f > first:            # f <= first: the splash is already under way when the film starts
                key(ring, "scale", fr, (size, size, 1.0 if size else 0.0))
        khoa_gia_tri(level.outputs[0], (f, 0.85), (f + 12, 0.7), (f + 34, 0.0))
    rng = random.Random(_dem[0])
    white = toon("#EAF8FB" if bung is None else "#9FDCEE")
    for i in range(giot):
        a, speed = rng.uniform(0, math.tau), rng.uniform(0.4, 1.0)
        drop = ellipsoid("giot_nuoc", (0.0055, 0.0055, 0.007) if bung is None else tuple(s * (0.5 + 0.8 * rng.random()) for s in (0.0036, 0.0036, 0.0075)), (x, y, z), white,
                         thickness=0.0025 if bung is None else 0.0012)
        reach, top = min(0.07 * speed * manh, max(0.01, limit)), 0.10 * rng.uniform(0.6, 1.0) * manh
        ra = 0.045 if bung else 0.0                                 # they leave from around the body
        if bung:
            reach, top = 0.10 * speed * bung, 0.10 * rng.uniform(0.5, 1.3) * bung
            drop.rotation_euler = (0, 0.5 * speed, a)               # streaks lean outwards
        for t in range(0, 17, 2):
            u = t / 16
            key(drop, "location", frame + t, (x + math.cos(a) * (ra + reach * u), y + math.sin(a) * (ra + reach * u),
                                              z + 4 * top * u * (1 - u)))
        for fr, size in ((first, 0.0), (frame - 1, 0.0), (frame, 1.0), (frame + 14, 1.0), (frame + 17, 0.0)):
            if fr != first or frame > first:
                key(drop, "scale", fr, (size,) * 3)
