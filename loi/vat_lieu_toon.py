"""Cel-shaded materials. Colors are given as sRGB hex and shown as-is under the Standard view transform."""
import bpy

# Lighting (luminance of a white Diffuse BSDF, scaled by LIGHT_SCALE) -> flat tint.
LIGHT_SCALE = 0.6
STEPS = (
    (0.00, (0.55, 0.47, 0.52)),   # shadow: slightly warm-violet
    (0.34, (0.80, 0.75, 0.74)),   # mid
    (0.50, (1.00, 1.00, 1.00)),   # light
)


def lin(hex_color, alpha=1.0):
    """sRGB hex -> linear RGBA."""
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, alpha)


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def sac_phong():
    """Colour socket shared by all toon materials: the tint of the whole room (white = unchanged).

    The light ramp has a fixed darkest step, so night is made here instead of with the lamps.
    """
    group = bpy.data.node_groups.get("sac_phong")
    if group is None:
        group = bpy.data.node_groups.new("sac_phong", "ShaderNodeTree")
        group.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
        rgb = group.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (1, 1, 1, 1)
        group.links.new(rgb.outputs[0], group.nodes.new("NodeGroupOutput").inputs[0])
    return next(n for n in group.nodes if n.bl_idname == "ShaderNodeRGB").outputs[0]


def _nhom_suong_xa():
    """Colour -> colour, paler with depth into the room (world Y). Strength 0 = unchanged."""
    group = bpy.data.node_groups.get("suong_xa")
    if group:
        return group
    group = bpy.data.node_groups.new("suong_xa", "ShaderNodeTree")
    group.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
    group.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    n, ln = group.nodes, group.links
    geo, sep, ramp = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMapRange")
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.45, 2.10
    level, mul = n.new("ShaderNodeValue"), n.new("ShaderNodeMath")
    level.outputs[0].default_value = 0.0
    mul.operation = "MULTIPLY"
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = lin("#F3E8D2")
    ln.new(geo.outputs["Position"], sep.inputs[0])
    ln.new(sep.outputs[1], ramp.inputs["Value"])
    ln.new(ramp.outputs[0], mul.inputs[0])
    ln.new(level.outputs[0], mul.inputs[1])
    ln.new(mul.outputs[0], mix.inputs[0])
    ln.new(n.new("NodeGroupInput").outputs[0], mix.inputs[6])
    ln.new(mix.outputs[2], n.new("NodeGroupOutput").inputs[0])
    return group


def dat_suong_xa(muc):
    """Aerial perspective for the set: 0 = off, 0.3-0.45 = background steps back from the main tank."""
    next(n for n in _nhom_suong_xa().nodes if n.bl_idname == "ShaderNodeValue").outputs[0].default_value = muc


def toon_from_color(mat, color_socket, theo_phong=True):
    """Finish a node tree: toon-light the color coming from `color_socket`.

    theo_phong=False keeps the material at full colour when the room goes dark (things under a lamp).
    """
    nt = mat.node_tree
    n, ln = nt.nodes, nt.links
    diff = n.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    diff.inputs["Roughness"].default_value = 1.0
    s2r = n.new("ShaderNodeShaderToRGB")
    bw = n.new("ShaderNodeRGBToBW")
    scale = n.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = LIGHT_SCALE
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = STEPS[0][0], (*STEPS[0][1], 1)
    el[1].position, el[1].color = STEPS[1][0], (*STEPS[1][1], 1)
    for pos, col in STEPS[2:]:
        el.new(pos).color = (*col, 1)
    mul = n.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    emit = n.new("ShaderNodeEmission")
    out = n.new("ShaderNodeOutputMaterial")
    ln.new(diff.outputs[0], s2r.inputs[0])
    ln.new(s2r.outputs[0], bw.inputs[0])
    ln.new(bw.outputs[0], scale.inputs[0])
    ln.new(scale.outputs[0], ramp.inputs[0])
    ln.new(ramp.outputs[0], mul.inputs[0])
    ln.new(color_socket, mul.inputs[1])
    far = n.new("ShaderNodeGroup")
    far.node_tree = _nhom_suong_xa()
    ln.new(mul.outputs[0], far.inputs[0])
    result = far.outputs[0]
    if theo_phong:
        sac_phong()
        room = n.new("ShaderNodeGroup")
        room.node_tree = bpy.data.node_groups["sac_phong"]
        tint = n.new("ShaderNodeVectorMath")
        tint.operation = "MULTIPLY"
        ln.new(result, tint.inputs[0])
        ln.new(room.outputs[0], tint.inputs[1])
        result = tint.outputs[0]
    ln.new(result, emit.inputs["Color"])
    ln.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def toon(hex_color, name=None, theo_phong=True):
    name = name or f"toon_{hex_color}" + ("" if theo_phong else "_sang")
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = new_material(name)
    rgb = mat.node_tree.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = lin(hex_color)
    return toon_from_color(mat, rgb.outputs[0], theo_phong)


def flat(hex_color, name=None):
    """Unlit color (eye highlights, label text)."""
    name = name or f"flat_{hex_color}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = new_material(name)
    n = mat.node_tree.nodes
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin(hex_color)
    out = n.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def glass(name="toon_glass", base_alpha=0.05, streak_alpha=0.18):
    """Clear pane with diagonal white streaks. Never outlined."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = new_material(name)
    nt = mat.node_tree
    n, ln = nt.nodes, nt.links

    def math(op, a, b=None):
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

    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ")
    ln.new(geo.outputs["Position"], sep.inputs[0])
    x, y, z = sep.outputs
    diag = math("ADD", math("ADD", x, math("MULTIPLY", y, 0.6)), math("MULTIPLY", z, -0.9))
    phase = math("FRACT", math("MULTIPLY", diag, 1.9))
    wide = math("MULTIPLY", math("GREATER_THAN", phase, 0.10), math("LESS_THAN", phase, 0.22))
    thin = math("MULTIPLY", math("GREATER_THAN", phase, 0.26), math("LESS_THAN", phase, 0.30))
    streak = math("ADD", wide, thin)
    alpha = math("ADD", math("MULTIPLY", streak, streak_alpha - base_alpha), base_alpha)

    tr = n.new("ShaderNodeBsdfTransparent")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin("#F4FBFF")
    mix = n.new("ShaderNodeMixShader")
    out = n.new("ShaderNodeOutputMaterial")
    ln.new(alpha, mix.inputs[0])
    ln.new(tr.outputs[0], mix.inputs[1])
    ln.new(emit.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = True
    return mat


def toon_wood(base_hex, grain_hex, scale=12.0, strength=0.09, name=None):
    """Toon material with faint wood grain running along the object's X axis."""
    name = name or f"wood_{base_hex}_{grain_hex}_{scale}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = new_material(name)
    n, ln = mat.node_tree.nodes, mat.node_tree.links
    coord = n.new("ShaderNodeTexCoord")
    stretch = n.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.12, 1.0, 1.0)
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    band = n.new("ShaderNodeMath")
    band.operation = "GREATER_THAN"
    band.inputs[1].default_value = 0.55
    amount = n.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = strength
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = lin(base_hex)
    mix.inputs[7].default_value = lin(grain_hex)
    ln.new(coord.outputs["Object"], stretch.inputs[0])
    ln.new(stretch.outputs[0], noise.inputs["Vector"])
    ln.new(noise.outputs["Fac"], band.inputs[0])
    ln.new(band.outputs[0], amount.inputs[0])
    ln.new(amount.outputs[0], mix.inputs[0])
    return toon_from_color(mat, mix.outputs[2])


def toon_water(hex_color="#4FA3B5", alpha=0.55, name="toon_water"):
    """Flat translucent water. Never outlined."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = new_material(name)
    n, ln = mat.node_tree.nodes, mat.node_tree.links
    tr = n.new("ShaderNodeBsdfTransparent")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin(hex_color)
    # dims with the room; through Strength, so scenes may still animate the Color input
    sac_phong()
    room, grey = n.new("ShaderNodeGroup"), n.new("ShaderNodeRGBToBW")
    room.node_tree = bpy.data.node_groups["sac_phong"]
    ln.new(room.outputs[0], grey.inputs[0])
    ln.new(grey.outputs[0], emit.inputs["Strength"])
    mix = n.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = alpha
    out = n.new("ShaderNodeOutputMaterial")
    ln.new(tr.outputs[0], mix.inputs[1])
    ln.new(emit.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = True
    return mat


def contact_shadow(half_x, half_y, hex_color="#2E1A00", strength=0.62, fade=0.03, core=0.45, name="bong_tiep_xuc"):
    """Soft unlit shadow for a flat quad centred on its object origin.

    Alpha is 0 at the quad edge, peaks `fade` metres inward (under the base of whatever stands on it)
    and eases down to strength * core towards the middle, so the floor stays readable.
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = new_material(name)
    n, ln = mat.node_tree.nodes, mat.node_tree.links

    def math(op, a, b):
        node = n.new("ShaderNodeMath")
        node.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            else:
                ln.new(v, node.inputs[i])
        return node.outputs[0]

    coord = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    ln.new(coord.outputs["Object"], sep.inputs[0])
    def clamp01(v):
        return math("MINIMUM", math("MAXIMUM", v, 0.0), 1.0)

    inward = [math("SUBTRACT", half, math("ABSOLUTE", axis, 0.0))
              for axis, half in ((sep.outputs[0], half_x), (sep.outputs[1], half_y))]
    depth = math("MINIMUM", inward[0], inward[1])       # distance from the nearest edge
    rise = clamp01(math("DIVIDE", depth, fade))
    ease = clamp01(math("DIVIDE", math("SUBTRACT", depth, fade), 0.07))
    level = math("SUBTRACT", 1.0, math("MULTIPLY", ease, 1.0 - core))
    alpha = math("MULTIPLY", math("MULTIPLY", rise, level), strength)
    tr = n.new("ShaderNodeBsdfTransparent")
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = lin(hex_color)
    mix = n.new("ShaderNodeMixShader")
    out = n.new("ShaderNodeOutputMaterial")
    ln.new(alpha, mix.inputs[0])
    ln.new(tr.outputs[0], mix.inputs[1])
    ln.new(emit.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat


ALPHA_NON_DEN = 0.18        # above this a lamp cone washes out the ink lines of whatever sits in it


def vat_lieu_non_den(hex_color, alpha=0.16, name="non_den", mo_theo_z=None):
    """Lamp light (cone, warm pool). Returns (material, value node); alpha never goes above ALPHA_NON_DEN."""
    from vat_the.khoi_phu_tro import vat_lieu_mo
    return vat_lieu_mo(name, hex_color, min(alpha, ALPHA_NON_DEN), mo_theo_z)


def tia_nuoc(diem, ban_kinh=0.007, ten="tia_nuoc", mau="#BDE9F5", alpha=0.75, parent=None, tu_frame=1, den_frame=None,
             bot=6):
    """A running stream along `diem` (top to bottom) with foam beads sliding down it.

    Returns (stream object, value node of its opacity). Shared by taps and filter outlets.
    """
    import numpy as np

    from loi.hinh_khoi import ellipsoid
    from vat_the.khoi_phu_tro import ghi_mang, ong, vat_lieu_mo
    mat, level = vat_lieu_mo(ten, mau, alpha)
    stream = ong(ten, diem, ban_kinh, mat, parent=parent, sides=12, outline=False)
    stream.visible_shadow = False
    pts = np.array(diem, float)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    last = bpy.context.scene.frame_end if den_frame is None else den_frame
    first = bpy.context.scene.frame_start
    for i in range(bot):
        bead = ellipsoid(f"{ten}_bot", (ban_kinh * 0.75, ban_kinh * 0.75, ban_kinh * 1.3), pts[0], toon("#F4FDFF"),
                         outline=False, parent=parent)
        bead.visible_shadow = False
        f = np.arange(first, bpy.context.scene.frame_end + 1)
        s = ((f / 14 + i / bot) % 1) * length[-1]
        side = ban_kinh * 0.55 * (1 if i % 2 else -1)
        ghi_mang(bead, "location", np.stack([np.interp(s, length, pts[:, 0]) + side * 0.4,
                                             np.interp(s, length, pts[:, 1]) - abs(side), np.interp(s, length, pts[:, 2])], 1), first)
        ghi_mang(bead, "scale", np.repeat(((f >= tu_frame) & (f <= last)).astype(float)[:, None], 3, 1), first)
    return stream, level
