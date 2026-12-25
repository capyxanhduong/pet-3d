"""Runs inside .venv-asr, called by dong_bo_giong.py: raw 16 kHz float32 file -> JSON word list on the last line."""
import json
import os
import sys
from pathlib import Path

# cuBLAS / cuDNN come from pip (nvidia-*-cu12); ctranslate2 looks for them on PATH
for folder in (Path(sys.prefix) / "Lib" / "site-packages" / "nvidia").glob("*/bin"):
    os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"

import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

raw, model_name, language, device = sys.argv[1:]
model = WhisperModel(model_name, device=device, compute_type="float16" if device == "cuda" else "int8")
segments, _ = model.transcribe(np.fromfile(raw, np.float32), language=language, word_timestamps=True, vad_filter=True)
words = [(w.word.strip(), float(w.start), float(w.end)) for s in segments for w in s.words if w.word.strip()]
print("WORDS " + json.dumps(words))     # ASCII, so the console code page does not matter
sys.stdout.flush()
