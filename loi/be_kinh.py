"""Rectangular glass tank (open top, no floor pane, so it can be lowered around an animal)."""
import math
from dataclasses import astuple, dataclass

import bpy

from .hinh_khoi import box, polygon
from .vien_muc import skip_outline
from .vat_lieu_toon import contact_shadow, flat, glass, toon, toon_water

SIZE = (1.20, 0.52, 0.48)     # width, depth, height; scenes made before V2 pass size=(0.90, 0.45, 0.42)
FRAME = "#2A272E"
BAR = 0.02
LABEL_TEXT = "@DuongZoo"   # config: override through build_terrarium(label=...)
SUBSTRATE = "#B08A5E"


@dataclass
class TankBounds:
    inner_x: tuple      # world (min, max) between the walls
    inner_y: tuple
    floor_z: float      # top of the substrate (= base_z without substrate)
    rim_top_z: float
    wall_t: float
    base_z: float       # surface the tank stands on
    center: tuple       # world (x, y)
    outer_size: tuple   # (width, depth, height)
    water_level: float  # above base_z, 0 = dry
    substrate_depth: float

    @property
    def inner_z(self):
        return (self.floor_z, self.rim_top_z)

    @property
    def rim_z(self):
        return self.rim_top_z


def build_terrarium(center, base_z, label=LABEL_TEXT, water_level=0.0, substrate_depth=0.0,
                    size=SIZE):
    """Returns (root, TankBounds). Animate the root to move the tank. Origin = bottom centre.

    water_level is measured from base_z; 0 means dry.
    """
    w, d, h = size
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

    # soft contact shadow so the tank sits on the cabinet; 2.5 cm wider than the base on every side
    sx, sy = w / 2 + 0.025, d / 2 + 0.025
    polygon("bong_day_be", [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)], contact_shadow(sx, sy, name=f"bong_tiep_xuc_{w:.2f}x{d:.2f}"),
            loc=(0, 0, 0.001), parent=root)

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

    iw, idp = w - 2 * BAR, d - 2 * BAR
    if substrate_depth > 0:
        box("substrate", (iw, idp, substrate_depth), (0, 0, substrate_depth / 2), toon(SUBSTRATE), 0.0,
            outline=False, parent=root)
    if water_level > substrate_depth:
        depth = water_level - substrate_depth
        water = box("water", (iw - 0.004, idp - 0.004, depth), (0, 0, substrate_depth + depth / 2),
                    toon_water(), 0.0, outline=False, parent=root)
        water.visible_shadow = False
    bpy.context.view_layer.update()
    for part in root.children:
        part.visible_shadow = False   # no tank shadow falling across the wall
    bounds = TankBounds((center[0] - iw / 2, center[0] + iw / 2), (center[1] - idp / 2, center[1] + idp / 2),
                        base_z + substrate_depth, base_z + h, BAR, base_z, (center[0], center[1]), tuple(size),
                        water_level, substrate_depth)
    root["role"] = "tank"
    ix, iy, floor_z, rim, wall_t, base = astuple(bounds)[:6]
    # relative to the root, so cong_cu/kiem_tra.py follows the tank if it moves
    root["bounds"] = [ix[0] - center[0], ix[1] - center[0], iy[0] - center[1], iy[1] - center[1],
                      floor_z - base, rim - base, wall_t]
    return root, bounds
