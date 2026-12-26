"""One contact sheet to check a whole episode by eye: two small frames per shot.

python cong_cu/xuat_duyet_canh.py <file.blend> <tap/tapXX/nhip_phim.json> --out <anh.jpg>

Shots come from nhip_phim.json["canh"] ([first, last] pairs, 0-based, end exclusive) when present,
otherwise from its beats. For each: the transition (8 frames in) and the main action (60 % through).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
W, H, HEAD, GAP, COLS = 270, 480, 30, 8, 8

ap = argparse.ArgumentParser()
ap.add_argument("blend", type=Path)
ap.add_argument("nhip", type=Path)
ap.add_argument("--out", type=Path, required=True)
args = ap.parse_args()

data = json.loads(args.nhip.read_text(encoding="utf-8"))
spans = data.get("canh") or [(b["start_frame"], b["end_frame"]) for b in data["beats"]]
if not spans:
    sys.exit("no shots: fill nhip_phim.json first")
frames = []                                     # Blender frames, 1-based
for a, z in spans:
    frames += [a + 1 + min(8, (z - a) // 4), a + 1 + int((z - a) * 0.6)]
frames = sorted(set(frames))

tmp = Path(tempfile.mkdtemp(prefix="duyet_"))
run = subprocess.run([BLENDER, "-b", str(args.blend.resolve()), "--python-exit-code", "1", "--python",
                      str(ROOT / "cong_cu" / "xuat_hinh.py"), "--", "stills", str(W), str(H), "6", str(tmp),
                      ",".join(map(str, frames))], capture_output=True, text=True, encoding="utf-8", errors="replace")
if run.returncode:
    sys.exit(run.stdout[-3000:] + run.stderr[-3000:])

cols = min(COLS, len(frames))
rows = -(-len(frames) // cols)
sheet = Image.new("RGB", (cols * (W + GAP) + GAP, rows * (H + HEAD + GAP) + GAP), (34, 32, 28))
draw, font = ImageDraw.Draw(sheet), ImageFont.truetype("arial.ttf", 20)
for i, f in enumerate(frames):
    x, y = GAP + (i % cols) * (W + GAP), GAP + (i // cols) * (H + HEAD + GAP)
    sheet.paste(Image.open(tmp / f"f{f:05d}.png").convert("RGB"), (x, y + HEAD))
    s = (f - 1) // 30
    draw.text((x + 4, y + 4), f"f{f:05d}  {s // 60:02d}:{s % 60:02d}", fill=(240, 230, 210), font=font)
args.out.parent.mkdir(parents=True, exist_ok=True)
sheet.save(args.out, quality=92)
shutil.rmtree(tmp, ignore_errors=True)
print("SHEET", args.out, sheet.size, f"{len(frames)} frames")
