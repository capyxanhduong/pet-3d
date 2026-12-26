"""Test #2, main shot (240 frames): the snake lies in a dry tank, a water bowl drops in, it goes to drink.

blender -b --factory-startup --python-exit-code 1 --python tap/test02_quy_trinh/canh_chinh.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from vat_the.ran_ngo import RADIUS, build_snake  # noqa: E402
from vat_the.chen_nuoc import build_water_bowl  # noqa: E402
from loi.may_quay import CameraRig  # noqa: E402
from loi.duong_cong import arc_length_at, fillet_path  # noqa: E402
from loi.chuong_nuoi import add_prop  # noqa: E402
from loi.boi_canh_phong_cu import TOP_Z, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, save_blend  # noqa: E402
from loi.be_kinh import build_terrarium  # noqa: E402

FRAMES = 240
DROP = 140      # lands at f158, on "đáy bể"


def build():
    scene = init_scene(FRAMES)
    build_room(scene)
    _, b = build_terrarium((0.0, 0.0), TOP_Z, size=(0.90, 0.45, 0.42))
    right, back, g = b.inner_x[1], b.inner_y[1], b.floor_z + RADIUS

    # resting U along the back and front glass, ending in front of the place for the bowl
    lane, left, turn = 0.112, b.inner_x[0] + 0.07, right - 0.11
    points, _ = fillet_path([(0.10, lane, g), (left, lane, g), (left, -lane, g), (turn, -lane, g),
                             (turn, 0.02, g)], 2.5 * RADIUS * 1.25)
    snake = build_snake(points)
    end = arc_length_at(snake.curve, len(points) - 1) - 0.045
    for frame, head in ((1, end - 0.17), (30, end - 0.17), (DROP, end - 0.15), (170, end - 0.15), (222, end),
                        (FRAMES, end)):
        snake.slide_to(frame, head)

    bowl = build_water_bowl(right - 0.10, back - 0.10, b.floor_z)
    add_prop(bowl, DROP, "drop_bounce", height=0.6, duration=18)

    cam = CameraRig(scene)
    cam.set(1, (0.0, 0.0, 0.98), 0, 16, 3.00)
    cam.move_to(22, (0.03, -0.01, 1.05), 10, 16, 2.55)      # 0.7 s hook
    cam.move_to(150, (0.05, -0.01, 1.05), 14, 17, 2.45)
    cam.move_to(232, (0.17, -0.02, 0.96), 22, 20, 1.85)     # in on the bowl
    scene["establishing_frames"] = [1, 8]


if __name__ == "__main__":
    build()
    save_blend(ROOT / "bo_nho_dem" / "test02_canh_chinh.blend")
