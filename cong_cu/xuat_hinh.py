"""Render from the cached .blend.

Stills: blender -b bo_nho_dem/test01.blend --python cong_cu/xuat_hinh.py -- stills 540 960 8 xuat/dir 15,55
Video:  blender -b bo_nho_dem/test01.blend --python cong_cu/xuat_hinh.py -- video 360 640 10 xuat/chunk.mp4 1,120
"""
import subprocess
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loi.vien_muc import VatAn, net_toi_thieu  # noqa: E402

mode, width, height, samples, out, frames = sys.argv[sys.argv.index("--") + 1:]
scene = bpy.context.scene
r = scene.render
r.resolution_x, r.resolution_y = int(width), int(height)
r.resolution_percentage = 100
scene.eevee.taa_render_samples = int(samples)
net_toi_thieu(scene)
out = Path(out).resolve()
nums = [int(x) for x in frames.split(",")]
van = VatAn(scene, min(nums), max(nums))

if mode == "stills":
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    for f in nums:
        van.dat(f, f)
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
    parts = van.doan()
    names = [out] if len(parts) == 1 else [out.with_name(f"{out.stem}_doan{i:03d}.mp4") for i in range(len(parts))]
    for (first, last), name in zip(parts, names):
        van.dat(first, last)
        scene.frame_start, scene.frame_end = first, last
        r.filepath = str(name)
        bpy.ops.render.render(animation=True)
    if len(parts) > 1:                              # same encoder settings: join without touching the pictures
        listing = out.with_suffix(".txt")
        listing.write_text("".join(f"file '{n.as_posix()}'\n" for n in names), encoding="utf-8")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(out)], check=True)
        for n in (*names, listing):
            n.unlink()
print("RENDERED", out)
