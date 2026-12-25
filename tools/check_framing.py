"""9:16 safe-area check with world_to_camera_view (no rendering).

blender -b cache/test01.blend --python tools/check_framing.py
Safe area: below the top 20% and above the bottom 30% of the frame.
  f001-f024 (snake in front of the tank): whole tank + whole snake.
  f034-f060 (snake landed in the tank):   whole tank + whole snake.
  f061-f240 (close-up after the cut):     snake head + neck (front 0.22 m).
"""
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

U0, U1, V0, V1 = 0.02, 0.98, 0.30, 0.80
scene = bpy.context.scene
cam = scene.camera
tank = bpy.data.objects["terrarium"]
bodies = [bpy.data.objects[n] for n in ("corn_snake_front", "corn_snake")]
for b in bodies:
    b.modifiers["Outline"].show_viewport = False
    b.modifiers["Subsurf"].show_viewport = False


def extent(points):
    uv = [world_to_camera_view(scene, cam, p) for p in points]
    return (min(p.x for p in uv), max(p.x for p in uv), min(p.y for p in uv), max(p.y for p in uv))


def inside(e):
    return e[0] >= U0 and e[1] <= U1 and e[2] >= V0 and e[3] <= V1


def fmt(e):
    return "u %.3f..%.3f  v %.3f..%.3f" % e


failed = []
for frame in [*range(1, 25), *range(34, 241)]:
    scene.frame_set(frame)
    body = bodies[0] if frame < 25 else bodies[1]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    snake = [ev.matrix_world @ v.co for v in me.vertices]
    head_n = len(snake) // 5   # last rings of the mesh = head and neck
    head = snake[-head_n:]
    ev.to_mesh_clear()
    mw = tank.evaluated_get(dg).matrix_world
    corners = [mw @ Vector((sx * 0.45, sy * 0.225, z)) for sx in (-1, 1) for sy in (-1, 1) for z in (0, 0.42)]
    groups = {"tank": corners, "snake": snake} if frame <= 60 else {"head": head}
    for name, pts in groups.items():
        e = extent(pts)
        if not inside(e):
            failed.append((frame, name, fmt(e)))
    if frame in (1, 45, 61, 105, 155, 135, 150, 165, 196, 225, 240):
        print("CHECK f%03d" % frame, {k: fmt(extent(v)) for k, v in groups.items()},
              "| tank", fmt(extent(corners)))

print("FAILED", len(failed))
for row in failed[::6][:30]:
    print("  FAIL f%03d %s %s" % row)
sys.stdout.flush()
