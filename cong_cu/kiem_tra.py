"""Hard gates for any episode .blend, driven by obj["role"] (pet, tank, prop, camera).

blender -b <file.blend> --python-exit-code 1 --python cong_cu/kiem_tra.py
Exit code is non-zero if any gate fails. Needs <file>.meta.json (loi.canh_co_ban.save_blend).

 1 SAFE-ZONE    pet head+neck in the 9:16 safe area on every frame; tank, props and whole pet too on
                the frames listed in scene["establishing_frames"] = [first, last, first, last, ...]
 2 NO-TELEPORT  no tagged thing moves > 0.30 m in one frame (or toggles visibility) outside cut_frames
 3 NO-CLIPPING  no pet or prop surface (vertices + points every 8 mm along edges) inside a tank wall /
                rim, or under the floor it is over
 4 CURVE-PINCH  no pet path bends tighter than 2.5 x its radius
 5 HYGIENE      EEVEE, Standard, no DOF, 30 fps, @DuongZoo label, every mesh has material + outline slot

A pet marks its head with pet["head_verts"] (vertex indices) or pet["head_obj"] (object name, for rigs
made of several parts). With several animals: pet["khung_can"] = [first, last, ...] lists the frames where this one must be in shot
(default: always), and pet["appear_frame"] is when it first enters the film.
A prop with prop["appear_frame"] (set by add_prop) is ignored before that frame.
tank["nghi_z"] (world z of the surface it lands on): while the tank hangs above it, only its walls are solid
and animals are checked against that surface.
scene["pov_frames"] = [first, last, ...]: the lens is the animal's eye, so gate 1 skips the pet head there.
scene["is_pip"] = True: no tank or label needed, and a prop may stand in for the pet as the subject.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loi.duong_cong import min_bend_radius  # noqa: E402
from loi.chuong_nuoi import tank_hits  # noqa: E402
from loi.be_kinh import LABEL_TEXT  # noqa: E402

SAFE_U, SAFE_V = (0.02, 0.98), (0.30, 0.80)
MAX_STEP = 0.30
EDGE_STEP = 0.008   # a wall is 20 mm thick, so a box pushed through it cannot slip between samples

scene = bpy.context.scene
cam = scene.camera
meta_path = Path(bpy.data.filepath).with_suffix(".meta.json")
if not meta_path.exists():
    sys.exit(f"VALIDATE: {meta_path.name} missing - save the scene with loi.canh_co_ban.save_blend")
meta = json.loads(meta_path.read_text(encoding="utf-8"))
cuts = set(meta["camera_cuts"])
is_pip = bool(scene.get("is_pip", False))
spans = list(scene.get("establishing_frames", []))
establishing = {f for a, b in zip(spans[::2], spans[1::2]) for f in range(a, b + 1)}
pov_spans = list(scene.get("pov_frames", []))
if len(pov_spans) % 2:
    sys.exit("VALIDATE: pov_frames must hold first/last pairs")
pov = {f for a, b in zip(pov_spans[::2], pov_spans[1::2]) for f in range(a, b + 1)}
roles = {}
for ob in scene.objects:
    if "role" in ob:
        roles.setdefault(ob["role"], []).append(ob)
pets, tanks, props = roles.get("pet", []), roles.get("tank", []), roles.get("prop", [])
errors = {1: [], 2: [], 3: [], 4: [], 5: []}
missing = [n for n in [*meta["subject_objects"], meta["tank_name"]] if n and n not in scene.objects]
if missing:
    sys.exit(f"VALIDATE: listed in meta but not in the scene: {missing}")

# gate 5 (static)
for label, ok in (("engine is BLENDER_EEVEE", scene.render.engine == "BLENDER_EEVEE"),
                  ("view transform is Standard", scene.view_settings.view_transform == "Standard"),
                  ("look is None", scene.view_settings.look == "None"),
                  ("depth of field off", bool(cam) and not cam.data.dof.use_dof),
                  ("30 fps", scene.render.fps == 30 and scene.render.fps_base == 1)):
    if not ok:
        errors[5].append((0, f"expected: {label}"))
for tank in () if is_pip else tanks:
    if not any(c.type == "FONT" and c.data.body == LABEL_TEXT for c in tank.children_recursive):
        errors[5].append((0, f"{tank.name}: no {LABEL_TEXT} label"))
for ob in scene.objects:
    if ob.type != "MESH":
        continue
    mats = ob.data.materials
    if not len(mats) or any(m is None for m in mats):
        errors[5].append((0, f"{ob.name}: missing material"))
    elif "Outline" in ob.modifiers:
        slot = ob.modifiers["Outline"].material_offset
        if slot != len(mats) - 1 or mats[slot].name != "ink_outline":
            errors[5].append((0, f"{ob.name}: outline does not use the ink slot"))

# an empty scene must not pass
for name, found in (("pet", pets or (is_pip and props)), ("tank", is_pip or tanks), ("camera", cam)):
    if not found:
        sys.exit(f"VALIDATE: nothing tagged '{name}' - refusing to pass an unchecked scene")



def family(ob):
    return [ob, *ob.children_recursive]


for pet in pets:
    head = pet.get("head_obj")
    if head is None and "head_verts" not in pet:
        sys.exit(f"VALIDATE: {pet.name} needs head_verts or head_obj")
    if head is not None and head not in scene.objects:
        sys.exit(f"VALIDATE: {pet.name}: head_obj '{head}' is not in the scene")
    for part in family(pet):
        for mod in part.modifiers:
            if mod.type in ("SOLIDIFY", "SUBSURF"):
                mod.show_viewport = False   # check the control cage (slightly larger than the render)
            elif mod.type == "CURVE":       # gate 4 (static)
                got, need = min_bend_radius(mod.object), 2.5 * pet["radius"]
                if got < need - 0.001:
                    errors[4].append((0, f"{pet.name}: bend radius {got:.3f} < {need:.3f}"))


def world_points(ob, dg, edges=False):
    """World vertices of an object and everything parented to it, as an (n, 3) array.

    edges=True appends samples along every edge longer than EDGE_STEP (after all the vertices).
    """
    out, extra = [], []
    for part in family(ob):
        if part.type not in ("MESH", "FONT"):
            continue
        ev = part.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        pairs = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get("vertices", pairs)
        ev.to_mesh_clear()
        mw = np.array(ev.matrix_world)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        out.append(co)
        if edges and len(pairs):
            a, b = co[pairs[::2]], co[pairs[1::2]]
            count = np.ceil(np.linalg.norm(b - a, axis=1) / EDGE_STEP).astype(int)
            for n in np.unique(count[count > 1]):
                pick = count == n
                t = (np.arange(1, n) / n)[:, None, None]
                extra.append((a[pick] * (1 - t) + b[pick] * t).reshape(-1, 3))
    return np.concatenate(out + extra) if out else np.empty((0, 3))


def outside_safe(points):
    lo, hi = points.min(0), points.max(0)
    # projecting the 8 box corners is conservative and fast
    corners = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    uv = [world_to_camera_view(scene, cam, c) for c in corners]
    u = (min(p.x for p in uv), max(p.x for p in uv))
    v = (min(p.y for p in uv), max(p.y for p in uv))
    if u[0] < SAFE_U[0] or u[1] > SAFE_U[1] or v[0] < SAFE_V[0] or v[1] > SAFE_V[1]:
        return "u %.3f..%.3f v %.3f..%.3f" % (*u, *v)
    return None


def can_thay(pet, frame):
    """Is this animal meant to be in the picture now?"""
    spans = list(pet.get("khung_can", []))
    return not spans or any(a <= frame <= b for a, b in zip(spans[::2], spans[1::2]))


def hits(solid, c, rel, rest):
    """tank_hits(), except that a tank still in the air has no floor of its own."""
    in_wall, under = tank_hits(solid - c, rel)
    if rest is not None and c[2] > rest + 0.002:
        under = solid[:, 2] < rest - 0.008
    return in_wall, under


previous = {}
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    tracked = {"camera": (np.array(cam.evaluated_get(dg).matrix_world.translation), False)}

    boxes = []
    for tank in tanks:
        c = np.array(tank.evaluated_get(dg).matrix_world.translation)
        boxes.append((c, list(tank["bounds"]), tank.get("nghi_z")))
        tracked[tank.name] = (c, tank.hide_render)
        if frame in establishing:
            bad = outside_safe(world_points(tank, dg))
            if bad:
                errors[1].append((frame, f"{tank.name} {bad}"))

    for prop in props:
        if frame < prop.get("appear_frame", frame):
            continue    # not on screen yet; its first tracked frame has no predecessor, so no jump
        ev = prop.evaluated_get(dg)
        tracked[prop.name] = (np.array(ev.matrix_world.translation), prop.hide_render)
        pts = world_points(prop, dg)
        if not len(pts):
            continue
        if frame in establishing:
            bad = outside_safe(pts)
            if bad:
                errors[1].append((frame, f"{prop.name} {bad}"))
        solid = world_points(prop, dg, edges=True) if boxes else None
        for c, rel, rest in boxes:
            in_wall, under = hits(solid, c, rel, rest)
            if in_wall.any() or under.any():
                errors[3].append((frame, f"{prop.name}: {int(in_wall.sum())} in wall, "
                                         f"{int(under.sum())} under floor"))

    for pet in pets:
        if frame < pet.get("appear_frame", frame):
            continue
        pts = world_points(pet, dg)
        if "head_obj" in pet:
            head = world_points(scene.objects[pet["head_obj"]], dg)
        else:
            head = pts[list(pet["head_verts"])]
        if not len(head):
            sys.exit(f"VALIDATE: {pet.name}: the head has no geometry")
        tracked[pet.name + " head"] = (head.mean(0), pet.hide_render)
        tracked[pet.name + " body"] = (pts.mean(0), pet.hide_render)
        bad = None if frame in pov or not can_thay(pet, frame) else outside_safe(head)
        if bad:
            errors[1].append((frame, f"{pet.name} head {bad}"))
        if frame in establishing and can_thay(pet, frame):
            bad = outside_safe(pts)
            if bad:
                errors[1].append((frame, f"{pet.name} {bad}"))
        solid = world_points(pet, dg, edges=True) if boxes else None
        for c, rel, rest in boxes:
            in_wall, under = hits(solid, c, rel, rest)
            if in_wall.any() or under.any():
                errors[3].append((frame, f"{pet.name}: {int(in_wall.sum())} points in wall, "
                                         f"{int(under.sum())} under floor"))

    for name, (pos, hidden) in tracked.items():
        if name in previous and frame not in cuts:
            step = float(np.linalg.norm(pos - previous[name][0]))
            if step > MAX_STEP:
                errors[2].append((frame, f"{name} jumped {step:.2f} m"))
            if hidden != previous[name][1]:
                errors[2].append((frame, f"{name} visibility toggled"))
    previous = tracked

NAMES = {1: "SAFE-ZONE", 2: "NO-TELEPORT", 3: "NO-CLIPPING", 4: "CURVE-PINCH", 5: "HYGIENE"}
for gate, found in errors.items():
    print(f"GATE {gate} {NAMES[gate]}: {'PASS' if not found else f'FAIL ({len(found)})'}")
    for frame, msg in found[:: max(1, len(found) // 12)]:
        print(f"    f{frame:05d} {msg}")
total = sum(map(len, errors.values()))
print(f"VALIDATE: {total} errors")
sys.stdout.flush()
if total:
    sys.exit(1)
