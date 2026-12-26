"""FROZEN: the first room (drawer cabinet, 2.5 m top, wall right behind it).

Only for scenes staged on that cabinet: Test #1, Test #2 and Tap 1, whose animals walk out to x = 1.15 m.
New scenes use loi/boi_canh_phong.py.
"""
import math
import random

import bpy
from mathutils import Vector

from .hinh_khoi import box, disc, ellipsoid, polygon
from .vien_muc import skip_outline
from .vat_lieu_toon import lin, toon, toon_wood

WALL = "#E8D8B8"
WOOD = "#7D5032"
FLOOR = "#C37542"
KNOB = "#E8C77A"
SUN_COLOR, SUN_STRENGTH = "#FFF6E8", 2.4
WORLD_COLOR, WORLD_STRENGTH = "#E6EDF2", 0.65

WALL_Y = 0.42
CAB_X, CAB_W, CAB_D = 0.0, 2.50, 0.76
TOP_Z = 0.75   # cabinet top surface


def _mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def _mesh_from_faces(name, faces, mat, y):
    """One unoutlined object holding many flat decals."""
    verts, polys = [], []
    for pts in faces:
        polys.append(range(len(verts), len(verts) + len(pts)))
        verts.extend(pts)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(p) for p in polys])
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = (0, y, 0)
    return skip_outline(obj)


def _wall():
    box("wall", (9.0, 0.05, 6.0), (0, WALL_Y + 0.025, 2.0), toon(WALL), bevel=0, outline=False)
    petal = toon(_mix(WALL, "#B5586A", 0.15), "flower_petal")
    heart = toon(_mix(WALL, "#8A6A2A", 0.15), "flower_heart")
    rng = random.Random(7)
    step = 0.21
    petals, hearts = [], []
    for row in range(-1, 18):
        for col in range(-12, 13):
            x = col * step + (row % 2) * step / 2 + rng.uniform(-0.012, 0.012)
            z = row * step + rng.uniform(-0.012, 0.012)
            spin = rng.uniform(0, math.tau)
            pts = []
            for i in range(30):
                a = spin + i / 30 * math.tau
                radius = 0.036 * (0.62 + 0.38 * abs(math.cos(2.5 * (a - spin))))
                pts.append((x + radius * math.cos(a), 0, z + radius * math.sin(a)))
            petals.append(pts)
            hearts.append([(x + 0.009 * math.cos(i / 10 * math.tau), 0, z + 0.009 * math.sin(i / 10 * math.tau))
                           for i in range(10)])
    stripe = toon(_mix(WALL, "#B08A50", 0.09), "wall_stripe")
    stripes = [[(x - 0.035, 0, 0), (x + 0.035, 0, 0), (x + 0.035, 0, 3.8), (x - 0.035, 0, 3.8)]
               for x in (i * 0.42 + 0.105 for i in range(-10, 10))]
    _mesh_from_faces("wall_stripes", stripes, stripe, WALL_Y - 0.0005)
    box("baseboard", (9.0, 0.018, 0.11), (0, WALL_Y - 0.009, 0.055), toon(_mix(WALL, WOOD, 0.45)), bevel=0.004)
    _mesh_from_faces("wall_flowers_petal", petals, petal, WALL_Y - 0.001)
    _mesh_from_faces("wall_flowers_heart", hearts, heart, WALL_Y - 0.002)


def _oval(cx, cz, rx, rz, segments=20):
    return [(cx + rx * math.cos(i / segments * math.tau), 0, cz + rz * math.sin(i / segments * math.tau))
            for i in range(segments)]


def _layers(x, y, z, layers):
    """Flat toon shapes stacked back to front, each a hair in front of the one before."""
    for depth, (colour, shapes) in enumerate(layers):
        for pts in shapes:
            polygon("art_layer", pts, toon(colour), (x, y - depth * 0.0006, z))


def _landscape(hw, hh):
    """Sun, cloud, two hills and a tree."""
    return [
        ("#F6D36B", [_oval(0.052, 0.082, 0.026, 0.026)]),
        ("#FBF8EF", [_oval(-0.055, 0.070, 0.028, 0.015), _oval(-0.028, 0.078, 0.022, 0.020),
                     _oval(-0.006, 0.068, 0.024, 0.013)]),
        ("#A9C79A", [[(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, 0.012), (0.045, 0, 0.034), (-0.02, 0, -0.03),
                      (-hw, 0, -0.01)]]),
        ("#7FA86C", [[(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, -0.065), (0.02, 0, -0.045), (-0.055, 0, -0.012),
                      (-hw, 0, -0.055)]]),
        ("#8A5A38", [[(0.050, 0, -0.085), (0.062, 0, -0.085), (0.062, 0, -0.035), (0.050, 0, -0.035)]]),
        ("#558A52", [_oval(0.056, -0.020, 0.028, 0.034)]),
    ]


def _lotus_pond(hw, hh):
    """Sun, water, lily pads and one lotus."""
    def petal(angle, length, width):
        a = math.radians(angle)
        ux, uz, base = math.sin(a), math.cos(a), -0.050
        return [(0.012, 0, base), (0.012 + ux * length * 0.5 + uz * width, 0, base + uz * length * 0.5 - ux * width),
                (0.012 + ux * length, 0, base + uz * length),
                (0.012 + ux * length * 0.5 - uz * width, 0, base + uz * length * 0.5 + ux * width)]

    return [
        ("#F6E2A0", [_oval(-0.048, 0.078, 0.030, 0.030)]),
        ("#8FC6C4", [[(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, -0.022), (-hw, 0, -0.022)]]),
        ("#6FA35A", [_oval(-0.052, -0.085, 0.040, 0.016), _oval(0.058, -0.108, 0.034, 0.014),
                     _oval(0.018, -0.056, 0.046, 0.017)]),
        ("#E58FA3", [petal(-58, 0.058, 0.014), petal(58, 0.058, 0.014)]),
        ("#F2AEBE", [petal(-28, 0.070, 0.016), petal(28, 0.070, 0.016)]),
        ("#FBD3DC", [petal(0, 0.078, 0.017)]),
    ]


def _picture(x, z, w, h, sky, art):
    y = WALL_Y - 0.018
    box("frame", (w, 0.03, h), (x, y, z), toon("#9A6740"))
    box("mat", (w - 0.06, 0.008, h - 0.06), (x, y - 0.017, z), toon("#FBF3E2"), bevel=0, outline=False)
    iw, ih = w - 0.12, h - 0.12
    box("art_sky", (iw, 0.006, ih), (x, y - 0.022, z), toon(sky), bevel=0, outline=False)
    _layers(x, y - 0.0265, z, art(iw / 2, ih / 2))


def _clock(x, z):
    y = WALL_Y - 0.022
    disc("clock_rim", 0.125, 0.038, (x, y, z), toon("#8A5A38"))
    disc("clock_face", 0.102, 0.008, (x, y - 0.022, z), toon("#FFF8E8"), outline=False)
    ink = toon("#2A272E")
    for i in range(12):
        a = i / 12 * math.tau
        disc("tick", 0.006, 0.004, (x + 0.082 * math.sin(a), y - 0.028, z + 0.082 * math.cos(a)), ink,
             segments=10, outline=False)
    for length, width, ang in ((0.055, 0.012, -60), (0.078, 0.008, 60)):
        a = math.radians(ang)
        hand = box("hand", (width, 0.004, length), (x + math.sin(a) * length / 2, y - 0.032,
                                                   z + math.cos(a) * length / 2), ink, bevel=0, outline=False)
        hand.rotation_euler = (0, a, 0)
    disc("pin", 0.01, 0.006, (x, y - 0.036, z), ink, segments=16, outline=False)


def _cabinet():
    wood, dark = toon(WOOD), toon("#6B4229")
    front = -CAB_D / 2
    box("cab_top", (CAB_W + 0.06, CAB_D + 0.04, 0.045), (CAB_X, 0, TOP_Z - 0.0225), toon_wood("#8E5C3A", "#3E1E0E", scale=14.0, strength=0.10),
        bevel=0.01)
    box("cab_body", (CAB_W, CAB_D, 0.62), (CAB_X, 0, 0.395), wood, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("cab_leg", (0.07, 0.07, 0.09),
                (CAB_X + sx * (CAB_W / 2 - 0.08), sy * (CAB_D / 2 - 0.07), 0.045), dark)
    for i in range(3):
        z = 0.19 + i * 0.205
        box("drawer", (CAB_W - 0.1, 0.022, 0.18), (CAB_X, front - 0.011, z), wood, bevel=0.008)
        for sx in (-0.40, 0.40):
            ellipsoid("knob", (0.03, 0.024, 0.03), (CAB_X + sx, front - 0.038, z), toon(KNOB))


def _floor():
    rng = random.Random(3)
    tones = [FLOOR, _mix(FLOOR, "#8E4E2A", 0.22), _mix(FLOOR, "#E49A5E", 0.3)]
    box("floor_base", (9.0, 6.0, 0.05), (0, -2.5, -0.045), toon("#7A4526"), bevel=0, outline=False)
    width, length = 0.17, 1.2
    for i in range(-22, 23):
        y = 0.4 - rng.random()
        while y > -5.2:
            box("plank", (width - 0.006, length - 0.006, 0.04), (i * width, y - length / 2, -0.02),
                toon(rng.choice(tones)), bevel=0, outline=False)
            y -= length


def plant(x, y, z=TOP_Z):
    disc("pot", 0.06, 0.11, (x, y, z + 0.055), toon("#D98A5F"), axis="Z", radius_top=0.08)
    disc("pot_lip", 0.088, 0.028, (x, y, z + 0.118), toon("#E59A6E"), axis="Z")
    disc("soil", 0.072, 0.008, (x, y, z + 0.134), toon("#4A3226"), axis="Z", outline=False)
    greens = [toon("#6FA35A"), toon("#8DBB66"), toon("#558A52")]
    rng = random.Random(11)
    for i in range(11):
        a = i / 11 * math.tau + rng.uniform(-0.2, 0.2)
        lean = rng.uniform(0.3, 0.95)
        length = rng.uniform(0.07, 0.11)
        d = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)))
        leaf = ellipsoid("leaf", (0.028, 0.009, length), Vector((x, y, z + 0.14)) + d * length * 0.9,
                         greens[i % 3], thickness=0.004)
        leaf.rotation_mode = "QUATERNION"
        leaf.rotation_quaternion = d.to_track_quat("Z", "Y")


def _lights(scene):
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = SUN_STRENGTH
    data.color = lin(SUN_COLOR)[:3]
    data.angle = math.radians(4)
    data.use_shadow = True
    sun = bpy.data.objects.new("sun", data)
    scene.collection.objects.link(sun)
    # 45 degrees elevation, from the front-left
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = Vector((-0.45, -0.55, 0.707)).to_track_quat("Z", "Y")

    world = bpy.data.worlds.new("room_world")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = lin(WORLD_COLOR)
    bg.inputs["Strength"].default_value = WORLD_STRENGTH
    return sun, bg


def build_room(scene):
    """Build the whole set. Returns (sun_object, world_background_node)."""
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    _wall()
    _floor()
    _cabinet()
    for x, sky, art in ((-0.23, "#BFD9E6", _landscape), (0.23, "#F3CFAE", _lotus_pond)):
        _picture(x, 1.50, 0.34, 0.40, sky, art)   # same size, same height, centred behind the tank
    _clock(0.0, 1.88)
    plant(0.76, 0.14)
    return _lights(scene)


# sun colour, sun energy, world colour, world strength
MOODS = {
    "day": (SUN_COLOR, SUN_STRENGTH, WORLD_COLOR, WORLD_STRENGTH),
    "dusk": ("#FFD2A0", 2.25, "#E0C0A6", 0.56),
    "night": ("#A9BCE8", 1.5, "#5A648C", 0.55),
}


def animate_lighting(sun, bg, f0, f1, mood="day"):
    """Blend from whatever the lights are at f0 to `mood` at f1."""
    sun_col, sun_energy, sky, strength = MOODS[mood]
    for frame, values in ((f0, None), (f1, (lin(sun_col)[:3], sun_energy, lin(sky), strength))):
        if values:
            sun.data.color, sun.data.energy = values[0], values[1]
            bg.inputs["Color"].default_value = values[2]
            bg.inputs["Strength"].default_value = values[3]
        sun.data.keyframe_insert("color", frame=frame)
        sun.data.keyframe_insert("energy", frame=frame)
        bg.inputs["Color"].keyframe_insert("default_value", frame=frame)
        bg.inputs["Strength"].keyframe_insert("default_value", frame=frame)
