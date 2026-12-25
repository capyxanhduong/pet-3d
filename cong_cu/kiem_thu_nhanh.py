"""Quick engine check, no render.

blender -b --factory-startup --python-exit-code 1 --python cong_cu/kiem_thu_nhanh.py
"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loi.may_quay import CameraRig  # noqa: E402
from loi.chuong_nuoi import ENTERS, add_prop  # noqa: E402
from loi.hinh_khoi import box, ellipsoid  # noqa: E402
from loi.vien_muc import add_outline  # noqa: E402
from loi.boi_canh_phong import MOODS, TOP_Z, animate_lighting, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, save_blend  # noqa: E402
from loi.be_kinh import build_terrarium  # noqa: E402
from loi.vat_lieu_toon import toon, toon_wood  # noqa: E402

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
print("SMOKE core: OK")

# ---- cong_cu/kiem_tra.py on small saved scenes
TMP = Path(tempfile.mkdtemp(prefix="pet3d_smoke_"))
VALIDATE = Path(__file__).with_name("kiem_tra.py")


CASES = []


def expect(name, ok, text=""):
    """Queue: validate must accept (ok) or reject the current scene, and mention `text`."""
    save_blend(TMP / f"case{len(CASES)}.blend")
    CASES.append((name, TMP / f"case{len(CASES)}.blend", ok, text))


def run_case(case):
    name, blend, ok, text = case
    run = subprocess.run([bpy.app.binary_path, "-b", str(blend), "--python-exit-code", "1",
                          "--python", str(VALIDATE)], capture_output=True, text=True, encoding="utf-8",
                         errors="replace")
    out = run.stdout + run.stderr
    passed = (run.returncode == 0) == ok and text in out
    return passed, f"{name}: {'0 errors' if ok else 'rejected as expected'}" if passed else f"{name}: WRONG\n{out}"


def turtle(x, z):
    """Empty root + shell + head: the multi-part layout Episode 1 will use."""
    root = bpy.data.objects.new("turtle", None)
    bpy.context.collection.objects.link(root)
    root.location = (x, 0, z)
    ellipsoid("shell", (0.09, 0.07, 0.04), (0, 0, 0.045), toon("#5E8C4A"), parent=root)
    ellipsoid("turtle_head", (0.03, 0.025, 0.022), (0.11, 0, 0.05), toon("#8DBB66"), parent=root)
    root["role"] = "pet"
    root["head_obj"] = "turtle_head"
    return root


def small_scene(pip):
    scene = init_scene(40, pip=pip)
    build_room(scene)
    if not pip:
        build_terrarium((0, 0), TOP_Z)
    CameraRig(scene).set(1, (0, 0, 0.90), 0, 16, 3.0 if not pip else 1.4)
    scene["establishing_frames"] = [1, 40]
    return scene


# 1 + 2: prop with appear_frame dropped next to a pet that uses head_obj
small_scene(False)
root = turtle(-0.15, TOP_Z)
prop = box("rock", (0.08, 0.08, 0.05), (0.25, 0, TOP_Z + 0.027), toon("#9A8F86"))
add_prop(prop, 15, "drop_bounce", height=0.5)
assert prop["appear_frame"] == 15
for f, size in ((1, 0.0), (14, 0.0), (15, 1.0), (40, 1.0)):
    bpy.context.scene.frame_set(f)
    assert abs(prop.scale.x - size) < 1e-5, f"appear scale at f{f}: {prop.scale.x}"
expect("appear_frame+head_obj", True)
prop.animation_data_clear()     # park it inside the glass wall: must be caught from frame 15 on
prop.scale, prop.location = (1, 1, 1), (0.44, 0, TOP_Z + 0.027)
expect("box through the glass", False, "rock: ")
prop.location.x = 0.25
root["head_obj"] = "no_such_object"
expect("bad head_obj", False, "is not in the scene")

# 3: PiP without tank or label
scene = small_scene(True)
turtle(0.0, TOP_Z)
expect("is_pip", True)
scene["is_pip"] = False
expect("same scene, not a pip", False, "nothing tagged 'tank'")
with ThreadPoolExecutor(2) as pool:     # at most 2 Blender workers
    results = list(pool.map(run_case, CASES))
for passed, line in results:
    print("SMOKE validate", line)
shutil.rmtree(TMP, ignore_errors=True)
assert all(passed for passed, _ in results)
print("SMOKE OK")
