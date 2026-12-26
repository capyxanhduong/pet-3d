"""Voice cues of this episode: moc("rùa lập tức") -> Blender frame where that phrase starts."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS = json.loads((HERE / "tu_ngu.json").read_text(encoding="utf-8"))
TONG = json.loads((HERE / "nhip_phim.json").read_text(encoding="utf-8"))["total_frames"]


def _sach(text):
    return re.sub(r"[.,!?…:;]", "", text.lower()).split()


_CHU = [_sach(w["word"])[0] for w in WORDS]


def moc(cum_tu, lan=1, cuoi=False):
    """Frame (1-based) of the lan-th occurrence of a phrase; cuoi=True gives where it ends."""
    want = _sach(cum_tu)
    hits = [i for i in range(len(_CHU) - len(want) + 1) if _CHU[i:i + len(want)] == want]
    if len(hits) < lan:
        raise KeyError(f"'{cum_tu}' is not in tu_ngu.json ({len(hits)} matches)")
    i = hits[lan - 1]
    return (WORDS[i + len(want) - 1]["end_frame"] if cuoi else WORDS[i]["start_frame"]) + 1
