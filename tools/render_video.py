"""Split the video over at most 2 Blender workers, then join the chunks without re-encoding.

python tools/render_video.py draft      # 360x640, 10 samples -> out/test01_v2_draft_360p.mp4
python tools/render_video.py final      # 1080x1920, 32 samples -> out/test01_v2_final_1080.mp4
Rebuild cache/test01.blend first if the scene changed.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
PRESETS = {"draft": (360, 640, 10, "test01_v2_draft_360p"), "final": (1080, 1920, 32, "test01_v2_final_1080")}
CHUNKS = ((1, 120), (121, 240))   # one worker each: max 2

width, height, samples, name = PRESETS[sys.argv[1]]
chunk_dir = ROOT / "cache" / "chunks" / name
chunk_dir.mkdir(parents=True, exist_ok=True)
files, workers = [], []
for start, end in CHUNKS:
    out = chunk_dir / f"{start:03d}.mp4"
    out.unlink(missing_ok=True)
    files.append(out)
    log = open(out.with_suffix(".log"), "w")
    workers.append(subprocess.Popen(
        [BLENDER, "-b", str(ROOT / "cache" / "test01.blend"), "--python-exit-code", "1", "--python",
         str(ROOT / "tools" / "render.py"), "--", "video", str(width), str(height), str(samples),
         str(out), f"{start},{end}"], stdout=log, stderr=subprocess.STDOUT))
if any([w.wait() for w in workers]):
    sys.exit(f"render failed, see logs in {chunk_dir}")

listing = chunk_dir / "list.txt"
listing.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
(ROOT / "out").mkdir(exist_ok=True)
result = ROOT / "out" / f"{name}.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                "-c", "copy", str(result)], check=True)
print("VIDEO", result)
