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
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loi.may_quay import (CameraRig, goc_can_mat_cat, goc_cheo, goc_nhin_thu, goc_toan_canh,  # noqa: E402
                          goc_tu_tren)
from loi.chuong_nuoi import ENTERS, add_prop  # noqa: E402
from loi.hinh_khoi import box, ellipsoid  # noqa: E402
from loi.vien_muc import TEN_MUC, TEN_NET, add_outline, bat_line_art, co_line_art, co_net  # noqa: E402
from loi.boi_canh_phong import MOODS, TOP_Z, animate_lighting, build_room  # noqa: E402
from loi.canh_co_ban import init_scene, save_blend  # noqa: E402
from loi.be_kinh import build_terrarium  # noqa: E402
from loi.vat_lieu_toon import STEPS, glass, toon, toon_gach, toon_luoi_chuong, toon_wood  # noqa: E402

# two-material mesh without Line Art: hull uses the appended ink slot, a second call is a no-op
scene = init_scene(10)
two = box("two_mat", (0.1, 0.1, 0.1), (0.6, 0, TOP_Z + 0.05), toon_wood("#804B29", "#5C2F19"), outline=False)
del two["skip_outline"]
two.data.materials.append(toon("#C88344"))
for i, p in enumerate(two.data.polygons):
    p.material_index = i % 2
add_outline(two)
assert add_outline(two) is None and co_net(two)
ev = two.evaluated_get(bpy.context.evaluated_depsgraph_get())
assert sorted({p.material_index for p in ev.data.polygons}) == [0, 1, 2]
assert two.data.materials[2].name == "ink_outline"

# switching Line Art on takes the hulls off, keeps glass out, and really draws strokes
pane = box("kinh_thu", (0.1, 0.01, 0.1), (0, 0, TOP_Z), glass(), outline=False)
sand = box("cat_thu", (0.1, 0.1, 0.1), (0.2, 0, TOP_Z), toon("#FFFFFF"), outline=False)
cam = CameraRig(scene)
cam.set(1, (0.6, 0, TOP_Z + 0.05), 30, 20, 1.0)
net = bat_line_art(scene)
assert co_line_art(scene) and net.name == TEN_NET and "Outline" not in two.modifiers and len(two.data.materials) == 2 and co_net(two)
assert pane.lineart.usage == "EXCLUDE" and sand.lineart.usage == "OCCLUSION_ONLY" and two.lineart.usage == "INHERIT"
later = box("sau_do", (0.1, 0.1, 0.1), (0.4, 0, TOP_Z + 0.05), toon("#C88344"))
assert "Outline" not in later.modifiers and co_net(later) and len(later.data.materials) == 1
scene.frame_set(1)
drawn = net.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.layers["net"].frames[0].drawing
assert len(drawn.strokes) > 3, "Line Art drew nothing"
assert max(bpy.data.materials[TEN_MUC].grease_pencil.color[:3]) > 0.005
assert len(STEPS) == 2 and min(STEPS[0][1]) >= 0.8
for mat in (toon_wood(van=(1.1, 0.14)), toon_gach(), toon_luoi_chuong()):
    assert any(n.bl_idname == "ShaderNodeTexBrick" for n in mat.node_tree.nodes), mat.name
print("SMOKE net ve + vat lieu: OK")

scene = init_scene(120)
sun, bg = build_room(scene)
assert sorted(o.name for o in scene.objects if o.name.startswith("wall_flowers")) == [
    "wall_flowers_heart", "wall_flowers_petal"]

_, bounds = build_terrarium((0, 0), TOP_Z, water_level=0.12, substrate_depth=0.05)
assert {"water", "substrate"} <= set(o.name for o in scene.objects)
assert abs(bounds.floor_z - (TOP_Z + 0.05)) < 1e-6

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

# ---- the V2 room: complete, light on the depsgraph, default tank size, three moods
scene = init_scene(120)
sun, bg = build_room(scene)
for name in ("mat_ban", "ke_duoi", "khung_ke", "be_oc_sen", "be_tac_ke", "tac_ke", "be_ca", "ca_0", "khung_cua_so", "hang_rao",
             "bau_troi_ngoai", "mat_trang", "sao_dem", "rem_cua", "la_lon", "tham"):
    assert name in scene.objects, f"room is missing {name}"
for o in scene.objects:
    if o.type == "MESH":
        assert len(o.data.materials) and all(o.data.materials), f"{o.name}: no material"
        assert co_net(o), f"{o.name}: outline state unclear"
assert len(scene.objects) < 170, f"room has {len(scene.objects)} objects"
top = scene.objects["mat_ban"]
size = [max(v.co[i] for v in top.data.vertices) - min(v.co[i] for v in top.data.vertices) for i in range(3)]
assert abs(top.location.z + size[2] / 2 - TOP_Z) < 1e-4 and abs(size[0] - 1.60) < 1e-3 and abs(size[1] - 0.70) < 1e-3, size
_, b = build_terrarium((0, 0), TOP_Z)
assert b.outer_size == (1.20, 0.52, 0.48), b.outer_size
assert b.outer_size[0] < size[0] and b.outer_size[1] < size[1]
_, small = build_terrarium((0, 0), TOP_Z, size=(0.90, 0.45, 0.42))
assert small.outer_size == (0.90, 0.45, 0.42) and abs(small.rim_top_z - TOP_Z - 0.42) < 1e-6
sky = next(n for n in bpy.data.materials["bau_troi_ngoai"].node_tree.nodes if n.bl_idname == "ShaderNodeEmission").inputs["Color"]
seen = []
for i, mood in enumerate(("dusk", "night", "day")):
    animate_lighting(sun, bg, 10 + 30 * i, 30 + 30 * i, mood)
for frame in (5, 30, 60, 90):
    scene.frame_set(frame)
    seen.append(tuple(round(v, 3) for v in sky.default_value[:3]))
assert len(set(seen)) == 3 and seen[0] == seen[3], seen
fish = scene.objects["ca_0"]
scene.frame_set(1)
start = fish.location.copy()
scene.frame_set(60)
assert (fish.location - start).length > 0.05, "fish do not swim"
print(f"SMOKE phong V2: OK ({len(scene.objects)} objects with two tanks, day / dusk / night)")

# ---- contact shadow under the tank
scene = init_scene(60)
tank, b = build_terrarium((0, 0), TOP_Z)
shadow = bpy.data.objects["bong_day_be"]
assert shadow.parent == tank and abs(shadow.location.z - 0.001) < 1e-6 and not shadow.visible_shadow
bpy.context.view_layer.update()
assert abs(shadow.dimensions.x - (b.outer_size[0] + 0.05)) < 1e-4, shadow.dimensions.x
assert abs(shadow.dimensions.y - (b.outer_size[1] + 0.05)) < 1e-4, shadow.dimensions.y
print("SMOKE bong_day_be: OK")

# ---- the five camera presets
rig = CameraRig(scene)


def shot(frame, pose):
    (rig.set if frame == 1 else rig.cut_to)(frame, *pose)
    scene.frame_set(frame)


def uv(point):
    p = world_to_camera_view(scene, rig.cam, Vector(point))
    return p.x, p.y


def safe(points):
    return all(0.02 <= u <= 0.98 and 0.30 <= v <= 0.80 for u, v in map(uv, points))


ox, oy = b.outer_size[0] / 2, b.outer_size[1] / 2
shot(1, goc_toan_canh(b))
assert safe([(x, y, z) for x in (-ox, ox) for y in (-oy, oy) for z in (b.base_z, b.rim_top_z)]), "toan_canh"
for frame, side, sign in ((5, "phai", 1), (9, "trai", -1)):
    pose = goc_cheo(b, side)
    shot(frame, pose)
    assert sign * rig.cam.location.x > 0.5 and safe([pose[0], (sign * ox, -oy, b.rim_top_z),
                                                     (sign * ox, -oy, b.base_z)]), f"cheo {side}"
assert goc_cheo(b, gan=True)[3] < goc_cheo(b)[3]
pose = goc_can_mat_cat(b, x=0.15)
shot(13, pose)
assert abs(uv(pose[0])[0] - 0.5) < 0.02 and safe([pose[0]]), "can_mat_cat"
assert rig.cam.location.y < -oy and 0 < rig.cam.location.z - b.floor_z < 0.25, rig.cam.location
shot(17, goc_tu_tren(b))
assert rig.cam.location.z > b.rim_top_z + 1
assert safe([(x, y, b.floor_z) for x in b.inner_x for y in b.inner_y]), "tu_tren"
eye = Vector((-0.2, 0.0, b.floor_z + 0.06))
shot(21, goc_nhin_thu(eye, eye + Vector((0.4, -0.05, 0)), 21, 30))
assert (rig.cam.location - eye).length < 1e-4 and list(scene["pov_frames"]) == [21, 30]
assert abs(uv(eye + Vector((0.4, -0.05, 0)))[0] - 0.5) < 0.02, "nhin_thu"
print("SMOKE presets may_quay: OK")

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
    global rig, bounds
    scene = init_scene(40, pip=pip)
    build_room(scene)
    if not pip:
        bounds = build_terrarium((0, 0), TOP_Z)[1]
    rig = CameraRig(scene)
    rig.set(1, *(((0, 0, 0.90), 0, 16, 1.4) if pip else goc_toan_canh(bounds)))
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
prop.scale, prop.location = (1, 1, 1), (bounds.inner_x[1] + bounds.wall_t / 2, 0, TOP_Z + 0.027)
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
# 4: POV frames skip the head safe-zone check, and only that
scene = small_scene(False)
del scene["establishing_frames"]
turtle(-0.15, TOP_Z)
wide = goc_toan_canh(bounds)
rig.cut_to(10, *goc_nhin_thu((-0.04, 0.0, TOP_Z + 0.09), (-0.04, 0.35, TOP_Z + 0.09), 10, 20))
rig.cut_to(21, *wide)
expect("pov_frames", True)
del scene["pov_frames"]
expect("same POV without pov_frames", False, "turtle head")

# ---- surfaces, blockers and the gates 3, 6, 7, 8
import json  # noqa: E402

from loi.khong_gian_be import KhongGianBe  # noqa: E402
from vat_the.rua_nuoc import RuaNuoc  # noqa: E402


def grounded(height, frames=40, state="dung"):
    """A turtle on the tank floor, `height` too high, with its state declared."""
    scene = small_scene(False)
    scene.frame_end = frames
    root = turtle(-0.15, TOP_Z + 0.001 + height)
    kg = KhongGianBe(bounds)
    kg.dang_ky_mat("day", *bounds.inner_x, *bounds.inner_y, bounds.floor_z)
    kg.luu(scene)
    root["trang_thai"] = json.dumps([[1, frames, state]])
    return scene, root


kg = KhongGianBe(bounds)
kg.dang_ky_mat("doc", -0.2, 0.2, -0.1, 0.1, lambda x, y: TOP_Z + 0.1 + 0.5 * x)
kg.dang_ky_vat_can("go", -0.05, 0.05, -0.05, 0.05, TOP_Z, TOP_Z + 0.2)
rua = RuaNuoc(40, "duc", 0.62)
x, y, z, nga, _ = kg.dat_len_mat(rua, "doc", 0.05, 0.0, huong=0)
assert abs(nga - 26.565) < 0.01 and abs((z - TOP_Z - 0.125) - (rua.dung + 0.002) * 1.25 ** 0.5) < 1e-6
rua.dat_vi_tri(1, (0.05, 0.0, TOP_Z + 0.3), 0)
assert len(kg.bam_mat(rua, "doc", 1, 40, vao=0, ra=0)) == 40
belly = rua.diem_bung(5, 5)[0][0]
gap = (belly[:, 2] - TOP_Z - 0.1 - 0.5 * belly[:, 0]).min()
assert abs(gap - 0.002) < 1e-4, f"belly {gap * 1000:.1f} mm off the ramp"
path = kg.ne_vat_can([(-0.2, 0.0, TOP_Z + 0.1), (0.2, 0.0, TOP_Z + 0.1)], 0.03, 1)
assert not any(abs(px) < 0.0799 and abs(py) < 0.0799 for px, py, _ in path), path
print("SMOKE khong_gian_be: OK")

# bristling fur: snaps up, settles, arches, raises the tail, and the crest grows out of the skin
import numpy as np  # noqa: E402

from loi.dien_xuat_thu import KENH_LONG, cong_song_lung, dung_duoi, luoi_gai_long, tao_gai_long, xu_long  # noqa: E402


class ThuGia:
    a = {k: np.zeros(80) for k in KENH_LONG}


xu_long(ThuGia, 10, 40)
fur = ThuGia.a["xu_long"]
assert fur[9] == 0 and 1.0 < fur[10:15].max() < 1.2 and abs(fur[30] - 1) < 1e-9 and fur[60] == 0
spine = np.stack([np.linspace(0.1, -0.1, 9), np.zeros(9), np.full(9, 0.2)], 1)
arched = cong_song_lung(spine, 1.0)
assert abs(arched[4, 2] - 0.25) < 1e-9 and np.allclose(arched[[0, -1]], spine[[0, -1]])
tail = dung_duoi(spine, 1.0)
assert tail[-1, 2] > 0.39 and abs(np.linalg.norm(np.diff(tail, axis=0), axis=1).sum() - 0.2) < 1e-9
low, high = (luoi_gai_long(spine, (0, 0, 1), k)[0][:, 2].max() for k in (0.0, 1.0))
assert low < 0.2 and 0.215 < high < 0.225
crest = tao_gai_long("gai_thu", spine, (0, 0, 1), toon("#C88344"))
assert "xu" in crest.data.shape_keys.key_blocks and co_net(crest)
bpy.data.objects.remove(crest, do_unlink=True)
print("SMOKE xu_long: OK")

grounded(0.0)
expect("standing on the floor", True)
grounded(0.03)
expect("hovering 30 mm", False, "GATE 6 GROUNDING: FAIL")
grounded(0.0, state="roi")
expect("falling for 40 frames", False, "GATE 6 GROUNDING: FAIL")
scene, _ = grounded(0.0)
box("rock_solid", (0.05, 0.05, 0.05), (-0.15, 0, TOP_Z + 0.03), toon("#9A8F86"))["solid"] = True
expect("turtle inside a solid prop", False, "inside rock_solid")
scene, root = grounded(0.0)
scene["seamless_loop"] = True
root.keyframe_insert("location", frame=1)
root.location.x += 0.05
root.keyframe_insert("location", frame=40)
expect("loop does not match", False, "GATE 7 LOOP-MATCH: FAIL")
grounded(0.0, frames=620)
expect("dead-front camera for 620 frames", False, "GATE 8 CAMERA-VARIETY: FAIL")

# ---- the two-room house (no tank): moving parts, and a pet that passes all gates in it
from loi.boi_canh_hai_phong import MAI_SAU, build_hai_phong  # noqa: E402

scene = init_scene(40)
sun, bg, nha = build_hai_phong(scene)
for mood in MOODS:
    animate_lighting(sun, bg, 1, 1 if mood == "day" else 2, mood)
animate_lighting(sun, bg, 2, 3, "day")
nha.cua.mo(10, 0)
nha.cua.mo(20, 85)
blockers = lambda ten: [v for v in nha.khong_gian.vat_can if v["ten"] == ten]
assert nha.cua.goc(5) == 0 and nha.cua.goc(15) == 42.5 and nha.cua.goc(40) == 85
assert blockers("canh_cua")[0]["x1"] < 0.1 and blockers("canh_cua")[-1]["x1"] > 0.8 and blockers("canh_cua")[-1]["y0"] > 0.2
assert blockers("khung_chan")[0]["tu"] == MAI_SAU and nha.khung_chan.scale.x == 0
nha.lap(nha.khung_chan, 25)
nha.lap(nha.khay_cat[2], 30)
assert blockers("khung_chan")[0]["tu"] == 25
assert {m["ten"] for m in nha.khong_gian.mat} == {"san_khach", "san_ngu", "mat_sofa", "mat_giuong", "day_hop", "cat_khay_1", "cat_khay_2", "cat_khay_3"}
nha.luu(scene)
root = turtle(-0.95, 0.001)
root["trang_thai"] = json.dumps([[1, 40, "dung"]])
rig = CameraRig(scene)
rig.set(1, (-0.6, 0.1, 0.4), 12, 14, 3.4)
expect("two-room house", True)
root.location.x = -0.02                                 # into the barrier fitted at frame 25
expect("pet inside the barrier", False, "inside khung_chan")

with ThreadPoolExecutor(2) as pool:     # at most 2 Blender workers
    results = list(pool.map(run_case, CASES))
for passed, line in results:
    print("SMOKE validate", line)
shutil.rmtree(TMP, ignore_errors=True)
assert all(passed for passed, _ in results)
print("SMOKE OK")
