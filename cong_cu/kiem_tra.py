"""Hard gates for any episode .blend, driven by obj["role"] (pet, tank, prop, camera).

blender -b <file.blend> --python-exit-code 1 --python cong_cu/kiem_tra.py
Add  -- 1-2000  to look at a part only. Exit code is non-zero if any gate fails. Needs <file>.meta.json (loi.canh_co_ban.save_blend).

 1 SAFE-ZONE    pet head+neck in the 9:16 safe area on every frame; tank, props and whole pet too on
                the frames listed in scene["establishing_frames"] = [first, last, first, last, ...]
 2 NO-TELEPORT  no tagged thing moves > 0.30 m in one frame (or toggles visibility) outside cut_frames
 3 NO-CLIPPING  no pet or prop surface (vertices + points every 8 mm along edges) inside a tank wall /
                rim, or under the floor it is over
 4 CURVE-PINCH  no pet path bends tighter than 2.5 x its radius
 5 HYGIENE      EEVEE, Standard, no DOF, 30 fps, @DuongZoo label, every mesh has a material and exactly one kind of
                lines: Grease Pencil Line Art for the whole scene, or a Solidify outline on the ink slot
 6 GROUNDING    pets with pet["trang_thai"] (JSON [[first, last, "boi"|"dung"|"roi"], ...]): swimming stays
                between floor and water + 3 cm, standing is <= 10 mm from a registered surface
                (loi/khong_gian_be.py), falling lasts at most 12 frames
 7 LOOP-MATCH   scene["seamless_loop"]: main pet and camera at frame_end within 8 mm of frame_start
 8 CAMERA-VARIETY  films of 600+ frames: never more than 540 frames in a row within 5 degrees of dead front

Gate 3 also checks pet against pet (except frames in scene["cho_phep_chong"] = [first, last, ...]) and pet
against every object with obj["solid"] = True (legs and tail may touch the prop it is standing on).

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
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loi.duong_cong import min_bend_radius  # noqa: E402
from loi.chuong_nuoi import tank_hits  # noqa: E402
from loi.be_kinh import LABEL_TEXT  # noqa: E402
from loi.vien_muc import TEN_MUC, TEN_NET, co_line_art  # noqa: E402

SAFE_U, SAFE_V = (0.08, 0.92), (0.30, 0.80)
SAFE_U_CA_BE = (0.02, 0.98)      # establishing frames: the tank itself may fill the width
GAP_MAX, SUNK_MAX, FALL_MAX = 0.010, 0.012, 12
PUSH_OFF = 12       # frames after leaving a prop in which the legs may still brush it
LOOP_MAX, FRONT_DEG, FRONT_RUN, VARIETY_FROM = 0.008, 5.0, 540, 600
LIMBS = ("chan_", "ban_chan", "duoi", "mong")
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
errors = {n: [] for n in range(1, 9)}
space = json.loads(scene.get("khong_gian_be", '{"mat": []}'))["mat"]
overlap_ok = list(scene.get("cho_phep_chong", []))
states = {p.name: json.loads(p["trang_thai"]) for p in pets if "trang_thai" in p}
solids = [o for o in scene.objects if o.get("solid")]
prop_trees, falling, front_run, ends, last_stood = {}, {}, 0, {}, {}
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
line_art = co_line_art(scene)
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
        if line_art:
            errors[5].append((0, f"{ob.name}: has a Solidify outline in a Line Art scene (double lines)"))
    elif not line_art and not ob.get("skip_outline"):
        errors[5].append((0, f"{ob.name}: no lines (add_outline or skip_outline)"))
if line_art:
    for mod in scene.objects[TEN_NET].modifiers:        # nothing here looks at the strokes, and they are slow to draw
        mod.show_viewport = False
if line_art:                                            # the other line system: one Grease Pencil object for the whole scene
    ink = bpy.data.materials.get(TEN_MUC)
    if ink is None or not ink.is_grease_pencil or max(ink.grease_pencil.color[:3]) <= 0.001:
        errors[5].append((0, "Line Art ink is missing or pure black"))
    if scene.objects[TEN_NET].hide_render:
        errors[5].append((0, f"{TEN_NET} is hidden from render"))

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


for prop in solids:
    for part in family(prop):
        for mod in part.modifiers:
            if mod.type == "SOLIDIFY":
                mod.show_viewport = False       # the ink hull is not part of the object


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


def outside_safe(points, safe_u=SAFE_U):
    lo, hi = points.min(0), points.max(0)
    # projecting the 8 box corners is conservative and fast
    corners = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    uv = [world_to_camera_view(scene, cam, c) for c in corners]
    u = (min(p.x for p in uv), max(p.x for p in uv))
    v = (min(p.y for p in uv), max(p.y for p in uv))
    if u[0] < safe_u[0] or u[1] > safe_u[1] or v[0] < SAFE_V[0] or v[1] > SAFE_V[1]:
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


def mesh_parts(ob, dg):
    """(name, world vertices, triangles) of every visible mesh of a family."""
    out = []
    for part in family(ob):
        if part.type != "MESH":
            continue
        ev = part.evaluated_get(dg)
        mw = np.array(ev.matrix_world)
        if abs(np.linalg.det(mw[:3, :3])) < 1e-12:
            continue                                  # scaled to nothing
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        ev.to_mesh_clear()
        out.append((part.name, co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3], tri.reshape(-1, 3)))
    return out


def tree(parts):
    co, tri, n = [], [], 0
    for _, v, t in parts:
        co.append(v)
        tri.append(t + n)
        n += len(v)
    if not co:
        return None
    co = np.concatenate(co)
    return BVHTree.FromPolygons(co.tolist(), np.concatenate(tri).tolist()), co.min(0), co.max(0)


def touching(a, b):
    if a is None or b is None or np.any(a[1] > b[2]) or np.any(b[1] > a[2]):
        return False
    return bool(a[0].overlap(b[0]))


def surface_gap(pts, frame):
    """Smallest height of any point above the surfaces under it, and the object that surface belongs to."""
    best, owner = None, ""
    for m in space:
        if m["ten"].startswith("nuoc") or not m["tu"] <= frame <= m["den"]:
            continue
        over = ((pts[:, 0] >= m["x0"]) & (pts[:, 0] <= m["x1"]) & (pts[:, 1] >= m["y0"]) & (pts[:, 1] <= m["y1"]))
        if not over.any():
            continue
        gap = (pts[over, 2] - (m["a"] * pts[over, 0] + m["b"] * pts[over, 1] + m["c"])) / math.sqrt(1 + m["a"] ** 2 + m["b"] ** 2)
        gap = gap[gap > -0.035]                       # a surface far above is a roof, not a floor
        if len(gap) and (best is None or gap.min() < best):
            best, owner = float(gap.min()), m["vat"]
    return best, owner


def water_range(point, frame):
    floor = top = None
    for m in space:
        if m["tu"] <= frame <= m["den"] and m["x0"] <= point[0] <= m["x1"] and m["y0"] <= point[1] <= m["y1"]:
            z = m["a"] * point[0] + m["b"] * point[1] + m["c"]
            if m["ten"].startswith("nuoc"):
                top = z if top is None else max(top, z)
            else:
                floor = z if floor is None else min(floor, z)
    return floor, top


def state_at(pet, frame):
    return next((s for a, b, s in states.get(pet.name, ()) if a <= frame <= b), None)


first, last = scene.frame_start, scene.frame_end
if "--" in sys.argv:                                    # quick look at a part; a release needs the full run
    first, last = map(int, sys.argv[sys.argv.index("--") + 1].split("-"))
    print(f"VALIDATE: only frames {first}-{last}, gate 7 needs the full run")
previous = {}
for frame in range(first, last + 1):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    tracked = {"camera": (np.array(cam.evaluated_get(dg).matrix_world.translation), False)}

    boxes = []
    for tank in tanks:
        c = np.array(tank.evaluated_get(dg).matrix_world.translation)
        boxes.append((c, list(tank["bounds"]), tank.get("nghi_z")))
        tracked[tank.name] = (c, tank.hide_render)
        if frame in establishing:
            bad = outside_safe(world_points(tank, dg), SAFE_U_CA_BE)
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
            bad = outside_safe(pts, SAFE_U_CA_BE)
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
            bad = outside_safe(pts, SAFE_U_CA_BE)
            if bad:
                errors[1].append((frame, f"{pet.name} {bad}"))
        solid = world_points(pet, dg, edges=True) if boxes else None
        for c, rel, rest in boxes:
            in_wall, under = hits(solid, c, rel, rest)
            if in_wall.any() or under.any():
                errors[3].append((frame, f"{pet.name}: {int(in_wall.sum())} points in wall, "
                                         f"{int(under.sum())} under floor"))

    # gate 3 (pets and solid props) and gate 6
    here = [p for p in pets if frame >= p.get("appear_frame", frame)]
    bodies = {p.name: mesh_parts(p, dg) for p in here}
    here = [p for p in here if bodies[p.name]]          # scaled to nothing = out of the picture
    bodies = {p.name: bodies[p.name] for p in here}
    trees = {n: tree(parts) for n, parts in bodies.items()}
    allowed = any(a <= frame <= b for a, b in zip(overlap_ok[::2], overlap_ok[1::2]))
    if not allowed:
        for i, a in enumerate(here):
            for b in here[i + 1:]:
                if touching(trees[a.name], trees[b.name]):
                    errors[3].append((frame, f"{a.name} inside {b.name}"))
    gaps = {}
    for pet in here:
        pts = np.concatenate([v for _, v, _ in bodies[pet.name]])
        body = [v for n, v, _ in bodies[pet.name] if not n.startswith(LIMBS)]
        gaps[pet.name] = (*surface_gap(pts, frame), surface_gap(np.concatenate(body), frame)[0])
    for prop in solids:
        if frame < prop.get("appear_frame", frame):
            continue
        stamp = tuple(round(v, 4) for o in family(prop) for row in o.evaluated_get(dg).matrix_world for v in row)
        if prop_trees.get(prop.name, (None,))[0] != stamp:
            parts = mesh_parts(prop, dg)
            tread = [p for p in parts if not scene.objects[p[0]].get("go_nham")]      # grip strips under a walker
            prop_trees[prop.name] = (stamp, tree(parts), tree(tread))
        solid_tree = prop_trees[prop.name][1]
        for pet in here:
            gap, owner, _ = gaps[pet.name]
            if state_at(pet, frame) == "dung" and owner == prop.name:
                last_stood[pet.name, prop.name] = frame
            standing = frame - last_stood.get((pet.name, prop.name), -99) <= PUSH_OFF
            test = tree([p for p in bodies[pet.name] if not p[0].startswith(LIMBS)]) if standing else trees[pet.name]
            if touching(test, prop_trees[prop.name][2] if standing else solid_tree):
                errors[3].append((frame, f"{pet.name} inside {prop.name}"))
    for pet in here:
        state = state_at(pet, frame)
        falling[pet.name] = falling.get(pet.name, 0) + 1 if state == "roi" else 0
        if state == "roi" and falling[pet.name] == FALL_MAX + 1:
            errors[6].append((frame, f"{pet.name} has been falling for more than {FALL_MAX} frames"))
        elif state == "dung":
            gap, _, belly = gaps[pet.name]
            on_friend = allowed and any(touching(trees[pet.name], trees[o.name]) or
                                        (trees[o.name] and -0.02 < trees[pet.name][1][2] - trees[o.name][2][2] <= GAP_MAX)
                                        for o in here if o != pet)
            if not on_friend and (gap is None or gap > GAP_MAX or belly < -SUNK_MAX):
                errors[6].append((frame, f"{pet.name} stands {'on nothing' if gap is None else f'{gap * 1000:.0f} mm off (belly {belly * 1000:.0f} mm)'}"))
        elif state == "boi":
            at = np.array(pet.evaluated_get(dg).matrix_world.translation)
            floor, top = water_range(at, frame)
            if floor is None or top is None or not floor <= at[2] <= top + 0.03:
                errors[6].append((frame, f"{pet.name} 'swims' outside the water (z {at[2]:.3f}, floor {floor}, water {top})"))

    # gates 7 and 8
    mw = cam.evaluated_get(dg).matrix_world
    if scene.get("seamless_loop") and frame in (scene.frame_start, scene.frame_end):
        main = scene.objects.get(scene.get("thu_chinh", pets[0].name))
        ends[frame] = (np.array(main.evaluated_get(dg).matrix_world.translation), np.array(mw.translation))
    ahead = -np.array(mw)[:3, 2]                       # the camera looks along its -Z
    azimuth = math.degrees(math.atan2(-ahead[0], ahead[1]))
    front_run = front_run + 1 if abs(azimuth) < FRONT_DEG else 0
    if front_run == FRONT_RUN + 1 and scene.frame_end - scene.frame_start + 1 >= VARIETY_FROM:
        errors[8].append((frame, f"camera within {FRONT_DEG:.0f} deg of dead front for more than {FRONT_RUN} frames"))

    for name, (pos, hidden) in tracked.items():
        if name in previous and frame not in cuts:
            step = float(np.linalg.norm(pos - previous[name][0]))
            if step > MAX_STEP:
                errors[2].append((frame, f"{name} jumped {step:.2f} m"))
            if hidden != previous[name][1]:
                errors[2].append((frame, f"{name} visibility toggled"))
    previous = tracked

if len(ends) == 2:
    for label, a, b in zip(("pet", "camera"), ends[scene.frame_start], ends[scene.frame_end]):
        if np.linalg.norm(a - b) > LOOP_MAX:
            errors[7].append((scene.frame_end, f"{label} is {np.linalg.norm(a - b) * 1000:.0f} mm away from frame {scene.frame_start}"))

NAMES = {1: "SAFE-ZONE", 2: "NO-TELEPORT", 3: "NO-CLIPPING", 4: "CURVE-PINCH", 5: "HYGIENE", 6: "GROUNDING",
         7: "LOOP-MATCH", 8: "CAMERA-VARIETY"}
for gate, found in errors.items():
    print(f"GATE {gate} {NAMES[gate]}: {'PASS' if not found else f'FAIL ({len(found)})'}")
    groups = {}
    for frame, msg in found:
        groups.setdefault(" ".join(w for w in msg.split() if not any(c.isdigit() for c in w)), []).append((frame, msg))
    for items in groups.values():
        runs = []
        for frame, _ in items:
            if runs and frame - runs[-1][1] <= 2:
                runs[-1][1] = frame
            else:
                runs.append([frame, frame])
        print(f"    {items[len(items) // 2][1]}  [{len(items)}] " + " ".join(f"f{a}-{b}" for a, b in runs[:14]))
total = sum(map(len, errors.values()))
print(f"VALIDATE: {total} errors")
sys.stdout.flush()
if total:
    sys.exit(1)
