"""Clamp-on basking lamp with a warm light cone that fades in and out."""
from loi.hinh_khoi import box, disc, ellipsoid
from loi.vat_lieu_toon import ALPHA_NON_DEN, flat, lin, toon, vat_lieu_non_den
from loi.vien_muc import skip_outline
from vat_the.khoi_phu_tro import goc_rong, khoa_gia_tri, nut, ong, tron_xoay


class DenSuoi:
    """Clamps on the back rim above (x, y); shines straight down on z_chieu."""

    def __init__(self, bounds, x, y, z_chieu, ten="den_suoi", chao="#D9574A", sang="#FFD978", bong="#FFE9A0", ban_kinh=0.128):
        """chao: shade colour; sang / bong: light and bulb colour (heat = warm, UVB = cool white)."""
        b = bounds
        rim = b.rim_top_z
        back_in, back_out = b.inner_y[1], b.inner_y[1] + b.wall_t
        self.root = root = goc_rong(ten, (x, y, rim))
        dark, metal = toon("#2F2D36"), toon(chao)
        dy = back_out - y
        # clamp: jaws on both sides of the rim, joined above it
        box("ngam_ngoai", (0.05, 0.014, 0.062), (0, dy + 0.018, -0.012), dark, 0.003, thickness=0.004, parent=root)
        box("ngam_trong", (0.05, 0.010, 0.040), (0, back_in - y - 0.017, -0.004), dark, 0.003, thickness=0.004, parent=root)
        box("ngam_tren", (0.05, dy + 0.025 - (back_in - y - 0.022), 0.012),
            (0, (dy + 0.025 + back_in - y - 0.022) / 2, 0.0165), dark, 0.003, thickness=0.004, parent=root)
        h = 0.185
        ong("can_den", [(0, dy + 0.018, 0.024), (0, dy + 0.018, h * 0.7), (0, dy - 0.03, h + 0.075), (0, 0.03, h + 0.085),
                        (0, 0, h + 0.072)], 0.0065, dark, parent=root)
        tron_xoay("chao_den", [(0.066, h), (0.060, h + 0.030), (0.034, h + 0.062), (0.018, h + 0.074), (0.001, h + 0.076),
                               (0.001, h + 0.068), (0.030, h + 0.054), (0.054, h + 0.026), (0.060, h)], metal, parent=root,
                  thickness=0.005, closed=True)
        self.bong_tat, self.bong_sang = "#CFC9BB", bong
        self.bong = ellipsoid("bong_den", (0.030, 0.030, 0.026), (0, 0, h + 0.012), flat(self.bong_tat, "bong_den" if ten == "den_suoi" else f"bong_{ten}"),
                              outline=False, parent=root)
        low = z_chieu - rim + 0.004
        mat, self.muc = vat_lieu_non_den(sang, 0.0, f"chum_sang_{ten}", mo_theo_z=(low, 0.35, h, 1.0))
        cone = tron_xoay("chum_sang", [(ban_kinh, low), (0.050, h - 0.002)], mat, parent=root, outline=False)
        mat2, self.muc_vung = vat_lieu_non_den(sang, 0.0, f"vung_am_{ten}")
        pool = disc("vung_am", ban_kinh - 0.002, 0.0015, (0, 0, low - 0.002), mat2, axis="Z", outline=False, parent=root)
        for ob in (cone, pool, self.bong):
            skip_outline(ob).visible_shadow = False

    def bat(self, f0, f1, muc=0.16):
        """Fade the lamp to `muc` (0 = off, capped at ALPHA_NON_DEN) between two frames."""
        muc = min(muc, ALPHA_NON_DEN)
        for sock, value in ((self.muc.outputs[0], muc), (self.muc_vung.outputs[0], muc * 0.9)):
            khoa_gia_tri(sock, (f0, sock.default_value), (f1, value))
        glow = nut(self.bong.data.materials[0], "ShaderNodeEmission").inputs["Color"]
        khoa_gia_tri(glow, (f0, tuple(glow.default_value)), (f1, lin(self.bong_sang if muc > 0 else self.bong_tat)))
