"""One-off check (not part of rendering): does the snake pass through the glass walls / top rim?

blender -b cache/test01.blend --python tools/check_clearance.py
"""
import bpy

scene = bpy.context.scene
body = bpy.data.objects["corn_snake"]
body.modifiers["Outline"].show_viewport = False
tank = bpy.data.objects["terrarium"]
worst = {}
for frame in [*range(1, 25, 6), *range(25, 241)]:
    scene.frame_set(frame)
    body = bpy.data.objects["corn_snake_front" if frame < 25 else "corn_snake"]
    body.modifiers["Outline"].show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    c = tank.evaluated_get(dg).matrix_world.translation
    hits = 0
    for v in me.vertices:
        p = ev.matrix_world @ v.co - c
        in_side = abs(abs(p.x) - 0.44) < 0.008 and abs(p.y) < 0.225 and p.z < 0.42
        in_front = abs(abs(p.y) - 0.215) < 0.008 and abs(p.x) < 0.45 and p.z < 0.42
        in_rim = 0.40 < p.z < 0.42 and ((0.43 < abs(p.x) < 0.45 and abs(p.y) < 0.225)
                                       or (0.205 < abs(p.y) < 0.225 and abs(p.x) < 0.45))
        in_wood = p.z < -0.008   # below the cabinet top
        hits += in_side or in_front or in_rim or in_wood
    ev.to_mesh_clear()
    if hits:
        worst[frame] = hits
print("CLEARANCE frames_with_hits", len(worst), dict(list(worst.items())[::4]))
