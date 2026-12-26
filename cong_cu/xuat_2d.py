"""Compose an episode: 3D video + 3D PiP clips + subtitles, callouts and overlays. Silent output.

python cong_cu/xuat_2d.py <episode_dir> <draft|final> [--frames 30,90]
  draft = 360x640      final = 1080x1920
Reads tu_ngu.json, nhip_phim.json, giong_doc.wav and xuat/<name>_<draft|final>.mp4 for "main" and every PiP "src".
Writes xuat/<episode>_<draft|final>_silent.mp4 (next step: cong_cu/tron_am_thanh.py).
--frames renders only those frames as PNG into xuat/_frames_<preset>/ for a visual check.
"""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REMOTION = ROOT / "do_hoa_2d"
FPS = 30
SIZES = {"draft": (360, 640), "final": (1080, 1920)}
CALLOUTS = ("thoi_gian", "chu_thich", "bieu_tuong")
SYMBOLS = ("cham_than", "dau_x", "trai_tim", "song_mui", "mui_ten", "vong_tron", "dau_tich", "vong_dut_net", "tia_hanh_dong")
ARROWS = {"▶▶": "toi", "◀◀": "lui"}      # may be typed in front of a time pill's text; drawn as an icon


def fail(message):
    sys.exit(f"REMOTION: {message}")


def run_limited(command, seconds):
    """Run the Remotion CLI; a hung render is stopped together with its browser instead of waiting forever."""
    proc = subprocess.Popen(command, cwd=REMOTION, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    try:
        log = proc.communicate(timeout=seconds)[0]
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        proc.communicate()
        fail(f"no result after {seconds} s, render stopped. Run it again")
    return proc.returncode, log


def probe(path):
    done = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height,r_frame_rate,nb_read_packets", "-of", "json", str(path)],
                          capture_output=True, text=True)
    if done.returncode:
        fail(f"cannot read {path}: {done.stderr.strip()}")
    s = json.loads(done.stdout)["streams"][0]
    return s["width"], s["height"], s["r_frame_rate"], int(s["nb_read_packets"])


def check_callout(item):
    """Fill in what the text implies and reject anything Remotion would draw wrong."""
    kind = item.get("type")
    if kind not in CALLOUTS:
        fail(f"callout type must be one of {CALLOUTS}, got {kind}")
    item = dict(item)
    for axis, limit in (("x", 1080), ("y", 1920)):
        if axis in item and not 0 <= item[axis] <= limit:
            fail(f"{kind}: {axis}={item[axis]} is outside 0..{limit}")
    path = item.get("duong_di")
    if path is not None:
        span = item["end_frame"] - item["start_frame"]
        if len(path) != span or not all(0 <= x <= 1080 and 0 <= y <= 1920 for x, y in path):
            fail(f"{kind}: duong_di needs {span} on-screen [x, y] points, got {len(path)}")
        item["x"], item["y"] = path[0]
    if kind == "bieu_tuong":
        if item.get("ky_hieu") not in SYMBOLS:
            fail(f"bieu_tuong: ky_hieu must be one of {SYMBOLS}, got {item.get('ky_hieu')}")
        if "x" not in item or "y" not in item:
            fail("bieu_tuong needs x and y: it has to sit next to the head or object it is about")
        if item["ky_hieu"] not in ("vong_tron", "vong_dut_net") and not 56 <= item.get("co", 72) <= 84:
            fail(f"bieu_tuong: co must be 56..84, got {item['co']}")
        return item
    if not item.get("text", "").strip():
        fail(f"{kind} needs text")
    if kind == "thoi_gian":
        for arrow, direction in ARROWS.items():
            if item["text"].startswith(arrow):
                item["text"], item["huong"] = item["text"][len(arrow):].strip(), direction
        if item.get("huong", "khong") not in ("toi", "lui", "khong"):
            fail(f"thoi_gian: huong must be toi, lui or khong, got {item['huong']}")
    elif item.get("kieu", "the") not in ("the", "chu_noi"):
        fail(f"chu_thich: kieu must be the or chu_noi, got {item['kieu']}")
    return item


def load_episode(folder, preset):
    """Check everything against everything else before spending time on a render."""
    for name in ("giong_doc.wav", "tu_ngu.json", "nhip_phim.json"):
        if not (folder / name).exists():
            fail(f"{folder / name} is missing (cong_cu/dong_bo_giong.py writes the json files)")
    words = json.loads((folder / "tu_ngu.json").read_text(encoding="utf-8"))
    beats = json.loads((folder / "nhip_phim.json").read_text(encoding="utf-8"))
    total = beats["total_frames"]
    with wave.open(str(folder / "giong_doc.wav")) as w:
        need = math.ceil(w.getnframes() / w.getframerate() * FPS - 1e-6)
    if total != need:
        fail(f"nhip_phim.json says {total} frames but giong_doc.wav needs {need}")
    if preset == "final" and beats.get("mock_voice"):
        print("REMOTION: WARNING - giong_doc.wav is a mock, not a recording")

    clips = {}

    def clip(stem):
        if stem not in clips:
            path = folder / "xuat" / f"{stem}_{preset}.mp4"
            if not path.exists():
                fail(f"{path} is missing: render that .blend with cong_cu/xuat_video.py ... {preset} --out {path}")
            clips[stem] = (path, *probe(path))
            if clips[stem][3] != f"{FPS}/1":
                fail(f"{path.name} is {clips[stem][3]} fps, expected {FPS}")
        return clips[stem]

    path, width, height, _, frames = clip(beats["main"])
    if (width, height) != SIZES[preset]:
        fail(f"{path.name} is {width}x{height}, expected {SIZES[preset]}")
    if frames != total:
        fail(f"{path.name} has {frames} frames, expected {total}")

    def spans(kind):
        for item in beats.get(kind, []):
            if not 0 <= item["start_frame"] < item["end_frame"] <= total:
                fail(f"{kind}: bad frame range {item['start_frame']}..{item['end_frame']}")
            yield item

    pips = []
    for item in spans("pips"):
        path, _, _, _, frames = clip(item["src"])
        if item["end_frame"] - item["start_frame"] > frames:
            fail(f"PiP {item['src']} is on screen longer than its {frames} frames")
        pips.append({**item, "src": path.name})
    callouts = [check_callout(item) for item in spans("callouts")]
    props = {"total_frames": total, "main": clips[beats["main"]][0].name, "words": words,
             "emphasis": beats.get("emphasis", []), "callouts": callouts, "pips": pips,
             "rewinds": list(spans("rewinds"))}
    return props, [c[0] for c in clips.values()]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("episode", type=Path)
    p.add_argument("preset", choices=SIZES)
    p.add_argument("--frames", help="comma-separated 0-based frames")
    args = p.parse_args()
    folder = args.episode.resolve()
    if not (REMOTION / "node_modules").exists():
        fail("run `npm ci` in do_hoa_2d/ first")
    props, files = load_episode(folder, args.preset)

    stage = ROOT / "bo_nho_dem" / "do_hoa_2d" / f"{folder.name}_{args.preset}"
    shutil.rmtree(stage, ignore_errors=True)
    (stage / "public").mkdir(parents=True)
    for path in files:
        shutil.copy2(path, stage / "public" / path.name)
    (stage / "props.json").write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

    width, height = SIZES[args.preset]
    cli = ["node", str(REMOTION / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"), "render",
           "ma_nguon/diem_vao.ts", "Episode"]
    common = [f"--props={stage / 'props.json'}", f"--public-dir={stage / 'public'}", f"--scale={width / 1080!r}",
              "--log=error", "--concurrency=2"]
    if args.frames:
        out = folder / "xuat" / f"_frames_{args.preset}"
        shutil.rmtree(out, ignore_errors=True)
        command = [*cli, str(out), f"--frames={args.frames}", "--image-format=png", *common]
    else:
        out = folder / "xuat" / f"{folder.name}_{args.preset}_silent.mp4"
        command = [*cli, str(out), "--codec=h264", "--muted", "--crf=16", "--color-space=bt709",
                   "--image-format=jpeg", "--jpeg-quality=95", *common]
    code, log = run_limited(command, 300 + 2 * props["total_frames"])
    if code:
        fail("render failed\n" + re.sub(r"\x1b\[[\d;]*m", "", log)[-3000:])
    if args.frames:
        print(f"REMOTION: {out} ({len(list(out.glob('*.png')))} frames)")
        return
    got = probe(out)
    if got != (width, height, f"{FPS}/1", props["total_frames"]):
        fail(f"unexpected output {got}")
    print(f"REMOTION: {out} {width}x{height}, {got[3]} frames")


if __name__ == "__main__":
    main()
