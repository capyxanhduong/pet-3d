"""Tap 1 - Rua nuoc: the whole episode as one flying take (no cuts, no PiP).

blender -b --factory-startup --python-exit-code 1 --python tap/tap01_rua/canh_chinh.py
Every cue is looked up in tu_ngu.json, so re-aligning the voice re-times the film.
Also writes bo_nho_dem/tap01_toa_do.json (screen positions) for nhip_phim.py.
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

import bpy  # noqa: E402

from loi.be_kinh import build_terrarium  # noqa: E402
from loi.boi_canh_phong_cu import TOP_Z, animate_lighting, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, key, save_blend  # noqa: E402
from loi.chuong_nuoi import add_prop  # noqa: E402
from loi.hinh_khoi import ellipsoid, polygon  # noqa: E402
from loi.may_quay import CameraRig, goc_can_mat_cat, goc_cheo, goc_toan_canh, goc_tu_tren  # noqa: E402
from loi.vat_lieu_toon import lin, toon  # noqa: E402
from moc_thoi_gian import TONG, moc  # noqa: E402
from vat_the import chau_nhua_rua  # noqa: E402
from vat_the.bai_phoi_nang import BaiPhoiNang  # noqa: E402
from vat_the.den_suoi_uvb import DenSuoi  # noqa: E402
from vat_the.khoi_phu_tro import ghi_mang, khoa_gia_tri, nut, vat_lieu_mo  # noqa: E402
from vat_the.may_loc_nuoc import MayLoc, build_da_cuoi  # noqa: E402
from vat_the.nap_luoi import build_nap_luoi  # noqa: E402
from vat_the.rua_nuoc import DUNG, RuaNuoc  # noqa: E402
from vat_the.vien_thuc_an import build_vien, gon_song  # noqa: E402

NUOC, NEN = 0.20, 0.02
NUOC_TRONG, NUOC_DUC = ("#4FA3B5", 0.24), ("#6F8A35", 0.66)

# ---- cues (Blender frames)
M = {
    "tha_vao_chau": moc("Thả vào chưa đầy"), "nuoc_nong": moc("vì nước nông"), "doi_be": moc("Đổi ngay sang"),
    "do_nuoc": moc("đổ nước sâu"), "vung_vay": moc("vùng vẫy"), "ban_dau": moc("Ban đầu thì"),
    "khong_lau": moc("Nhưng chưa được"), "moi": moc("mỏi nhừ"), "bam": moc("bám mãi"), "dung_tho": moc("đứng thở"),
    "rua_nuoc": moc("Rùa nước vẫn"), "kiet_suc": moc("kiệt sức"), "tha_bai": moc("Thả vào một bãi"),
    "treo_len": moc("lập tức trèo"), "bep": moc("bẹp"), "co_rut": moc("co rụt"), "mai_xin": moc("mai thì dần"),
    "hoi_am": moc("hơi ấm để"), "uvb": moc("tia UVB"), "kep_den": moc("Kẹp thêm"), "chieu": moc("chiếu thẳng"),
    "am_len": moc("vừa ấm lên"), "duoi": moc("duỗi thẳng"), "thoai_mai": moc("thoải mái"), "tha_vien": moc("thả mấy viên"),
    "la_chua": moc("Nhưng lạ chưa"), "ngoam": moc("ngoạm vào"), "lac": moc("lắc đầu"), "troi": moc("trôi"),
    "boi_vi": moc("Bởi vì rùa"), "gap": moc("gắp đồ ăn"), "nhay": moc("nhảy tùm"), "nuot": moc("nuốt nổi"),
    "moi_thu": moc("Mọi thứ tưởng"), "hai_ngay": moc("hai ngày sau"), "duc": moc("chuyển xanh đục"), "mui": moc("bốc mùi"),
    "gan_loc": moc("Gắn ngay một"), "rai_da": moc("rải thêm"), "to_hon": moc("to hơn đầu"), "xoay": moc("Dòng nước xoay"),
    "trong_vat": moc("trong vắt"), "tuong_xong": moc("Tưởng thế là"), "dem": moc("đêm hôm đó"), "leo_bai": moc("trèo lên bãi"),
    "bam_day": moc("bám luôn vào"), "du_vot": moc("đu vọt qua"), "ra_ngoai": moc("ra ngoài"), "nhin": moc("Rùa nhìn chậm"),
    "lap_nap": moc("Lắp thêm"), "anh_den": moc("ánh đèn vẫn"), "thu_leo": moc("Thử leo một"), "het_loi": moc("hết lối"),
    "quay_ve": moc("quay về bãi"), "ngu": moc("ngủ khò"), "va_tu": moc("Và từ cái"),
}


def T(h):
    return TOP_Z + h


# ------------------------------------------------------------------------------------- props
def dung_vat(scene, b, tank, water):
    """Everything except the turtle. Returns the objects the acting needs."""
    m = M
    # tub: slides out to the left while the tank comes down
    tub = chau_nhua_rua.build_chau_nhua(0, 0, TOP_Z)
    f = m["doi_be"] + 8
    for i in range(23):
        u = i / 22
        key(tub, "location", f + i, (-0.98 * u * u * (3 - 2 * u), 0, TOP_Z))

    tank["nghi_z"] = TOP_Z
    land = m["doi_be"] + 34
    for i in range(25):
        u = i / 24
        key(tank, "location", land - 24 + i, TOP_Z + 1.75 * (1 - u * u), index=2)
    for i, z in enumerate((0.012, 0.016, 0.009, 0.0), 1):
        key(tank, "location", land + i, TOP_Z + z, index=2)

    # water: poured in, later murky, then clear again
    full = NUOC - NEN
    f0, f1 = m["do_nuoc"], m["vung_vay"] - 14
    for i in range(0, f1 - f0 + 1):
        u = max(0.012, i / (f1 - f0))
        key(water, "scale", f0 + i, u, index=2)
        key(water, "location", f0 + i, NEN + full * u / 2, index=2)
    mix = nut(water.data.materials[0], "ShaderNodeMixShader").inputs[0]
    tint = nut(water.data.materials[0], "ShaderNodeEmission").inputs["Color"]
    clear, murky = NUOC_TRONG, NUOC_DUC
    khoa_gia_tri(mix, (1, clear[1]), (m["duc"] - 24, clear[1]), (m["duc"] + 30, murky[1]), (m["xoay"], murky[1]),
                 (m["trong_vat"] + 18, 0.20))
    khoa_gia_tri(tint, (1, lin(clear[0])), (m["duc"] - 24, lin(clear[0])), (m["duc"] + 30, lin(murky[0])),
                 (m["xoay"], lin(murky[0])), (m["trong_vat"] + 18, lin("#5DB4C6")))
    rng = random.Random(4)
    dirt = [toon("#5C6B2A"), toon("#7A6A38")]
    for i in range(18):
        x, y, z = rng.uniform(-0.38, -0.02), rng.uniform(-0.17, 0.17), rng.uniform(0.05, 0.18)
        speck = ellipsoid("can_nuoc", (0.0055, 0.0045, 0.0045), (x, y, T(z)), dirt[i % 2], outline=False)
        s0, s1 = m["duc"] - 10 + i, m["xoay"] + 10 + i * 2
        for fr, size in ((1, 0), (s0, 0), (s0 + 20, 1), (s1, 1), (s1 + 25, 0)):
            key(speck, "scale", fr, (size,) * 3)
        for k in range(9):
            key(speck, "location", s0 + k * 55, (x + 0.02 * math.sin(k + i), y + 0.012 * math.cos(k * 1.3 + i),
                                                 T(z + 0.008 * math.sin(k * 0.8 + i))))

    bank = BaiPhoiNang(b)
    add_prop(bank.root, m["tha_bai"] + 2, "drop_bounce", height=0.62, duration=18)
    lamp = DenSuoi(b, 0.245, 0.058, bank.mat_bai)
    add_prop(lamp.root, m["kep_den"] + 2, "drop_bounce", height=0.45, duration=18)
    lamp.bat(m["chieu"], m["chieu"] + 20)
    lamp.bat(m["tuong_xong"] + 24, m["tuong_xong"] + 40, 0.0)
    lamp.bat(m["anh_den"] - 6, m["anh_den"] + 16)

    loc = MayLoc(b, y_day=-0.02)
    add_prop(loc.root, m["gan_loc"] + 4, "drop_bounce", height=0.45, duration=18)
    spots = [(-0.345, -0.146, 0.046), (-0.240, -0.150, 0.043), (-0.340, 0.142, 0.045), (-0.278, -0.012, 0.047),
             (-0.135, -0.152, 0.044), (-0.240, 0.146, 0.044), (0.165, -0.150, 0.045), (0.300, -0.148, 0.048)]
    for i, stone in enumerate(build_da_cuoi([(x, y, b.floor_z, r) for x, y, r in spots])):
        add_prop(stone, m["rai_da"] + 2 + i * 7, "drop_bounce", height=0.50, duration=15)
    lid = build_nap_luoi(b)
    add_prop(lid, m["lap_nap"] + 14, "slide_in", duration=32, offset=(-1.15, 0.0, 0.11))
    return bank, lamp, tub


def dung_anh_sang(sun, bg):
    m = M
    f = m["hai_ngay"] - 8                       # two quick day/night turns
    for i, mood in enumerate(("night", "day", "night", "day")):
        animate_lighting(sun, bg, f + i * 9, f + i * 9 + 9, mood)
    animate_lighting(sun, bg, m["dem"] - 24, m["dem"] + 14, "night")
    animate_lighting(sun, bg, m["lap_nap"] - 4, m["lap_nap"] + 24, "day")


def man_dem(cam):
    """Moonlight: the toon ramp has a darkest step, so night needs a blue veil in front of the lens."""
    mat, level = vat_lieu_mo("man_dem", "#101A46", 0.0)
    veil = polygon("man_dem", [(-0.2, -0.3, 0), (0.2, -0.3, 0), (0.2, 0.3, 0), (-0.2, 0.3, 0)], mat, (0, 0, -0.13), cam)
    veil.visible_shadow = False
    m, f = M, M["hai_ngay"] - 8
    khoa_gia_tri(level.outputs[0], (1, 0.0), (f, 0.0), (f + 9, 0.42), (f + 18, 0.0), (f + 27, 0.42), (f + 36, 0.0),
                 (m["dem"] - 24, 0.0), (m["dem"] + 14, 0.46), (m["lap_nap"] - 4, 0.46), (m["lap_nap"] + 24, 0.0))


# ------------------------------------------------------------------------------------- acting
def dien_xuat(bank, b):
    m, r = M, RuaNuoc(TONG)
    san = T(chau_nhua_rua.SAN + DUNG)
    trong = (-0.43, 0.43, -0.205, 0.205)
    mat = T(NUOC)

    # 1. tiny tub: scrabbles, trots round the island, scrabbles and slips again and again
    a0 = math.radians(-42)
    r.dat_vi_tri(1, (0.112 * math.cos(a0), 0.112 * math.sin(a0), san + 0.056), -42)
    r.a["nga"][:] = 46
    r.cao_thanh(1, 70, (0.112 * math.cos(a0), 0.112 * math.sin(a0), san + 0.056), -42, 46, truot=(30, 52), tut=0.020)
    ring = [(0.094 * math.cos(math.radians(d)), 0.094 * math.sin(math.radians(d)), san + 0.006) for d in range(-85, -390, -40)]
    ring = [(x, y, z + lift) for (x, y, z), lift in zip(ring, (0.045, 0.018, *[0.0] * 9))]
    r.bo(72, m["tha_vao_chau"] - 4, ring, nhip=9)
    a1 = math.radians(-30)
    f, end = m["tha_vao_chau"] - 2, m["doi_be"] - 2
    r.cao_thanh(f, end, (0.114 * math.cos(a1), 0.114 * math.sin(a1), san + 0.056), -30, 48,
                truot=[f + 34, f + 66, m["nuoc_nong"] + 4, m["nuoc_nong"] + 36, m["nuoc_nong"] + 62], nhip=8, tut=0.020)

    # 2. lifted while the tub leaves and the tank comes down round it, then dropped into deep water
    f = m["doi_be"]
    for k, v in (("x", 0.0), ("y", 0.0), ("z", T(0.50)), ("nga", 8), ("co", 1.3)):
        r.den(k, f, f + 12, v)
    r.quay(f, f + 20, -20)
    drop = m["vung_vay"] - 13
    r._dap_chan(f, drop + 8, 9, 1.0)
    r.rung("z", f + 12, drop, 0.012, 24)
    r.den("z", drop, drop + 9, T(0.115))
    r.den("nga", drop, drop + 9, -12)
    r.den("co", drop, drop + 14, 1.0)
    gon_song(0.0, 0.0, mat, drop + 5, trong=trong)
    r.boi(drop + 12, m["khong_lau"] + 6, [(x, y, T(z)) for x, y, z in (
        (0.18, -0.07, 0.13), (0.27, 0.02, 0.145), (0.13, 0.10, 0.12), (-0.10, 0.08, 0.085), (-0.26, 0.01, 0.10),
        (-0.18, -0.09, 0.145), (0.05, -0.06, 0.15), (0.23, -0.03, 0.11), (0.14, 0.08, 0.09), (-0.06, 0.05, 0.12))],
        nhip=13, manh=1.1)
    r.den("mi", m["khong_lau"], m["moi"], 0.35)
    r.boi(m["khong_lau"] + 7, m["bam"] - 16, [(-0.15, 0.0, T(0.09)), (-0.06, -0.06, T(0.085))], nhip=30, manh=0.6,
          huong_cuoi=-90)
    f = m["bam"] - 14
    r.cao_thanh(f, m["dung_tho"] + 2, (-0.02, -0.064, T(0.150)), -90, 54, truot=(f + 26, f + 52, f + 80), nhip=10, tut=0.034)
    r.den("co_doc", f, f + 14, -34)
    f = m["dung_tho"] + 4
    for k, v in (("y", -0.040), ("z", T(0.162)), ("nga", 36), ("co", 1.4), ("co_doc", -10), ("mi", 0.5)):
        r.den(k, f, f + 22, v)
    r.quay(f, f + 40, -68)
    tired = m["tha_bai"] - 2
    r.ha_mieng_tho(f + 22, tired - 6)
    r._dap_chan(f + 10, tired, 34, 0.55)
    r.rung("x", f + 22, tired, 0.022, 90)
    r.rung("z", f + 22, tired, 0.008, 40)
    r.rung("co_ngang", f + 22, tired, 9, 58)

    # 3. basking bank: straight up the ramp, flops down, then pulls in and turns dull
    f = m["tha_bai"]
    r.den("mi", f, f + 12, 0.0)
    r.den("co_doc", f, f + 12, 0.0)
    r.boi(f + 2, m["treo_len"] - 22, [(-0.10, -0.035, T(0.135)), (-0.16, 0.0, T(0.12))], nhip=14, manh=0.9)
    yc, deck = bank.goc[1], bank.mat_bai + DUNG
    ramp = [(x, yc, bank.do_cao(x) + DUNG + 0.004) for x in np.linspace(bank.x_chan - 0.01, bank.x_mep, 6)]
    lie = (0.215, 0.055, deck)
    r.leo_doc(m["treo_len"] - 21, m["bep"] - 4, [(-0.11, yc - 0.01, T(0.110)), *ramp, (0.19, yc, deck), lie], nhip=9)
    r.quay(m["bep"] - 6, m["bep"] + 10, -20)
    r.den("z", m["bep"] - 2, m["bep"] + 4, deck - 0.007)
    r.den("co_ngang", m["bep"] + 4, m["bep"] + 12, 12)
    r.den("co_ngang", m["bep"] + 14, m["bep"] + 22, 0)
    r.rut_co(m["co_rut"] - 8, m["co_rut"] + 22, run_den=m["hoi_am"] - 2)
    r.den("xin", m["mai_xin"], m["mai_xin"] + 52, 1.0)
    f = m["hoi_am"]
    r.tho_dau(f, f + 14, 0.75)
    r.rung("co_ngang", f + 10, m["uvb"] - 4, 14, 34)
    r.rut_co(m["uvb"], m["uvb"] + 14, run_den=m["kep_den"] + 6)

    # 4. lamp on: colour returns, head out, superman legs
    f = m["am_len"]
    r.tho_dau(m["chieu"] + 14, m["chieu"] + 34, 1.25)
    r.den("co_doc", m["chieu"] + 24, f + 18, 26)
    r.rung("co_ngang", f, m["duoi"] - 8, 12, 46)
    r.den("xin", m["chieu"] + 18, f + 34, 0.0)
    r.duoi_chan_phoi_nang(m["duoi"] - 8, m["duoi"] + 34)
    stretch_end = m["tha_vien"] + 26
    r.rung("co_doc", m["duoi"] + 34, stretch_end, 5, 48)
    r.rung("co_ngang", m["duoi"] + 34, stretch_end, 8, 70)
    for name, phase in (("st", 0), ("sp", 0.5)):
        r.rung(f"{name}_nhac", m["duoi"] + 30, stretch_end, 9, 30, phase)

    # 5. pellets on dry land: bites, shakes, spits; then carries one into the water
    r.thu_chan(stretch_end, stretch_end + 16)
    r.den("z", stretch_end, stretch_end + 16, deck)
    look = m["la_chua"]
    r.den("co_doc", stretch_end + 16, look, -14)
    r.rung("co_ngang", stretch_end + 10, m["ngoam"] - 14, 15, 40)
    bite1 = m["ngoam"] + 4
    ngoam(r, bite1)
    r.lac_dau_nha_thuc_an(m["lac"] - 8, m["troi"] + 2)
    spit = m["troi"] - 3
    f = m["boi_vi"]
    r.rung("co_ngang", f - 14, m["gap"] - 14, 20, 52)
    r.ha_mieng_tho(f + 10, m["gap"] - 22)
    r.rung("nghieng", f, m["gap"] - 10, 4, 40)
    bite2 = m["gap"] + 4
    ngoam(r, bite2)
    jump = m["nhay"] + 2
    r.den("co_doc", bite2 + 4, jump, 10)
    r.quay(bite2 + 3, jump + 1, -148)
    r.nhay_xuong_nuoc(jump, jump + 15, (-0.070, -0.050, T(0.140)))
    gon_song(-0.075, -0.050, mat, jump + 12, manh=1.3, trong=trong)
    swallow = m["nuot"] + 2
    r.den("co_doc", jump + 6, jump + 18, 0)
    r.boi(jump + 18, m["moi_thu"] - 2, [(-0.14, -0.070, T(0.085)), (-0.22, -0.050, T(0.095)), (-0.26, 0.02, T(0.11))], nhip=14)
    r.den("mieng", swallow - 6, swallow, 24)
    r.den("mieng", swallow + 3, swallow + 8, 0)

    # 6. murky water: sluggish, head up for air; filter and stones; clear again
    f = m["moi_thu"]
    r.boi(f, m["hai_ngay"] + 24, [(-0.20, 0.08, T(0.13)), (-0.10, 0.03, T(0.14)), (-0.13, -0.07, T(0.13)), (-0.25, -0.06, T(0.12)),
                                  (-0.26, 0.04, T(0.11))], nhip=18)
    r.den("mi", m["duc"], m["mui"], 0.45)
    r.boi(m["hai_ngay"] + 25, m["mui"] - 6, [(-0.20, 0.02, T(0.13)), (-0.13, -0.03, T(0.140))], nhip=30, manh=0.6, huong_cuoi=-60)
    f = m["mui"] - 4
    for k, v in (("z", T(0.160)), ("nga", 36), ("co", 1.4)):
        r.den(k, f, f + 18, v)
    fresh = m["gan_loc"] - 4
    r.rung("co_ngang", f + 12, fresh, 26, 26)
    r.rung("mieng", f + 14, fresh, 9, 24)
    r.den("mieng", f + 10, f + 18, 10)
    r.den("mieng", fresh - 8, fresh, 0)
    r._dap_chan(f, fresh, 28, 0.7)
    r.rung("z", f + 18, fresh, 0.007, 36)
    r.rung("x", f + 18, fresh, 0.02, 80)
    r.den("co", fresh, fresh + 12, 1.0)
    r.den("mi", fresh, fresh + 12, 0.0)
    r.boi(fresh + 2, m["rai_da"] + 6, [(-0.17, -0.06, T(0.145)), (-0.22, 0.01, T(0.145)), (-0.13, 0.05, T(0.145))], nhip=18, manh=0.8)
    r.boi(m["rai_da"] + 7, m["to_hon"] - 12, [(-0.07, 0.04, T(0.150)), (-0.05, 0.015, T(0.150)), (-0.07, -0.005, T(0.140))], nhip=18, manh=0.8,
          huong_cuoi=180)
    f = m["to_hon"] - 12
    for k, v in (("x", -0.072), ("y", -0.010), ("z", T(0.122)), ("nga", -20), ("co", 1.35)):
        r.den(k, f, f + 14, v)
    r.rung("co_ngang", f + 10, m["xoay"] - 8, 16, 34)
    r.rung("co_doc", f + 10, m["xoay"] - 8, 12, 26)
    r._dap_chan(f, m["xoay"] - 4, 26, 0.6)
    r.rung("x", f + 14, m["xoay"] - 6, 0.010, 40)
    f = m["xoay"] - 4
    r.den("co", f, f + 10, 1.0)
    gon_song(-0.33, -0.02, mat, m["xoay"] + 4, giot=0, trong=trong)
    gon_song(-0.33, 0.02, mat, m["xoay"] + 34, giot=0, trong=trong)
    gon_song(-0.33, 0.0, mat, m["xoay"] + 60, giot=0, trong=trong)
    r.boi(f, m["tuong_xong"] + 4, [(-0.13, -0.05, T(0.150)), (-0.22, -0.045, T(0.150)), (-0.25, 0.02, T(0.150)), (-0.18, 0.06, T(0.145)),
                                   (-0.09, 0.02, T(0.150)), (-0.15, -0.05, T(0.150))], nhip=13, manh=1.05)

    # 7. night escape: up the bank, up the cord, over the rim
    r.boi(m["tuong_xong"] + 5, m["leo_bai"] - 26, [(-0.22, -0.04, T(0.150)), (-0.235, 0.02, T(0.14)), (-0.18, 0.055, T(0.12))], nhip=22, manh=0.7)
    hop = m["bam_day"] - 6
    r.leo_doc(m["leo_bai"] - 25, hop, [(-0.11, yc, T(0.110)), *ramp, (0.21, yc - 0.02, deck), (0.30, 0.0, deck), (0.325, -0.015, deck)],
              nhip=9, huong_cuoi=0)
    out = (0.645, -0.105, T(DUNG))
    r.treo_vuot_me(hop + 1, m["du_vot"] - 2, m["ra_ngoai"] - 4, 0.362, -0.020, T(0.335), T(0.42), out)
    f = m["ra_ngoai"] - 3
    r.den("nga", f, f + 3, -9)
    r.den("nga", f + 4, f + 10, 0)
    r.den("co", f, f + 14, 1.2)
    r.rung("co_ngang", f + 6, m["nhin"], 26, 20)
    r.rung("nghieng", f + 2, f + 20, 6, 8)
    r.bo(m["nhin"], m["lap_nap"] - 4, [(0.75, -0.20, T(DUNG)), (0.90, -0.27, T(DUNG)), (1.03, -0.21, T(DUNG)), (0.99, -0.10, T(DUNG)),
                                       (0.86, -0.13, T(DUNG))], nhip=7)

    # 8. home again, lid on, one last try, asleep
    f = m["lap_nap"] - 2
    back = m["lap_nap"] + 30
    r._dap_chan(f, back, 9, 1.0)
    r.di(f, back, [(0.74, -0.12, T(0.42)), (0.56, -0.08, T(0.60)), (0.38, -0.04, T(0.585)), (0.25, 0.02, T(0.42)), lie], quay_theo=False,
         nga_theo=0)
    r.quay(f, back, -20)
    r.den("co_doc", back, back + 20, 24)
    r.rung("co_ngang", back + 6, m["thu_leo"] - 40, 20, 44)
    r.rung("co_doc", back + 20, m["thu_leo"] - 40, 7, 52)
    f = m["thu_leo"]
    r.den("co_doc", f - 42, f - 30, 0)
    r.bo(f - 38, f - 6, [(0.25, 0.035, deck), (0.285, 0.005, deck)], nhip=10, huong_cuoi=-25)
    r.cao_thanh(f - 4, m["het_loi"] + 4, (0.285, 0.005, T(0.286)), -25, 74, truot=(), nhip=9)
    bump = m["het_loi"] - 14
    for k in range(3):
        r.den("z", bump + k * 9, bump + k * 9 + 3, T(0.293))
        r.den("z", bump + k * 9 + 3, bump + k * 9 + 8, T(0.282))
    f = m["het_loi"] + 5
    r.den("nga", f, f + 12, 0)
    r.den("z", f, f + 12, deck)
    r.den("co", f, f + 8, 0.35)
    r.den("co", f + 12, f + 24, 1.0)
    sleep = m["ngu"]
    r.quay(f + 8, f + 32, -85)
    r.den("x", f + 10, sleep - 10, lie[0])
    r.den("y", f + 10, sleep - 10, lie[1])
    r.quay(f + 34, sleep - 8, -20)
    for name, phase in (("tt", 0), ("tp", 0.5), ("st", 0.5), ("sp", 0)):
        r.rung(f"{name}_quet", f + 10, sleep - 8, 28, 11, phase)
    r.rung("nghieng", f + 10, sleep - 8, 5, 11)
    r.den("z", sleep - 14, sleep - 6, deck - 0.007)
    r.duoi_chan_phoi_nang(sleep - 12, sleep + 16)
    r.ngu_kho(sleep + 2, TONG)
    r.den("co", sleep + 16, sleep + 30, 1.25)
    for name, phase in (("st", 0), ("sp", 0.5)):
        r.rung(f"{name}_nhac", sleep + 20, TONG, 5, 60, phase)

    for a, z in ((drop + 6, m["du_vot"] - 3), (back - 2, TONG)):
        left = r.giu_trong(a, z, b)
        print(f"RUA: f{a}-f{z} clearance corrected, {left * 1000:.1f} mm left")
    thuc_an(r, bank, bite1, spit, bite2, swallow)      # last: pellets ride in the final mouth position
    return r


def ngoam(r, f):
    """Snap at a pellet: the mouth closes at frame f."""
    r.den("co", f - 12, f, 1.42)
    r.den("co_doc", f - 12, f, -21)
    r.den("mieng", f - 12, f - 4, 26)
    r.den("mieng", f - 3, f, 8)
    r.den("co", f + 4, f + 14, 1.1)
    r.den("co_doc", f + 4, f + 14, 0)


def thuc_an(r, bank, bite1, spit, bite2, swallow):
    """Pellet paths: fall on the bank, ride in the mouth, get spat out, get swallowed."""
    z = bank.mat_bai + 0.007
    grab1, grab2 = r.vi_tri_mieng(bite1), r.vi_tri_mieng(bite2)
    rest = [Vector((grab1.x, grab1.y, z)), Vector((grab2.x + 0.012, grab2.y - 0.016, z)), Vector((0.395, 0.050, z)),
            Vector((0.318, -0.012, z)), Vector((0.402, 0.012, z))]
    pellets = build_vien(rest)
    gone = M["hai_ngay"] - 4
    for i, ob in enumerate(pellets):
        ob["role"], land = "prop", M["tha_vien"] + 10 + i * 8
        ob["appear_frame"] = land - 12
        pos = np.repeat(np.array(rest[i])[None], TONG + 1, 0)
        t = np.arange(land - 12, land + 1)
        pos[:land - 12, 2] = rest[i].z + 0.40
        pos[t, 2] = rest[i].z + 0.40 * (1 - ((t - land + 12) / 12) ** 2)
        for f, h in ((land + 1, 0.010), (land + 2, 0.014), (land + 3, 0.008)):
            pos[f, 2] += h
        size = np.ones(TONG + 1)
        size[:land - 12] = 0
        size[gone:] = 0
        if i == 0:
            for f in range(bite1, spit):
                pos[f] = r.vi_tri_mieng(f)
            a, end = np.array(r.vi_tri_mieng(spit)), np.array((0.352, -0.018, z))
            for k in range(13):
                u = k / 12
                pos[spit + k] = a + (end - a) * u + np.array((0, 0, 0.10 * u * (1 - u)))
            pos[spit + 12:] = end
        if i == 1:
            a = pos[bite2 - 1].copy()
            for f in range(bite2 - 3, bite2):
                pos[f] = a + (np.array(r.vi_tri_mieng(bite2)) - a) * (f - bite2 + 4) / 4
            for f in range(bite2, swallow + 4):
                pos[f] = r.vi_tri_mieng(f)
            pos[swallow + 4:] = pos[swallow + 3]
            size[swallow:swallow + 4] = (0.8, 0.5, 0.2, 0.0)
            size[swallow + 4:] = 0
        ghi_mang(ob, "location", pos[1:])
        ghi_mang(ob, "scale", np.repeat(size[1:, None], 3, 1))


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
    return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * s[i]
            + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * s[i + 1])


def bay(b, bank):
    """Flight plan: (frame, pose, how strongly the aim follows the head). Poses start from the presets."""
    m = M

    def g(pose, x=None, y=None, z=None, az=None, el=None, d=None):
        t, a, e, dist = pose
        t = Vector((t.x if x is None else x, t.y if y is None else y, t.z if z is None else T(z)))
        return (t, a if az is None else az, e if el is None else el, dist if d is None else d)

    wide, right, left = goc_toan_canh(b), goc_cheo(b), goc_cheo(b, "trai")
    low, top = goc_can_mat_cat(b), goc_tu_tren(b)
    tub = g(wide, z=0.09)
    return [
        (1, wide, 0.0),
        (25, g(tub, az=-26, el=30, d=1.20), 0.55),
        (90, g(tub, az=-8, el=36, d=1.10), 0.45),
        (150, g(tub, az=8, el=33, d=1.00), 0.60),
        (m["nuoc_nong"], g(tub, az=24, el=37, d=0.95), 0.70),
        (m["doi_be"] - 6, g(tub, az=36, el=35, d=1.08), 0.70),
        (m["doi_be"] + 22, g(wide, z=0.26, az=16, el=13, d=2.35), 0.25),
        (m["do_nuoc"] + 4, g(wide, z=0.22, az=2, el=12, d=2.15), 0.30),
        (m["vung_vay"], g(low, x=0.0, z=0.19, az=-10, el=10, d=1.55), 0.55),
        (m["ban_dau"] + 26, g(low, z=0.14, az=-15, el=7, d=1.30), 0.70),
        (m["khong_lau"] - 10, g(low, z=0.13, az=13, el=8, d=1.22), 0.72),
        (m["moi"], g(low, z=0.12, az=4, el=7, d=1.05), 0.80),
        (m["bam"] + 14, g(low, x=-0.02, z=0.15, az=-12, el=6, d=0.90), 0.75),
        (m["dung_tho"] - 6, g(low, x=-0.02, z=0.15, az=8, el=7, d=0.80), 0.75),
        (m["rua_nuoc"] + 24, g(low, x=-0.02, z=0.21, az=17, el=14, d=0.72), 0.85),
        (m["kiet_suc"], g(low, x=-0.02, z=0.21, az=-12, el=12, d=0.80), 0.80),
        (m["tha_bai"] + 14, g(right, x=0.12, z=0.22, az=20, el=15, d=1.55), 0.45),
        (m["treo_len"] - 6, g(right, x=0.10, z=0.20, az=22, el=11, d=1.20), 0.65),
        (m["bep"] - 6, g(right, x=0.24, z=0.27, az=14, el=11, d=0.90), 0.75),
        (m["co_rut"] + 16, g(right, x=0.24, z=0.27, az=2, el=10, d=0.72), 0.70),
        (m["mai_xin"] + 40, g(right, x=0.23, z=0.27, az=-15, el=9, d=0.70), 0.65),
        (m["hoi_am"] - 30, g(right, x=0.23, z=0.27, az=2, el=12, d=0.86), 0.60),
        (m["uvb"], g(right, x=0.24, z=0.27, az=13, el=9, d=0.70), 0.70),
        (m["kep_den"] + 22, g(right, x=0.23, z=0.46, az=6, el=7, d=1.40), 0.05),
        (m["chieu"] + 14, g(right, x=0.23, z=0.43, az=-8, el=8, d=1.28), 0.15),
        (m["am_len"] + 14, g(right, x=0.23, z=0.30, az=-22, el=11, d=0.88), 0.55),
        (m["duoi"] + 3, g(right, x=0.17, z=0.27, az=-40, el=46, d=0.92), 0.35),
        (m["thoai_mai"] + 12, g(right, x=0.18, z=0.27, az=-28, el=50, d=0.86), 0.40),
        (m["tha_vien"] + 12, g(top, x=0.26, y=0.02, z=0.24, az=-8, el=56, d=1.02), 0.45),
        (m["la_chua"] + 6, g(top, x=0.29, y=0.0, z=0.24, az=4, el=54, d=0.90), 0.55),
        (m["lac"] + 16, g(top, x=0.30, y=0.0, z=0.25, az=22, el=48, d=0.70), 0.60),
        (m["boi_vi"] + 6, g(right, x=0.29, z=0.26, az=0, el=52, d=0.86), 0.60),
        (m["boi_vi"] + 50, g(right, x=0.29, z=0.26, az=-20, el=48, d=0.76), 0.62),
        (m["gap"] + 9, g(right, x=0.27, z=0.26, az=6, el=51, d=0.92), 0.65),
        (m["nhay"] + 14, g(low, x=0.05, z=0.17, az=-4, el=9, d=1.02), 0.70),
        (m["nuot"] + 8, g(low, x=-0.10, z=0.12, az=-14, el=6, d=0.86), 0.80),
        (m["moi_thu"] + 34, g(low, x=0.0, z=0.18, az=2, el=9, d=1.75), 0.25),
        (m["duc"], g(low, x=0.0, z=0.18, az=10, el=10, d=2.00), 0.15),
        (m["mui"] + 10, g(low, x=-0.08, z=0.20, az=-4, el=12, d=1.35), 0.55),
        (m["gan_loc"] - 20, g(left, x=-0.15, z=0.22, az=-18, el=13, d=1.15), 0.60),
        (m["gan_loc"] + 26, g(left, x=-0.30, z=0.24, az=-25, el=14, d=1.62), 0.15),
        (m["rai_da"] + 24, g(low, x=-0.10, z=0.13, az=-12, el=11, d=1.20), 0.45),
        (m["to_hon"] + 6, g(low, x=-0.05, z=0.12, az=10, el=9, d=1.02), 0.55),
        (m["xoay"] - 4, g(low, x=-0.06, z=0.12, az=20, el=10, d=1.05), 0.55),
        (m["trong_vat"] + 6, g(low, x=-0.10, z=0.17, az=-6, el=9, d=1.40), 0.45),
        (m["tuong_xong"] + 24, g(low, x=-0.02, z=0.20, az=8, el=11, d=1.75), 0.35),
        (m["leo_bai"] - 22, g(right, x=0.02, z=0.20, az=17, el=14, d=1.25), 0.65),
        (m["bam_day"] - 10, g(right, x=0.28, z=0.28, az=8, el=11, d=1.00), 0.80),
        (m["du_vot"] - 6, g(right, x=0.34, z=0.42, az=1, el=12, d=1.12), 0.80),
        (m["du_vot"] + 20, g(right, x=0.45, z=0.50, az=10, el=14, d=1.35), 0.85),
        (m["ra_ngoai"] + 4, g(right, x=0.62, y=-0.05, z=0.12, az=21, el=20, d=1.12), 0.85),
        (m["nhin"] + 40, g(right, x=0.85, y=-0.18, z=0.08, az=26, el=25, d=1.05), 0.85),
        (m["lap_nap"] - 12, g(right, x=0.90, y=-0.15, z=0.10, az=8, el=20, d=1.20), 0.80),
        (m["lap_nap"] + 20, g(right, x=0.30, z=0.42, az=0, el=22, d=1.62), 0.60),
        (m["lap_nap"] + 48, g(wide, x=0.06, z=0.40, az=-14, el=30, d=1.55), 0.10),
        (m["anh_den"] + 34, g(right, x=0.18, z=0.36, az=-2, el=12, d=1.20), 0.35),
        (m["thu_leo"] + 6, g(right, x=0.27, z=0.33, az=10, el=16, d=1.00), 0.55),
        (m["het_loi"] + 6, g(right, x=0.27, z=0.33, az=0, el=21, d=0.95), 0.55),
        (m["quay_ve"] + 6, g(right, x=0.23, z=0.27, az=-14, el=10, d=0.84), 0.55),
        (m["ngu"] + 12, g(right, x=0.23, z=0.27, az=-22, el=10, d=0.78), 0.50),
        (m["va_tu"] + 50, g(right, x=0.14, z=0.25, az=-12, el=13, d=1.55), 0.15),
        (TONG, wide, 0.0),
    ]


def duong_bay(plan, r):
    """Per-frame (target, azimuth, elevation, distance)."""
    at = np.arange(1, TONG + 1)
    keys = [p[0] for p in plan]
    assert keys == sorted(set(keys)), "camera keys out of order"
    col = lambda f: noi_muot(keys, [f(p) for p in plan], at)
    base = np.stack([col(lambda p, i=i: p[1][0][i]) for i in range(3)], 1)
    weight = col(lambda p: p[2])[:, None]
    head = np.array([r.vi_tri_dau(int(f)) for f in at])
    k = np.exp(-0.5 * (np.arange(-24, 25) / 8) ** 2)
    k /= k.sum()
    head = np.stack([np.convolve(np.pad(head[:, i], 24, "edge"), k, "valid") for i in range(3)], 1)
    target = base + weight * (head - base)
    drift = 1.6 * np.sin(at / 47) * np.minimum(1, np.minimum(at - 1, TONG - at) / 60)
    return target, col(lambda p: p[1][1]) + drift, col(lambda p: p[1][2]), col(lambda p: p[1][3])


def chieu_man_hinh(pose, points):
    """Project one world point per frame to 1080x1920 pixels (same lens and shift as CameraRig)."""
    target, az, el, dist = pose
    a, e = np.radians(az), np.radians(el)
    back = np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], 1)
    eye = target + back * dist[:, None]
    right = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    up = np.cross(back, right)
    rel = points - eye
    depth = -(rel * back).sum(1)
    scale = 45 / 36 * 1920 / depth
    return np.stack([540 + (rel * right).sum(1) * scale, 960 - (rel * up).sum(1) * scale - 0.05 * 1920], 1)


def build():
    scene = init_scene(TONG)
    sun, bg = build_room(scene)
    tank, b = build_terrarium((0.0, 0.0), TOP_Z, water_level=NUOC, substrate_depth=NEN,
                              size=(0.90, 0.45, 0.42))
    water = next(o for o in tank.children if o.name.startswith("water"))
    bank, lamp, tub = dung_vat(scene, b, tank, water)
    dung_anh_sang(sun, bg)
    r = dien_xuat(bank, b)
    r.ghi()

    rig = CameraRig(scene)
    man_dem(rig.cam)
    pose = duong_bay(bay(b, bank), r)
    for i in range(TONG):
        rig.set(i + 1, tuple(pose[0][i]), float(pose[1][i]), float(pose[2][i]), float(pose[3][i]))
    scene["establishing_frames"] = [TONG - 12, TONG]

    head = np.array([r.vi_tri_dau(f) for f in range(1, TONG + 1)])
    fixed = {"bai": (0.235, 0.03, bank.mat_bai), "mat_nuoc": (-0.18, -0.12, T(NUOC)), "vung_nuoc": (-0.16, -0.15, T(0.13)),
             "day_be": (-0.115, -0.15, T(0.09))}
    out = {"dau": chieu_man_hinh(pose, head)}
    out.update({k: chieu_man_hinh(pose, np.repeat(np.array(v)[None], TONG, 0)) for k, v in fixed.items()})
    path = ROOT / "bo_nho_dem" / "tap01_toa_do.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({k: np.round(v, 1).tolist() for k, v in out.items()}), encoding="utf-8")

    # the flight must never rest: longest run of frames with almost no camera motion
    a, e = np.radians(pose[1]), np.radians(pose[2])
    eye = pose[0] + np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], 1) * pose[3][:, None]
    speed = np.linalg.norm(np.diff(eye, axis=0), axis=1) * 30
    still = run = where = 0
    for i, v in enumerate(speed):
        run = run + 1 if v < 0.010 else 0
        if run > still:
            still, where = run, i + 2
    print(f"CAMERA: max {speed.max():.2f} m/s, longest rest {still} frames (ends f{where})")
    assert still <= 30, "camera rests for more than a second"


if __name__ == "__main__":
    build()
    save_blend(ROOT / "bo_nho_dem" / "tap01_rua.blend")
