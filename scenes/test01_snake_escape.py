"""Test Replica #1: corn snake climbs out of its tank. 240 frames @ 30fps, 9:16.

Build and save:  blender -b --factory-startup --python scenes/test01_snake_escape.py
"""
import math
import sys
from pathlib import Path

import bpy
from bpy_extras import anim_utils
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from assets.corn_snake import LENGTH, arc_length_at, build_snake  # noqa: E402
from core.room_stage import SUN_COLOR, SUN_STRENGTH, TOP_Z, WORLD_COLOR, WORLD_STRENGTH, build_room  # noqa: E402
from core.terrarium import build_terrarium  # noqa: E402
from core.toon_shader import lin  # noqa: E402

FRAMES, FPS = 240, 30
TANK_X = 0.0
DROP = 25   # jump cut: the snake is let go above the tank
BLEND = ROOT / "cache" / "test01.blend"

G = TOP_Z + 0.033   # snake centre height when resting on the cabinet
RIM = TOP_Z + 0.42  # top of the tank
# Tail -> head direction. The first part is the resting S shape inside the tank.
PATH = [
    (-0.35, 0.07, G), (-0.21, 0.125, G), (-0.07, 0.02, G), (-0.19, -0.09, G), (-0.05, -0.135, G),
    (0.11, -0.07, G), (0.09, 0.08, G), (0.23, 0.105, G),
    (0.320, 0.030, G),                  # 8: turns to the right pane
    (0.378, -0.015, G + 0.090),         # 9: rises inside the glass
    (0.385, -0.025, G + 0.270),
    (0.388, -0.022, RIM + 0.030),       # 11: straight up past the rim
    (0.452, -0.020, RIM + 0.098),       # 12: top of the wide arch
    (0.528, -0.025, RIM + 0.035),       # 13: outside the tank
    (0.565, -0.045, G + 0.210),
    (0.590, -0.075, G + 0.040),         # 15: lands on the cabinet
    (0.635, -0.165, G),
    (0.735, -0.180, G),
    (0.800, -0.095, G),                 # 18: head next to the plant
    (0.900, -0.070, G),
]
REST_HEAD_INDEX = 7
# the snake before the jump cut, lying across the front of the cabinet
FRONT_PATH = [(-0.56 + 0.16 * i, -0.308 + (0.038 if i % 2 else -0.038) * (0 < i < 7), G) for i in range(8)]


def key(obj, path, frame, value, index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, index=index, frame=frame)


def animate_snake(body, face, curve):
    start = arc_length_at(curve, REST_HEAD_INDEX) - LENGTH      # tail offset at rest
    rise = arc_length_at(curve, 10) - LENGTH
    over = arc_length_at(curve, 12) - LENGTH                    # head at the top of the arch
    peek = arc_length_at(curve, 13) - LENGTH                    # head outside the tank
    end = arc_length_at(curve, 18) - LENGTH
    keys = ((1, start), (60, start), (75, start + 0.02), (105, rise), (135, over), (150, peek),
            (162, peek + 0.015), (196, arc_length_at(curve, 15) - LENGTH), (232, end), (FRAMES, end + 0.01))
    for ob in (body, face):
        for frame, offset in keys:
            key(ob, "location", frame, offset, index=0)
    # let go above the tank, fall, 3-frame bounce
    for ob in (body, face, curve):
        for frame, height in ((DROP, 0.55), (28, 0.49), (31, 0.31), (34, 0.0), (36, 0.022), (37, 0.0)):
            key(ob, "location", frame, height, index=2)


def show(objects, first, last):
    for ob in objects:
        for frame, hidden in ((1, first > 1), (first, False), (last + 1, True)):
            if 1 <= frame <= FRAMES:
                for attr in ("hide_render", "hide_viewport"):
                    setattr(ob, attr, hidden)
                    ob.keyframe_insert(attr, frame=frame)


def animate_dusk(sun, bg):
    for frame, sun_col, sun_e, sky, sky_e in (
            (60, SUN_COLOR, SUN_STRENGTH, WORLD_COLOR, WORLD_STRENGTH),
            (110, "#FFD2A0", 2.25, "#E0C0A6", 0.56)):
        sun.data.color = lin(sun_col)[:3]
        sun.data.energy = sun_e
        sun.data.keyframe_insert("color", frame=frame)
        sun.data.keyframe_insert("energy", frame=frame)
        for socket, value in (("Color", lin(sky)), ("Strength", sky_e)):
            bg.inputs[socket].default_value = value
            bg.inputs[socket].keyframe_insert("default_value", frame=frame)


def cam_position(target, azimuth, elevation, distance):
    a, e = math.radians(azimuth), math.radians(elevation)
    return Vector(target) + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e),
                                    math.sin(e))) * distance


# frame: target, azimuth (deg, + = from the right), elevation, distance
CUT = 61   # hard cut from the wide shot to the close-up of the right corner
CAMERA_KEYS = (
    (1, (0.00, 0.00, 0.96), 0, 16, 3.00),          # dead front, locked off
    (CUT - 1, (0.00, 0.00, 0.96), 0, 16, 3.00),
    (CUT, (0.27, -0.02, 0.98), 32, 14, 1.90),
    (150, (0.34, -0.03, 1.05), 34, 14, 1.75),
    (196, (0.52, -0.08, 0.95), 28, 17, 1.85),
    (240, (0.66, -0.12, 0.88), 22, 18, 1.90),
)


def hard_cut(obj):
    """Hold the last wide-shot key, and start the close-up without inherited momentum."""
    anim = obj.animation_data
    bag = anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)
    for curve in bag.fcurves:
        for k in curve.keyframe_points:
            if round(k.co.x) == CUT - 1:
                k.interpolation = "CONSTANT"
            elif round(k.co.x) == CUT:
                k.handle_left_type = k.handle_right_type = "VECTOR"
        curve.update()


def build_camera(scene):
    target = bpy.data.objects.new("cam_target", None)
    scene.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 45
    cam_data.shift_y = -0.05   # lifts the subject into the 9:16 safe band
    cam_data.dof.use_dof = False
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis, track.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    for frame, tgt, az, el, dist in CAMERA_KEYS:
        key(target, "location", frame, Vector(tgt))
        key(cam, "location", frame, cam_position(tgt, az, el, dist))
    hard_cut(target)
    hard_cut(cam)
    return cam


def setup_render(scene):
    scene.render.engine = "BLENDER_EEVEE"   # Blender 5.x name of EEVEE Next
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.eevee.taa_render_samples = 32
    scene.render.film_transparent = False
    scene.render.use_motion_blur = False
    scene.eevee.use_shadows = True


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_render(scene)
    sun, bg = build_room(scene)
    build_terrarium((TANK_X, 0.0), TOP_Z)
    body, face, curve = build_snake(PATH)
    front_body, front_face, front_curve = build_snake(FRONT_PATH, "corn_snake_front")
    centred = (arc_length_at(front_curve, len(FRONT_PATH) - 1) - LENGTH) / 2
    front_body.location.x = front_face.location.x = centred
    animate_snake(body, face, curve)
    show((front_body, front_face), 1, DROP - 1)
    show((body, face), DROP, FRAMES)
    animate_dusk(sun, bg)
    build_camera(scene)
    scene.frame_set(1)
    return scene


if __name__ == "__main__":
    build()
    BLEND.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print("SAVED", BLEND)
