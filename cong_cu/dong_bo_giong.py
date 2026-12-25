"""Word timings for a recorded voice. The audio itself is never changed and never replaced by TTS.

python cong_cu/dong_bo_giong.py tap/tapXX/giong_doc.wav
  -> tu_ngu.json   [{"word", "start", "end", "start_frame", "end_frame"}]  (30 fps, frame 0 = first frame)
  -> nhip_phim.json   template, only if it does not exist yet

python cong_cu/dong_bo_giong.py tap/tapXX/giong_doc.wav --mock-wav [--mock-text "..."] [--mock-duration 8]
  Pipeline tests only: writes a synthetic buzz (not speech, not TTS) with evenly timed words.
  Refuses to touch an existing giong_doc.wav.

Frames here are 0-based (Remotion). Blender frame = frame + 1.
"""
import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

FPS = 30
ASR_PYTHON = Path(__file__).resolve().parents[1] / ".venv-asr" / "Scripts" / "python.exe"
MOCK_TEXT = "Bé rắn khát nước rồi. Bể này thiếu chén nước. Thả chén vào đáy bể. Giờ thì uống thôi!"


def wav_duration(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def frames_for(seconds):
    """Frames needed to cover the whole recording."""
    return math.ceil(seconds * FPS - 1e-6)


def entry(word, start, end, total):
    a = min(round(start * FPS), total - 1)
    return {"word": word, "start": round(start, 3), "end": round(end, 3),
            "start_frame": a, "end_frame": min(max(round(end * FPS), a + 1), total)}


def transcribe(path, model_name, language):
    """faster-whisper in its own venv and process: a hard GPU crash then only costs the CPU retry."""
    if not ASR_PYTHON.exists():
        sys.exit("ALIGN: .venv-asr is missing. Set it up once:\n  python -m venv .venv-asr\n"
                 "  .venv-asr\\Scripts\\python -m pip install -r cong_cu/yeu_cau_nhan_giong.txt")
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "voice.f32"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", str(raw)],
                       check=True)
        for device in ("cuda", "cpu"):
            done = subprocess.run([str(ASR_PYTHON), str(Path(__file__).with_name("tien_trinh_nhan_giong.py")), str(raw),
                                   model_name, language, device], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            line = next((x for x in done.stdout.splitlines() if x.startswith("WORDS ")), None)
            if line:
                print(f"ALIGN: whisper {model_name} on {device}")
                return json.loads(line[6:])
            reason = (done.stderr.strip().splitlines() or [f"exit code {done.returncode}"])[-1]
            print(f"ALIGN: whisper failed on {device}: {reason}")
    sys.exit("ALIGN: transcription failed; tu_ngu.json not written")


def mock_words(text, duration):
    """Spread the words over the duration with a pause after each sentence."""
    words = text.split()
    pauses = [0.35 if re.search(r"[.!?…]$", w) else 0.0 for w in words[:-1]] + [0.0]
    lead, tail = 0.2, 0.3
    step = (duration - lead - tail - sum(pauses)) / len(words)
    if step < 0.12:
        sys.exit("ALIGN: too many mock words for this duration")
    out, t = [], lead
    for word, pause in zip(words, pauses):
        out.append((word, t, t + step * 0.92))
        t += step + pause
    return out


def write_mock_wav(path, words, duration, rate=48000):
    """One harmonic buzz per word, about speech level."""
    audio = np.zeros(round(duration * rate))
    for i, (_, start, end) in enumerate(words):
        t = np.arange(round((end - start) * rate)) / rate
        pitch = 135 + 30 * math.sin(i * 1.7)
        tone = sum(np.sin(2 * np.pi * pitch * k * t) / k for k in range(1, 9))
        shape = np.sin(np.pi * np.linspace(0, 1, len(t))) ** 0.6
        a = round(start * rate)
        audio[a:a + len(t)] += tone * shape
    audio *= 0.35 / np.abs(audio).max()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((audio * 32767).astype("<i2").tobytes())


def beats_template(episode, words, duration, total, mock):
    """One beat per phrase: split where the voice pauses for 0.3 s or a sentence ends."""
    beats, group = [], []
    for i, w in enumerate(words):
        group.append(w)
        last = i == len(words) - 1
        if last or words[i + 1]["start"] - w["end"] >= 0.3 or re.search(r"[.!?…]$", w["word"]):
            beats.append({"id": len(beats) + 1, "text": " ".join(x["word"] for x in group),
                          "start_frame": group[0]["start_frame"], "end_frame": group[-1]["end_frame"],
                          # required by the mute test: shot, animal acting, visible event
                          "goc_may": "", "hanh_dong_thu": "", "bien_co": ""})
            group = []
    return {"episode": episode, "fps": FPS, "duration_sec": round(duration, 3), "total_frames": total,
            "mock_voice": mock, "main": "canh_chinh", "beats": beats, "emphasis": [],
            "callouts": [], "pips": [], "rewinds": [], "sfx": [], "bgm": None}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("voice", type=Path)
    p.add_argument("--model", default="large-v3")
    p.add_argument("--language", default="vi")
    p.add_argument("--mock-wav", action="store_true")
    p.add_argument("--mock-text", default=MOCK_TEXT)
    p.add_argument("--mock-duration", type=float, default=8.0)
    args = p.parse_args()
    voice = args.voice.resolve()

    if args.mock_wav:
        if voice.exists():
            sys.exit(f"ALIGN: {voice} already exists; --mock-wav never overwrites a recording")
        voice.parent.mkdir(parents=True, exist_ok=True)
        raw = mock_words(args.mock_text, args.mock_duration)
        write_mock_wav(voice, raw, args.mock_duration)
    elif not voice.exists():
        sys.exit(f"ALIGN: {voice} not found. Record it first (no TTS), or use --mock-wav for a pipeline test")
    else:
        raw = transcribe(voice, args.model, args.language)
        if not raw:
            sys.exit("ALIGN: no speech found; tu_ngu.json not written")

    duration = wav_duration(voice)
    total = frames_for(duration)
    words = [entry(*w, total) for w in raw]
    folder = voice.parent
    (folder / "tu_ngu.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ALIGN: {len(words)} words, {duration:.3f} s, {total} frames -> {folder / 'tu_ngu.json'}")

    beats_path = folder / "nhip_phim.json"
    if beats_path.exists():
        have = json.loads(beats_path.read_text(encoding="utf-8")).get("total_frames")
        note = "" if have == total else f"  WARNING: it says total_frames={have}, the voice needs {total}"
        print(f"ALIGN: kept existing nhip_phim.json{note}")
    else:
        beats = beats_template(folder.name, words, duration, total, args.mock_wav)
        beats_path.write_text(json.dumps(beats, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"ALIGN: wrote template nhip_phim.json with {len(beats['beats'])} beats")


if __name__ == "__main__":
    main()
