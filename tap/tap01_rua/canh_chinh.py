"""Tap 1 V2 - Rua nuoc (132 s, 18 shots): wash basin -> 1.2 m tank -> two turtles -> nesting box.

blender -b --factory-startup --python-exit-code 1 --python tap/tap01_rua/canh_chinh.py
Every cue is looked up in tu_ngu.json. Four camera flights joined by three cuts (new place, weeks later,
days later) plus the loop back to the basin. Writes bo_nho_dem/tap01_toa_do.json for dien_nhip_phim.py.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from loi.be_kinh import build_terrarium  # noqa: E402
from loi.boi_canh_phong import TOP_Z, animate_lighting, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, key, save_blend  # noqa: E402
from loi.chuong_nuoi import add_prop  # noqa: E402
from loi.hinh_khoi import ellipsoid  # noqa: E402
from loi.may_quay import CameraRig, goc_can_mat_cat, goc_cheo, goc_toan_canh, goc_tu_tren  # noqa: E402
from loi.vat_lieu_toon import lin, toon  # noqa: E402
from moc_thoi_gian import CANH, M, TONG  # noqa: E402
from vat_the.bai_phoi_nang import BaiPhoiNang  # noqa: E402
from vat_the.den_suoi_uvb import DenSuoi  # noqa: E402
from vat_the.khay_cat_trung import KhayCat, hat_vang  # noqa: E402
from vat_the.khoi_phu_tro import ghi_mang, khoa_gia_tri, nut  # noqa: E402
from vat_the.khuc_lua import build_khuc_lua  # noqa: E402
from vat_the.lavabo_rua import SAN, Lavabo, long_chau  # noqa: E402
from vat_the.may_loc_nuoc import MayLoc, build_da_cuoi  # noqa: E402
from vat_the.rua_nuoc import RuaNuoc  # noqa: E402
from vat_the.vach_ngan_luoi import build_mai_muc, build_vach_ngan  # noqa: E402
from vat_the.vien_thuc_an import build_vien, gon_song  # noqa: E402

LX = -3.8                                    # wash basin corner, far left of the main bench
NUOC, NEN = 0.22, 0.02
CAT_DOI_BE, CAT_VAI_TUAN, CAT_VAI_HOM, CAT_LOOP = M["doi_be"], M["vai_tuan"], M["vai_hom"], M["vay_ma"]
X_HO = 0.43                                  # nest hole, in the box at the right front
X_VACH = 0.112                               # divider
TRONG, DUC = ("#4FA3B5", 0.20), ("#6F8A35", 0.68)


def T(h):
    return TOP_Z + h


def den_ve_dau(r, f):
    """Neutral pose from frame f on (used right at a cut)."""
    for k in r.KENH:
        if k not in ("x", "y", "z", "huong"):
            r.a[k][f:] = 1.0 if k == "co" else 0.0


def dao_dien(b):
    """Props of the main tank and of the basin."""
    m = M
    lav = Lavabo(LX, 0.0, TOP_Z)
    lav.muc_nuoc((1, 0.062), (m["xa_nuoc"], 0.062), (m["xa_nuoc"] + 38, 0.105), (CAT_LOOP - 1, 0.105), (CAT_LOOP, 0.062))
    lav.chay((1, 0), (m["xa_nuoc"] - 2, 0), (m["xa_nuoc"] + 1, 2.0), (m["xa_nuoc"] + 32, 2.0), (m["xa_nuoc"] + 40, 0))

    dao1 = BaiPhoiNang(b)
    add_prop(dao1.root, m["xay_dao"] + 4, "drop_bounce", height=0.70, duration=18)
    nong = DenSuoi(b, 0.368, 0.118, dao1.mat_bai, ban_kinh=0.092)
    uvb = DenSuoi(b, 0.484, 0.118, dao1.mat_bai, ten="den_uvb", chao="#EDEFF2", sang="#D9ECFF", bong="#F2FAFF", ban_kinh=0.084)
    add_prop(nong.root, m["kep_den"] - 8, "drop_bounce", height=0.42, duration=16)
    add_prop(uvb.root, m["den_uvb"] - 14, "drop_bounce", height=0.42, duration=16)
    nong.bat(m["kep_den"] + 14, m["kep_den"] + 30)
    uvb.bat(m["den_uvb"] + 8, m["den_uvb"] + 22, 0.30)

    loc = MayLoc(b, vong_day=False)
    add_prop(loc.root, m["lap_loc"] + 6, "drop_bounce", height=0.45, duration=18)
    stones = [(-0.480, -0.180, 0.043), (-0.365, -0.192, 0.039), (-0.245, -0.180, 0.044), (-0.125, -0.193, 0.039), (0.000, -0.184, 0.043),
              (0.125, -0.192, 0.040), (0.225, -0.155, 0.036), (-0.150, 0.184, 0.040), (0.045, 0.188, 0.038)]
    for i, ob in enumerate(build_da_cuoi([(x, y, b.floor_z, r) for x, y, r in stones])):
        add_prop(ob, m["rai_da"] + 2 + i * 5, "drop_bounce", height=0.55, duration=15)

    dao2 = BaiPhoiNang(b, "trai")
    add_prop(dao2.root, m["dung_dao2"] + 8, "drop_bounce", height=0.70, duration=18)
    nho = DenSuoi(b, -0.440, 0.118, dao2.mat_bai, ten="den_nho", ban_kinh=0.100)
    add_prop(nho.root, m["dung_dao2"] + 34, "drop_bounce", height=0.42, duration=16)
    nho.bat(m["dung_dao2"] + 54, m["dung_dao2"] + 70)
    lua = build_khuc_lua(-0.030, 0.062, b.floor_z)
    add_prop(lua, m["khuc_lua"] + 2, "drop_bounce", height=0.62, duration=18)

    khay = KhayCat(0.300, 0.560, -0.228, -0.006, dao1.mat_bai, X_HO)
    khay.dao((m["dao_ho"] + 2, 0.0), (m["dao_ho"] + 16, 0.22), (m["dao_ho"] + 30, 0.55), (m["dao_ho"] + 52, 1.0), (m["lap_cat"] + 2, 1.0),
             (m["lap_cat"] + 20, 0.42), (m["lap_cat"] + 36, 0.0))
    khay.vun((m["lap_cat"] + 10, 0.0), (m["lap_cat"] + 32, 1.0), (m["lap_cat"] + 52, 0.12))
    khay.mai_che.parent = None
    khay.mai_che.location = (khay.root.location.x, -0.006 - 0.052, dao1.mat_bai)
    add_prop(khay.root, m["lap_khay"] + 8, "drop_bounce", height=0.60, duration=20)
    add_prop(khay.mai_che, m["che_nhe"], "drop_bounce", height=0.40, duration=18)

    vach = build_vach_ngan(b, X_VACH)
    add_prop(vach, m["tha_vach"] - 2, "drop_bounce", height=0.60, duration=24)
    muc = build_mai_muc(0.520, 0.052, dao1.mat_bai)
    add_prop(muc, m["boi_bo"] + 2, "drop_bounce", height=0.38, duration=12)
    return lav, dao1, dao2, khay


def nuoc_be(water):
    """Main tank: poured in, turns green and cloudy, clears again."""
    m, full = M, NUOC - NEN
    f0, f1 = m["do_nuoc"], m["do_nuoc"] + 46
    for f, u in [(1, 0.22)] + [(f0 + i, 0.22 + 0.78 * i / (f1 - f0)) for i in range(f1 - f0 + 1)]:
        key(water, "scale", f, u, index=2)
        key(water, "location", f, NEN + full * u / 2, index=2)
    mix = nut(water.data.materials[0], "ShaderNodeMixShader").inputs[0]
    tint = nut(water.data.materials[0], "ShaderNodeEmission").inputs["Color"]
    a, z, c0, c1 = m["nuoc_duc"] - 16, m["nuoc_duc"] + 24, m["tao_dong"] + 4, m["nuoc_sach"] + 30
    khoa_gia_tri(mix, (1, TRONG[1]), (a, TRONG[1]), (z, DUC[1]), (c0, DUC[1]), (c1, TRONG[1]))
    khoa_gia_tri(tint, (1, lin(TRONG[0])), (a, lin(TRONG[0])), (z, lin(DUC[0])), (c0, lin(DUC[0])), (c1, lin(TRONG[0])))
    rng = random.Random(4)
    tones = [toon("#5C6B2A"), toon("#7A6A38")]
    for i in range(22):
        x, y, h = rng.uniform(-0.5, 0.25), rng.uniform(-0.20, 0.16), rng.uniform(0.05, 0.20)
        speck = ellipsoid("can_nuoc", (0.0050, 0.0042, 0.0042), (x, y, T(h)), tones[i % 2], outline=False)
        s0, s1 = a + i, c0 + 6 + i * 2
        for fr, size in ((1, 0), (s0, 0), (s0 + 16, 1), (s1, 1), (s1 + 22, 0)):
            key(speck, "scale", fr, (size,) * 3)
        for k in range(6):
            key(speck, "location", s0 + k * 45, (x + 0.02 * math.sin(k + i), y + 0.012 * math.cos(k * 1.3 + i), T(h + 0.008 * math.sin(k * 0.8 + i))))


def anh_sang(sun, bg):
    m, f = M, M["hai_ngay"] - 8
    for i, mood in enumerate(("night", "day", "night", "day")):
        animate_lighting(sun, bg, f + i * 9, f + i * 9 + 9, mood)
    animate_lighting(sun, bg, CAT_VAI_TUAN - 1, CAT_VAI_TUAN, "dusk")
    animate_lighting(sun, bg, m["treo_dao"], m["treo_dao"] + 90, "day")


def vong(cx, cy, rx, ry, z, start, turns, n=8):
    """Points of an oval lap (degrees, turns < 0 = clockwise)."""
    k = max(2, round(abs(turns) * n))
    return [(cx + rx * math.cos(math.radians(start) + math.tau * turns * i / k), cy + ry * math.sin(math.radians(start) + math.tau * turns * i / k), z)
            for i in range(1, k + 1)]


# ------------------------------------------------------------------------------------- the male
def rua_duc(b, dao1, dao2):
    m, r = M, RuaNuoc(TONG, "duc", 0.62, "rua_duc")
    trong = (*b.inner_x, *b.inner_y)
    mat, deck1, deck2 = T(NUOC), dao1.mat_bai + r.dung, dao2.mat_bai + r.dung

    def tren_lavabo(f):
        """Hanging above the basin, face to the camera: first and last frame of the film."""
        den_ve_dau(r, f)
        r.dat_vi_tri(f, (LX - 0.006, 0.012, T(0.350)), -74)
        i = f if f > 1 else 0
        r.a["nga"][i:], r.a["co"][i:], r.a["mieng"][i:] = 14, 1.25, 16

    # 1. HOOK. Falls together with the camera, hits the shallow water in half a second
    tren_lavabo(1)
    san, hit = T(SAN) + r.dung + 0.004, 15
    r._dap_chan(1, 24, 7, 1.15)
    fall = np.clip(np.arange(-1, hit - 1) / (hit - 2), 0, 1)
    r.a["z"][1:hit + 1] = T(0.350) - (T(0.350) - san) * fall ** 2
    r.a["z"][hit:] = san
    r.den("nga", hit - 2, hit + 6, 0)
    gon_song(LX - 0.006, 0.012, T(0.062), hit - 1, manh=0.8, giot=34, trong=(LX - 0.13, LX + 0.13, -0.11, 0.11), bung=1.5)
    r.den("mieng", hit + 4, hit + 14, 0)
    r.den("co", hit, hit + 6, 0.6)
    r.den("co", hit + 7, hit + 13, 1.0)
    # no room at all: every turn ends against the porcelain
    r.boi_cung_thanh(hit + 7, 32, 46, (LX + 0.052, -0.004, san))
    r.boi_cung_thanh(47, 60, 74, (LX - 0.052, 0.010, san))
    r._dap_chan(34, 46, 8, 0.8)
    r._dap_chan(62, 78, 8, 0.8)
    # full blast on the shell: spun round like a leaf, then afloat
    f = m["xa_nuoc"]
    r.den("x", 72, f, LX + 0.004)
    r.den("y", 72, f, 0.022)
    turn = r.a["huong"][f]
    for k in range(3):
        gon_song(LX + 0.004, 0.020, T(0.070 + 0.012 * k), f + 1 + 9 * k, manh=0.8, giot=16, trong=(LX - 0.13, LX + 0.13, -0.11, 0.11), bung=0.8)
    r.den("huong", f + 1, f + 32, turn + 400)
    r.den("x", f + 4, f + 24, LX - 0.030)
    r.den("y", f + 4, f + 24, -0.016)
    r.den("z", f + 4, f + 34, T(0.086))
    r.rung("nghieng", f, f + 36, 17, 12)
    r.rung("nga", f, f + 36, 11, 15)
    r._dap_chan(f, f + 34, 7, 1.1)
    r.den("co", f, f + 4, 0.55)
    r.den("co", f + 14, f + 26, 1.15)
    r.den("mieng", f + 14, f + 20, 14)
    r.den("mieng", f + 30, f + 38, 0)
    r.boi(f + 35, m["moi_dau"] - 2, [(LX + 0.02, -0.035, T(0.086)), (LX + 0.06, 0.0, T(0.086))], nhip=12)
    # 2. happy laps
    r.boi(m["moi_dau"] - 1, m["nhung_chi"] - 2, vong(LX, 0, 0.066, 0.040, T(0.086), 0, 3.2), nhip=10, manh=1.15)
    # 3. two strokes and bump, twice
    f = m["nhung_chi"] - 1
    r.boi(f, m["hai_sai"] - 2, [(LX - 0.01, 0.035, T(0.086)), (LX - 0.055, 0.008, T(0.086))], nhip=18, manh=0.7, huong_cuoi=-5)
    r.den("mi", f + 20, f + 40, 0.35)
    r.den("mi", m["hai_sai"] - 6, m["hai_sai"], 0.0)
    r.boi_cung_thanh(m["hai_sai"] - 1, m["cung"], m["dung_thanh"] + 6, (LX + 0.070, -0.010, T(0.086)))
    f = m["dung_thanh"] + 7
    r.boi_cung_thanh(f, f + 10, CAT_DOI_BE - 2, (LX + 0.070, -0.004, T(0.086)))
    r.den("mi", f + 32, f + 40, 0.5)
    r.rung("z", f + 14, CAT_DOI_BE - 1, 0.003, 26)
    r._dap_chan(f + 14, CAT_DOI_BE - 1, 24, 0.5)
    r.giu_trong_chau(hit + 1, m["xa_nuoc"] - 1, (LX, 0), *long_chau(0.062), T(SAN))
    r.giu_trong_chau(m["xa_nuoc"], CAT_DOI_BE - 1, (LX, 0), *long_chau(0.086), T(SAN))

    # 4. the big tank: lowered in, water rises, rolls over and rights itself
    den_ve_dau(r, CAT_DOI_BE)
    r.dat_vi_tri(CAT_DOI_BE, (-0.02, -0.06, T(0.66)), -25)
    f = CAT_DOI_BE + 22
    r._dap_chan(CAT_DOI_BE, f + 14, 9, 0.9)
    r.den("z", f, f + 13, T(NEN) + r.dung + 0.004)
    gon_song(-0.02, -0.06, T(0.063), f + 12, manh=0.8, trong=trong)
    r.bo(f + 16, m["do_nuoc"] + 8, [(0.05, -0.08, T(NEN) + r.dung + 0.004), (0.10, -0.05, T(NEN) + r.dung + 0.006)], nhip=11)
    r.boi(m["do_nuoc"] + 9, m["lat_ngua"] - 8, [(0.13, 0.02, T(0.09)), (0.05, 0.07, T(0.125)), (-0.05, 0.02, T(0.135)), (0.0, -0.05, T(0.135))], nhip=13)
    f = m["lat_ngua"] - 6
    r.quay(f - 6, f + 6, -35)
    r.den("nghieng", f, f + 15, 178)
    r._dap_chan(f, m["xoay_nguoi"] + 16, 7, 1.1)
    r.rung("nghieng", f + 12, m["xoay_nguoi"] - 2, 13, 11)
    r.rung("co_ngang", f + 10, m["xoay_nguoi"], 24, 12)
    r.den("nghieng", m["xoay_nguoi"] - 4, m["xoay_nguoi"] + 13, 360)
    r.boi(m["xoay_nguoi"] + 16, m["vua_phong"] - 2, vong(0.0, 0.0, 0.17, 0.09, T(0.130), -80, 0.9), nhip=12)
    # 5. laps, tired, slides down the glass, gasps at the surface
    r.boi(m["vua_phong"] - 1, m["moi_nhu"] - 24, vong(0.05, 0.0, 0.28, 0.11, T(0.125), 0, 1.0), nhip=9, manh=1.2)
    r.boi(m["moi_nhu"] - 23, m["bam_mai"] - 8, [(0.22, -0.02, T(0.10)), (0.20, -0.09, T(0.105))], nhip=26, manh=0.6, huong_cuoi=-90)
    r.den("mi", m["moi_nhu"] - 10, m["moi_nhu"] + 10, 0.35)
    f = m["bam_mai"] - 6
    r.bam_kinh_truot(f, m["truot_tuot"] + 4, (0.200, -0.140, T(0.150)), -90, (f + 20, f + 42), tut=0.030)
    r.den("z", m["truot_tuot"] + 2, m["truot_tuot"] + 20, T(0.070))
    f = m["rua_nuoc"] + 6
    for k, v in (("y", -0.120), ("z", T(0.214)), ("nga", 34), ("co", 1.4), ("co_doc", -8), ("mi", 0.5)):
        r.den(k, f, f + 18, v)
    r.quay(f, f + 26, -66)
    tired = m["xay_dao"] - 4
    r.ha_mieng_tho(f + 16, tired - 2)
    r._dap_chan(f, tired, 30, 0.6)
    for k, amp, per in (("x", 0.014, 90), ("z", 0.005, 40), ("co_ngang", 9, 56)):
        r.rung(k, f + 18, tired, amp, per)
    # 6. bank, lamps, superman
    f = m["xay_dao"]
    for k, v in (("mi", 0.0), ("co_doc", 0.0), ("co", 1.0)):
        r.den(k, f, f + 12, v)
    r.boi(f, m["co_doc_nham"] - 6, [(0.12, -0.14, T(0.150)), (0.02, -0.08, T(0.140)), (0.02, 0.05, T(0.120))], nhip=14)
    yc = dao1.goc[1]
    doc = [(x, yc, dao1.do_cao(x) + r.dung + 0.003) for x in np.linspace(dao1.x_chan, dao1.x_mep, 6)]
    nam = (0.415, 0.098, deck1)
    r.leo_doc(m["co_doc_nham"] - 5, m["den_uvb"] + 8, [(0.09, yc - 0.01, T(0.100)), *doc, (0.36, yc, deck1), nam], nhip=11, huong_cuoi=-24)
    r.den("co_doc", m["den_uvb"] + 8, m["am_len"], 24)
    r.rung("co_ngang", m["den_uvb"] + 6, m["duoi_thang"] + 14, 20, 28)
    r.duoi_chan_phoi_nang(m["duoi_thang"] - 8, m["duoi_thang"] + 26)
    sway = m["rua_an"] - 4
    r.rung("co_doc", m["duoi_thang"] + 26, sway, 5, 46)
    r.rung("co_ngang", m["duoi_thang"] + 26, sway, 9, 68)
    for name, phase in (("st", 0), ("sp", 0.5)):
        r.rung(f"{name}_nhac", m["duoi_thang"] + 24, sway, 9, 30, phase)
    # 7. eats in the water, dirties it, two days later it stinks
    f = m["rua_an"]
    r.thu_chan(f - 6, f + 4)
    r.quay(f - 6, f + 3, -148)
    r.nhay_xuong_nuoc(f + 3, f + 16, (0.130, -0.075, T(0.150)), cao=0.06)
    gon_song(0.130, -0.075, mat, f + 13, manh=0.9, trong=trong)
    r.boi(f + 18, m["thai_ban"] - 4, [(0.05, -0.10, T(0.180)), (-0.03, -0.10, T(0.182)), (-0.11, -0.07, T(0.178))], nhip=12)
    r.boi(m["thai_ban"] - 3, m["hai_ngay"] + 24, vong(-0.05, 0.0, 0.17, 0.08, T(0.130), 200, 0.7), nhip=15)
    r.den("mi", m["nuoc_duc"], m["boc_mui"], 0.45)
    r.boi(m["hai_ngay"] + 25, m["boc_mui"] - 6, [(-0.02, 0.03, T(0.130)), (-0.04, -0.06, T(0.150))], nhip=28, manh=0.6, huong_cuoi=-60)
    f, fresh = m["boc_mui"] - 5, m["lap_loc"] + 6
    for k, v in (("z", T(0.214)), ("nga", 34), ("co", 1.4)):
        r.den(k, f, f + 14, v)
    r.rung("co_ngang", f + 8, fresh, 26, 24)
    r.den("mieng", f + 6, f + 14, 12)
    r.den("mieng", fresh - 6, fresh, 0)
    r._dap_chan(f, fresh, 26, 0.7)
    # 8. filter, stones, clear water
    for k, v in (("co", 1.0), ("mi", 0.0)):
        r.den(k, fresh, fresh + 10, v)
    r.boi(fresh + 1, m["rai_da"] - 2, [(-0.06, 0.03, T(0.155)), (-0.16, 0.05, T(0.150)), (-0.20, -0.02, T(0.150)), (-0.12, -0.05, T(0.150))], nhip=16, manh=0.85)
    r.boi(m["rai_da"] - 1, m["to_hon"], [(-0.03, -0.02, T(0.160)), (0.04, 0.01, T(0.155)), (0.06, -0.05, T(0.135))], nhip=16, manh=0.8, huong_cuoi=-140)
    f = m["to_hon"] + 1
    for k, v in (("x", 0.070), ("y", -0.125), ("z", T(0.122)), ("nga", -24), ("co", 1.3)):
        r.den(k, f, f + 14, v)
    r.rung("co_ngang", f + 8, m["nuoc_sach"] - 4, 18, 26)
    r.rung("co_doc", f + 8, m["nuoc_sach"] - 4, 12, 20)
    r._dap_chan(f, m["nuoc_sach"], 24, 0.6)
    for i in range(5):
        gon_song(-0.485, 0.015 * (-1) ** i, mat, m["tao_dong"] - 6 + i * 22, giot=4 if i < 2 else 0, manh=0.8, trong=trong)
    f = m["nuoc_sach"] - 3
    r.den("co", f, f + 10, 1.0)
    r.boi(f, m["thay_no"] - 2, [(0.0, -0.08, T(0.150)), (-0.12, -0.06, T(0.150)), (-0.16, 0.03, T(0.140)), (-0.03, 0.04, T(0.100))], nhip=13)

    # 9. lonely on the bottom; a splash wakes him up
    f, low = m["thay_no"] - 1, T(NEN) + r.dung + 0.002
    r.boi(f, f + 24, [(0.06, 0.00, T(0.060)), (0.075, -0.060, low)], nhip=22, manh=0.6, huong_cuoi=-125)
    for k, v in (("mi", 0.55), ("co_doc", -20), ("co", 0.8)):
        r.den(k, f + 20, f + 36, v)
    r.rung("co_ngang", f + 30, m["mua_them"] + 14, 24, 40)
    r.rung("nghieng", f + 24, m["mua_them"] + 14, 3, 40)
    for name, phase in (("tt", 0), ("tp", 0.5)):
        r.rung(f"{name}_quet", f + 24, m["mua_them"] + 14, 16, 34, phase)
    f = m["tha_cai"] + 8
    for k, v in (("mi", 0.0), ("co_doc", 8), ("co", 1.35)):
        r.den(k, f, f + 8, v)
    r.quay(f, f + 14, 180)
    # 10. blocks her way, stretches both arms out, flutters the claws
    r.boi(f + 14, m["cham_mat"] + 8, [(0.13, -0.02, T(0.100)), (0.125, -0.05, T(0.130))], nhip=12, huong_cuoi=180)
    r.den("co_doc", m["cham_mat"], m["cham_mat"] + 10, 0)
    r.den("y", m["cham_mat"] + 14, m["cham_mat"] + 30, -0.005)
    f = m["chan_truoc"]
    r.den("y", f - 2, f + 18, -0.072)
    r.den("x", f, f + 24, 0.086)
    r.rung_mong_tan_tinh(m["duoi_tay"] + 2, m["tuong_hai"] - 10)
    r.rung("x", f + 26, m["tuong_hai"] - 10, 0.006, 58)
    r.rung("z", f + 26, m["tuong_hai"] - 10, 0.004, 44)

    # 11. up on the bank and onto her back (she climbs first)
    f = m["tuong_hai"] - 2
    r.boi(f, m["len_dao"] - 14, [(0.14, -0.02, T(0.130)), (0.05, 0.03, T(0.125)), (0.03, 0.10, T(0.110))], nhip=12, huong_cuoi=0)
    r.leo_doc(m["len_dao"] - 13, m["treo_tot"] - 2, [(0.09, yc + 0.01, T(0.098)), *doc, (0.330, yc, deck1)], nhip=8, huong_cuoi=0)
    return r, doc, nam


def rua_cai(b, dao1):
    m, r = M, RuaNuoc(TONG, "cai", 0.70, "rua_cai")
    trong, mat, deck = (*b.inner_x, *b.inner_y), T(NUOC), dao1.mat_bai + r.dung
    f = m["tha_cai"] - 6
    r.root["appear_frame"] = f
    r.dat_vi_tri(1, (-0.330, -0.060, T(1.75)), 0)
    r.den("z", f - 34, f - 6, T(0.62))
    r._dap_chan(f - 34, f + 16, 9, 1.0)
    r.den("z", f, f + 12, T(0.130))
    r.den("nga", f + 2, f + 12, -10)
    r.den("nga", f + 13, f + 24, 0)
    gon_song(-0.330, -0.060, mat, f + 9, manh=1.0, trong=trong)
    # meets him nose to nose, tries to slip past, gets blocked
    r.boi(f + 16, m["cham_mat"] + 8, [(-0.25, -0.05, T(0.125)), (-0.130, -0.050, T(0.130))], nhip=14, huong_cuoi=0)
    r.boi(m["cham_mat"] + 14, m["chan_truoc"] + 6, [(-0.115, 0.000, T(0.130))], nhip=14, huong_cuoi=18)
    r.quay(m["chan_truoc"] + 6, m["duoi_tay"], 0)
    r.den("x", m["chan_truoc"] + 4, m["duoi_tay"] + 6, -0.100)
    r.den("y", m["chan_truoc"] + 4, m["duoi_tay"] + 6, -0.072)
    shy, end = m["duoi_tay"] + 14, m["tuong_hai"] - 8
    r.den("co", shy, shy + 14, 0.75)
    r.rung("co_ngang", shy, end, 9, 52)
    r.rung("co_doc", shy, end, 7, 38)
    r.rung("z", shy, end, 0.004, 48)
    r._dap_chan(shy, end, 30, 0.45)
    for t in range(shy + 24, end - 20, 62):
        r.den("mi", t, t + 4, 1.0)
        r.den("mi", t + 8, t + 13, 0.0)
    # bank, pinned down in the shade
    r.den("co", end, end + 10, 1.0)
    yc = dao1.goc[1]
    doc = [(x, yc, dao1.do_cao(x) + r.dung + 0.003) for x in np.linspace(dao1.x_chan, dao1.x_mep, 6)]
    nam = (0.435, 0.108, deck)
    r.boi(end + 2, m["tuong_hai"] + 26, [(-0.05, 0.00, T(0.125)), (0.03, yc - 0.02, T(0.112))], nhip=12, huong_cuoi=0)
    r.leo_doc(m["tuong_hai"] + 27, m["len_dao"] + 22, [(0.09, yc, T(0.100)), *doc, (0.37, yc, deck), nam], nhip=8, huong_cuoi=-20)
    r.den("co_doc", m["len_dao"] + 22, m["len_dao"] + 34, 16)
    f = m["nam_de"] - 14
    r.den("co_doc", f, f + 8, -8)
    r.den("co", f, f + 12, 0.75)
    r.rung("co_ngang", f + 8, m["con_duoi"] + 14, 17, 34)
    r.rung("nghieng", f, m["dung_dao2"], 2.2, 13)
    for name, phase in (("tt", 0), ("tp", 0.5)):
        r.rung(f"{name}_quet", f, m["con_duoi"] + 6, 14, 24, phase)
    r.den("xin", m["con_duoi"], m["con_duoi"] + 34, 0.75)
    r.den("mi", m["con_duoi"], m["con_duoi"] + 14, 0.5)
    # pulls in, peeks out, gets her tail nipped, pulls in again
    r.rut_co(m["con_duoi"] + 14, m["con_duoi"] + 26, run_den=m["con_duoi"] + 40)
    r.tho_dau(m["con_duoi"] + 42, m["con_duoi"] + 54, 0.85)
    r.rung("co_ngang", m["con_duoi"] + 46, m["can_duoi"], 24, 22, vao=5)
    r.den("x", m["can_duoi"], m["can_duoi"] + 6, nam[0] + 0.014)
    r.rut_co(m["can_duoi"] + 1, m["can_duoi"] + 7, run_den=m["dung_dao2"] + 20)
    # free again
    f = m["dung_dao2"] + 24
    r.tho_dau(f, f + 14, 1.15)
    r.den("mi", f, f + 12, 0.0)
    r.den("xin", f, f + 40, 0.0)
    r.rung("co_ngang", f + 10, CAT_VAI_TUAN - 10, 12, 50)
    r.duoi_chan_phoi_nang(m["goc_rieng"] - 6, m["goc_rieng"] + 20)
    r.rung("co_doc", m["goc_rieng"] + 20, CAT_VAI_TUAN - 2, 4, 44)

    # 13. weeks later: off her food, dashing at the glass, digging at bare rock
    c = CAT_VAI_TUAN
    den_ve_dau(r, c)
    r.dat_vi_tri(c, (-0.235, -0.120, T(0.150)), 20)
    r.boi(c + 1, m["bo_an"] - 4, [(-0.13, -0.140, T(0.145)), (0.02, -0.140, T(0.150)), (0.10, -0.08, T(0.135)), (0.03, -0.11, T(0.130)),
                                  (-0.10, -0.140, T(0.140))], nhip=13)
    r.boi(m["bo_an"] - 3, m["dap_kinh"] - 3, [(-0.20, -0.135, T(0.150)), (-0.27, -0.125, T(0.145))], nhip=14, huong_cuoi=-60)
    r.rung("co_ngang", m["bo_an"], m["dap_kinh"] - 4, 24, 14)
    r.boi_dap_kinh(m["dap_kinh"] - 2, m["treo_dao"] - 4, -0.27, 0.10, -0.145, T(0.140), nhip=13)
    r.leo_doc(m["treo_dao"] - 3, m["cao_da"] + 4, [(0.075, -0.04, T(0.115)), (0.075, yc - 0.03, T(0.100)), *doc, (0.36, yc, deck), (0.420, 0.118, deck)],
              nhip=7, huong_cuoi=-28)
    r.cao_da(m["cao_da"] + 4, m["ban_tuong"] + 24, nhip=10)
    f = m["ban_tuong"] + 28
    r.den("co_ngang", f, f + 10, -38)
    r.den("mi", f, f + 10, 0.4)
    r.rung("co_doc", f, m["khong_phai"] + 24, 7, 26)
    r.den("co_ngang", m["khong_phai"] + 22, m["khong_phai"] + 32, 0)
    r.cao_da(m["khong_phai"] + 30, m["neu_khong"] - 4, nhip=12, manh=0.9)
    r.ha_mieng_tho(m["mang_trung"] + 10, m["neu_khong"] + 30)
    r.cao_da(m["neu_khong"] + 4, m["lap_khay"] - 6, nhip=9)
    r.den("mi", m["neu_khong"], m["neu_khong"] + 10, 0.55)
    # 15. watches the box arrive
    f = m["lap_khay"] - 2
    r.thu_chan(f, f + 12)
    r.quay(f + 2, f + 26, -30)
    r.den("x", f + 2, f + 26, 0.415)
    r.den("y", f + 2, f + 26, 0.125)
    r.rung("co_ngang", f + 24, m["rua_cai_bo"] - 6, 22, 46)
    r.rung("co_doc", f + 30, m["rua_cai_bo"] - 6, 9, 34)
    r.den("co", f + 24, f + 40, 1.3)
    # 16. backs onto the sand, digs, lays, fills in
    f = m["rua_cai_bo"] - 2
    to = (X_HO, -0.108, deck + 0.001)
    r.den("co", f, f + 10, 1.0)
    r.quay(f, f + 16, 90)
    r.den("x", f + 4, m["dao_ho"], to[0])
    r.den("y", f + 10, m["dao_ho"], to[1])
    r.den("z", f + 10, m["dao_ho"], to[2])
    for name, phase in (("tt", 0), ("tp", 0.5), ("st", 0.5), ("sp", 0)):
        r.rung(f"{name}_quet", f, m["dao_ho"], 28, 9, phase)
    eggs = [m["de_tung"] + 3 + i * 8 for i in range(5)]
    r.dao_ho_de_trung(m["dao_ho"] + 1, m["de_tung"], eggs[-1] + 8, eggs)
    r.lap_cat(m["lap_cat"], m["lap_cat"] + 50)
    f = m["o_trung"]
    r.den("co_ngang", f, f + 14, -34)
    r.den("co", f, f + 14, 1.3)
    r.rung("co_doc", f + 6, m["anh_rua"] - 2, 6, 24)
    r.den("co_ngang", m["anh_rua"] - 2, m["anh_rua"] + 10, 0)
    # 17. back on the bank, a cuttlebone lands beside her
    f = m["anh_rua"] + 6
    r.bo(f, m["dinh_treu"] + 10, [(0.425, -0.03, deck + 0.001), (0.400, 0.050, deck), (0.395, 0.098, deck)], nhip=11, huong_cuoi=60)
    r.quay(m["dinh_treu"] + 10, m["tha_vach"] - 4, -20)
    r.rung("co_ngang", m["dinh_treu"] + 14, m["boi_bo"] - 4, 18, 48)
    f = m["boi_bo"] + 14
    r.den("co", f, f + 8, 1.35)
    r.den("co_doc", f, f + 8, -20)
    r.den("mieng", f + 2, f + 8, 10)
    r.rung("mieng", f + 8, CAT_VAI_HOM - 1, 9, 7, vao=2)

    # 18. days later: stretched out in the light
    c = CAT_VAI_HOM
    den_ve_dau(r, c)
    r.dat_vi_tri(c, (0.400, 0.100, deck), -22)
    r.duoi_chan_phoi_nang(c + 40, c + 78)
    r.den("co", c, c + 10, 1.25)
    r.rung("co_ngang", c + 6, c + 60, 14, 38)
    r.rung("co_doc", c + 78, CAT_LOOP - 1, 5, 52)
    r.rung("co_ngang", c + 78, CAT_LOOP - 1, 8, 74)
    for name, phase in (("st", 0), ("sp", 0.5)):
        r.rung(f"{name}_nhac", c + 76, CAT_LOOP - 1, 8, 32, phase)
    return r, eggs


def rua_duc_tiep(r, cai, b, dao1, dao2):
    """Second half of the male's part; needs her position for the climb."""
    m = M
    trong, deck2 = (*b.inner_x, *b.inner_y), dao2.mat_bai + r.dung
    f = m["treo_tot"] - 1
    r.treo_de_lung(f, m["nam_de"] + 2, cai)
    r.den("co", m["nam_de"], m["nam_de"] + 14, 1.35)
    r.den("co_doc", m["nam_de"], m["nam_de"] + 14, 16)
    r.den("mi", m["nam_de"] + 20, m["nam_de"] + 40, 0.5)
    r.rung("co_ngang", m["nam_de"] + 10, m["dung_dao2"] - 4, 13, 54)
    r.rung("nghieng", m["nam_de"] + 4, m["dung_dao2"] - 4, 2.0, 30)
    for name, phase in (("tt", 0), ("tp", 0.5)):
        r.rung(f"{name}_nhac", m["nam_de"] + 10, m["dung_dao2"] - 4, 9, 26, phase)
    f = m["can_duoi"] - 4
    r.den("co_doc", f, f + 6, -34)
    r.den("mieng", f, f + 5, 22)
    r.den("mieng", f + 6, f + 9, 0)
    r.den("co_doc", f + 9, f + 16, 0)
    # 12. his own island
    f = m["dung_dao2"] + 2
    r.thu_chan(f, f + 8)
    r.quay(f, f + 9, -145)
    r.nhay_xuong_nuoc(f + 8, f + 22, (0.130, -0.095, T(0.140)), cao=0.05)
    gon_song(0.130, -0.095, T(NUOC), f + 19, manh=0.9, trong=trong)
    r.boi(f + 24, m["khuc_lua"] + 12, [(0.02, -0.115, T(0.150)), (-0.12, -0.120, T(0.150)), (-0.22, -0.075, T(0.135))], nhip=10, manh=1.1)
    yc = dao2.goc[1]
    doc = [(x, yc, dao2.do_cao(x) + r.dung + 0.003) for x in np.linspace(dao2.x_chan, dao2.x_mep, 6)]
    nam = (-0.420, 0.098, deck2)
    # the ramp faces the driftwood, so he comes round its foot from the front
    r.boi(m["khuc_lua"] + 13, m["khuc_lua"] + 34, [(-0.205, 0.010, T(0.130)), (-0.180, yc - 0.02, T(0.165))], nhip=10, huong_cuoi=180)
    r.leo_doc(m["khuc_lua"] + 35, m["goc_rieng"] + 14, [*doc[2:], (-0.350, yc, deck2), nam], nhip=9, huong_cuoi=205)
    r.duoi_chan_phoi_nang(m["goc_rieng"] + 18, m["goc_rieng"] + 40)
    r.rung("co_ngang", m["goc_rieng"] + 40, CAT_VAI_TUAN - 1, 9, 50)

    # weeks later he is asleep on it, then goes looking for trouble
    c = CAT_VAI_TUAN
    den_ve_dau(r, c)
    r.dat_vi_tri(c, nam, 215)
    r.duoi_chan_phoi_nang(c, c + 1)
    f = m["anh_rua"] - 22
    r.rung("co_doc", c + 10, f, 4, 60)
    r.rung("co_ngang", c + 10, f, 10, 84)
    r.thu_chan(f, f + 8)
    r.quay(f, f + 12, 300)
    r.nhay_xuong_nuoc(f + 13, f + 27, (-0.300, -0.095, T(0.140)), cao=0.05)
    gon_song(-0.300, -0.095, T(NUOC), f + 24, manh=0.9, trong=trong)
    r.boi(f + 30, m["dinh_treu"], [(-0.20, -0.135, T(0.140)), (-0.10, -0.140, T(0.150)), (-0.03, -0.130, T(0.150)), (-0.10, -0.120, T(0.140)),
                                   (-0.16, -0.135, T(0.145)), (-0.075, -0.140, T(0.150))], nhip=12, huong_cuoi=10)
    r.boi(m["dinh_treu"] + 1, m["tha_vach"] + 6, [(-0.045, -0.138, T(0.150)), (-0.060, -0.135, T(0.150))], nhip=16, manh=0.7, huong_cuoi=5)
    f = m["tach_rieng"] - 2
    r.boi_cung_thanh(f, f + 14, f + 50, (0.004, -0.135, T(0.150)))
    r._dap_chan(f + 20, f + 58, 22, 0.6)
    r.boi(f + 58, CAT_VAI_HOM - 1, [(-0.09, -0.125, T(0.145)), (-0.20, -0.115, T(0.145))], nhip=16, manh=0.8)

    c = CAT_VAI_HOM
    den_ve_dau(r, c)
    r.dat_vi_tri(c, nam, 215)
    r.duoi_chan_phoi_nang(c, c + 1)
    r.rung("co_ngang", c + 4, CAT_LOOP - 1, 12, 66)
    r.rung("co_doc", c + 4, CAT_LOOP - 1, 5, 48)

    # loop: back above the basin, exactly as in frame 1
    den_ve_dau(r, CAT_LOOP)
    r.dat_vi_tri(CAT_LOOP, (LX - 0.006, 0.012, T(0.350)), -74)
    r.a["nga"][CAT_LOOP:], r.a["co"][CAT_LOOP:], r.a["mieng"][CAT_LOOP:] = 14, 1.25, 16
    r._dap_chan(CAT_LOOP, TONG, 8, 1.0)
    r.rung("z", CAT_LOOP, TONG, 0.010, 17)


def thuc_an(r):
    """Floating pellets: two get eaten, the rest and the droppings sink."""
    m = M
    f, z = m["rua_an"], T(NUOC) + 0.002
    eat = {0: f + 26, 1: f + 38}
    spots = [None, None, (-0.17, 0.02, z), (0.02, 0.05, z), (-0.10, -0.15, z)]
    for i, ob in enumerate(build_vien([(0, 0, z)] * 5)):
        ob["role"], land = "prop", f - 14 + i * 5
        start = np.array(r.vi_tri_mieng(eat[i])) if i in eat else np.array(spots[i])
        start[2] = z
        pos = np.repeat(start[None], TONG + 1, 0)
        t = np.arange(land - 12, land + 1)
        pos[t, 2] = z + 0.45 * (1 - ((t - land + 12) / 12) ** 2)
        ob["appear_frame"] = land - 12
        size = np.ones(TONG + 1) * 0.8
        size[:land - 12] = 0
        if i in eat:
            for k in range(6):
                pos[eat[i] - 3 + k] = start + (np.array(r.vi_tri_mieng(eat[i] - 3 + k)) - start) * min(1, (k + 1) / 4)
            pos[eat[i] + 3:] = pos[eat[i] + 2]
            size[eat[i]:eat[i] + 3], size[eat[i] + 3:] = (0.6, 0.4, 0.2), 0
        else:
            end = m["tao_dong"] + 20
            sink = np.arange(m["thai_ban"], TONG + 1)
            pos[sink, 2] = z - (NUOC - NEN - 0.004) * np.clip((sink - m["thai_ban"]) / 70, 0, 1) ** 1.3
            size[end:end + 20], size[end + 20:] = np.linspace(0.8, 0, 20), 0
        ghi_mang(ob, "location", pos[1:])
        ghi_mang(ob, "scale", np.repeat(size[1:, None], 3, 1))
    # droppings
    for i in range(4):
        t0 = m["thai_ban"] + 4 + i * 9
        c = math.radians(r.kenh("huong")[t0])
        x, y, h = r.vi_tri(t0)
        x, y = x - math.cos(c) * 0.075, y - math.sin(c) * 0.075
        ob = ellipsoid("chat_thai", (0.0085, 0.0045, 0.0042), (x, y, h), toon("#7A5230"), rot=(0, 0, i), thickness=0.0022)
        for fr, size in ((1, 0), (t0 - 1, 0), (t0, 1), (m["tao_dong"] + 24, 1), (m["tao_dong"] + 44, 0)):
            key(ob, "scale", fr, (size,) * 3)
        for k in range(7):
            key(ob, "location", t0 + k * 8, (x + 0.006 * math.sin(k + i), y, h + (T(NEN + 0.006) - h) * (k / 6) ** 1.2))


def thuc_an_bo(c):
    """Weeks later: food she ignores."""
    for i, ob in enumerate(build_vien([(-0.205 + 0.045 * i, -0.075 - 0.02 * (i % 2), T(NUOC) + 0.002) for i in range(4)])):
        ob.name = f"vien_bo_{i}"
        for fr, size in ((1, 0), (CAT_VAI_TUAN - 1, 0), (CAT_VAI_TUAN, 0.8), (M["treo_dao"], 0.8), (M["treo_dao"] + 20, 0)):
            key(ob, "scale", fr, (size,) * 3)


# ------------------------------------------------------------------------------------- camera
def noi_muot(frames, values, at):
    """Monotone cubic interpolation: no stop at the keys, no overshoot."""
    x, y = np.asarray(frames, float), np.asarray(values, float)
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    s = np.zeros_like(y)
    for i in range(1, len(y) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            s[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = np.clip(np.searchsorted(x, at, "right") - 1, 0, len(h) - 1)
    t = (at - x[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * s[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * s[i + 1])


def ke_hoach_bay(b):
    """Four flights. Key = (frame, pose from a preset, follow male, follow female)."""
    m = M

    def g(pose, x=None, y=None, z=None, az=None, el=None, d=None):
        t, a, e, dist = pose
        t = Vector((t.x if x is None else x, t.y if y is None else y, t.z if z is None else T(z)))
        return (t, a if az is None else az, e if el is None else el, dist if d is None else d)

    wide, cheo, trai = goc_toan_canh(b), goc_cheo(b), goc_cheo(b, "trai")
    gan, low, top = goc_cheo(b, gan=True), goc_can_mat_cat(b), goc_tu_tren(b)
    bon = g(cheo, x=LX, y=0.0, z=0.10)
    mo_dau = g(bon, z=0.10, az=-20, el=22, d=0.36)
    lavabo = [
        (1, mo_dau, 1.0, 0), (9, g(bon, az=-19, el=32, d=0.37), 1.0, 0), (17, g(bon, z=0.08, az=-12, el=56, d=0.52), 0.75, 0), (32, g(bon, z=0.08, az=2, el=60, d=0.72), 0.35, 0),
        (60, g(bon, z=0.08, az=-12, el=54, d=0.66), 0.45, 0), (m["xa_nuoc"] + 4, g(bon, z=0.10, az=4, el=47, d=0.80), 0.35, 0), (m["xa_nuoc"] + 32, g(bon, az=20, el=46, d=0.68), 0.50, 0),
        (m["moi_dau"] + 20, g(bon, az=2, el=48, d=0.78), 0.30, 0), (m["moi_dau"] + 70, g(bon, az=-22, el=46, d=0.74), 0.35, 0),
        (m["nhung_chi"] + 10, g(bon, az=-6, el=46, d=0.70), 0.45, 0), (m["cung"] - 8, g(bon, az=10, el=46, d=0.56), 0.75, 0),
        (m["dung_thanh"] + 18, g(bon, az=20, el=45, d=0.46), 0.85, 0), (CAT_DOI_BE - 1, g(bon, az=4, el=48, d=0.51), 0.80, 0)]
    be_lon = [
        (CAT_DOI_BE, wide, 0.0, 0), (CAT_DOI_BE + 34, g(wide, az=4, el=15, d=3.3), 0.10, 0), (m["do_nuoc"] + 20, g(wide, z=0.20, az=12, el=12, d=2.0), 0.35, 0),
        (m["lat_ngua"] - 4, g(low, z=0.14, az=8, el=8, d=0.95), 0.80, 0), (m["xoay_nguoi"] + 8, g(low, z=0.14, az=-8, el=9, d=0.86), 0.80, 0),
        (m["co_be_boi"] + 22, g(low, z=0.16, az=-15, el=10, d=1.40), 0.50, 0), (m["vua_phong"] + 24, g(cheo, x=0.05, z=0.18, az=4, el=11, d=1.75), 0.35, 0),
        (m["moi_nhu"], g(gan, x=0.18, z=0.14, az=22, el=9, d=1.12), 0.65, 0), (m["bam_mai"] + 14, g(gan, x=0.20, z=0.15, az=14, el=6, d=0.74), 0.75, 0),
        (m["truot_tuot"] + 12, g(gan, x=0.20, z=0.12, az=4, el=8, d=0.64), 0.75, 0), (m["rua_nuoc"] + 34, g(gan, x=0.20, z=0.22, az=-9, el=4, d=0.62), 0.75, 0),
        (m["kiet_suc"], g(gan, x=0.20, z=0.22, az=12, el=3, d=0.70), 0.70, 0),
        (m["xay_dao"] + 20, g(cheo, x=0.22, z=0.30, az=20, el=13, d=1.85), 0.25, 0), (m["kep_den"] - 10, g(cheo, x=0.30, z=0.36, az=14, el=12, d=1.70), 0.25, 0),
        (m["den_uvb"], g(cheo, x=0.36, y=0.05, z=0.47, az=6, el=9, d=1.55), 0.10, 0), (m["am_len"] + 6, g(cheo, x=0.40, y=0.08, z=0.32, az=-4, el=10, d=1.00), 0.45, 0),
        (m["duoi_thang"] + 24, g(cheo, x=0.38, y=0.09, z=0.28, az=-26, el=11, d=0.62), 0.50, 0), (m["the_la_nghi"] + 10, g(cheo, x=0.38, y=0.09, z=0.29, az=-10, el=12, d=0.70), 0.50, 0),
        (m["rua_an"] + 14, g(low, x=0.08, z=0.20, az=4, el=10, d=1.10), 0.65, 0), (m["thai_ban"] + 4, g(low, x=-0.02, z=0.15, az=16, el=8, d=0.88), 0.70, 0),
        (m["hai_ngay"] + 10, g(low, x=-0.02, z=0.18, az=4, el=10, d=1.65), 0.30, 0), (m["nuoc_duc"] + 14, g(low, x=-0.04, z=0.18, az=-10, el=10, d=1.70), 0.25, 0),
        (m["boc_mui"] + 14, g(low, x=-0.04, z=0.21, az=2, el=4, d=0.95), 0.60, 0),
        (m["lap_loc"] + 26, g(trai, x=-0.36, z=0.30, az=-24, el=13, d=1.75), 0.20, 0), (m["tao_dong"] + 4, g(trai, x=-0.32, z=0.22, az=-18, el=11, d=1.35), 0.30, 0),
        (m["to_hon"] + 2, g(low, x=0.00, y=-0.14, z=0.10, az=-4, el=9, d=0.86), 0.45, 0), (m["to_hon"] + 34, g(low, x=0.02, y=-0.14, z=0.10, az=12, el=9, d=0.74), 0.50, 0),
        (m["nuoc_sach"] + 24, g(low, x=-0.02, z=0.17, az=2, el=10, d=1.45), 0.40, 0),
        (m["thay_no"] + 30, g(low, x=0.06, z=0.09, az=-6, el=19, d=0.80), 0.75, 0), (m["mua_them"] + 10, g(low, x=-0.10, z=0.22, az=2, el=10, d=1.55), 0.30, 0),
        (m["tha_cai"] + 18, g(low, x=-0.12, z=0.20, az=8, el=10, d=1.40), 0.35, 0.15), (m["cham_mat"] + 14, g(low, x=0.0, z=0.13, az=-4, el=8, d=0.82), 0.40, 0.40),
        (m["duoi_tay"] + 6, g(low, x=0.0, y=-0.07, z=0.13, az=24, el=9, d=0.66), 0.35, 0.35), (m["rung_mong"] + 40, g(low, x=0.0, y=-0.07, z=0.13, az=5, el=7, d=0.54), 0.40, 0.40),
        (m["trong_nhu"] + 24, g(low, x=0.0, y=-0.07, z=0.13, az=26, el=14, d=0.62), 0.35, 0.35), (m["that_ra"] + 46, g(low, x=0.0, y=-0.07, z=0.13, az=3, el=6, d=0.52), 0.40, 0.40),
        (m["tuong_hai"] + 26, g(cheo, x=0.10, z=0.18, az=2, el=10, d=1.35), 0.25, 0.25), (m["len_dao"] + 14, g(cheo, x=0.32, y=0.08, z=0.27, az=12, el=11, d=1.05), 0.25, 0.25),
        (m["nam_de"], g(cheo, x=0.40, y=0.09, z=0.30, az=-6, el=11, d=0.80), 0.25, 0.25), (m["sai_roi"], g(cheo, x=0.42, y=0.09, z=0.31, az=-24, el=13, d=0.64), 0.20, 0.25),
        (m["con_duoi"] + 10, g(cheo, x=0.42, y=0.09, z=0.30, az=0, el=11, d=0.56), 0.10, 0.45), (m["can_duoi"], g(cheo, x=0.41, y=0.09, z=0.30, az=4, el=12, d=0.66), 0.20, 0.30),
        (m["dung_dao2"] + 36, g(top, x=0.05, y=0.0, z=0.20, az=5, el=42, d=2.75), 0.05, 0.05), (m["khuc_lua"] + 30, g(top, x=0.0, y=0.02, z=0.20, az=-4, el=52, d=3.05), 0.0, 0.0),
        (m["hoa_binh"], g(top, x=0.0, y=0.02, z=0.22, az=6, el=46, d=2.95), 0.0, 0.0), (CAT_VAI_TUAN - 1, g(top, x=0.0, y=0.02, z=0.22, az=11, el=42, d=3.05), 0.0, 0.0)]
    vai_tuan = [
        (CAT_VAI_TUAN, g(low, x=-0.10, z=0.17, az=-8, el=9, d=1.40), 0, 0.35), (m["bo_an"] - 14, g(low, x=-0.05, z=0.16, az=8, el=8, d=1.05), 0, 0.65),
        (m["dap_kinh"], g(low, x=-0.10, z=0.15, az=16, el=7, d=0.85), 0, 0.75), (m["treo_dao"], g(cheo, x=0.10, z=0.18, az=6, el=9, d=1.05), 0, 0.65),
        (m["cao_da"] + 10, g(cheo, x=0.36, y=0.07, z=0.27, az=-12, el=10, d=0.84), 0, 0.45), (m["ban_tuong"] + 14, g(cheo, x=0.365, y=0.10, z=0.262, az=-46, el=9, d=0.40), 0, 0.06),
        (m["khong_phai"] + 12, g(cheo, x=0.39, y=0.08, z=0.28, az=-14, el=12, d=0.62), 0, 0.50), (m["mang_trung"] + 30, g(cheo, x=0.37, y=0.06, z=0.265, az=-38, el=10, d=0.52), 0, 0.30),
        (m["neu_khong"] + 40, g(cheo, x=0.38, y=0.07, z=0.27, az=-18, el=11, d=0.60), 0, 0.40), (m["lap_khay"] - 6, g(cheo, x=0.38, y=0.04, z=0.27, az=-28, el=12, d=0.80), 0, 0.40),
        (m["lap_khay"] + 34, g(cheo, x=0.40, y=-0.05, z=0.23, az=-20, el=13, d=1.28), 0, 0.20), (m["che_nhe"] - 14, g(cheo, x=0.42, y=-0.08, z=0.22, az=-6, el=12, d=1.05), 0, 0.20),
        (m["che_nhe"] + 26, g(cheo, x=0.42, y=-0.06, z=0.25, az=8, el=12, d=1.12), 0, 0.20), (m["rua_cai_bo"] - 8, g(cheo, x=0.38, y=-0.05, z=0.25, az=3, el=13, d=1.60), 0, 0.15),
        (m["dao_ho"] - 4, g(low, x=X_HO, y=-0.16, z=0.22, az=6, el=10, d=0.90), 0, 0.15), (m["dao_ho"] + 36, g(low, x=X_HO, y=-0.18, z=0.200, az=-6, el=9, d=0.62), 0, 0.10),
        (m["de_tung"] + 24, g(low, x=X_HO, y=-0.18, z=0.200, az=6, el=8, d=0.57), 0, 0.08), (m["lap_cat"] + 34, g(low, x=X_HO, y=-0.17, z=0.215, az=-8, el=10, d=0.66), 0, 0.15),
        (m["o_trung"] + 24, g(low, x=X_HO, y=-0.14, z=0.225, az=5, el=11, d=0.84), 0, 0.20),
        (m["anh_rua"] + 26, g(low, x=-0.04, z=0.21, az=-4, el=11, d=1.80), 0.20, 0), (m["dinh_treu"], g(low, x=0.04, z=0.21, az=6, el=10, d=1.55), 0.20, 0),
        (m["tha_vach"] + 20, g(low, x=0.10, z=0.24, az=12, el=11, d=1.85), 0.15, 0), (m["tach_rieng"] + 22, g(low, x=0.10, z=0.22, az=3, el=10, d=1.55), 0.15, 0.05),
        (m["boi_bo"] - 4, g(cheo, x=0.38, y=0.03, z=0.28, az=-6, el=11, d=1.15), 0, 0.40), (CAT_VAI_HOM - 1, g(cheo, x=0.42, y=0.05, z=0.28, az=6, el=11, d=0.84), 0, 0.50)]
    vai_hom = [
        (CAT_VAI_HOM, g(cheo, x=0.40, y=0.08, z=0.28, az=-22, el=11, d=0.72), 0, 0.55), (m["duoi_cuoi"] + 10, g(cheo, x=0.39, y=0.08, z=0.28, az=-6, el=11, d=0.62), 0, 0.50),
        (m["tu_mot"] - 10, g(cheo, x=0.30, y=0.05, z=0.28, az=8, el=12, d=1.00), 0, 0.35), (m["tu_mot"] + 60, g(cheo, x=0.05, y=0.0, z=0.27, az=10, el=14, d=2.35), 0, 0.05),
        (CAT_LOOP - 20, g(wide, az=2, el=16, d=3.95), 0, 0), (CAT_LOOP - 1, wide, 0, 0)]
    loop = [(CAT_LOOP, g(bon, z=0.16, az=-46, el=30, d=1.45), 0.15, 0), (TONG, mo_dau, 1.0, 0)]
    return [lavabo, be_lon, vai_tuan, vai_hom, loop]


def duong_bay(plans, duc, cai):
    """Per-frame (target, azimuth, elevation, distance) over all flights."""
    def head(r):
        h = np.array([r.vi_tri_dau(f) for f in range(1, TONG + 1)])
        k = np.exp(-0.5 * (np.arange(-24, 25) / 8) ** 2)
        k /= k.sum()
        for plan in plans:                                  # never smooth across a cut
            a, z = plan[0][0] - 1, plan[-1][0]
            raw = h[a:z].copy()
            h[a:z] = np.stack([np.convolve(np.pad(raw[:, i], 24, "edge"), k, "valid") for i in range(3)], 1)
            if a == 0:                                      # the hook: stay glued to the fall, relax after it
                near = np.stack([np.convolve(np.pad(raw[:, i], 2, "edge"), (0.1, 0.2, 0.4, 0.2, 0.1), "valid") for i in range(3)], 1)
                u = np.clip((np.arange(z) - 14) / 26, 0, 1)[:, None]
                h[a:z] = near + (h[a:z] - near) * u * u * (3 - 2 * u)
        return h

    hd, hc = head(duc), head(cai)
    target, rest = np.zeros((TONG, 3)), np.zeros((TONG, 3))
    for plan in plans:
        keys = [p[0] for p in plan]
        assert keys == sorted(set(keys)), f"camera keys out of order: {keys}"
        at = np.arange(keys[0], keys[-1] + 1)
        col = lambda f: noi_muot(keys, [f(p) for p in plan], at)
        base = np.stack([col(lambda p, i=i: p[1][0][i]) for i in range(3)], 1)
        wd, wc = col(lambda p: p[2])[:, None], col(lambda p: p[3])[:, None]
        s = slice(keys[0] - 1, keys[-1])
        target[s] = base * (1 - wd - wc) + wd * hd[s] + wc * hc[s]
        drift = 1.5 * np.sin((at - keys[0]) / 44) * np.minimum(1, (keys[-1] - at) / 40)
        rest[s] = np.stack([col(lambda p: p[1][1]) + drift, col(lambda p: p[1][2]), col(lambda p: p[1][3])], 1)
    return target, rest[:, 0], rest[:, 1], rest[:, 2]


def chieu_man_hinh(pose, points):
    """World point per frame -> 1080x1920 pixels (same lens and shift as CameraRig)."""
    target, az, el, dist = pose
    a, e = np.radians(az), np.radians(el)
    back = np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], 1)
    right = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    up = np.cross(back, right)
    rel = points - (target + back * dist[:, None])
    scale = 45 / 36 * 1920 / -(rel * back).sum(1)
    return np.stack([540 + (rel * right).sum(1) * scale, 960 - (rel * up).sum(1) * scale - 0.05 * 1920], 1)


def build():
    scene = init_scene(TONG)
    sun, bg = build_room(scene)
    tank, b = build_terrarium((0.0, 0.0), TOP_Z, water_level=NUOC, substrate_depth=NEN, size=(1.20, 0.52, 0.48))
    nuoc_be(next(o for o in tank.children if o.name.startswith("water")))
    lav, dao1, dao2, khay = dao_dien(b)
    anh_sang(sun, bg)

    duc, _, _ = rua_duc(b, dao1, dao2)
    cai, eggs = rua_cai(b, dao1)
    rua_duc_tiep(duc, cai, b, dao1, dao2)
    for r, spans in ((duc, ((CAT_DOI_BE + 36, CAT_VAI_TUAN - 1), (CAT_VAI_TUAN, CAT_VAI_HOM - 1), (CAT_VAI_HOM, CAT_LOOP - 1))),
                     (cai, ((M["tha_cai"] + 8, CAT_VAI_TUAN - 1), (CAT_VAI_TUAN, CAT_VAI_HOM - 1), (CAT_VAI_HOM, TONG)))):
        for a, z in spans:
            left = r.giu_trong(a, z, b, ho=0.007)
            assert left < 0.004, f"{r.ten} f{a}-f{z}: {left * 1000:.1f} mm still in the glass"
    thuc_an(duc)
    thuc_an_bo(cai)
    khay.trung(eggs, (X_HO, -0.190, khay.mat_cat + 0.018))
    hat_vang(X_HO, -0.185, khay.mat_cat + 0.004, M["dao_ho"] + 6, M["de_tung"] - 4)
    hat_vang(X_HO, -0.185, khay.mat_cat + 0.004, M["lap_cat"] + 2, M["lap_cat"] + 40)
    duc.root["khung_can"] = [1, M["dung_dao2"] - 2, M["goc_rieng"], CAT_VAI_TUAN - 1, M["anh_rua"] + 20, M["tach_rieng"] + 30, CAT_LOOP - 30, TONG]
    # close-up of her scraping feet: the head may leave the picture for a moment
    cai.root["khung_can"] = [M["cham_mat"], M["cao_da"] + 12, M["khong_phai"] + 12, M["anh_rua"] - 2, M["boi_bo"], CAT_LOOP - 1]
    duc.ghi()
    cai.ghi()

    rig = CameraRig(scene)
    plans = ke_hoach_bay(b)
    pose = duong_bay(plans, duc, cai)
    starts = {p[0][0] for p in plans[1:]}
    for i in range(TONG):
        put = rig.cut_to if i + 1 in starts else rig.set
        put(i + 1, tuple(pose[0][i]), float(pose[1][i]), float(pose[2][i]), float(pose[3][i]))
    scene["establishing_frames"] = [CAT_LOOP - 8, CAT_LOOP - 1]

    heads = {n: np.array([r.vi_tri_dau(f) for f in range(1, TONG + 1)]) for n, r in (("duc", duc), ("cai", cai))}
    deck = dao1.mat_bai
    fixed = {"canh_tren": (0.0, -0.26, T(0.48)), "den_nong": (0.368, 0.118, T(0.66)), "den_uvb": (0.484, 0.118, T(0.66)), "mat_nuoc": (-0.20, -0.15, T(NUOC)),
             "da": (0.0, -0.20, T(0.07)), "bai": (0.42, 0.06, deck), "cat": (0.32, -0.232, T(0.13)), "chan_sau": (0.385, 0.06, deck)}
    out = {n: chieu_man_hinh(pose, h) for n, h in heads.items()}
    out.update({k: chieu_man_hinh(pose, np.repeat(np.array(v)[None], TONG, 0)) for k, v in fixed.items()})
    path = ROOT / "bo_nho_dem" / "tap01_toa_do.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({k: np.round(v, 1).tolist() for k, v in out.items()}), encoding="utf-8")

    # the flights must never rest
    a, e = np.radians(pose[1]), np.radians(pose[2])
    eye = pose[0] + np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], 1) * pose[3][:, None]
    speed = np.linalg.norm(np.diff(eye, axis=0), axis=1) * 30
    run = still = 0
    for v in speed:
        run = run + 1 if v < 0.03 else 0
        still = max(still, run)
    print(f"CAMERA: {len(plans)} flights, longest stretch under 3 cm/s: {still} frames")
    assert still <= 30, "camera rests for more than a second"
    print("CANH:", " ".join(f"{i}:{a}-{z}" for i, (a, z) in enumerate(CANH, 1)))


if __name__ == "__main__":
    build()
    save_blend(ROOT / "bo_nho_dem" / "tap01_rua.blend")
