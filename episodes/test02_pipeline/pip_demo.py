"""Test #2, picture-in-picture (75 frames): close-up of the snake finding the water bowl. No tank.

blender -b --factory-startup --python-exit-code 1 --python episodes/test02_pipeline/pip_demo.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from assets.corn_snake import RADIUS, build_snake  # noqa: E402
from assets.water_bowl import build_water_bowl  # noqa: E402
from core.camera_rig import CameraRig  # noqa: E402
from core.curve_utils import arc_length_at, fillet_path  # noqa: E402
from core.room_stage import TOP_Z, build_room  # noqa: E402
from core.scene_base import init_scene, save_blend  # noqa: E402

FRAMES = 75


def build():
    scene = init_scene(FRAMES, pip=True)
    build_room(scene)
    g = TOP_Z + RADIUS
    points, _ = fillet_path([(-1.05, 0.10, g), (-0.55, 0.10, g), (-0.30, -0.06, g), (0.10, -0.06, g)],
                            2.5 * RADIUS * 1.25)
    snake = build_snake(points)
    end = arc_length_at(snake.curve, len(points) - 1) - 0.055
    for frame, head in ((1, end - 0.10), (45, end), (FRAMES, end)):
        snake.slide_to(frame, head)
    build_water_bowl(0.17, -0.06, TOP_Z)["role"] = "prop"

    # a close-up never shows the whole snake, so no establishing_frames; the head is still checked
    cam = CameraRig(scene, shift_y=0.015)
    cam.set(1, (0.02, -0.05, 0.82), 12, 24, 1.05)
    cam.move_to(FRAMES, (0.06, -0.05, 0.81), 20, 26, 0.88)


if __name__ == "__main__":
    build()
    save_blend(ROOT / "cache" / "test02_pip_demo.blend")
