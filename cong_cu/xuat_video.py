"""Render any episode .blend over at most 2 Blender workers, then join without re-encoding.

python cong_cu/xuat_video.py <blend_path> <draft|final> [--out <name>]
  draft = 360x640, 10 samples      final = 1080x1920, 32 samples
  PiP clips (scene["is_pip"]): draft 608x360, final 1216x720, same samples.
--khung 1-403,3936-3970: render only these frames and put them into the video that already exists.
--out: a bare name goes to xuat/<name>.mp4, a path ending in .mp4 is used as given.
Frame range and fps come from <blend>.meta.json (written by loi.canh_co_ban.save_blend).
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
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
parser.add_argument("--khung", help="frame ranges to redo, e.g. 1-403,3936-3970")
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
if args.khung:
    if not result.exists():
        sys.exit(f"--khung needs the full video first: {result}")
    ranges = sorted(tuple(map(int, r.split("-"))) for r in args.khung.split(","))
    if any(not first <= a <= z <= last for a, z in ranges) or any(p[1] >= q[0] for p, q in zip(ranges, ranges[1:])):
        sys.exit(f"--khung: ranges must not overlap and must lie in {first}-{last}")
    share = -(-sum(z - a + 1 for a, z in ranges) // WORKERS)
    chunks = [(s, min(s + share - 1, z)) for a, z in ranges for s in range(a, z + 1, share)]

chunk_dir = ROOT / "bo_nho_dem" / "chunks" / name
chunk_dir.mkdir(parents=True, exist_ok=True)


def render(span):
    start, end = span
    out = chunk_dir / f"{start:05d}.mp4"
    out.unlink(missing_ok=True)
    with open(out.with_suffix(".log"), "w") as log:
        return out, subprocess.run(
        [BLENDER, "-b", str(blend), "--python-exit-code", "1", "--python",
         str(ROOT / "cong_cu" / "xuat_hinh.py"), "--", "video", str(width), str(height), str(samples),
         str(out), f"{start},{end}"], stdout=log, stderr=subprocess.STDOUT).returncode


with ThreadPoolExecutor(WORKERS) as pool:
    done = list(pool.map(render, chunks))
if any(code for _, code in done):
    sys.exit(f"render failed, see logs in {chunk_dir}")
files = [out for out, _ in done]

if args.khung:                      # old frames and new frames, cut at exact frame numbers
    parts, at = [], first
    for i, (a, z) in enumerate(chunks, 1):
        if at < a:
            parts.append(f"[0:v]trim=start_frame={at - first}:end_frame={a - first}")
        parts.append(f"[{i}:v]trim=start_frame=0:end_frame={z - a + 1}")
        at = z + 1
    if at <= last:
        parts.append(f"[0:v]trim=start_frame={at - first}:end_frame={total}")
    graph = ";".join(f"{p},setpts=PTS-STARTPTS[v{k}]" for k, p in enumerate(parts))
    graph += ";" + "".join(f"[v{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=1[v]"
    joined = chunk_dir / "ghep.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *(x for f in (result, *files) for x in ("-i", str(f))), "-filter_complex", graph,
                    "-map", "[v]", "-r", str(meta.get("fps", 30)), "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", str(joined)], check=True)
    count = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of",
                                "csv=p=0", str(joined)], capture_output=True, text=True, check=True).stdout.strip().strip(","))
    if count != total:
        sys.exit(f"splice has {count} frames instead of {total}; {result.name} was left alone")
    joined.replace(result)
    print("VIDEO", result, f"({total} frames, redone: {args.khung})")
    sys.exit()

listing = chunk_dir / "list.txt"
listing.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
result.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                "-c", "copy", str(result)], check=True)
print("VIDEO", result, f"({total} frames, {len(chunks)} workers)")
