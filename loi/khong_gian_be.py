"""Where things can stand and what is solid: no more hand-typed Z next to props.

    kg = KhongGianBe(bounds)
    kg.dang_ky_mat("day", x0, x1, y0, y1, z)                 # flat floor
    kg.dang_ky_mat("doc", x0, x1, y0, y1, lambda x, y: ...)  # ramp, z_tai must be linear
    kg.dat_len_mat(rua, "doc", x, y, tu=f0, den=f1)          # z and tilt come from the surface
    kg.bam_mat(rua, ["day", "doc", "dao"], f0, f1)           # keep a walking path glued to them
    kg.luu(scene)                                            # read back by cong_cu/kiem_tra.py

Surfaces whose name starts with "nuoc" are water levels, not something to stand on.
"""
import json
import math

import numpy as np

MAI_SAU = 999999


def _trai(kenh, a, z, need, sign):
    """Add a correction of at least `need`, spread in time so the path stays smooth."""
    pad = 24
    wide = np.max([np.roll(np.pad(need, pad), k) for k in range(-9, 10)], 0)[pad:-pad]
    k = np.exp(-0.5 * (np.arange(-12, 13) / 4) ** 2)
    soft = np.maximum(np.convolve(np.pad(wide, 12, "edge"), k / k.sum(), "valid"), need)
    kenh[a:z + 1] += sign * soft


def _lan(value, on, vao, ra):
    """Keep `value` where `on`; elsewhere let the nearest such value fade out over vao / ra frames."""
    idx = np.flatnonzero(on)
    if not len(idx):
        return np.zeros_like(value)
    i = np.arange(len(value))
    k = np.searchsorted(idx, i)
    nxt, prv = idx[np.minimum(k, len(idx) - 1)], idx[np.maximum(k - 1, 0)]
    before = np.where(nxt >= i, np.clip(1 - (nxt - i) / max(1, vao), 0, 1), 0)
    after = np.where(prv <= i, np.clip(1 - (i - prv) / max(1, ra), 0, 1), 0)
    before, after = (w * w * (3 - 2 * w) for w in (before, after))
    return np.where(on, value, value[nxt] * before * (before >= after) + value[prv] * after * (after > before))


class KhongGianBe:
    def __init__(self, bounds=None):
        self.bounds = bounds
        self.mat, self.vat_can = [], []

    # ------------------------------------------------------------------ register
    def dang_ky_mat(self, ten, x0, x1, y0, y1, z_tai, phap_tuyen=None, tu_frame=1, den_frame=MAI_SAU, vat=None):
        """z_tai: a height, or a linear function (x, y) -> z. `vat`: the prop object this surface belongs to."""
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        if callable(z_tai):
            z00 = z_tai(x0, y0)
            a, b = (z_tai(x1, y0) - z00) / (x1 - x0), (z_tai(x0, y1) - z00) / (y1 - y0)
        elif phap_tuyen is not None:
            nx, ny, nz = phap_tuyen
            a, b = -nx / nz, -ny / nz
            z00 = z_tai + a * (x0 - (x0 + x1) / 2) + b * (y0 - (y0 + y1) / 2)
        else:
            z00, a, b = z_tai, 0.0, 0.0
        self.mat.append({"ten": ten, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "a": a, "b": b, "c": z00 - a * x0 - b * y0,
                         "tu": tu_frame, "den": den_frame, "vat": getattr(vat, "name", vat) or ""})

    def dang_ky_vat_can(self, ten, x0, x1, y0, y1, z0, z1, tu_frame=1, den_frame=MAI_SAU, day=None):
        """day: the way day_ra() pushes animals out of it: "x+", "x-", "y+", "y-", "z+" (None: never)."""
        self.vat_can.append({"ten": ten, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "z0": z0, "z1": z1,
                             "tu": tu_frame, "den": den_frame, "day": day})

    # ------------------------------------------------------------------ query
    def z_mat(self, ten, x, y, frame=None):
        """Height of the named surface(s) under (x, y); the highest one that covers the point, else None."""
        names = (ten,) if isinstance(ten, str) else tuple(ten)
        best = None
        for m in self.mat:
            if m["ten"] not in names or (frame is not None and not m["tu"] <= frame <= m["den"]):
                continue
            if m["x0"] - 1e-6 <= x <= m["x1"] + 1e-6 and m["y0"] - 1e-6 <= y <= m["y1"] + 1e-6:
                z = m["a"] * x + m["b"] * y + m["c"]
                if best is None or z > best[0]:
                    best = (z, m["a"], m["b"])
        return best

    def _dat(self, thu, ten, x, y, huong, bu_z, frame=None):
        hit = self.z_mat(ten, x, y, frame)
        if hit is None:                                 # not there yet, but nose, feet or tail may be
            c, s, k = math.cos(math.radians(huong)), math.sin(math.radians(huong)), getattr(thu, "s", 1.0)
            near = [self.z_mat(ten, x + k * (c * u - s * v), y + k * (s * u + c * v), frame)
                    for u, v in ((0.15, 0), (0.10, 0.05), (0.10, -0.05), (0.05, 0.10), (0.05, -0.10), (-0.05, 0.09), (-0.05, -0.09), (-0.10, 0))]
            near = [n[0] for n in near if n]
            return (max(near) + thu.dung + bu_z, None, None) if near else None
        z, a, b = hit
        c, s = math.cos(math.radians(huong)), math.sin(math.radians(huong))
        reach = 0.05 * getattr(thu, "s", 1.0)
        ends = [self.z_mat(ten, x + k * c * reach, y + k * s * reach, frame) for k in (1, -1)]
        if all(ends):                                   # a concave corner: rest on nose and tail
            z = max(z, (ends[0][0] + ends[1][0]) / 2)
        steep = math.sqrt(1 + a * a + b * b)            # clearance is measured square to the slope
        return (z + (thu.dung + bu_z) * steep, math.degrees(math.atan(a * c + b * s)), math.degrees(math.atan(-a * s + b * c)))

    def _dinh(self, ten, p, frames):
        """Height of the named surfaces under points p (frames, n, 3); -9 where there is none."""
        top = np.full(p.shape[:2], -9.0)
        for m in self.mat:
            if m["ten"] in ten:
                on = ((p[:, :, 0] >= m["x0"]) & (p[:, :, 0] <= m["x1"]) & (p[:, :, 1] >= m["y0"]) & (p[:, :, 1] <= m["y1"])
                      & ((frames >= m["tu"]) & (frames <= m["den"]))[:, None])
                top = np.where(on, np.maximum(top, m["a"] * p[:, :, 0] + m["b"] * p[:, :, 1] + m["c"]), top)
        return top

    # ------------------------------------------------------------------ animals
    def dat_len_mat(self, thu, ten_mat, x, y, bu_z=0.002, tu=None, den=None, huong=None, chuyen=8):
        """Rest `thu` on a surface at (x, y). Returns (x, y, z, pitch, roll).

        With tu: ease there over `chuyen` frames from tu and hold until `den` (default: for good).
        """
        if huong is None:
            huong = float(thu.a["huong"][tu or 1])
        put = self._dat(thu, ten_mat, x, y, huong, bu_z, tu)
        if put is None:
            raise ValueError(f"({x:.3f}, {y:.3f}) is not on surface {ten_mat}")
        z, nga, nghieng = put[0], put[1] or 0.0, put[2] or 0.0
        if tu is not None:
            end = len(thu.a["x"]) - 1 if den is None else den
            u = np.clip(np.arange(end - tu + 1) / max(1, chuyen), 0, 1)
            u = u * u * (3 - 2 * u)
            for k, v in (("x", x), ("y", y), ("z", z), ("nga", nga), ("nghieng", nghieng), ("huong", huong)):
                a = thu.a[k]
                if k == "huong":
                    v = a[tu] + (v - a[tu] + 180) % 360 - 180
                a[tu:end + 1] = a[tu] + (v - a[tu]) * u
                if den is None:
                    a[end:] = v
        return x, y, z, nga, nghieng

    def bam_mat(self, thu, ten_mat, tu, den, bu_z=0.002, vao=8, ra=8):
        """Glue the path to the surface(s) from tu to den: z and pitch follow x, y, heading.

        Exact on every frame that is over a surface. Before and after, the correction fades out over
        `vao` / `ra` frames, reaching outside tu..den too (0: not at all, next to a camera cut).
        Needs thu.diem_bung(f0, f1) -> (belly, whole animal) points. Returns the set of frames in contact.
        """
        names = (ten_mat,) if isinstance(ten_mat, str) else tuple(ten_mat)
        a, z = max(1, tu - vao), min(len(thu.a["x"]) - 1, den + ra)
        frames = np.arange(a, z + 1)
        inside = (frames >= tu) & (frames <= den)
        over = np.zeros(len(frames), bool)
        pitch = np.zeros(len(frames))
        for i in np.flatnonzero(inside):
            f = frames[i]
            put = self._dat(thu, names, thu.a["x"][f], thu.a["y"][f], thu.a["huong"][f], bu_z, f)
            if put is not None and put[1] is not None:
                over[i], pitch[i] = True, put[1] - thu.a["nga"][f]
        if not over.any():
            return set()
        thu.a["nga"][a:z + 1] += _lan(np.convolve(np.pad(_lan(pitch, over, vao, ra), 3, "edge"), np.ones(7) / 7, "valid"), inside, vao, ra)
        # the belly itself is laid on the surface, whatever the pitch, roll and wobble of the moment
        belly, front = thu.diem_bung(a, z)
        need = (self._dinh(names, belly, frames) + bu_z - belly[:, :, 2]).max(1)
        nose = (self._dinh(names, front, frames) + bu_z - front[:, :, 2]).max(1)
        lift = np.where(over, need, np.maximum(0, np.maximum(need, nose)))
        held = inside & (over | (lift > 0))
        thu.a["z"][a:z + 1] += _lan(lift, held, vao, ra)
        return set(frames[held].tolist())

    # ------------------------------------------------------------------ paths
    def _dang_co(self, frame):
        return [v for v in self.vat_can if v["tu"] <= frame <= v["den"]]

    def ne_vat_can(self, diem_list, ban_kinh, frame, buoc=0.04):
        """Resample the path and push every point out of the blockers (sideways, the shortest way)."""
        pts = [np.array(diem_list[0], float)]
        for a, b in zip(diem_list, diem_list[1:]):
            a, b = np.array(a, float), np.array(b, float)
            n = max(1, int(math.ceil(np.linalg.norm(b - a) / buoc)))
            pts += [a + (b - a) * i / n for i in range(1, n + 1)]
        for p in pts:
            for v in self._dang_co(frame):
                lo = np.array((v["x0"], v["y0"], v["z0"])) - ban_kinh
                hi = np.array((v["x1"], v["y1"], v["z1"])) + ban_kinh
                if np.all(p > lo) and np.all(p < hi):
                    moves = [(p[0] - lo[0], 0, lo[0]), (hi[0] - p[0], 0, hi[0]), (p[1] - lo[1], 1, lo[1]), (hi[1] - p[1], 1, hi[1])]
                    if self.bounds is not None:         # never push an animal through the glass
                        walls = (self.bounds.inner_x, self.bounds.inner_y)
                        moves = [m for m in moves if walls[m[1]][0] + ban_kinh <= m[2] <= walls[m[1]][1] - ban_kinh] or moves
                    _, axis, value = min(moves)
                    p[axis] = value
        return [tuple(p) for p in pts[1:]]

    def day_ra(self, thu, f0, f1, ho=0.004, lan=4):
        """Push the baked path out of every blocker that has a push direction, smoothly.

        thu._diem_bao(f0, f1) -> (frames, points, 3) wraps the whole animal.
        """
        worst = 0.0
        for _ in range(lan):
            worst = 0.0
            for v in self.vat_can:
                a, z = max(f0, v["tu"]), min(f1, v["den"])
                if not v["day"] or z <= a:
                    continue
                p = thu._diem_bao(a, z)
                lo = np.array((v["x0"], v["y0"], v["z0"])) - ho
                hi = np.array((v["x1"], v["y1"], v["z1"])) + ho
                inside = np.all((p > lo) & (p < hi), axis=2)
                if not inside.any():
                    continue
                axis, up = "xyz".index(v["day"][0]), v["day"][1] == "+"
                need = np.where(inside, hi[axis] - p[:, :, axis] if up else p[:, :, axis] - lo[axis], 0).max(1)
                worst = max(worst, float(need.max()))
                _trai(thu.a[v["day"][0]], a, z, need, 1 if up else -1)
            if worst < 1e-3:
                break
        return worst

    def tach_truc_y(self, thu1, thu2, f0, f1, kc_toi_thieu=0.14, gan_x=0.19, ben=None):
        """While two animals pass each other (close in x), push them apart in y, smoothly.

        ben: +1 keeps thu1 at the larger y, -1 at the smaller (default: as they are when closest in x).
        """
        a, b = thu1.a, thu2.a
        s = slice(f0, f1 + 1)
        dx = np.abs(a["x"][s] - b["x"][s])
        dy = a["y"][s] - b["y"][s]
        side = float(ben) if ben else (1.0 if dy[dx.argmin()] >= 0 else -1.0)
        near = np.clip((gan_x - dx) / 0.04 + 1, 0, 1)
        need = np.maximum(kc_toi_thieu - dy * side, 0) * near
        if need.max() <= 0:
            return 0.0
        wide = np.max([np.roll(np.pad(need, 24), k) for k in range(-10, 11)], 0)[24:-24]
        k = np.exp(-0.5 * (np.arange(-12, 13) / 4) ** 2)
        soft = np.maximum(np.convolve(np.pad(wide, 12, "edge"), k / k.sum(), "valid"), need)
        fade = np.minimum(1, np.minimum(np.arange(len(soft)), np.arange(len(soft))[::-1]) / 10)
        a["y"][s] += side * soft / 2 * fade
        b["y"][s] -= side * soft / 2 * fade
        return float(need.max())

    # ------------------------------------------------------------------ save
    def luu(self, scene):
        scene["khong_gian_be"] = json.dumps({"mat": self.mat, "vat_can": self.vat_can})
