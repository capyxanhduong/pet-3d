"""Quick engine check, no render.

blender -b --factory-startup --python-exit-code 1 --python tools/smoke_test.py
"""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.camera_rig import CameraRig  # noqa: E402
from core.enclosure import ENTERS, add_prop  # noqa: E402
from core.mesh import box  # noqa: E402
from core.outline import add_outline  # noqa: E402
from core.room_stage import MOODS, TOP_Z, animate_lighting, build_room  # noqa: E402
from core.scene_base import init_scene  # noqa: E402
from core.terrarium import build_terrarium  # noqa: E402
from core.toon_shader import toon, toon_wood  # noqa: E402

scene = init_scene(120)
sun, bg = build_room(scene)
assert sorted(o.name for o in scene.objects if o.name.startswith("wall_flowers")) == [
    "wall_flowers_heart", "wall_flowers_petal"]

_, bounds = build_terrarium((0, 0), TOP_Z, water_level=0.12, substrate_depth=0.05)
assert {"water", "substrate"} <= set(o.name for o in scene.objects)
assert abs(bounds.floor_z - (TOP_Z + 0.05)) < 1e-6

# two-material mesh: hull uses the appended ink slot, a second call is a no-op
two = box("two_mat", (0.1, 0.1, 0.1), (0.6, 0, TOP_Z + 0.05), toon_wood("#804B29", "#5C2F19"), outline=False)
del two["skip_outline"]
two.data.materials.append(toon("#C88344"))
for i, p in enumerate(two.data.polygons):
    p.material_index = i % 2
add_outline(two)
assert add_outline(two) is None
ev = two.evaluated_get(bpy.context.evaluated_depsgraph_get())
assert sorted({p.material_index for p in ev.data.polygons}) == [0, 1, 2]
assert two.data.materials[2].name == "ink_outline"

for i, enter in enumerate(ENTERS):
    prop = box("p_" + enter, (0.05,) * 3, (-0.2 + 0.2 * i, 0, TOP_Z + 0.1), toon("#D98A5F"))
    add_prop(prop, 10, enter)
for i, mood in enumerate(MOODS):
    animate_lighting(sun, bg, 10 + 30 * i, 30 + 30 * i, mood)

cam = CameraRig(scene)
cam.set(1, (0, 0, 0.96), 0, 16, 3.0)
cam.move_to(30, (0.2, 0, 1.0), 30, 14, 2.0)
cam.cut_to(60, (0, 0, 0.96), 0, 16, 3.0)
assert list(scene["cut_frames"]) == [60]
scene.frame_set(59)
before = cam.cam.location.copy()
scene.frame_set(60)
assert (cam.cam.location - before).length > 0.5, "cut_to did not cut"
print("SMOKE OK")
