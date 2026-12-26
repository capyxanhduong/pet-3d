"""Tiny pastel turtle tub with a plastic palm island. Move the returned root to move all of it."""
import math

from loi.hinh_khoi import disc, ellipsoid
from loi.vat_lieu_toon import toon, toon_water
from vat_the.khoi_phu_tro import goc_rong, ong, tron_xoay

DAY, MIENG, CAO = 0.200, 0.245, 0.125      # inner floor radius, rim radius, height
SAN = 0.012                                # inner floor above the ground
NUOC = 0.046
BAN_KINH_DAO = 0.046


def build_chau_nhua(x, y, z):
    root = goc_rong("chau_nhua", (x, y, z))
    blue = toon("#8CCBE0")
    tron_xoay("thanh_chau", [(DAY + 0.006, 0.0), (MIENG + 0.004, CAO - 0.012), (MIENG + 0.016, CAO - 0.010),
                             (MIENG + 0.016, CAO), (MIENG - 0.004, CAO), (DAY + 0.004, SAN + 0.012), (DAY - 0.010, SAN), (DAY - 0.030, SAN), (0.001, SAN), (0.001, 0.0)],
              blue, parent=root, thickness=0.006, closed=True)
    water = disc("nuoc_chau", DAY + 0.012, 0.003, (0, 0, NUOC), toon_water(), axis="Z", outline=False, parent=root)
    water.visible_shadow = False
    disc("dao_chau", BAN_KINH_DAO, 0.045, (0, 0, SAN + 0.022), toon("#F0D58C"), axis="Z", radius_top=0.032, parent=root,
         thickness=0.004)
    ellipsoid("co_dao", (0.034, 0.034, 0.012), (0, 0, SAN + 0.046), toon("#8CC070"), parent=root, thickness=0.004)
    top = (0.022, 0.006, 0.185)
    ong("than_dua", [(0, 0, 0.05), (0.004, 0.0, 0.095), (0.012, 0.003, 0.145), top], 0.0085, toon("#B9814F"), parent=root)
    green = [toon("#5FA05A"), toon("#7DBB66")]
    for i in range(7):
        a = i / 7 * math.tau + 0.2
        leaf = ellipsoid("la_dua", (0.044, 0.013, 0.005),
                         (top[0] + 0.036 * math.cos(a), top[1] + 0.036 * math.sin(a), top[2] - 0.004), green[i % 2],
                         parent=root, thickness=0.0035)
        leaf.rotation_euler = (0, math.radians(24), a)
    for a in (0.6, 2.7, 4.7):
        ellipsoid("trai_dua", (0.0085,) * 3, (top[0] + 0.011 * math.cos(a), top[1] + 0.011 * math.sin(a), top[2] - 0.012),
                  toon("#8A5A38"), parent=root, thickness=0.003)
    return root
