"""Bezier paths for animals: exact-radius fillets, arc length, twist levelling."""
import math

import bpy
from mathutils import Vector


def fillet_path(waypoints, radius):
    """Polyline -> straight segments joined by circular arcs of `radius`.

    Returns (points, spans): points are (co, handle_left, handle_right); spans[i] is the
    (first, last) point index of the corner at waypoint i (both ends map to a single point).
    The bend radius is therefore never below `radius`. Raises if a segment is too short.
    """
    pts = [Vector(p) for p in waypoints]
    corners = []
    for i, p in enumerate(pts):
        if i in (0, len(pts) - 1):
            corners.append((p, p, 0.0, None, None, 0.0))
            continue
        u = (p - pts[i - 1]).normalized()
        v = (pts[i + 1] - p).normalized()
        theta = u.angle(v, 0.0)
        t = radius * math.tan(theta / 2)
        handle = 4 / 3 * math.tan(theta / 4) * radius
        corners.append((p - u * t, p + v * t, t, u, v, handle))
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        need = corners[i][2] + corners[i + 1][2]
        if (b - a).length + 1e-6 < need:
            raise ValueError(f"fillet_path: segment {i} is {(b - a).length:.3f} m, needs {need:.3f} m")

    nodes, spans = [], []   # node = [co, incoming handle offset, outgoing handle offset]

    def add(co, inc, out):
        if nodes and (nodes[-1][0] - co).length < 1e-5:
            if out is not None:
                nodes[-1][2] = out
            return len(nodes) - 1
        nodes.append([co, inc, out])
        return len(nodes) - 1

    for t1, t2, t, u, v, handle in corners:
        if u is None or t < 1e-6:
            idx = add(t1, None, None)
            spans.append((idx, idx))
        else:
            spans.append((add(t1, None, u * handle), add(t2, -v * handle, None)))

    points = []
    for i, (co, inc, out) in enumerate(nodes):
        # any handle not set by an arc belongs to a straight segment
        if inc is None:
            inc = (nodes[i - 1][0] - co) / 3 if i else None
        if out is None:
            out = (nodes[i + 1][0] - co) / 3 if i + 1 < len(nodes) else None
        inc = -out if inc is None else inc
        out = -inc if out is None else out
        points.append((co, co + inc, co + out))
    return points, spans


def make_curve(points, name="path"):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.twist_mode = "MINIMUM"
    cu.resolution_u = 32
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, (co, hl, hr) in zip(sp.bezier_points, points):
        bp.handle_left_type = bp.handle_right_type = "FREE"
        bp.co, bp.handle_left, bp.handle_right = co, hl, hr
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    return ob


def segment_point(a, b, t):
    return (a.co * (1 - t) ** 3 + a.handle_right * 3 * (1 - t) ** 2 * t
            + b.handle_left * 3 * (1 - t) * t ** 2 + b.co * t ** 3)


def arc_length_at(curve_obj, index):
    """Arc length from the start of the path to control point `index`."""
    pts = curve_obj.data.splines[0].bezier_points
    total = 0.0
    for i in range(index):
        a, b = pts[i], pts[i + 1]
        prev = a.co.copy()
        for k in range(1, 65):
            p = segment_point(a, b, k / 64)
            total += (p - prev).length
            prev = p
    return total


def min_bend_radius(curve_obj, samples=64):
    """Smallest radius of curvature along the path (inf for a straight line)."""
    pts = curve_obj.data.splines[0].bezier_points
    best = math.inf
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        p0, p1, p2, p3 = a.co, a.handle_right, b.handle_left, b.co
        for k in range(samples + 1):
            t = k / samples
            d1 = (p1 - p0) * 3 * (1 - t) ** 2 + (p2 - p1) * 6 * (1 - t) * t + (p3 - p2) * 3 * t ** 2
            d2 = (p2 - p1 * 2 + p0) * 6 * (1 - t) + (p3 - p2 * 2 + p1) * 6 * t
            cross = d1.cross(d2).length
            if d1.length > 1e-6 and cross > 1e-9:
                best = min(best, d1.length ** 3 / cross)
    return best


def level_belly(curve, samples=600, passes=8):
    """Set per-point tilt so the belly stays underneath wherever the path is not steep.

    Minimum twist avoids flips on a climb but lets roll drift through coils; a probe strip bent
    along the whole path measures that drift. Returns the worst remaining roll in degrees.
    """
    points = curve.data.splines[0].bezier_points
    lengths = [arc_length_at(curve, i) for i in range(len(points))]
    total = lengths[-1]
    me = bpy.data.meshes.new("belly_probe")
    verts = [(total * i / (samples - 1), 0, z) for i in range(samples) for z in (0.0, 0.02)]
    me.from_pydata(verts, [(2 * i, 2 * i + 1) for i in range(samples)], [])
    probe = bpy.data.objects.new("belly_probe", me)
    bpy.context.collection.objects.link(probe)
    mod = probe.modifiers.new("Path", "CURVE")
    mod.object, mod.deform_axis = curve, "POS_X"

    def measure():
        curve.data.update_tag()
        bpy.context.view_layer.update()
        ev = probe.evaluated_get(bpy.context.evaluated_depsgraph_get())
        co = [v.co.copy() for v in ev.to_mesh().vertices]
        ev.to_mesh_clear()
        errors = {}
        for k, s in enumerate(lengths):
            i = min(samples - 3, max(2, round(s / total * (samples - 1))))
            tangent = (co[2 * i + 4] - co[2 * i - 4]).normalized()
            if abs(tangent.z) > 0.6:
                continue
            up = co[2 * i + 1] - co[2 * i]
            up = (up - tangent * up.dot(tangent)).normalized()
            ref = Vector((0, 0, 1)) - tangent * tangent.z
            ref.normalize()
            errors[k] = math.atan2(tangent.dot(up.cross(ref)), up.dot(ref))
        return errors

    sign, errors = 1.0, measure()
    for _ in range(passes):
        before = [p.tilt for p in points]
        keys = sorted(errors)
        tilts = {k: points[k].tilt + sign * errors[k] for k in keys}
        for k, p in enumerate(points):
            if k in tilts:
                p.tilt = tilts[k]
                continue
            lo = max((i for i in keys if i < k), default=keys[0])
            hi = min((i for i in keys if i > k), default=keys[-1])
            u = (lengths[k] - lengths[lo]) / (lengths[hi] - lengths[lo]) if hi != lo else 0.0
            p.tilt = tilts[lo] + (tilts[hi] - tilts[lo]) * u
        new = measure()
        if max(map(abs, new.values())) > max(map(abs, errors.values())) + 1e-4:
            for p, v in zip(points, before):
                p.tilt = v
            sign = -sign
            errors = measure()
        else:
            errors = new
    bpy.data.objects.remove(probe)
    bpy.data.meshes.remove(me)
    return math.degrees(max(map(abs, errors.values())))
