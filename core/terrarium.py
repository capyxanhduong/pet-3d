"""Rectangular glass tank (open top, no floor pane, so it can be lowered around an animal)."""
import math

import bpy

from .mesh import box, polygon
from .outline import skip_outline
from .toon_shader import flat, glass, toon

SIZE = (0.90, 0.45, 0.42)
FRAME = "#2A272E"
BAR = 0.02
LABEL_TEXT = "@PetLab3D"   # config: override through build_terrarium(label=...)


def build_terrarium(center, base_z, label=LABEL_TEXT):
    """Returns the root empty; move/animate it to move the tank. Origin = bottom centre."""
    w, d, h = SIZE
    root = bpy.data.objects.new("terrarium", None)
    bpy.context.collection.objects.link(root)
    root.location = (center[0], center[1], base_z)
    frame = toon(FRAME)

    for z in (BAR / 2, h - BAR / 2):
        for sy in (-1, 1):
            box("bar_x", (w, BAR, BAR), (0, sy * (d - BAR) / 2, z), frame, 0.004, thickness=0.004,
                parent=root)
        for sx in (-1, 1):
            box("bar_y", (BAR, d - 2 * BAR, BAR), (sx * (w - BAR) / 2, 0, z), frame, 0.004,
                thickness=0.004, parent=root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("post", (BAR, BAR, h - 2 * BAR), (sx * (w - BAR) / 2, sy * (d - BAR) / 2, h / 2), frame,
                0.003, thickness=0.004, parent=root)

    g = glass()
    hw, hd = (w - BAR) / 2, (d - BAR) / 2
    z0, z1 = BAR, h - BAR
    panes = {
        "front": [(-hw, -hd, z0), (hw, -hd, z0), (hw, -hd, z1), (-hw, -hd, z1)],
        "back": [(hw, hd, z0), (-hw, hd, z0), (-hw, hd, z1), (hw, hd, z1)],
        "right": [(hw, -hd, z0), (hw, hd, z0), (hw, hd, z1), (hw, -hd, z1)],
        "left": [(-hw, hd, z0), (-hw, -hd, z0), (-hw, -hd, z1), (-hw, hd, z1)],
    }
    for name, pts in panes.items():
        pane = polygon(f"glass_{name}", pts, g, parent=root)
        pane.visible_shadow = False

    # sticker: sits on the bottom front bar, right-hand end, never over the glass
    lw, lh = 0.105, 0.022
    lx, lz = w / 2 - BAR - lw / 2, lh / 2
    box("label", (lw, 0.003, lh), (lx, -d / 2 - 0.0045, lz), flat("#FDFCF7"), 0.0008, outline=False,
        parent=root)
    curve = bpy.data.curves.new("label_text", "FONT")
    curve.body = label
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.size = 0.017
    curve.offset = 0.0002   # fake bold
    text = bpy.data.objects.new("label_text", curve)
    bpy.context.collection.objects.link(text)
    text.parent = root
    text.location = (lx, -d / 2 - 0.0065, lz)
    text.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    if text.dimensions.x > lw * 0.9:
        curve.size *= lw * 0.9 / text.dimensions.x
    curve.materials.append(flat("#17161A"))
    skip_outline(text)
    bpy.context.view_layer.update()
    for part in root.children:
        part.visible_shadow = False   # no tank shadow falling across the wall
    return root
