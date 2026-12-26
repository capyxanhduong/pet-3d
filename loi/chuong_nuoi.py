"""Things that happen to an enclosure: props arriving, animals climbing out."""
import math
from dataclasses import dataclass

import bpy
from mathutils import Vector

from .canh_co_ban import key

SKIN = 0.01     # outline thickness + margin between an animal and a surface
ENTERS = ("drop_bounce", "slide_in", "pop_scale", "truot_khop", "thay_the", "ban_tay_dat")


def add_prop(obj, at_frame, enter="drop_bounce", height=0.6, duration=18, offset=(-0.6, 0.0, 0.0),
             role="prop"):
    """Animate `obj` into its current place, starting at `at_frame`. Never teleports.

    drop_bounce: appears `height` above its place, falls with gravity, one small bounce.
    slide_in:    appears at place + offset, eases in.
    pop_scale:   scales up from zero with a slight overshoot.
    truot_khop:  slides straight from place + offset (default: from above) and clicks into place.
    thay_the:    is simply there from at_frame; use it on a cut or time skip, never mid-shot.
    ban_tay_dat: a cartoon hand (vat_the/canh_tay.py) lowers it from place + height in up to 14 frames.
    Until at_frame - 1 the object has zero scale (no hide_viewport toggling). obj["appear_frame"]
    tells cong_cu/kiem_tra.py when to start checking it.
    """
    if enter not in ENTERS:
        raise ValueError(f"enter must be one of {ENTERS}")
    if "role" not in obj:
        obj["role"] = role
    obj["appear_frame"] = at_frame
    rest, base = obj.location.copy(), obj.scale.copy()
    if enter == "ban_tay_dat":
        duration = min(duration, 14)
    end = at_frame + duration
    first = bpy.context.scene.frame_start
    if enter != "pop_scale" and at_frame > first:
        for f in sorted({first, at_frame - 1}):
            key(obj, "scale", f, (0, 0, 0))
        key(obj, "scale", at_frame, base)
    if enter == "drop_bounce":
        for f in range(at_frame, end + 1):
            u = (f - at_frame) / duration
            key(obj, "location", f, rest + Vector((0, 0, height * (1 - u * u))))
        for f, z in ((end + 1, 0.018), (end + 2, 0.024), (end + 3, 0.015), (end + 4, 0.0)):
            key(obj, "location", f, rest + Vector((0, 0, z)))
    elif enter == "slide_in":
        for f in range(at_frame, end + 1):
            u = (f - at_frame) / duration
            key(obj, "location", f, rest + Vector(offset) * (1 - u * u * (3 - 2 * u)))
    elif enter == "truot_khop":
        away = Vector(offset) if tuple(offset) != (-0.6, 0.0, 0.0) else Vector((0.0, 0.0, 0.45))
        for f in range(at_frame, end + 1):
            u = (f - at_frame) / duration
            key(obj, "location", f, rest + away * (1 - u) ** 2.2)
        for f, k in ((end + 1, -0.004), (end + 3, 0.0)):    # the small "click"
            key(obj, "location", f, rest + away.normalized() * k)
    elif enter == "thay_the":
        key(obj, "location", at_frame, rest)
    elif enter == "ban_tay_dat":
        from vat_the.canh_tay import CanhTay
        bpy.context.view_layer.update()
        top = max((obj.matrix_world @ Vector(c)).z for o in (obj, *obj.children_recursive) if o.type == "MESH"
                  for c in o.bound_box) if obj.type == "MESH" or obj.children else rest.z
        grip = Vector((rest.x, rest.y, max(top - 0.02, rest.z)))
        path = CanhTay().dat(tuple(grip), at_frame, cao=height, xuong=duration)
        for f, p in path.items():
            key(obj, "location", f, rest + Vector(p) - grip)
    else:
        mid = at_frame + round(duration * 0.7)
        for f, s in ((at_frame, 0.0), (mid, 1.12), (end, 1.0)):
            key(obj, "scale", f, base * s)


@dataclass
class ClimbPath:
    waypoints: list      # base of the wall, top inside, top outside, landing
    radius: float        # bend radius to fillet with


def build_climb_over_rim_path(bounds, pet_radius, start_xy, exit_xy):
    """Waypoints for climbing the left or right wall (the side is taken from exit_xy).

    start_xy is the floor point inside the tank that the climb is approached from, exit_xy the
    landing point outside. Clearance over the rim and the minimum bend radius are added here.
    """
    side = 1.0 if exit_xy[0] > sum(bounds.inner_x) / 2 else -1.0
    wall_inner = bounds.inner_x[1] if side > 0 else bounds.inner_x[0]
    climb_x = wall_inner - side * (pet_radius + SKIN)
    reach = bounds.wall_t + 2 * (pet_radius + SKIN)          # inside leg -> outside leg, at least
    radius = max(2.5 * pet_radius * 1.25, reach / 2)
    outer_x = climb_x + side * 2 * radius
    if side * (exit_xy[0] - outer_x) < -1e-6:
        raise ValueError(f"exit_xy.x must be at or beyond {outer_x:.3f}")
    if side * (climb_x - start_xy[0]) < radius:
        raise ValueError(f"start_xy.x must be at least {radius:.3f} m inside of {climb_x:.3f}")
    # the arch must clear the rim above the inner edge by at least pet_radius + 25 mm
    arch_at_edge = math.sqrt(max(radius ** 2 - (radius - pet_radius - SKIN) ** 2, 0.0))
    top = bounds.rim_top_z + radius + max(0.0, pet_radius + 0.025 - arch_at_edge)
    y = start_xy[1]
    return ClimbPath(
        [Vector((climb_x, y, bounds.floor_z + pet_radius)), Vector((climb_x, y, top)),
         Vector((outer_x, y, top)), Vector((exit_xy[0], exit_xy[1], bounds.base_z + pet_radius))],
        radius)


def tank_hits(points, bounds_rel, margin=0.004, sunk=0.008):
    """Clearance test for an (n, 3) numpy array of points relative to the tank root.

    bounds_rel = root["bounds"]. Returns (in_wall, under_floor) boolean arrays: inside any of the
    four walls / the rim, or below the floor (substrate inside, supporting surface outside).
    """
    x0, x1, y0, y1, floor, rim, wall = bounds_rel
    x, y, z = points[:, 0], points[:, 1], points[:, 2]
    outer = ((x > x0 - wall - margin) & (x < x1 + wall + margin)
             & (y > y0 - wall - margin) & (y < y1 + wall + margin))
    inner = (x > x0 + margin) & (x < x1 - margin) & (y > y0 + margin) & (y < y1 - margin)
    in_wall = outer & ~inner & (z < rim + margin) & (z > -sunk)
    under = (inner & (z < floor - sunk)) | (~inner & (z < -sunk))
    return in_wall, under
