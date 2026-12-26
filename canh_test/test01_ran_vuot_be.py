"""Test Replica #1: corn snake climbs out of its tank. 240 frames @ 30fps, 9:16.

Build and save:  blender -b --factory-startup --python canh_test/test01_ran_vuot_be.py
One take: snake already in the tank at f001, 0.7 s hook push-in, dusk f045-f068, climbs out, camera follows.
"""
import sys
from pathlib import Path

from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vat_the.ran_ngo import RADIUS, build_snake  # noqa: E402
from loi.may_quay import CameraRig  # noqa: E402
from loi.duong_cong import arc_length_at, fillet_path  # noqa: E402
from loi.chuong_nuoi import build_climb_over_rim_path  # noqa: E402
from loi.boi_canh_phong_cu import TOP_Z, animate_lighting, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, save_blend  # noqa: E402
from loi.be_kinh import build_terrarium  # noqa: E402

FRAMES, FPS = 240, 30
BLEND = ROOT / "bo_nho_dem" / "test01.blend"


def snake_path(bounds):
    """Resting coil on the tank floor -> over the right wall -> S curve next to the plant."""
    g = bounds.floor_z + RADIUS
    climb = build_climb_over_rim_path(bounds, RADIUS, start_xy=(0.10, 0.0), exit_xy=(0.625, -0.02))
    coil = [(0.16, 0.112, g), (-0.36, 0.112, g), (-0.36, -0.112, g), (-0.08, -0.112, g), (0.10, 0.0, g)]
    ground = bounds.base_z + RADIUS
    # at least one snake length of S curve on the cabinet, so the tail ends lying flat
    tail = [(x, y, ground) for x, y in ((0.625, -0.27), (0.89, -0.27), (0.89, -0.01), (1.15, -0.01),
                                        (1.15, -0.30))]
    waypoints = [Vector(p) for p in coil] + climb.waypoints + tail
    points, spans = fillet_path(waypoints, climb.radius)
    return points, spans, len(coil)


def animate_snake(snake, spans, base):
    """base = waypoint index of the wall base; then top-in, top-out, landing."""
    def arc(index):
        return arc_length_at(snake.curve, index)

    rest = arc(spans[base][0])
    rise = arc(spans[base + 1][0])      # top of the straight climb
    apex = arc(spans[base + 1][1])      # middle of the arch
    peek = arc(spans[base + 2][1])      # head outside, pointing down
    land = arc(spans[base + 3][0])
    end = arc(len(snake.curve.data.splines[0].bezier_points) - 1) - 0.01
    for frame, head in ((1, rest), (24, rest), (68, rest + 0.035), (105, rise - 0.03), (135, apex),
                        (150, peek), (160, peek + 0.02), (185, land), (234, end), (FRAMES, end + 0.01)):
        snake.slide_to(frame, head)


def build():
    scene = init_scene(FRAMES, FPS)
    sun, bg = build_room(scene)
    _, bounds = build_terrarium((0.0, 0.0), TOP_Z, size=(0.90, 0.45, 0.42))

    points, spans, base = snake_path(bounds)
    snake = build_snake(points)
    animate_snake(snake, spans, base)

    animate_lighting(sun, bg, 45, 68, "dusk")

    cam = CameraRig(scene)
    cam.set(1, (0.00, 0.00, 0.96), 0, 16, 3.00)
    cam.move_to(22, (0.14, -0.01, 0.94), 20, 15, 2.15)      # 0.7 s hook push-in
    cam.move_to(68, (0.27, -0.02, 0.98), 32, 14, 1.90)
    cam.move_to(150, (0.36, -0.03, 1.07), 34, 14, 1.80)
    cam.move_to(188, (0.62, -0.08, 0.92), 24, 18, 1.95)     # follow the head down
    cam.move_to(236, (0.88, -0.13, 0.85), 14, 23, 2.25)     # the whole snake is out
    scene["establishing_frames"] = [1, 8]
    return scene


if __name__ == "__main__":
    build()
    save_blend(BLEND)
