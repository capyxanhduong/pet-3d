"""Render from the cached .blend.

Stills: blender -b cache/test01.blend --python tools/render.py -- stills 540 960 8 out/dir 15,55
Video:  blender -b cache/test01.blend --python tools/render.py -- video 360 640 10 out/chunk.mp4 1,120
"""
import sys
from pathlib import Path

import bpy

mode, width, height, samples, out, frames = sys.argv[sys.argv.index("--") + 1:]
scene = bpy.context.scene
r = scene.render
r.resolution_x, r.resolution_y = int(width), int(height)
r.resolution_percentage = 100
scene.eevee.taa_render_samples = int(samples)
out = Path(out).resolve()
nums = [int(x) for x in frames.split(",")]

if mode == "stills":
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    for f in nums:
        scene.frame_set(f)
        r.filepath = str(out / f"f{f:05d}.png")
        bpy.ops.render.render(write_still=True)
else:
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.gopsize = 30
    r.ffmpeg.audio_codec = "NONE"
    scene.frame_start, scene.frame_end = nums
    r.filepath = str(out)
    bpy.ops.render.render(animation=True)
print("RENDERED", out)
