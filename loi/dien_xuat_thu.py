"""Snappy acting shared by all animals: six faces and two cartoon easings.

An animal takes part by having channels (thu.a, indexed by Blender frame):
    mi     eyelids 0..1        cuoi   happy ^ ^ eyes 0..1       mo_to  wide eyes, small pupils 0..1
    co     neck reach          co_doc neck pitch                mieng  jaw (degrees)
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
