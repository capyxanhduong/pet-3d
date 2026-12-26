"""Five review stills of the V2 room -> xuat/duyet_phong_v2.jpg (no video).

blender -b --factory-startup --python-exit-code 1 --python canh_test/duyet_phong_moi.py
python cong_cu/anh_xem_nhanh.py bo_nho_dem/duyet_phong xuat/duyet_phong_v2.jpg
"""
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from loi.be_kinh import build_terrarium  # noqa: E402
from loi.boi_canh_phong import TOP_Z, animate_lighting, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, save_blend  # noqa: E402
from loi.hinh_khoi import ellipsoid  # noqa: E402
from loi.may_quay import CameraRig, goc_cheo, goc_toan_canh  # noqa: E402
from loi.vat_lieu_toon import toon  # noqa: E402
from loi.vien_muc import net_toi_thieu  # noqa: E402

OUT = ROOT / "bo_nho_dem" / "duyet_phong"


def nhin_ra_ben(pose, dx, zoom):
    """The 3/4 presets aim at the tank; slide the aim sideways so the neighbour behind it comes into frame."""
    target, az, el, dist = pose
    return (target + Vector((dx, 0.15, 0.02)), az, el, dist * zoom)


def main():
    scene = init_scene(120)
    sun, bg = build_room(scene)
    _, b = build_terrarium((0, 0), TOP_Z, water_level=0.16, substrate_depth=0.03)
    ellipsoid("da_mau", (0.085, 0.070, 0.062), (0.22, 0.02, b.floor_z + 0.052), toon("#9AA3A8"), thickness=0.006)
    animate_lighting(sun, bg, 70, 78, "dusk")
    animate_lighting(sun, bg, 90, 100, "night")

    rig = CameraRig(scene)
    # the right-hand camera looks across to the left side of the room, and the other way round
    shots = ((1, goc_toan_canh(b)), (30, nhin_ra_ben(goc_cheo(b, "phai"), -1.55, 1.15)),
             (60, nhin_ra_ben(goc_cheo(b, "trai"), 1.55, 1.15)), (80, goc_toan_canh(b)), (110, goc_toan_canh(b)))
    for frame, pose in shots:
        (rig.set if frame == 1 else rig.cut_to)(frame, *pose)
    print("PHONG:", len(scene.objects), "objects,", sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH"), "faces")
    save_blend(ROOT / "bo_nho_dem" / "duyet_phong.blend")

    shutil.rmtree(OUT, ignore_errors=True)
    r = scene.render
    r.resolution_x, r.resolution_y, scene.eevee.taa_render_samples = 540, 960, 16
    net_toi_thieu(scene)
    r.image_settings.media_type, r.image_settings.file_format = "IMAGE", "PNG"
    for frame, _ in shots:
        scene.frame_set(frame)
        r.filepath = str(OUT / f"f{frame:05d}.png")
        bpy.ops.render.render(write_still=True)
    print("DUYET PHONG: 5 stills in", OUT)


if __name__ == "__main__":
    main()
