"""Ink lines. Two systems, never both on one object:

  Line Art    bat_line_art(scene), called by the current rooms. One Grease Pencil object draws contours, creases,
              intersections and colour borders of the whole scene, at the same width in pixels at any distance.
  Solidify    inverted hull, for scenes without Line Art (Test #1, Test #2). add_outline() picks the right one.
"""
import math

import bpy
from bpy_extras import anim_utils

from .vat_lieu_toon import _nhom_suong_xa, lin, new_material, sac_phong

INK = "#1C1917"                 # warm black; pure #000000 is not allowed
MIN_T, MAX_T = 0.004, 0.008
SKIP_KEY = "skip_outline"
TEN_NET, TEN_MUC = "vien_line_art", "muc_line_art"


# ------------------------------------------------------------------------------------- Line Art
def co_line_art(scene=None):
    """Does this scene draw its lines with Grease Pencil Line Art?"""
    scene = scene or bpy.context.scene
    return any(o.type == "GREASEPENCIL" and any(m.type == "LINEART" for m in o.modifiers) for o in scene.objects)


def _nhom_net_deu(do_day, nhat_xa):
    """Geometry nodes after the Line Art modifier: width in pixels (for 1920 px of height), paler with depth (world Y)."""
    group = bpy.data.node_groups.new("net_deu", "GeometryNodeTree")
    for way in ("INPUT", "OUTPUT"):
        group.interface.new_socket("Geometry", in_out=way, socket_type="NodeSocketGeometry")
    start, width = group.nodes.new("NodeGroupInput"), group.nodes.new("ShaderNodeValue")
    width.name, width.outputs[0].default_value = "Do day", do_day
    n, ln = group.nodes.new, group.links.new

    def math_node(op, a, b=None):
        node = n("ShaderNodeMath")
        node.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            elif v is not None:
                ln(v, node.inputs[i])
        return node.outputs[0]

    cam, where, pos, optics = n("GeometryNodeInputActiveCamera"), n("GeometryNodeObjectInfo"), n("GeometryNodeInputPosition"), n("GeometryNodeCameraInfo")
    where.transform_space = "RELATIVE"
    ln(cam.outputs[0], where.inputs["Object"])
    ln(cam.outputs[0], optics.inputs["Camera"])
    dist, sensor, sep = n("ShaderNodeVectorMath"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeSeparateXYZ")
    dist.operation = "DISTANCE"
    ln(where.outputs["Location"], dist.inputs[0])
    ln(pos.outputs[0], dist.inputs[1])
    ln(optics.outputs["Sensor"], sensor.inputs[0])
    ln(pos.outputs[0], sep.inputs[0])
    # half the width in metres at that distance
    metre = math_node("MULTIPLY", dist.outputs["Value"], math_node("DIVIDE", sensor.outputs[0], optics.outputs["Focal Length"]))
    radius, colour, far = n("GeometryNodeSetCurveRadius"), n("GeometryNodeSetGreasePencilColor"), n("ShaderNodeMapRange")
    ln(math_node("MULTIPLY", metre, math_node("MULTIPLY", width.outputs[0], 1 / 2 / 1920)), radius.inputs["Radius"])
    far.interpolation_type = "SMOOTHSTEP"
    for key, v in zip(("From Min", "From Max", "To Min", "To Max"), (0.45, 2.10, 1.0, 1.0 - nhat_xa)):
        far.inputs[key].default_value = v
    ln(sep.outputs[1], far.inputs["Value"])
    ln(far.outputs[0], colour.inputs["Opacity"])
    colour.inputs["Color"].default_value = (*lin(INK)[:3], 0.0)      # alpha 0: keep the material colour
    end = n("NodeGroupOutput")
    ln(start.outputs[0], radius.inputs[0])
    ln(radius.outputs[0], colour.inputs[0])
    ln(colour.outputs[0], end.inputs[0])
    return group


def bat_line_art(scene, do_day=2.5, goc_nep=130.0, collection=None, nhat_xa=0.45):
    """Draw the scene's lines with Grease Pencil Line Art. Call it before building: later objects join in by themselves.

    do_day: width in pixels on a 1080x1920 picture, whatever the distance (drafts scale it down with the picture).
    goc_nep: an edge is inked when its faces meet at less than this angle. collection: only this one (None: whole scene).
    nhat_xa: how much lighter lines get towards the back wall. Objects marked by skip_outline() are left out.
    """
    old = scene.objects.get(TEN_NET)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    data = bpy.data.grease_pencils.new(TEN_NET)
    ob = bpy.data.objects.new(TEN_NET, data)
    scene.collection.objects.link(ob)
    ink = bpy.data.materials.get(TEN_MUC) or bpy.data.materials.new(TEN_MUC)
    if not ink.is_grease_pencil:
        bpy.data.materials.create_gpencil_data(ink)
    ink.grease_pencil.color = lin(INK)
    data.materials.append(ink)
    data.stroke_depth_order = "3D"                      # opaque things in front hide the lines behind them
    layer = data.layers.new("net")
    layer.use_lights = False
    layer.frames.new(scene.frame_start)

    art = ob.modifiers.new("Line Art", "LINEART")
    art.source_type = "COLLECTION" if collection else "SCENE"
    if collection:
        art.source_collection = collection
    art.target_layer, art.target_material = "net", ink
    art.use_contour = art.use_crease = art.use_intersection = art.use_material = True
    art.use_loose = art.use_edge_mark = False
    art.crease_threshold = math.radians(goc_nep)
    art.stroke_depth_offset = 0.01                      # just enough not to sink into the surface
    art.radius = 0.003
    ob.modifiers.new("Net deu", "NODES").node_group = _nhom_net_deu(do_day, nhat_xa)

    for obj in scene.objects:                           # whatever was built before the switch
        if obj.get(SKIP_KEY):
            if obj.lineart.usage == "INHERIT":
                skip_outline(obj)
        elif "Outline" in obj.modifiers:
            obj.modifiers.remove(obj.modifiers["Outline"])
            if len(obj.data.materials) > 1 and obj.data.materials[-1].name == "ink_outline":
                obj.data.materials.pop(index=len(obj.data.materials) - 1)
    return ob


def net_toi_thieu(scene, toi_thieu=1.3):
    """Small pictures (drafts, contact sheets): never let the lines get thinner than `toi_thieu` real pixels."""
    ob = scene.objects.get(TEN_NET)
    mod = ob and ob.modifiers.get("Net deu")
    if not mod:
        return
    high = max(scene.render.resolution_x, scene.render.resolution_y) * scene.render.resolution_percentage / 100
    width = mod.node_group.nodes["Do day"].outputs[0]
    width.default_value = max(width.default_value, toi_thieu * 1920 / high)


class VatAn:
    """Render helper: makes Line Art fast in scenes full of hidden drops, grains and waiting props.

    Things scaled to nothing collapse into single points, and looking for intersections there makes Line Art up to a
    hundred times slower. Blender ignores changes of usage once an animation is rendering, so it is decided up front:

        van = VatAn(scene, first, last)
        for a, z in van.doan(): van.dat(a, z); render frames a..z

    In every stretch the hidden things are left out. Tiny things (under `nho` metres) that come and go keep their
    contour but take no part in intersections. The picture stays the same.
    """

    def __init__(self, scene, dau, cuoi, nho=0.03):
        self.dau, self.cuoi, self.nho_, self.vat, self._biet = dau, cuoi, nho, [], {}
        if not co_line_art(scene):
            return
        for ob in scene.objects:
            if ob.type == "MESH" and ob.lineart.usage != "EXCLUDE" and self._an(ob):
                size = max(max(c[i] for c in ob.bound_box) - min(c[i] for c in ob.bound_box) for i in range(3))
                self.vat.append((ob, self._an(ob), ob.lineart.usage, size < nho))

    def _an(self, ob):
        """Frames on which the object or a parent has zero scale, read from the keys."""
        if ob is None:
            return frozenset()
        if ob.name not in self._biet:
            gone, anim, keyed, every = set(), ob.animation_data, set(), range(self.dau, self.cuoi + 1)
            if anim and anim.action:
                bag = anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)
                for c in bag.fcurves if bag else ():
                    if c.data_path == "scale":
                        keyed.add(c.array_index)
                        if min(abs(k.co.y) for k in c.keyframe_points) < 1e-6:
                            gone |= {f for f in every if abs(c.evaluate(f)) < 1e-6}
            if any(abs(v) < 1e-6 for i, v in enumerate(ob.scale) if i not in keyed):
                gone = set(every)
            self._biet[ob.name] = frozenset(gone | self._an(ob.parent))
        return self._biet[ob.name]

    def doan(self):
        """[(first, last), ...]: cut wherever something that is not tiny appears or disappears."""
        cuts = {self.dau, self.cuoi + 1}
        for _, gone, _, tiny in self.vat:
            if not tiny:
                cuts |= {f for f in range(self.dau + 1, self.cuoi + 1) if (f in gone) != (f - 1 in gone)}
        cuts = sorted(cuts)
        return [(a, z - 1) for a, z in zip(cuts, cuts[1:])]

    def dat(self, a, z):
        """Set the usage of everything for frames a..z."""
        for ob, gone, usual, tiny in self.vat:
            hidden = all(f in gone for f in range(a, z + 1))
            ob.lineart.usage = "EXCLUDE" if hidden else "NO_INTERSECTION" if tiny and usual == "INHERIT" else usual


def mau_net(tint):
    """Line colour under a room tint (r, g, b): lines go dark and soft with the room."""
    return (*(c * t for c, t in zip(lin(INK), tint)), 1.0)


def net_giao(obj):
    """A plain surface (wall, floor) that has no hull but takes part in Line Art: it hides lines and shows where things meet it."""
    obj[SKIP_KEY] = True
    obj.lineart.usage = "INCLUDE"
    return obj


def vat_canh(bevel):
    """Bevel to model: with Line Art a hairline bevel would swallow the crease, so small ones become sharp edges."""
    return 0 if bevel <= 0.012 and co_line_art() else bevel


# ------------------------------------------------------------------------------------- inverted hull
def ink_material():
    if "ink_outline" in bpy.data.materials:
        return bpy.data.materials["ink_outline"]
    mat = new_material("ink_outline")
    n = mat.node_tree.nodes
    emit = n.new("ShaderNodeEmission")
    ink = n.new("ShaderNodeRGB")
    ink.outputs[0].default_value = lin(INK)
    far = n.new("ShaderNodeGroup")          # lines fade with depth together with the colours
    far.node_tree = _nhom_suong_xa()
    mat.node_tree.links.new(ink.outputs[0], far.inputs[0])
    sac_phong()                             # and darken with the room, or far lines would glow at night
    room, tint = n.new("ShaderNodeGroup"), n.new("ShaderNodeVectorMath")
    room.node_tree = bpy.data.node_groups["sac_phong"]
    tint.operation = "MULTIPLY"
    mat.node_tree.links.new(far.outputs[0], tint.inputs[0])
    mat.node_tree.links.new(room.outputs[0], tint.inputs[1])
    mat.node_tree.links.new(tint.outputs[0], emit.inputs["Color"])
    out = n.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emit.outputs[0], out.inputs["Surface"])
    mat.use_backface_culling = True
    mat.use_backface_culling_shadow = True  # the hull must not shadow its own object
    return mat


def skip_outline(obj):
    """No lines of its own: glass, water, baked shadows, decals, sand, eyes. add_outline() ignores it.

    For Line Art, see-through and flat things do not exist at all; solid opaque ones still hide what is behind them.
    """
    obj[SKIP_KEY] = True
    obj.lineart.usage = "OCCLUSION_ONLY" if _khoi_duc(obj) else "EXCLUDE"
    return obj


def _khoi_duc(obj):
    """An opaque body with volume (not glass, not a flat decal)?"""
    if obj.type != "MESH" or not len(obj.data.vertices):
        return False
    if any(m and m.surface_render_method == "BLENDED" for m in obj.data.materials):
        return False
    for i in range(3):
        side = [v.co[i] for v in obj.data.vertices]
        if max(side) - min(side) < 1e-5:
            return False
    return True


def thickness_for(obj):
    size = max(obj.dimensions)
    return max(MIN_T, min(MAX_T, MIN_T + (size - 0.1) * 0.004))


def add_outline(obj, thickness=None):
    """Give an object its lines: Line Art when the scene uses it (returns None), else an inverted hull."""
    if obj.get(SKIP_KEY) or obj.type != "MESH" or "Outline" in obj.modifiers:
        return None
    n = len(obj.data.materials)
    if not n:
        return None
    obj.lineart.usage = "INHERIT"               # it may have been skipped before
    if co_line_art():
        return None
    obj.data.materials.append(ink_material())   # hull face indices are clamped to this last slot
    mod = obj.modifiers.new("Outline", "SOLIDIFY")
    mod.thickness = thickness or thickness_for(obj)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_even_offset = True
    mod.use_rim = False
    mod.material_offset = n
    return mod


def co_net(obj, scene=None):
    """Exactly one line system, or deliberately none: what every mesh of a room must satisfy."""
    hull, skip = "Outline" in obj.modifiers, bool(obj.get(SKIP_KEY))
    return (not hull) if co_line_art(scene) else hull != skip
