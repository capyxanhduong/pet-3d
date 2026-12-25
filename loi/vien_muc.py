"""Inverted-hull ink outline."""
import bpy

from .vat_lieu_toon import lin, new_material

INK = "#290700"
MIN_T, MAX_T = 0.004, 0.008
SKIP_KEY = "skip_outline"


def ink_material():
    if "ink_outline" in bpy.data.materials:
        return bpy.data.materials["ink_outline"]
    mat = new_material("ink_outline")
    n = mat.node_tree.nodes
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin(INK)
    out = n.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emit.outputs[0], out.inputs["Surface"])
    mat.use_backface_culling = True
    mat.use_backface_culling_shadow = True  # the hull must not shadow its own object
    return mat


def skip_outline(obj):
    """Mark glass, baked shadows, wall decals: add_outline() ignores them."""
    obj[SKIP_KEY] = True
    return obj


def thickness_for(obj):
    size = max(obj.dimensions)
    return max(MIN_T, min(MAX_T, MIN_T + (size - 0.1) * 0.004))


def add_outline(obj, thickness=None):
    if obj.get(SKIP_KEY) or obj.type != "MESH" or "Outline" in obj.modifiers:
        return None
    n = len(obj.data.materials)
    if not n:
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
