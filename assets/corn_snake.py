"""Stylised corn snake that slides along a Bezier path.

The mesh lies along +X (tail at x=0, snout at x=LENGTH) and a Curve modifier bends it,
so the only animation parameter is `offset` = object.location.x = arc length of the tail.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from core.outline import add_outline, skip_outline
from core.toon_shader import flat, lin, new_material, toon_from_color

LENGTH = 1.12
RADIUS = 0.034
SIDES = 20
RINGS = 150

BODY, SADDLE, EDGE = "#E86A33", "#C2321F", "#4A1C18"
BELLY_W, BELLY_K = "#F6EFE2", "#2B2628"

# (distance from snout, half width, half height)
HEAD = [(0.000, 0.010, 0.006), (0.010, 0.022, 0.011), (0.032, 0.034, 0.017), (0.064, 0.044, 0.022),
        (0.090, 0.045, 0.024), (0.122, 0.033, 0.024), (0.170, 0.028, 0.027), (0.270, RADIUS, RADIUS * 0.95)]


def radii(s):
    """Half width / half height at arc position s (0 = tail)."""
    d = LENGTH - s
    if d <= HEAD[-1][0]:
        for (d0, w0, h0), (d1, w1, h1) in zip(HEAD, HEAD[1:]):
            if d0 <= d <= d1:
                t = (d - d0) / (d1 - d0)
                return w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    tail = 0.42
    if s < tail:
        k = 0.12 + 0.88 * math.sin(s / tail * math.pi / 2)
        return RADIUS * k, RADIUS * 0.95 * k
    return RADIUS, RADIUS * 0.95


def _pattern_material():
    mat = new_material("corn_snake_skin")
    nt = mat.node_tree
    n, ln = nt.nodes, nt.links

    def math_(op, a, b=None):
        node = n.new("ShaderNodeMath")
        node.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            else:
                ln.new(v, node.inputs[i])
        return node.outputs[0]

    def mix(fac, a, b):
        node = n.new("ShaderNodeMix")
        node.data_type = "RGBA"
        ln.new(fac, node.inputs[0])
        for sock, v in ((node.inputs[6], a), (node.inputs[7], b)):
            if isinstance(v, str):
                sock.default_value = lin(v)
            else:
                ln.new(v, sock)
        return node.outputs[2]

    attr = n.new("ShaderNodeAttribute")
    attr.attribute_name = "skin"          # (arc position, across -1..1, up -1..1)
    sep = n.new("ShaderNodeSeparateXYZ")
    ln.new(attr.outputs["Vector"], sep.inputs[0])
    s, across, up = sep.outputs

    # dorsal saddles
    cell = math_("SUBTRACT", math_("FRACT", math_("DIVIDE", s, 0.115)), 0.5)
    d = math_("ADD", math_("POWER", math_("DIVIDE", cell, 0.31), 2),
              math_("POWER", math_("DIVIDE", across, 0.82), 2))
    top = math_("GREATER_THAN", up, 0.0)
    before_head = math_("LESS_THAN", s, LENGTH - 0.12)
    on_back = math_("MULTIPLY", top, before_head)
    edge = math_("MULTIPLY", math_("LESS_THAN", d, 1.55), on_back)
    core = math_("MULTIPLY", math_("LESS_THAN", d, 0.95), on_back)
    color = mix(edge, BODY, EDGE)
    color = mix(core, color, SADDLE)

    # black & white checkered belly
    belly = math_("LESS_THAN", up, -0.68)
    check = math_("ADD", math_("FLOOR", math_("DIVIDE", s, 0.03)),
                  math_("FLOOR", math_("MULTIPLY", across, 2.2)))
    check = math_("GREATER_THAN", math_("FLOORED_MODULO", check, 2.0), 0.5)
    color = mix(belly, color, mix(check, BELLY_W, BELLY_K))
    return toon_from_color(mat, color)


def _body_mesh():
    bm = bmesh.new()
    rings, skin = [], []
    for i in range(RINGS + 1):
        u = i / RINGS
        s = LENGTH * u
        if i > RINGS - 4:
            s = LENGTH - (RINGS - i) * 0.004
        elif u < 1:
            s = (LENGTH - 0.016) * i / (RINGS - 4)
        w, h = radii(s)
        ring = []
        for j in range(SIDES):
            a = j / SIDES * math.tau
            ring.append(bm.verts.new((s, w * math.cos(a), h * math.sin(a))))
            skin.append((s, math.cos(a), math.sin(a)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(SIDES):
            k = (j + 1) % SIDES
            bm.faces.new((r0[j], r0[k], r1[k], r1[j]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("snake_body")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    attr = me.attributes.new("skin", "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", [c for v in skin for c in v])
    return me


def _face_mesh():
    """Eyes, glints and tongue in one mesh (no outline)."""
    mats = [flat("#16121A"), flat("#FFFFFF"), flat("#C63A4F")]
    bm = bmesh.new()

    def sphere(center, r, slot):
        res = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=r,
                                        matrix=Matrix.Translation(center))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = slot
            f.smooth = True

    sx = LENGTH - 0.052
    w, h = radii(sx)
    r, a = 0.0145, math.radians(32)
    for side in (-1, 1):
        skin = Vector((sx, side * w * math.cos(a), h * math.sin(a)))
        normal = Vector((0, side * math.cos(a) / w, math.sin(a) / h)).normalized()
        eye = skin - normal * r * 0.6
        sphere(eye, r, 0)
        sphere(eye + normal * r * 0.93 + Vector((0.004, 0, 0.002)), 0.0036, 1)

    # forked tongue
    x0, x1 = LENGTH - 0.004, LENGTH + 0.035
    for side in (-1, 1):
        pts = [(x0, side * 0.0022, -0.004), (x1, side * 0.0022, -0.006),
               (x1 + 0.02, side * 0.011, -0.006), (x1, side * 0.0004, -0.006), (x0, 0, -0.004)]
        face = bm.faces.new([bm.verts.new(p) for p in pts])
        face.material_index = 2
    me = bpy.data.meshes.new("snake_face")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def _curve(points):
    cu = bpy.data.curves.new("snake_path", "CURVE")
    cu.dimensions = "3D"
    cu.twist_mode = "MINIMUM"
    cu.resolution_u = 32
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new("snake_path", cu)
    bpy.context.collection.objects.link(ob)
    return ob


def arc_length_at(curve_obj, index):
    """Arc length from the start of the path to control point `index`."""
    sp = curve_obj.data.splines[0]
    total = 0.0
    pts = sp.bezier_points
    for a, b in zip(pts[:index], pts[1:index + 1]):
        prev = a.co.copy()
        for i in range(1, 65):
            t = i / 64
            p = (a.co * (1 - t) ** 3 + a.handle_right * 3 * (1 - t) ** 2 * t
                 + b.handle_left * 3 * (1 - t) * t ** 2 + b.co * t ** 3)
            total += (p - prev).length
            prev = p
    return total


def level_belly(curve, samples=600, passes=8):
    """Set per-point tilt so the belly stays underneath wherever the path is not steep.

    Minimum twist avoids flips on the climb but lets roll drift through coils; a probe strip bent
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


def build_snake(path_points, name="corn_snake"):
    """Returns (body, face, curve). Animate body.location.x and face.location.x together."""
    curve = _curve(path_points)
    print("BELLY", name, "max roll %.1f deg" % level_belly(curve))
    body = bpy.data.objects.new(name, _body_mesh())
    face = bpy.data.objects.new(name + "_face", _face_mesh())
    body.data.materials.append(_pattern_material())
    for ob in (body, face):
        bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.update()
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 2
    add_outline(body, 0.005)
    skip_outline(face)
    for ob in (body, face):
        mod = ob.modifiers.new("Path", "CURVE")
        mod.object = curve
        mod.deform_axis = "POS_X"
    return body, face, curve
