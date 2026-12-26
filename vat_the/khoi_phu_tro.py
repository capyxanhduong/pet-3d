"""Shape and animation helpers shared by the props in vat_the/."""
import math

import bmesh
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Vector

from loi.vat_lieu_toon import lin, new_material
from loi.vien_muc import add_outline, skip_outline


def goc_rong(name, loc=(0, 0, 0), parent=None):
    """Empty used as a pivot."""
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.parent = parent
    return ob


def tu_bmesh(name, bm, mats, loc=(0, 0, 0), parent=None, smooth=True, outline=True, thickness=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.parent = parent
    if outline:
        add_outline(ob, thickness)
    else:
        skip_outline(ob)
    return ob


def tron_xoay(name, profile, mat, loc=(0, 0, 0), parent=None, segments=48, outline=True, thickness=None,
              closed=False):
    """Surface of revolution around Z. profile = [(radius, z), ...], listed so that faces point outwards."""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z))
              for a in (i / segments * math.tau for i in range(segments))] for r, z in profile]
    pairs = list(zip(rings, rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    for r0, r1 in pairs:
        for i in range(segments):
            k = (i + 1) % segments
            bm.faces.new((r0[i], r0[k], r1[k], r1[i]))
    if closed:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return tu_bmesh(name, bm, [mat], loc, parent, True, outline, thickness)


def ong(name, points, radius, mat, loc=(0, 0, 0), parent=None, sides=8, smooth_steps=8, outline=True,
        thickness=0.004):
    """Round tube through the points (Catmull-Rom)."""
    pts = np.array(points, float)
    ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    path = []
    for i in range(1, len(ext) - 2):
        for k in range(smooth_steps):
            t = k / smooth_steps
            p0, p1, p2, p3 = ext[i - 1:i + 3]
            path.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                               + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    path.append(pts[-1])
    bm, rings = bmesh.new(), []
    side = None
    for i, p in enumerate(path):
        d = Vector(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        ref = side if side is not None else (Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0)))
        side = (ref - d * ref.dot(d)).normalized()
        up = d.cross(side)
        rings.append([bm.verts.new(Vector(p) + (side * math.cos(a) + up * math.sin(a)) * radius)
                      for a in (j / sides * math.tau for j in range(sides))])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(sides):
            k = (j + 1) % sides
            bm.faces.new((r0[j], r0[k], r1[k], r1[j]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return tu_bmesh(name, bm, [mat], loc, parent, True, outline, thickness)


def vat_lieu_mo(name, hex_color, alpha=0.5, mo_theo_z=None):
    """Flat see-through colour. Returns (material, value node): animate node.outputs[0] to fade.

    mo_theo_z = (z_low, a_low, z_high, a_high): extra fade along the object's own Z.
    """
    mat = new_material(name)
    n, ln = mat.node_tree.nodes, mat.node_tree.links
    level = n.new("ShaderNodeValue")
    level.outputs[0].default_value = alpha
    fac = level.outputs[0]
    if mo_theo_z:
        coord, sep, ramp, mul = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                                                    "ShaderNodeMapRange", "ShaderNodeMath"))
        ln.new(coord.outputs["Object"], sep.inputs[0])
        ln.new(sep.outputs[2], ramp.inputs["Value"])
        for key, v in zip(("From Min", "To Min", "From Max", "To Max"), mo_theo_z):
            ramp.inputs[key].default_value = v
        mul.operation = "MULTIPLY"
        ln.new(ramp.outputs[0], mul.inputs[0])
        ln.new(fac, mul.inputs[1])
        fac = mul.outputs[0]
    tr, emit = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin(hex_color)
    mix, out = n.new("ShaderNodeMixShader"), n.new("ShaderNodeOutputMaterial")
    ln.new(fac, mix.inputs[0])
    ln.new(tr.outputs[0], mix.inputs[1])
    ln.new(emit.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat, level


def nut(mat, kind):
    """First node of a type ("ShaderNodeRGB", ...): display names change between Blender versions."""
    return next(n for n in mat.node_tree.nodes if n.bl_idname == kind)


def khoa_gia_tri(socket, *keys):
    """Keyframe a node socket: khoa_gia_tri(sock, (frame, value), ...)."""
    for frame, value in keys:
        socket.default_value = value
        socket.keyframe_insert("default_value", frame=frame)


def ghi_mang(obj, data_path, values, first=1):
    """Bake an (n_frames, k) or (n_frames,) array onto a property, one key per frame. Fast."""
    values = np.asarray(values, float)
    if values.ndim == 1:
        values = values[:, None]
    vector = hasattr(getattr(obj, data_path), "__len__")
    if np.ptp(values, axis=0).max() < 1e-7:
        setattr(obj, data_path, values[0] if vector else values[0, 0])
        return
    setattr(obj, data_path, values[0] if vector else values[0, 0])
    obj.keyframe_insert(data_path, frame=first)
    anim = obj.animation_data
    bag = anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)
    n = len(values)
    for axis in range(values.shape[1]):
        fc = bag.fcurves.find(data_path, index=axis)
        fc.keyframe_points.add(n - len(fc.keyframe_points))
        co = np.empty(n * 2)
        co[::2], co[1::2] = np.arange(first, first + n), values[:, axis]
        fc.keyframe_points.foreach_set("co", co)
        fc.update()
