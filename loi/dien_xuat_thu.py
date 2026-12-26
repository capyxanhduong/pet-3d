"""Snappy acting shared by all animals: six faces, two cartoon easings, and bristling fur.

An animal takes part by having channels (thu.a, indexed by Blender frame):
    mi     eyelids 0..1        cuoi   happy ^ ^ eyes 0..1       mo_to  wide eyes, small pupils 0..1
    co     neck reach          co_doc neck pitch                mieng  jaw (degrees)
Furry animals (vat_the/meo_nha.py) add, all 0..1:
    xu_long    fur spikes along spine and tail   cong_lung  arched back   dung_duoi  tail straight up
"""
import numpy as np

#                  mi    cuoi  mo_to  co     co_doc  mieng
BIEU_CAM = {
    "binh_thuong": (0.00, 0.0, 0.0, 1.00, 0, 0),
    "vui":         (0.00, 1.0, 0.0, 1.20, 8, 9),
    "hoang_lo":    (0.00, 0.0, 1.0, 1.25, 10, 8),      # never closes the eyes
    "gian":        (0.38, 0.0, 0.0, 1.30, -6, 6),
    "met":         (0.55, 0.0, 0.0, 0.80, -14, 0),
    "ngu":         (1.00, 0.0, 0.0, 0.70, -10, 0),
}
KENH_MAT = ("mi", "cuoi", "mo_to")
KENH_THE = ("co", "co_doc", "mieng")


def nhay_bat(u, do_nay=1.4):
    """Ease 0 -> 1 with a small overshoot."""
    u = np.clip(u, 0, 1) - 1
    return 1 + (do_nay + 1) * u ** 3 + do_nay * u ** 2


def giat_minh(mang, frame, bien_do, do_dai=6):
    """A sharp 3-6 frame jolt added on top of a channel: two frames out, a quick settle back."""
    u = np.arange(do_dai + 1) / do_dai
    rise = 2 / do_dai
    pulse = np.where(u <= rise, u / rise, np.clip(1 - (u - rise) / (1 - rise), 0, 1) ** 2)
    end = min(len(mang), frame + do_dai + 1)
    mang[frame:end] += bien_do * pulse[:end - frame]


def bieu_cam(thu, ten, f0, f1=None, vao=5, tu_the=True):
    """Snap to a face at f0 and hold it until f1 (None: for good). tu_the=False: eyes only."""
    values = dict(zip(KENH_MAT + KENH_THE, BIEU_CAM[ten]))
    n = len(thu.a["mi"])
    end = n - 1 if f1 is None else f1
    for k in KENH_MAT + (KENH_THE if tu_the else ()):
        a = thu.a[k]
        u = np.clip(np.arange(end - f0 + 1) / max(1, vao), 0, 1)
        s = nhay_bat(u) if k in KENH_THE else u * u * (3 - 2 * u)
        a[f0:end + 1] = a[f0] + (values[k] - a[f0]) * s
        if f1 is None:
            a[end:] = values[k]
    if ten == "hoang_lo":
        giat_minh(thu.a["co"], f0, -0.45)
        giat_minh(thu.a["co_doc"], f0, 14)


# ------------------------------------------------------------------------------------- bristling fur
KENH_LONG = ("xu_long", "cong_lung", "dung_duoi")


def xu_long(thu, f0, f1=None, muc=1.0, vao=4, ra=14, cong=1.0, duoi=1.0):
    """Bristle at f0 (snaps up in `vao` frames, with overshoot), settle again from f1 on over `ra` frames.

    muc: spikes 0..1; cong / duoi: how much of it goes into the arched back and the raised tail.
    """
    n = len(thu.a["xu_long"])
    stop = n - 1 if f1 is None else min(n - 1, f1)
    for k, goal in zip(KENH_LONG, (muc, muc * cong, muc * duoi)):
        a = thu.a[k]
        rest = a[f0]
        u = np.arange(stop - f0 + 1) / max(1, vao)
        a[f0:stop + 1] = rest + (goal - rest) * nhay_bat(u)
        a[stop:] = goal
        if f1 is not None and stop < n - 1:
            u = np.clip(np.arange(n - stop) / max(1, ra), 0, 1)
            a[stop:] = goal + (rest - goal) * u * u * (3 - 2 * u)


def cong_song_lung(diem, muc, cao=0.05):
    """Arch a spine: points (n, 3) from neck to rump; the middle rises by muc * cao, both ends stay put."""
    p = np.array(diem, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    p[:, 2] += muc * cao * np.sin(np.pi * s / s[-1]) ** 0.8
    return p


def dung_duoi(diem, muc, ngua=0.12):
    """Raise a tail: points (n, 3) from root to tip bend towards straight up (muc = 1), leaning back by `ngua`."""
    p = np.array(diem, float)
    seg = np.diff(p, axis=0)
    size = np.linalg.norm(seg, axis=1, keepdims=True)
    back = np.array([seg[0, 0], seg[0, 1], 0.0])
    back /= max(np.linalg.norm(back), 1e-9)
    up = np.array([0, 0, 1.0]) + back * ngua
    way = seg / size * (1 - muc) + up / np.linalg.norm(up) * muc
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    return np.vstack([p[:1], p[0] + np.cumsum(way * size, axis=0)])


def luoi_gai_long(diem, huong, muc, so_gai=11, cao=0.022, day=0.010, chim=0.006, nga=0.45, vuot=0.55):
    """Saw-toothed crest along a curve: spine, or a side of the tail. Returns (vertices, faces).

    diem: points (n, 3) on the skin, front to back. huong: outward direction, (3,) or (n, 3).
    muc 0: folded away `chim` metres under the skin. 1: spikes `cao` high, leaning back by `nga`, tallest mid-crest
    (vuot: how much shorter the end spikes are). The topology never changes, so two calls make a shape key.
    """
    p = np.array(diem, float)
    h = np.broadcast_to(np.array(huong, float), p.shape)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = np.linspace(0, s[-1], so_gai + 1)
    mid = (at[:-1] + at[1:]) / 2
    noi = lambda v, t: np.stack([np.interp(t, s, v[:, i]) for i in range(3)], 1)
    a, b, m, up = noi(p, at[:-1]), noi(p, at[1:]), noi(p, mid), noi(h, mid)
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    along = b - a
    side = np.cross(along, up)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    tall = cao * (1 - vuot * np.abs(2 * mid / s[-1] - 1) ** 1.6) * np.where(np.arange(so_gai) % 2, 0.78, 1.0)
    root = -up * chim
    tip = m + root + (up * (tall + chim)[:, None] + along * nga) * muc
    quad = [a + root, m + root - side * day, b + root, m + root + side * day, tip]
    verts = np.stack(quad, 1).reshape(-1, 3)
    faces = [tuple(5 * i + k for k in f) for i in range(so_gai) for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0))]
    return verts, faces


def tao_gai_long(ten, diem, huong, mat, parent=None, **k):
    """Crest mesh with a shape key "xu" (0 hidden under the skin, 1 bristling). Line Art inks every tooth.

    Bake thu.a["xu_long"] onto obj.data.shape_keys.key_blocks["xu"].value; options as in luoi_gai_long().
    """
    import bpy

    from .vien_muc import add_outline
    flat, faces = luoi_gai_long(diem, huong, 0.0, **k)
    raised, _ = luoi_gai_long(diem, huong, 1.0, **k)
    me = bpy.data.meshes.new(ten)
    me.from_pydata(flat.tolist(), [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(ten, me)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob.shape_key_add(name="phang")
    key = ob.shape_key_add(name="xu")
    key.slider_max = 1.3                                # room for the overshoot of xu_long()
    key.data.foreach_set("co", raised.ravel())
    add_outline(ob, 0.003)
    return ob
