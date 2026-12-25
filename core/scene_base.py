"""Episode-independent scene setup, keyframing and saving."""
import json
from pathlib import Path

import bpy


def init_scene(frames, fps=30):
    """Fresh 9:16 EEVEE scene at final quality (1080x1920, 32 samples)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_EEVEE"   # Blender 5.x name of EEVEE Next
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
    r.fps = fps
    r.film_transparent = False
    r.use_motion_blur = False
    scene.frame_start, scene.frame_end = 1, frames
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_shadows = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    return scene


def key(obj, path, frame, value, index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, index=index, frame=frame)


def save_blend(path):
    """Save the .blend plus <name>.meta.json, which tools/render_video.py reads."""
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.frame_set(scene.frame_start)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    tagged = [(o.name, o["role"]) for o in scene.objects if "role" in o]
    meta = {"frame_start": scene.frame_start, "frame_end": scene.frame_end, "fps": scene.render.fps,
            "subject_objects": [n for n, r in tagged if r in ("pet", "prop")],
            "tank_name": next((n for n, r in tagged if r == "tank"), None),
            "camera_cuts": list(scene.get("cut_frames", []))}
    path.with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")
    print("SAVED", path)
