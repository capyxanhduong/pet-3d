"""Small mesh builders shared by the stage, the tank and the assets."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from .vien_muc import add_outline, skip_outline, vat_canh


def _finish(name, bm, mat, loc, outline, thickness, parent, smooth):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if parent:
        obj.parent = parent
    bpy.context.view_layer.update()
    if outline:
        add_outline(obj, thickness)
    else:
        skip_outline(obj)
    return obj


def box(name, size, loc, mat, bevel=0.006, outline=True, thickness=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    b = min(vat_canh(bevel), min(size) * 0.3)
    if b > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, profile=0.5, affect="EDGES")
    return _finish(name, bm, mat, loc, outline, thickness, parent, False)


def disc(name, radius, depth, loc, mat, axis="Y", segments=40, outline=True, thickness=None,
         parent=None, radius_top=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                          radius2=radius if radius_top is None else radius_top, depth=depth)
    if axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    return _finish(name, bm, mat, loc, outline, thickness, parent, False)


def ellipsoid(name, radii, loc, mat, rot=(0, 0, 0), outline=True, thickness=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    bmesh.ops.scale(bm, vec=radii, verts=bm.verts)
    obj = _finish(name, bm, mat, loc, False, None, parent, True)
    obj.rotation_euler = rot
    if outline:
        del obj["skip_outline"]
        bpy.context.view_layer.update()
        add_outline(obj, thickness)
    return obj


def polygon(name, points, mat, loc=(0, 0, 0), parent=None):
    """Flat unoutlined face (decals on the wall)."""
    bm = bmesh.new()
    verts = [bm.verts.new(Vector(p)) for p in points]
    bm.faces.new(verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if parent:
        obj.parent = parent
    return skip_outline(obj)
