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
from loi.dien_xuat_thu import bieu_cam, giat_minh  # noqa: E402
from loi.khong_gian_be import KhongGianBe, _trai  # noqa: E402
from loi.hinh_khoi import ellipsoid  # noqa: E402
from loi.may_quay import CameraRig, goc_can_mat_cat, goc_can_thu, goc_cheo, goc_toan_canh, goc_tu_tren  # noqa: E402
from loi.vat_lieu_toon import lin, toon  # noqa: E402
from moc_thoi_gian import CANH, M, TONG  # noqa: E402
from vat_the.bai_phoi_nang import BaiPhoiNang  # noqa: E402
from vat_the.canh_tay import CanhTay  # noqa: E402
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
HUONG_MO = -58                               # heading of the first and the last frame
CHANS_TEN = ("tt", "tp", "st", "sp")
DA_CUOI = [(-0.480, -0.190, 0.040), (-0.365, -0.192, 0.037), (-0.245, -0.190, 0.039), (-0.125, -0.192, 0.037), (0.000, -0.190, 0.038),
           (0.125, -0.192, 0.037), (0.225, -0.190, 0.033), (-0.150, 0.192, 0.036), (0.045, 0.194, 0.035)]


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
    uvb.bat(m["den_uvb"] + 8, m["den_uvb"] + 22, 0.14)

    loc = MayLoc(b, vong_day=False)
    add_prop(loc.root, m["lap_loc"] + 6, "drop_bounce", height=0.45, duration=18)
    loc.chay(T(NUOC), m["lap_loc"] + 26)
    for i in range(14):                         # rings where the stream lands
        gon_song(loc.mieng_xa[0] + 0.012, loc.mieng_xa[1], T(NUOC), m["lap_loc"] + 28 + i * 17, manh=0.55, vong=2, giot=3 if i < 3 else 0,
                 trong=(*b.inner_x, *b.inner_y))
    for i, ob in enumerate(build_da_cuoi([(x, y, b.floor_z, r) for x, y, r in DA_CUOI])):
        ob["solid"] = True
        add_prop(ob, m["rai_da"] + 2 + i * 5, "drop_bounce", height=0.55, duration=15)

    dao2 = BaiPhoiNang(b, "trai")
    add_prop(dao2.root, m["dung_dao2"] + 8, "drop_bounce", height=0.70, duration=18)
    nho = DenSuoi(b, -0.440, 0.118, dao2.mat_bai, ten="den_nho", ban_kinh=0.100)
    add_prop(nho.root, m["dung_dao2"] + 34, "drop_bounce", height=0.42, duration=16)
    nho.bat(m["dung_dao2"] + 54, m["dung_dao2"] + 70)
    lua = build_khuc_lua(-0.030, 0.062, b.floor_z)
    add_prop(lua, m["khuc_lua"] + 2, "drop_bounce", height=0.62, duration=18)

    # flush against the bank: same deck height, sides lined up with the top of the ramp and the deck end
    khay = KhayCat(dao1.x_mep - 0.016, dao1.x_phai, -0.228, dao1.y0 + 0.001, dao1.mat_bai, X_HO)
    khay.dao((m["dao_ho"] + 2, 0.0), (m["dao_ho"] + 16, 0.22), (m["dao_ho"] + 30, 0.55), (m["dao_ho"] + 52, 1.0), (m["lap_cat"] + 2, 1.0),
             (m["lap_cat"] + 20, 0.42), (m["lap_cat"] + 36, 0.0))
    khay.vun((m["lap_cat"] + 10, 0.0), (m["lap_cat"] + 32, 1.0), (m["lap_cat"] + 52, 0.12))
    khay.mai_che.parent = None
    khay.mai_che.location = (khay.root.location.x, dao1.y0 - 0.051, dao1.mat_bai)
    add_prop(khay.root, m["lap_khay"] + 8, "truot_khop", duration=22, offset=(0.0, 0.0, 0.55))
    add_prop(khay.mai_che, m["che_nhe"], "truot_khop", duration=18, offset=(0.0, 0.0, 0.40))

    vach = build_vach_ngan(b, X_VACH)
    add_prop(vach, m["tha_vach"] - 2, "truot_khop", duration=24, offset=(0.0, 0.0, 0.55))
    muc = build_mai_muc(0.450, 0.014, dao1.mat_bai)
    add_prop(muc, m["boi_bo"] + 2, "drop_bounce", height=0.38, duration=12)
    for fr, size in ((CAT_VAI_HOM - 1, 1.0), (CAT_VAI_HOM, 0.0)):      # days later it is eaten up
        key(muc, "scale", fr, (size,) * 3)
    for ob in (dao1.root, dao2.root, lua, khay.root, khay.mai_che, vach):
        ob["solid"] = True
    return lav, dao1, dao2, khay


def khong_gian(b, dao1, dao2, khay):
    """Every floor, ramp, deck, sand surface and water level of the film."""
    m, kg = M, KhongGianBe(b)
    kg.dang_ky_mat("day", *b.inner_x, *b.inner_y, b.floor_z, tu_frame=CAT_DOI_BE)
    kg.dang_ky_mat("nuoc", *b.inner_x, *b.inner_y, T(NEN + (NUOC - NEN) * 0.22), den_frame=m["do_nuoc"] - 1)
    kg.dang_ky_mat("nuoc", *b.inner_x, *b.inner_y, T(NUOC), tu_frame=m["do_nuoc"])
    bowl = (LX - 0.15, LX + 0.15, -0.11, 0.11)
    for a, z in ((1, CAT_DOI_BE - 1), (CAT_LOOP, TONG)):
        kg.dang_ky_mat("day_lavabo", *bowl, T(SAN), tu_frame=a, den_frame=z)
    kg.dang_ky_mat("nuoc_lavabo", *bowl, T(0.062), den_frame=m["xa_nuoc"] - 1)
    kg.dang_ky_mat("nuoc_lavabo", *bowl, T(0.105), tu_frame=m["xa_nuoc"], den_frame=CAT_DOI_BE - 1)
    kg.dang_ky_mat("nuoc_lavabo", *bowl, T(0.062), tu_frame=CAT_LOOP)
    for name, dao, since in (("1", dao1, m["xay_dao"] + 4), ("2", dao2, m["dung_dao2"] + 8)):
        kg.dang_ky_mat("doc" + name, dao.x_chan, dao.x_mep, dao.y0, dao.y1, lambda x, y, d=dao: d.do_cao(x) + 0.005, tu_frame=since,
                       vat=dao.root)
        kg.dang_ky_mat("dao" + name, dao.x_mep, dao.x_phai, dao.y0, dao.y1, dao.mat_bai, tu_frame=since, vat=dao.root)
    kg.dang_ky_mat("cat", dao1.x_mep - 0.016, dao1.x_phai, -0.228, dao1.y0 + 0.001, khay.mat_cat + 0.003, tu_frame=m["lap_khay"] + 8, vat=khay.root)
    # driftwood: foot, trunk, root and front branch each get a box of their own
    for name, x0, x1, y0, y1, z0, z1 in (("goc", -0.19, -0.08, -0.074, 0.02, NEN, 0.098), ("than", -0.16, 0.02, -0.066, 0.16, 0.098, 0.34),
                                         ("re", -0.05, 0.07, 0.06, 0.19, NEN, 0.13), ("nhanh", -0.02, 0.06, -0.022, 0.10, 0.19, 0.31)):
        kg.dang_ky_vat_can("khuc_lua_" + name, x0, x1, y0, y1, T(z0), T(z1), tu_frame=m["khuc_lua"] + 4, den_frame=CAT_LOOP - 1, day="y-")
    for i, (x, y, r) in enumerate(DA_CUOI):
        kg.dang_ky_vat_can(f"da_cuoi_{i}", x - r, x + r, y - r, y + r, b.floor_z, b.floor_z + 1.4 * r, tu_frame=m["rai_da"] + 4,
                           den_frame=CAT_LOOP - 1, day="z+")
    return kg


BO_1, BO_2 = ("doc1", "dao1", "cat"), ("doc2", "dao2")
BANKS = {"rua_duc": [(BO_1, M["co_doc_nham"] - 5, M["rua_an"] + 2), (BO_1, M["len_dao"] - 13, M["treo_tot"] - 2),
                     (BO_2, M["khuc_lua"] + 35, M["anh_rua"] - 10), (BO_2, CAT_VAI_HOM, CAT_LOOP - 1)],
         "rua_cai": [(BO_1, M["tuong_hai"] + 27, CAT_VAI_TUAN - 1), (BO_1, M["treo_dao"] - 3, TONG)]}


def bam_bo(kg, duc, cai):
    """Every stretch spent on a bank or the sand: height and tilt come from the surface."""
    m, cuts = M, (CAT_VAI_TUAN, CAT_VAI_HOM, CAT_LOOP)
    duc.cham, cai.cham = set(), set()
    for r, names, a, z in (
            (duc, BO_1, m["co_doc_nham"] - 5, m["rua_an"] + 2), (duc, BO_1, m["len_dao"] - 13, duc.nhun[0] - 1),
            (duc, BO_2, m["khuc_lua"] + 26, CAT_VAI_TUAN - 1), (duc, BO_2, CAT_VAI_TUAN, m["anh_rua"] - 10), (duc, BO_2, CAT_VAI_HOM, CAT_LOOP - 1),
            (cai, BO_1, m["tuong_hai"] + 27, CAT_VAI_TUAN - 1), (cai, BO_1, m["treo_dao"] - 3, CAT_VAI_HOM - 1), (cai, BO_1, CAT_VAI_HOM, TONG)):
        r.cham |= kg.bam_mat(r, names, a, z, vao=0 if a in cuts else 8, ra=0 if z + 1 in cuts or z == TONG else 8)


def ngoai_doc(kg, r, f0, f1, b):
    """Swimmers never cut through a ramp or deck: lift a little, or pass in front of the bank."""
    for names, x_from, x_to, since in ((BO_1, 0.135, 0.60, M["xay_dao"] + 4), (BO_2, -0.60, -0.135, M["dung_dao2"] + 8)):
        a = max(f0, since)
        if a >= f1:
            continue
        p = r._diem_bao(a, f1)
        over = (p[:, :, 0] > x_from) & (p[:, :, 0] < x_to) & (p[:, :, 1] > 0.0)
        top = np.full(over.shape, -9.0)
        for m in kg.mat:
            if m["ten"] in names[:2]:
                on = (p[:, :, 0] >= m["x0"]) & (p[:, :, 0] <= m["x1"]) & (p[:, :, 1] >= m["y0"])
                top = np.where(on, m["a"] * p[:, :, 0] + m["c"], top)
        depth = np.where(over, top + 0.004 - p[:, :, 2], 0).max(1)
        walking = np.zeros(len(depth), bool)
        for n2, s, z in BANKS[r.ten]:
            walking[max(0, s - a - 6):max(0, z - a + 12)] = True
        side = np.where((depth > 0.002) & ~walking, np.where(over, p[:, :, 1] + 0.008, 0).max(1), 0)
        if side.max() > 0:
            _trai(r.a["y"], a, f1, side, -1)


def khoang(frames):
    """Sorted {frame: state} -> [[first, last, state], ...]."""
    out = []
    for f, s in sorted(frames.items()):
        if out and out[-1][2] == s and out[-1][1] == f - 1:
            out[-1][1] = f
        else:
            out.append([f, f, s])
    return out


def trang_thai(kg, duc, cai):
    """Say what each turtle is doing on every frame, for gate 6."""
    m = M

    def water(f):
        if f < CAT_DOI_BE or f >= CAT_LOOP:
            return T(0.105) if m["xa_nuoc"] <= f < CAT_DOI_BE else T(0.062)
        return T(NEN + (NUOC - NEN) * 0.22) if f < m["do_nuoc"] else T(NUOC)

    jumps = {duc: [(m["rua_an"] + 3, m["rua_an"] + 14), (m["dung_dao2"] + 10, m["dung_dao2"] + 24), (m["anh_rua"] - 9, m["anh_rua"] + 5),
                   (CAT_DOI_BE, CAT_DOI_BE + 16), (TONG - 11, TONG)],
             cai: [(m["tha_cai"] - 6, m["tha_cai"] + 8)]}
    for r in (duc, cai):
        state = {}
        for f in range(1, TONG + 1):
            if r is cai and f < m["tha_cai"] - 6 or r is duc and CAT_LOOP <= f < TONG - 11:
                continue
            state[f] = "boi"
            if f in r.cham:
                state[f] = "dung"
            if any(a <= f <= z for a, z in jumps[r]) and r.a["z"][f] > water(f) + 0.028:
                state[f] = "roi"
        if r is duc:                                        # riding on her back
            for f in range(r.nhun[1] + 1, m["dung_dao2"] + 10):
                state[f] = "dung"
            for f in range(r.nhun[0], r.nhun[1] + 1):       # the hop onto her
                state[f] = "roi"
        r.root["trang_thai"] = json.dumps(khoang(state))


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
def tha_tay(r, dich, f0, cao, xuong=11):
    """A hand carries the turtle down to `dich` in `xuong` frames and lets go."""
    path = CanhTay().dat(dich, f0, cao=cao, xuong=xuong)
    for f, p in path.items():
        if f <= TONG:
            for k, v in zip("xyz", p):
                r.a[k][f] = v
    for k, v in zip("xyz", dich):
        r.a[k][min(f0 + xuong, TONG):] = v


def rua_duc(b, dao1, dao2):
    m, r = M, RuaNuoc(TONG, "duc", 0.62, "rua_duc")
    trong = (*b.inner_x, *b.inner_y)
    mat, deck1, deck2 = T(NUOC), dao1.mat_bai + r.dung, dao2.mat_bai + r.dung

    san = T(SAN) + r.dung + 0.004
    mo = (LX - 0.006, 0.034, san)                     # the pose shared by the first and the last frame

    def luc_cham(f):
        den_ve_dau(r, f)
        r.dat_vi_tri(f, mo, HUONG_MO)
        i = f if f > 1 else 0
        r.a["nga"][i:], r.a["co"][i:], r.a["mieng"][i:], r.a["mo_to"][i:] = 10, 1.25, 16, 1.0

    # 1. HOOK. Splash on frame 1, wide eyes, and every direction ends against the porcelain
    luc_cham(1)
    r._dap_chan(1, 9, 7, 1.15)
    CanhTay().rut_len(mo, 1)                          # the hand of the last frame, leaving
    gon_song(mo[0], mo[1], T(0.062), -3, manh=0.8, giot=34, trong=(LX - 0.13, LX + 0.13, -0.11, 0.11), bung=1.5)
    r.den("nga", 3, 10, 0)
    r.den("mieng", 8, 18, 0)
    giat_minh(r.a["co"], 2, -0.6)
    r.boi_cung_thanh(10, 26, 42, (LX + 0.052, -0.004, san))
    r.boi_cung_thanh(43, 58, 74, (LX - 0.052, 0.010, san))
    r._dap_chan(30, 42, 8, 0.8)
    r._dap_chan(62, 78, 8, 0.8)
    r.den("mo_to", 70, 80, 0.0)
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
    r.giu_trong_chau(3, m["xa_nuoc"] - 1, (LX, 0), *long_chau(0.062), T(SAN))
    r.giu_trong_chau(m["xa_nuoc"], CAT_DOI_BE - 1, (LX, 0), *long_chau(0.086), T(SAN))

    # 4. the big tank: lowered in, water rises, rolls over and rights itself
    den_ve_dau(r, CAT_DOI_BE)
    r.dat_vi_tri(CAT_DOI_BE, (-0.02, -0.06, T(0.66)), -25)
    f = CAT_DOI_BE + 22
    r._dap_chan(CAT_DOI_BE, f + 14, 9, 0.9)
    tha_tay(r, (-0.02, -0.06, T(NEN) + r.dung + 0.004), CAT_DOI_BE, cao=0.62)
    gon_song(-0.02, -0.06, T(0.063), CAT_DOI_BE + 9, manh=0.9, giot=14, trong=trong, bung=0.6)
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
    r.nhay_xuong_nuoc(f + 3, f + 14, (0.130, -0.075, T(0.150)), cao=0.05)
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
    r.boi(m["rai_da"] - 1, m["to_hon"], [(-0.03, -0.02, T(0.160)), (0.04, 0.01, T(0.155)), (0.06, -0.05, T(0.152))], nhip=16, manh=0.8, huong_cuoi=-140)
    f = m["to_hon"] + 1
    for k, v in (("x", 0.0625), ("y", -0.095), ("z", T(0.136)), ("nga", -24), ("co", 1.3)):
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
    r.den("x", f, f + 24, 0.100)
    r.rung_mong_tan_tinh(m["duoi_tay"] + 2, m["tuong_hai"] - 10)
    r.rung("x", f + 26, m["tuong_hai"] - 10, 0.006, 58)
    r.rung("z", f + 26, m["tuong_hai"] - 10, 0.004, 44)

    # 11. up on the bank and onto her back (she climbs first)
    r.den("x", m["tuong_hai"] - 14, m["tuong_hai"] - 3, 0.116)
    f = m["tuong_hai"] - 2
    r.boi(f, m["len_dao"] - 14, [(0.09, -0.135, T(0.135)), (-0.04, -0.135, T(0.135)), (-0.10, -0.02, T(0.125)), (-0.04, 0.09, T(0.110))], nhip=9, manh=1.2, huong_cuoi=0)
    r.leo_doc(m["len_dao"] - 13, m["treo_tot"] - 2, [(0.09, yc + 0.01, T(0.098)), *doc, (0.292, yc, deck1)], nhip=8, huong_cuoi=0)
    return r, doc, nam


def rua_cai(b, dao1):
    m, r = M, RuaNuoc(TONG, "cai", 0.70, "rua_cai")
    trong, mat, deck = (*b.inner_x, *b.inner_y), T(NUOC), dao1.mat_bai + r.dung
    f = m["tha_cai"] - 6
    r.root["appear_frame"] = f
    r.dat_vi_tri(1, (-0.330, -0.060, T(1.25)), 0)
    r._dap_chan(f, f + 16, 9, 1.0)
    tha_tay(r, (-0.330, -0.060, T(0.140)), f, cao=1.10)
    for fr, size in ((1, 0.0), (f - 1, 0.0), (f, r.s)):
        key(r.root, "scale", fr, (size,) * 3)
    gon_song(-0.330, -0.060, mat, f + 9, manh=1.0, giot=16, trong=trong, bung=0.7)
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
    nam = (0.452, 0.108, deck)
    r.boi(end + 2, m["tuong_hai"] + 26, [(-0.05, 0.045, T(0.125)), (0.03, yc - 0.01, T(0.112))], nhip=12, huong_cuoi=0)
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
    r.boi(c + 1, m["bo_an"] - 4, [(-0.13, -0.162, T(0.145)), (0.02, -0.164, T(0.150)), (0.10, -0.150, T(0.140)), (0.03, -0.162, T(0.135)),
                                  (-0.10, -0.165, T(0.140))], nhip=13)
    r.boi(m["bo_an"] - 3, m["dap_kinh"] - 3, [(-0.20, -0.162, T(0.150)), (-0.27, -0.160, T(0.145))], nhip=14, huong_cuoi=-30)
    r.rung("co_ngang", m["bo_an"], m["dap_kinh"] - 4, 24, 14)
    r.boi_dap_kinh(m["dap_kinh"] - 2, m["treo_dao"] - 4, -0.27, 0.10, -0.172, T(0.140), nhip=13, lui=0.018, goc=32)
    r.leo_doc(m["treo_dao"] - 3, m["cao_da"] + 4, [(0.165, -0.085, T(0.185)), (0.235, 0.020, T(0.190)), (0.300, 0.085, deck), (0.36, yc, deck), (0.420, 0.118, deck)],
              nhip=7, huong_cuoi=-28)
    r.cao_da(m["cao_da"] + 4, m["ban_tuong"] + 24, nhip=8, manh=1.3)
    f = m["ban_tuong"] + 28
    r.den("co_ngang", f, f + 10, -30)
    r.rung("co_doc", f, m["khong_phai"] + 24, 7, 26)
    r.den("co_ngang", m["khong_phai"] + 22, m["khong_phai"] + 32, 0)
    r.cao_da(m["khong_phai"] + 30, m["neu_khong"] - 4, nhip=9, manh=1.2)
    r.ha_mieng_tho(m["mang_trung"] + 10, m["neu_khong"] + 30)
    r.cao_da(m["neu_khong"] + 4, m["lap_khay"] - 6, nhip=7, manh=1.35)
    bieu_cam(r, "hoang_lo", m["cao_da"] + 4, m["lap_khay"] - 4, tu_the=False)
    for t in (m["ban_tuong"], m["khong_phai"], m["neu_khong"]):
        giat_minh(r.a["co"], t, -0.45)
    r.den("mo_to", m["lap_khay"] - 4, m["lap_khay"] + 8, 0.0)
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
    to = (X_HO, -0.102, deck + 0.001)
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
    r.quay(m["dinh_treu"] + 10, m["tha_vach"] - 4, -58)
    r.rung("co_ngang", m["dinh_treu"] + 14, m["boi_bo"] - 4, 18, 48)
    f = m["boi_bo"] + 14
    r.den("co", f, f + 8, 1.35)
    r.den("co_doc", f, f + 8, -9)
    r.den("mieng", f + 2, f + 8, 10)
    r.rung("mieng", f + 8, CAT_VAI_HOM - 1, 9, 7, vao=2)

    # 18. days later: stretched out in the light
    c = CAT_VAI_HOM
    den_ve_dau(r, c)
    r.dat_vi_tri(c, (0.400, 0.100, deck), -40)
    r.duoi_chan_phoi_nang(c + 40, c + 78)
    for name in CHANS_TEN:                              # soles flat on the stone, nothing held in the air
        r.den(f"{name}_nhac", c + 40, c + 78, -7)
    r.den("co", c, c + 10, 1.25)
    r.rung("co_ngang", c + 6, c + 60, 14, 38)
    r.rung("co_doc", c + 78, CAT_LOOP - 1, 5, 52)
    r.rung("co_ngang", c + 78, CAT_LOOP - 1, 8, 74)
    for name, phase in (("st", 0), ("sp", 0.5)):
        r.rung(f"{name}_quet", c + 76, CAT_LOOP - 1, 8, 32, phase)
    bieu_cam(r, "vui", c + 90, CAT_LOOP - 1, tu_the=False)
    return r, eggs


def rua_duc_tiep(r, cai, b, dao1, dao2):
    """Second half of the male's part; needs her position for the climb."""
    m = M
    trong, deck2 = (*b.inner_x, *b.inner_y), dao2.mat_bai + r.dung
    f = m["treo_tot"] - 1
    r.nhun = r.treo_de_lung(f, m["nam_de"] + 2, cai)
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
    r.boi(m["khuc_lua"] + 13, m["khuc_lua"] + 34, [(-0.235, -0.118, T(0.182)), (-0.245, -0.030, T(0.196))], nhip=10, huong_cuoi=115)
    r.leo_doc(m["khuc_lua"] + 35, m["goc_rieng"] + 14, [(-0.265, 0.050, T(0.200)), (-0.330, yc - 0.01, deck2), nam], nhip=9, huong_cuoi=205)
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
    r.quay(f, f + 12, 342)
    r.nhay_xuong_nuoc(f + 13, f + 27, (-0.265, -0.128, T(0.140)), cao=0.085)
    gon_song(-0.265, -0.128, T(NUOC), f + 24, manh=0.9, trong=trong)
    r.boi(f + 30, m["dinh_treu"], [(-0.20, -0.156, T(0.142)), (-0.13, -0.158, T(0.150)), (-0.060, -0.156, T(0.150))], nhip=12, huong_cuoi=10)
    r.boi(m["dinh_treu"] + 1, m["tha_vach"] + 6, [(-0.045, -0.138, T(0.150)), (-0.060, -0.135, T(0.150))], nhip=16, manh=0.7, huong_cuoi=5)
    f = m["tach_rieng"] - 2
    r.boi_cung_thanh(f, f + 14, f + 50, (-0.006, -0.135, T(0.150)))
    r._dap_chan(f + 20, f + 58, 22, 0.6)
    r.boi(f + 58, CAT_VAI_HOM - 1, [(-0.09, -0.125, T(0.145)), (-0.20, -0.115, T(0.145))], nhip=16, manh=0.8)

    c = CAT_VAI_HOM
    den_ve_dau(r, c)
    r.dat_vi_tri(c, nam, 215)
    r.duoi_chan_phoi_nang(c, c + 1)
    r.rung("co_ngang", c + 4, CAT_LOOP - 1, 12, 66)
    r.rung("co_doc", c + 4, CAT_LOOP - 1, 5, 48)

    # loop: back above the basin, exactly as in frame 1
    mo = (LX - 0.006, 0.034, T(SAN) + r.dung + 0.004)
    den_ve_dau(r, CAT_LOOP)
    r.dat_vi_tri(CAT_LOOP, mo, HUONG_MO)
    r.a["nga"][CAT_LOOP:], r.a["co"][CAT_LOOP:], r.a["mieng"][CAT_LOOP:], r.a["mo_to"][CAT_LOOP:] = 10, 1.25, 16, 1.0
    r.a["z"][CAT_LOOP:TONG - 11] = mo[2] + 0.52
    r._dap_chan(TONG - 11, TONG, 8, 1.0)
    tha_tay(r, mo, TONG - 11, cao=0.52, xuong=11)
    for fr, size in ((1, r.s), (CAT_LOOP - 1, r.s), (CAT_LOOP, 0.0), (TONG - 12, 0.0), (TONG - 11, r.s)):
        key(r.root, "scale", fr, (size,) * 3)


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
    duc_dai, cai_dai = 0.190, 0.186          # across the spread legs; goc_can_thu frames them at 40-46 % of the width
    can = lambda x, y, z, size, az, el, share: goc_can_thu((x, y, T(z)), size, az, el, share)
    bon = g(cheo, x=LX, y=0.0, z=0.10)
    mo_dau = g(bon, z=0.06, az=-20, el=57, d=0.52)
    lavabo = [
        (1, mo_dau, 1.0, 0), (17, g(bon, z=0.08, az=-12, el=56, d=0.58), 0.75, 0), (32, g(bon, z=0.08, az=2, el=60, d=0.72), 0.35, 0),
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
        (m["duoi_thang"] + 24, can(0.41, 0.095, 0.27, duc_dai, -28, 11, 0.43), 0.40, 0), (m["the_la_nghi"] + 10, can(0.41, 0.095, 0.28, duc_dai, -10, 12, 0.40), 0.40, 0),
        (m["rua_an"] + 14, g(low, x=0.08, z=0.20, az=4, el=10, d=1.10), 0.65, 0), (m["thai_ban"] + 4, g(low, x=-0.02, z=0.15, az=16, el=8, d=0.88), 0.70, 0),
        (m["hai_ngay"] + 10, g(low, x=-0.02, z=0.18, az=4, el=10, d=1.65), 0.30, 0), (m["nuoc_duc"] + 14, g(low, x=-0.04, z=0.18, az=-10, el=10, d=1.70), 0.25, 0),
        (m["boc_mui"] + 14, g(low, x=-0.04, z=0.21, az=2, el=4, d=0.95), 0.60, 0),
        (m["lap_loc"] + 26, g(trai, x=-0.34, z=0.30, az=33, el=12, d=2.05), 0.15, 0), (m["tao_dong"] + 4, g(trai, x=-0.36, z=0.23, az=26, el=10, d=1.40), 0.20, 0),
        (m["to_hon"] + 2, g(low, x=0.00, y=-0.14, z=0.10, az=-4, el=9, d=0.86), 0.45, 0), (m["to_hon"] + 34, g(low, x=0.02, y=-0.14, z=0.10, az=12, el=9, d=0.74), 0.50, 0),
        (m["nuoc_sach"] + 24, g(low, x=-0.02, z=0.17, az=2, el=10, d=1.45), 0.40, 0),
        (m["thay_no"] + 30, g(low, x=0.06, z=0.09, az=-6, el=19, d=0.80), 0.75, 0), (m["mua_them"] + 10, g(low, x=-0.10, z=0.22, az=2, el=10, d=1.55), 0.30, 0),
        (m["tha_cai"] + 18, g(low, x=-0.01, z=0.20, az=8, el=10, d=1.90), 0.35, 0.15), (m["cham_mat"] + 14, g(low, x=0.0, z=0.13, az=-4, el=8, d=0.82), 0.40, 0.40),
        (m["duoi_tay"] + 6, can(0.0, -0.07, 0.13, duc_dai, 24, 9, 0.41), 0.35, 0.35), (m["rung_mong"] + 40, can(0.0, -0.07, 0.13, duc_dai, 6, 8, 0.47), 0.40, 0.40),
        (m["trong_nhu"] + 24, can(0.0, -0.07, 0.13, duc_dai, 27, 13, 0.42), 0.35, 0.35), (m["that_ra"] + 46, can(0.0, -0.07, 0.13, duc_dai, 6, 7, 0.47), 0.40, 0.40),
        (m["tuong_hai"] + 26, g(cheo, x=0.10, z=0.18, az=2, el=10, d=1.35), 0.25, 0.25), (m["len_dao"] + 14, g(cheo, x=0.32, y=0.08, z=0.27, az=12, el=11, d=1.05), 0.25, 0.25),
        (m["nam_de"], can(0.42, 0.09, 0.30, cai_dai, -8, 11, 0.42), 0.25, 0.25), (m["sai_roi"], g(cheo, x=0.44, y=0.08, z=0.32, az=-34, el=12, d=1.12), 0.15, 0.15),
        (m["con_duoi"] + 10, can(0.43, 0.09, 0.30, cai_dai, -4, 11, 0.45), 0.10, 0.35), (m["can_duoi"], can(0.42, 0.09, 0.30, cai_dai, 8, 12, 0.42), 0.20, 0.30),
        (m["dung_dao2"] + 36, g(top, x=0.05, y=0.0, z=0.20, az=5, el=42, d=2.75), 0.05, 0.05), (m["khuc_lua"] + 30, g(top, x=0.0, y=0.02, z=0.20, az=-4, el=52, d=3.25), 0.0, 0.0),
        (m["hoa_binh"], g(top, x=0.0, y=0.02, z=0.22, az=6, el=46, d=3.45), 0.0, 0.0), (CAT_VAI_TUAN - 1, g(top, x=0.0, y=0.02, z=0.22, az=11, el=42, d=3.55), 0.0, 0.0)]
    vai_tuan = [
        (CAT_VAI_TUAN, g(low, x=-0.10, z=0.17, az=-8, el=9, d=1.40), 0, 0.35), (m["bo_an"] - 14, g(low, x=-0.05, z=0.16, az=8, el=8, d=1.05), 0, 0.65),
        (m["dap_kinh"], g(low, x=-0.10, z=0.15, az=16, el=7, d=0.85), 0, 0.75), (m["treo_dao"], g(cheo, x=0.10, z=0.18, az=6, el=9, d=1.05), 0, 0.65),
        (m["cao_da"] + 10, can(0.41, 0.110, 0.27, cai_dai, -14, 10, 0.42), 0, 0.25), (m["ban_tuong"] + 14, can(0.41, 0.115, 0.265, cai_dai, -34, 10, 0.46), 0, 0.15),
        (m["khong_phai"] + 12, can(0.41, 0.115, 0.27, cai_dai, -14, 12, 0.44), 0, 0.25), (m["mang_trung"] + 30, can(0.41, 0.115, 0.265, cai_dai, -32, 11, 0.46), 0, 0.15),
        (m["neu_khong"] + 40, can(0.41, 0.115, 0.265, cai_dai, -16, 11, 0.45), 0, 0.20), (m["lap_khay"] - 6, can(0.41, 0.090, 0.265, cai_dai, -26, 12, 0.40), 0, 0.30),
        (m["lap_khay"] + 34, g(cheo, x=0.40, y=-0.05, z=0.23, az=-20, el=13, d=1.28), 0, 0.20), (m["che_nhe"] - 14, g(cheo, x=0.42, y=-0.08, z=0.22, az=-6, el=12, d=1.05), 0, 0.20),
        (m["che_nhe"] + 26, g(cheo, x=0.42, y=-0.06, z=0.25, az=8, el=12, d=1.12), 0, 0.20), (m["rua_cai_bo"] - 8, g(cheo, x=0.38, y=-0.05, z=0.25, az=3, el=13, d=1.60), 0, 0.15),
        (m["dao_ho"] - 4, g(low, x=X_HO, y=-0.16, z=0.22, az=6, el=10, d=0.90), 0, 0.15), (m["dao_ho"] + 36, can(X_HO, -0.17, 0.205, 0.158, -6, 9, 0.45), 0, 0.10),
        (m["de_tung"] + 24, can(X_HO, -0.17, 0.205, 0.158, 6, 8, 0.47), 0, 0.08), (m["lap_cat"] + 34, g(low, x=X_HO, y=-0.17, z=0.215, az=-8, el=10, d=0.66), 0, 0.15),
        (m["o_trung"] + 24, g(low, x=X_HO, y=-0.14, z=0.225, az=5, el=11, d=0.84), 0, 0.20),
        (m["anh_rua"] + 26, g(low, x=-0.04, z=0.21, az=-4, el=11, d=1.80), 0.20, 0), (m["dinh_treu"], g(low, x=0.04, z=0.21, az=6, el=10, d=1.55), 0.20, 0),
        (m["tha_vach"] + 20, g(cheo, x=0.14, z=0.25, az=-33, el=12, d=2.05), 0.10, 0), (m["tach_rieng"] + 22, g(cheo, x=0.08, z=0.22, az=-16, el=10, d=1.55), 0.15, 0.05),
        (m["boi_bo"] - 4, can(0.42, 0.070, 0.265, cai_dai, -18, 13, 0.36), 0, 0.20), (CAT_VAI_HOM - 1, can(0.42, 0.055, 0.258, cai_dai, -8, 14, 0.47), 0, 0.15)]
    vai_hom = [
        (CAT_VAI_HOM, can(0.41, 0.080, 0.27, cai_dai, -22, 12, 0.40), 0, 0.30), (m["duoi_cuoi"] + 10, can(0.41, 0.080, 0.27, cai_dai, -8, 12, 0.45), 0, 0.30),
        (m["tu_mot"] - 10, g(cheo, x=0.32, y=0.05, z=0.28, az=8, el=13, d=1.25), 0, 0.25), (m["tu_mot"] + 60, g(cheo, x=0.05, y=0.0, z=0.27, az=10, el=14, d=2.95), 0, 0.05),
        (CAT_LOOP - 20, g(wide, az=2, el=16, d=3.95), 0, 0), (CAT_LOOP - 1, wide, 0, 0)]
    loop = [(CAT_LOOP, g(bon, z=0.16, az=-46, el=30, d=1.45), 0.0, 0), (TONG - 11, g(bon, z=0.16, az=-30, el=44, d=1.05), 0.0, 0), (TONG, mo_dau, 1.0, 0)]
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

    kg = khong_gian(b, dao1, dao2, khay)
    duc, _, _ = rua_duc(b, dao1, dao2)
    cai, eggs = rua_cai(b, dao1)
    rua_duc_tiep(duc, cai, b, dao1, dao2)
    # 01:07 they cross paths: keep the shells apart (not during the courtship, which is nose to nose)
    spans = ((duc, ((CAT_DOI_BE + 36, CAT_VAI_TUAN - 1), (CAT_VAI_TUAN, CAT_VAI_HOM - 1), (CAT_VAI_HOM, CAT_LOOP - 1))),
             (cai, ((M["tha_cai"] + 8, CAT_VAI_TUAN - 1), (CAT_VAI_TUAN, CAT_VAI_HOM - 1), (CAT_VAI_HOM, TONG))))
    for _ in range(5):                          # solved together, the glass has the last word
        apart = kg.tach_truc_y(duc, cai, M["tuong_hai"] - 2, M["len_dao"] - 24, kc_toi_thieu=0.145, gan_x=0.16, ben=-1)
        for r, parts in spans:
            for a, z in parts:
                pushed = kg.day_ra(r, a, z, lan=1)
                ngoai_doc(kg, r, a, z, b)
                left = r.giu_trong(a, z, b, ho=0.005)
                print(f"GIAI {r.ten} f{a}: blockers {pushed * 1000:.0f} mm, glass {left * 1000:.0f} mm, apart {apart * 1000:.0f} mm")
    assert left < 0.004, "a turtle is still in the glass"
    bam_bo(kg, duc, cai)
    trang_thai(kg, duc, cai)
    kg.luu(scene)
    scene["cho_phep_chong"] = [duc.nhun[0] + 4, M["dung_dao2"] + 20]
    scene["seamless_loop"], scene["thu_chinh"] = True, duc.root.name
    thuc_an(duc)
    thuc_an_bo(cai)
    khay.trung(eggs, (X_HO, -0.207, khay.mat_cat - 0.010))
    hat_vang(X_HO, -0.185, khay.mat_cat + 0.004, M["dao_ho"] + 6, M["de_tung"] - 4)
    hat_vang(X_HO, -0.185, khay.mat_cat + 0.004, M["lap_cat"] + 2, M["lap_cat"] + 40)
    duc.root["khung_can"] = [1, M["dung_dao2"] - 2, M["goc_rieng"], CAT_VAI_TUAN - 1, M["anh_rua"] + 20, M["tach_rieng"] + 30, TONG - 2, TONG]
    # close-up of her scraping feet: the head may leave the picture for a moment
    cai.root["khung_can"] = [M["cham_mat"], M["anh_rua"] - 2, M["boi_bo"], CAT_LOOP - 1]
    duc.ghi()
    cai.ghi()

    rig = CameraRig(scene)
    plans = ke_hoach_bay(b)
    pose = duong_bay(plans, duc, cai)
    # seamless loop: the last frames glide into exactly the opening pose
    w = np.clip((np.arange(TONG) - (TONG - 24)) / 23, 0, 1)
    w = w * w * (3 - 2 * w)
    pose = (pose[0] + (pose[0][0] - pose[0]) * w[:, None], *(v + (v[0] - v) * w for v in pose[1:]))
    starts = {p[0][0] for p in plans[1:]}
    for i in range(TONG):
        put = rig.cut_to if i + 1 in starts else rig.set
        put(i + 1, tuple(pose[0][i]), float(pose[1][i]), float(pose[2][i]), float(pose[3][i]))
    scene["establishing_frames"] = [CAT_LOOP - 8, CAT_LOOP - 1]      # the finished tank

    heads = {n: np.array([r.vi_tri_dau(f) for f in range(1, TONG + 1)]) for n, r in (("duc", duc), ("cai", cai))}
    deck = dao1.mat_bai
    fixed = {"canh_tren": (0.0, -0.26, T(0.48)), "den_nong": (0.368, 0.118, T(0.66)), "den_uvb": (0.484, 0.118, T(0.66)), "mat_nuoc": (-0.20, -0.15, T(NUOC)),
             "da": (0.0, -0.20, T(0.07)), "bai": (0.42, 0.06, deck), "cat": (0.32, -0.232, T(0.13)), "chan_sau": (0.385, 0.06, deck)}
    heads["mai_cai"] = np.stack([cai.a[k][1:TONG + 1] for k in "xyz"], 1)
    yaw = np.radians(cai.a["huong"][1:TONG + 1])
    heads["chan_cao"] = heads["mai_cai"] - np.stack([np.cos(yaw), np.sin(yaw), 0.2 + 0 * yaw], 1) * 0.075
    out = {n: chieu_man_hinh(pose, h) for n, h in heads.items()}
    out.update({k: chieu_man_hinh(pose, np.repeat(np.array(v)[None], TONG, 0)) for k, v in fixed.items()})
    path = ROOT / "bo_nho_dem" / "tap01_toa_do.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({k: np.round(v, 1).tolist() for k, v in out.items()}), encoding="utf-8")

    for name, r, size in (("duc", duc, None), ("cai", cai, None)):       # how much of the width each one fills
        p = r._diem_bao(1, TONG)[:, ::2]
        u = np.stack([chieu_man_hinh(pose, p[:, i])[:, 0] for i in range(p.shape[1])], 1)
        share = (u.max(1) - u.min(1)) / 1080
        print("BE NGANG", name, " ".join(f"{k}:{share[M[k] + d - 1]:.2f}" for k, d in (
            ("duoi_thang", 24), ("rung_mong", 40), ("that_ra", 46), ("sai_roi", 0), ("cao_da", 10), ("ban_tuong", 14), ("neu_khong", 40),
            ("dao_ho", 36), ("de_tung", 24), ("duoi_cuoi", 10))))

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
