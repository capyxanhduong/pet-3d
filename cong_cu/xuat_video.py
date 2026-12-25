"""Render any episode .blend over at most 2 Blender workers, then join without re-encoding.

python cong_cu/xuat_video.py <blend_path> <draft|final> [--out <name>]
  draft = 360x640, 10 samples      final = 1080x1920, 32 samples
  PiP clips (scene["is_pip"]): draft 608x360, final 1216x720, same samples.
--out: a bare name goes to xuat/<name>.mp4, a path ending in .mp4 is used as given.
Frame range and fps come from <blend>.meta.json (written by loi.canh_co_ban.save_blend).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
PRESETS = {"draft": (360, 640, 10, "draft_360p"), "final": (1080, 1920, 32, "final_1080")}
PIP_SIZES = {"draft": (608, 360), "final": (1216, 720)}
WORKERS = 2

parser = argparse.ArgumentParser()
parser.add_argument("blend", type=Path)
parser.add_argument("preset", choices=PRESETS)
parser.add_argument("--out", help="output name without extension")
args = parser.parse_args()

blend = args.blend.resolve()
meta_path = blend.with_suffix(".meta.json")
if not blend.exists() or not meta_path.exists():
    sys.exit(f"need both {blend} and {meta_path.name}: build the scene first")
meta = json.loads(meta_path.read_text(encoding="utf-8"))
first, last = meta["frame_start"], meta["frame_end"]
width, height, samples, suffix = PRESETS[args.preset]
if meta.get("is_pip"):
    width, height = PIP_SIZES[args.preset]
if args.out and args.out.endswith(".mp4"):
    result = Path(args.out).resolve()
else:
    result = ROOT / "xuat" / f"{args.out or f'{blend.stem}_{suffix}'}.mp4"
name = result.stem

total = last - first + 1
size = -(-total // WORKERS)
chunks = [(s, min(s + size - 1, last)) for s in range(first, last + 1, size)]

chunk_dir = ROOT / "bo_nho_dem" / "chunks" / name
chunk_dir.mkdir(parents=True, exist_ok=True)
files, workers = [], []
for start, end in chunks:
    out = chunk_dir / f"{start:05d}.mp4"
    out.unlink(missing_ok=True)
    files.append(out)
    log = open(out.with_suffix(".log"), "w")
    workers.append(subprocess.Popen(
        [BLENDER, "-b", str(blend), "--python-exit-code", "1", "--python",
         str(ROOT / "cong_cu" / "xuat_hinh.py"), "--", "video", str(width), str(height), str(samples),
         str(out), f"{start},{end}"], stdout=log, stderr=subprocess.STDOUT))
if any([w.wait() for w in workers]):
    sys.exit(f"render failed, see logs in {chunk_dir}")

listing = chunk_dir / "list.txt"
listing.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
result.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                "-c", "copy", str(result)], check=True)
print("VIDEO", result, f"({total} frames, {len(chunks)} workers)")
