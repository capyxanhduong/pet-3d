"""Mix voice + SFX + optional BGM under a finished video and master it.

python cong_cu/tron_am_thanh.py <episode_dir> <video_in> <video_out>

giong_doc.wav goes in untouched (unity gain, no processing before the master); everything else sits below it.
SFX and BGM come from nhip_phim.json:
  "sfx": [{"file": "bup.wav", "frame": 66, "gain_db": -6}]      files in am_thanh/hieu_ung/
  "bgm": {"file": "calm.mp3", "gain_db": -20}  or null          files in am_thanh/nhac_nen/, ducked under the voice
Target: -15.1 LUFS, true peak <= -1.2 dBTP, 48 kHz stereo AAC. The finished file is measured again with
ebur128, and the command fails if it misses the target.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[1]
SFX_DIR, BGM_DIR = ROOT / "am_thanh" / "hieu_ung", ROOT / "am_thanh" / "nhac_nen"
RATE, FPS = 48000, 30
TARGET_I, MAX_TP, TOLERANCE = -15.1, -1.2, 0.3
DUCK_DB = -10


def run(*cmd):
    done = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        sys.exit(f"AUDIO: {cmd[0]} failed\n{done.stderr[-2000:]}")
    return done.stdout, done.stderr


def db(value):
    return 10 ** (value / 20)


def make_sfx():
    """Fill in any missing stock effect (procedural, no samples from elsewhere)."""
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5)

    def time(seconds):
        return np.arange(round(seconds * RATE)) / RATE

    def pop():
        t = time(0.12)
        return np.sin(2 * np.pi * (420 * t + 900 * t ** 2 * 2)) * np.exp(-t * 38)

    def whoosh():
        t = time(0.45)
        noise = sosfilt(butter(2, (350, 3200), "band", fs=RATE, output="sos"), rng.standard_normal(len(t)))
        return noise * np.sin(np.pi * t / t[-1]) ** 2

    def ding():
        t = time(0.9)
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
                   for f, a, d in ((1318.5, 1.0, 5), (2637, 0.4, 8), (3951, 0.15, 12)))

    def thud():
        t = time(0.3)
        body = np.sin(2 * np.pi * (70 * t + 60 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 16)
        knock = sosfilt(butter(2, 900, fs=RATE, output="sos"), rng.standard_normal(len(t))) * np.exp(-t * 70)
        return body + 0.8 * knock

    def splash():
        t = time(0.55)
        low = sosfilt(butter(2, (180, 1400), "band", fs=RATE, output="sos"), rng.standard_normal(len(t))) * np.exp(-t * 9)
        spray = sosfilt(butter(2, 2500, "high", fs=RATE, output="sos"), rng.standard_normal(len(t)))
        return low + 0.16 * spray * np.exp(-t * 6) * np.clip(t * 25, 0, 1) + 0.5 * np.sin(2 * np.pi * (190 * t - 130 * t ** 2)) * np.exp(-t * 14)

    def scratch():
        t = time(0.30)
        grit = sosfilt(butter(2, (1400, 5200), "band", fs=RATE, output="sos"), rng.standard_normal(len(t)))
        return grit * (np.sin(np.pi * np.clip(t / 0.13, 0, 1)) + 0.8 * np.sin(np.pi * np.clip((t - 0.15) / 0.14, 0, 1)))

    def pour():
        t = time(1.35)
        rush = sosfilt(butter(2, (300, 2600), "band", fs=RATE, output="sos"), rng.standard_normal(len(t)))
        flutter = sosfilt(butter(1, 14, fs=RATE, output="sos"), rng.standard_normal(len(t)))
        return rush * (1 + 0.5 * flutter / np.abs(flutter).max()) * np.clip(t / 0.05, 0, 1) * np.clip((t[-1] - t) / 0.45, 0, 1)

    for name, build in (("bup", pop), ("vut", whoosh), ("ting", ding), ("bich", thud), ("tom", splash), ("cao", scratch), ("nuoc_xoi", pour)):
        path = SFX_DIR / f"{name}.wav"
        if path.exists():
            continue
        x = build()
        fade = min(len(x), round(0.004 * RATE))
        x[:fade] *= np.linspace(0, 1, fade)
        x[-fade:] *= np.linspace(1, 0, fade)
        wavfile.write(path, RATE, (x / np.abs(x).max() * db(-3) * 32767).astype(np.int16))
        print("AUDIO: generated", path.relative_to(ROOT))


def load(path):
    """Any audio file -> float32 (n, 2) at 48 kHz."""
    if not path.exists():
        sys.exit(f"AUDIO: {path} not found")
    done = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
                          capture_output=True)
    if done.returncode:
        sys.exit(f"AUDIO: cannot read {path}\n{done.stderr.decode(errors='replace')}")
    return np.frombuffer(done.stdout, np.float32).reshape(-1, 2).copy()


def duck_gain(voice):
    """Sidechain: BGM drops by DUCK_DB while the voice speaks (fast attack, slow release)."""
    block = RATE // 100
    n = -(-len(voice) // block)
    level = np.array([np.sqrt((voice[i * block:(i + 1) * block] ** 2).mean()) for i in range(n)])
    speaking = level > db(-40)
    gain, g = np.empty(n), 1.0
    for i, on in enumerate(speaking):
        goal, rate = (db(DUCK_DB), 0.25) if on else (1.0, 0.03)
        g += (goal - g) * rate
        gain[i] = g
    return np.interp(np.arange(len(voice)), np.arange(n) * block, gain)[:, None]


def build_mix(episode, beats, length):
    voice = load(episode / "giong_doc.wav")
    if len(voice) > length + RATE // FPS:
        sys.exit(f"AUDIO: voice ({len(voice) / RATE:.2f} s) is longer than the video ({length / RATE:.2f} s)")
    mix = np.zeros((length, 2), np.float32)
    mix[:len(voice)] += voice[:length]
    dry = mix.copy()
    for cue in beats.get("sfx", []):
        clip = load(SFX_DIR / cue["file"]) * db(cue.get("gain_db", -8))
        at = round(cue["frame"] * RATE / FPS)
        if not 0 <= at < length:
            sys.exit(f"AUDIO: sfx {cue['file']} at frame {cue['frame']} is outside the video")
        part = clip[:length - at]
        mix[at:at + len(part)] += part
    bgm = beats.get("bgm")
    if bgm:
        music = load(BGM_DIR / bgm["file"])
        music = np.tile(music, (-(-length // len(music)), 1))[:length] * db(bgm.get("gain_db", -20))
        fade = min(length, RATE)
        music[-fade:] *= np.linspace(1, 0, fade)[:, None]
        mix += (music * duck_gain(dry)).astype(np.float32)
    return mix


def measure(path):
    """Integrated loudness and true peak of the first audio stream (ebur128)."""
    _, log = run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true",
                 "-f", "null", "-")
    summary = log[log.rindex("Summary:"):]
    return (float(re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summary)[1]),
            float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary)[1]))


def master(mix_wav, video, out):
    """Two-pass loudnorm + AAC. Retried with nudged targets because AAC can move peak and level."""
    want_i, want_tp = TARGET_I, MAX_TP - 0.3
    for attempt in range(1, 6):
        base = f"loudnorm=I={want_i:.2f}:TP={want_tp:.2f}:LRA=11"
        _, log = run("ffmpeg", "-hide_banner", "-i", mix_wav, "-af", base + ":print_format=json", "-f", "null", "-")
        m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
        if m["input_i"] == "-inf":
            sys.exit("AUDIO: the mix is silent")
        second = (f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                  f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        run("ffmpeg", "-y", "-v", "error", "-i", video, "-i", mix_wav, "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-af", second, "-ar", RATE, "-ac", 2, "-c:a", "aac", "-b:a", "256k",
            "-movflags", "+faststart", out)
        loud, peak = measure(out)
        print(f"AUDIO: pass {attempt}: {loud:.1f} LUFS, {peak:.1f} dBTP")
        if abs(loud - TARGET_I) <= 0.1 and peak <= MAX_TP:
            break
        want_i += TARGET_I - loud
        if peak > MAX_TP:
            want_tp -= peak - MAX_TP + 0.1
    return loud, peak


def video_info(path):
    out, _ = run("ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                 "stream=r_frame_rate,nb_read_packets", "-of", "json", path)
    s = json.loads(out)["streams"][0]
    return s["r_frame_rate"], int(s["nb_read_packets"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("episode", type=Path)
    p.add_argument("video_in", type=Path)
    p.add_argument("video_out", type=Path)
    args = p.parse_args()
    if args.video_in.resolve() == args.video_out.resolve():
        sys.exit("AUDIO: video_in and video_out must differ")
    make_sfx()
    beats = json.loads((args.episode / "nhip_phim.json").read_text(encoding="utf-8"))
    rate, frames = video_info(args.video_in)
    if rate != f"{FPS}/1":
        sys.exit(f"AUDIO: video is {rate} fps, expected {FPS}")
    mix = build_mix(args.episode, beats, frames * RATE // FPS)
    args.video_out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        mix_wav = Path(tmp) / "mix.wav"
        wavfile.write(mix_wav, RATE, mix)     # float32: no clipping before the master
        loud, peak = master(mix_wav, args.video_in, args.video_out)
    print(f"AUDIO: {args.video_out}  integrated {loud:.1f} LUFS (target {TARGET_I}), "
          f"true peak {peak:.1f} dBTP (max {MAX_TP})")
    if abs(loud - TARGET_I) > TOLERANCE or peak > MAX_TP:
        sys.exit("AUDIO: FAIL, target missed")
    print("AUDIO: PASS")


if __name__ == "__main__":
    main()
