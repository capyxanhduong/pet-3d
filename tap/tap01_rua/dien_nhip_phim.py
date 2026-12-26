"""Fill nhip_phim.json (beats, graphics, sound cues) from the voice cues and the camera flight.

python tap/tap01_rua/dien_nhip_phim.py      run after canh_chinh.py, which writes the screen positions
"""
import json
from pathlib import Path

from moc_thoi_gian import TONG, moc

HERE = Path(__file__).resolve().parent
PIXEL = json.loads((HERE.parents[1] / "bo_nho_dem" / "tap01_toa_do.json").read_text(encoding="utf-8"))
f = lambda phrase, **k: moc(phrase, **k) - 1        # 0-based frames here


def bam_theo(vat, start, end, dx=0, dy=0):
    """Screen path that rides with an object, kept inside the picture."""
    return [[round(min(1010, max(70, PIXEL[vat][i][0] + dx)), 1), round(min(1190, max(230, PIXEL[vat][i][1] + dy)), 1)]
            for i in range(start, end)]


def ky_hieu(kind, start, length, vat="dau", dx=0, dy=-120, **k):
    return {"type": "bieu_tuong", "ky_hieu": kind, "start_frame": start, "end_frame": start + length,
            "duong_di": bam_theo(vat, start, start + length, dx, dy), **k}


def chu(text, start, end, vat, dx=0, dy=0, **k):
    return {"type": "chu_thich", "text": text, "start_frame": start, "end_frame": end,
            "duong_di": bam_theo(vat, start, end, dx, dy), **k}


BEATS = [  # (first words, last words, camera, acting, visible event)
    ("Mua một bé", "ở giữa", "goc_toan_canh, đẩy 0,8 s sà sát chậu rồi vòng trái sang phải", "Cào thành chậu, trượt xuống, chạy vòng quanh đảo dừa", "Chậu nhựa tí hon, rùa không quay nổi người"),
    ("Thả vào chưa", "không được", "Vòng cung ôm chậu, nâng góc nhìn vào lòng chậu", "Dựng người cào loạn xạ, trượt 5 lần", "Dấu chấm than bật cạnh đầu"),
    ("Đổi ngay sang", "vùng vẫy", "Bay lùi mở rộng đón bể hạ xuống", "Được nhấc lên quẫy chân, rơi tùm xuống nước", "Chậu trượt đi, bể kính hạ xuống, nước dâng"),
    ("Ban đầu thì", "khắp bể", "goc_can_mat_cat, lướt ngang theo đường bơi", "Bơi vòng khắp bể, đạp chân nhanh", "Gợn sóng và giọt nước bắn"),
    ("Nhưng chưa được", "đứng thở", "Áp sát mặt kính trước, vòng theo cú trượt", "Đạp chậm dần, bám kính rồi tụt xuống 3 lần", "Mắt lim dim, nhãn Thiếu chỗ nghỉ"),
    ("Rùa nước vẫn", "sức ngay", "Nâng theo cổ rùa lên mặt nước", "Ngẩng cổ há miệng thở dốc", "Đầu nhô khỏi mặt nước"),
    ("Thả vào một", "xỉn màu", "goc_cheo phải, bám lưng rùa lên dốc rồi vòng ra trước đầu", "Bò lên dốc, nằm bẹp, rụt cổ run rẩy", "Bãi nắng rơi vào bể, mai chuyển xám, 24°C"),
    ("Hóa ra ở", "cứng mai", "Vòng chậm quanh bãi", "Thò đầu ngó rồi rụt lại, run", "Mai xám xỉn"),
    ("Kẹp thêm chiếc", "thoải mái", "Ngước lên đón đèn, trượt theo chùm sáng, vòng ra góc sau", "Thò đầu, duỗi thẳng hai chân sau kiểu siêu nhân", "Đèn sáng, mai xanh lại, 26°C và 32°C"),
    ("Tiện tay thả", "nó ăn", "Vồng lên goc_tu_tren", "Thu chân, cúi nhìn thức ăn", "Năm viên cám rơi xuống bãi"),
    ("Nhưng lạ chưa", "không trôi", "Từ trên hạ dần sát đầu", "Ngoạm viên cám, lắc đầu mạnh, nhả ra", "Dấu ✖ cạnh đầu, viên cám văng ra"),
    ("Bởi vì rùa", "nuốt nổi", "Chúi theo cú nhảy xuống goc_can_mat_cat", "Ngoạm lại, xoay người nhảy tùm xuống nước, nuốt", "Bọt nước và vòng sóng"),
    ("Mọi thứ tưởng", "trong đó", "Lùi ra mặt cắt rộng khoe cả bể", "Bơi uể oải, ngoi đầu lắc lắc tránh mùi", "Ngày đêm chớp hai lần, nước chuyển xanh đục, sóng mùi"),
    ("Gắn ngay một", "nuốt nhầm", "Lướt sang trái đón máy lọc, rồi dọc đáy bể theo đá", "Quay xem đá rơi, chúi đầu hít thử đá", "Máy lọc gắn vào, 8 viên đá to rơi"),
    ("Dòng nước xoay", "trở lại", "Lùi mở rộng khi nước trong dần", "Bơi vòng vui vẻ", "Nước từ đục thành trong vắt"),
    ("Tưởng thế là", "trốn ra ngoài", "Vòng theo quỹ đạo leo, vượt mép bể cùng rùa", "Lén bò lên bãi, bám dây, đu qua mép, rơi bộp", "Phòng tối, đèn tắt, rùa ra ngoài"),
    ("Rùa nhìn chậm", "cực đỉnh", "Lướt theo rùa trên mặt tủ", "Bò thật nhanh vòng quanh chậu cây", "Rùa ở ngoài bể"),
    ("Lắp thêm tấm", "bịt kín", "Vòng lên mép trên đón nắp lưới", "Về lại bãi, ngước nhìn đèn", "Trời sáng, nắp lưới đậy, tia sáng xuyên lưới"),
    ("Thử leo một", "ngủ khò", "Bám cú leo rồi quay về bãi", "Đứng thẳng húc đầu vào lưới, rụt cổ, bò về, nhắm mắt", "Đầu cụng lưới ba lần, tim bay"),
    ("Và từ cái", "trong phòng", "Bay lùi chậm về goc_toan_canh", "Ngủ, thở nhẹ, duỗi chân", "Toàn cảnh khu nghỉ dưỡng hoàn chỉnh"),
]


def main():
    path = HERE / "nhip_phim.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    words = json.loads((HERE / "tu_ngu.json").read_text(encoding="utf-8"))
    beats = []
    for i, (a, b, goc, thu, bien) in enumerate(BEATS, 1):
        start = f(a)
        end = min(moc(b, lan=n, cuoi=True) - 1 for n in range(1, 4) if _co(b, n) and moc(b, lan=n) - 1 > start)
        beats.append({"id": i, "text": " ".join(w["word"] for w in words if start <= w["start_frame"] < end),
                      "start_frame": start, "end_frame": end, "goc_may": goc, "hanh_dong_thu": thu, "bien_co": bien})
    scratch, slip = f("Thả vào chưa đầy"), f("vì nước nông")
    data.update(
        beats=beats, pips=[], rewinds=[], bgm=None,
        emphasis=["chậu", "dừa", "loạn", "xạ", "kính", "sâu", "mỏi", "nhừ", "phổi", "kiệt", "sức", "nắng", "rụt", "xỉn", "UVB", "32",
                  "độ", "siêu", "lắc", "tùm", "đục", "ngầu", "rình", "lọc", "cuội", "to", "trốn", "đỉnh", "lưới", "khò", "nghỉ", "dưỡng"],
        callouts=[
            ky_hieu("cham_than", 14, 46, dx=70, dy=-95),
            ky_hieu("cham_than", slip, 60, dx=70, dy=-95),
            ky_hieu("cham_than", f("trơn tuột"), 34, dx=120, dy=-70),
            chu("Thiếu chỗ nghỉ", f("không có chỗ"), f("Rùa nước vẫn") + 8, "dau", dy=-230, kieu="chu_noi"),
            chu("24°C", f("co rụt") + 6, f("Hóa ra ở") + 4, "bai", dx=170, dy=-320, mau="#2F7FC4", kieu="the"),
            # side by side: water on the left, bank under the lamp on the right
            {"type": "chu_thich", "text": "26°C", "x": 260, "y": 1165, "start_frame": f("vừa ấm lên"), "end_frame": f("duỗi thẳng") + 12},
            {"type": "chu_thich", "text": "32°C · UVB", "x": 790, "y": 520, "start_frame": f("vừa ấm lên") + 6,
             "end_frame": f("duỗi thẳng") + 12},
            ky_hieu("trai_tim", f("phơi nắng cực"), 66, dy=-115),
            ky_hieu("dau_x", f("lắc đầu"), f("trôi") + 12 - f("lắc đầu"), dx=95, dy=-90),
            {"type": "thoi_gian", "text": "2 ngày sau", "huong": "toi", "start_frame": f("hai ngày sau") - 8,
             "end_frame": f("chuyển xanh đục") + 4},
            ky_hieu("song_mui", f("bốc mùi"), 78, vat="mat_nuoc", dx=-60, dy=-75),
            ky_hieu("song_mui", f("bốc mùi") + 8, 70, vat="mat_nuoc", dx=230, dy=-75),
            chu("Đá to hơn đầu", f("nhớ là phải"), f("nuốt nhầm") + 14, "day_be", dx=60, dy=165),
            {"type": "thoi_gian", "text": "Đêm đó", "huong": "toi", "dem": True, "start_frame": f("đêm hôm đó") - 4,
             "end_frame": f("bất ngờ") + 10},
            ky_hieu("cham_than", f("vọt qua"), 34, dx=85, dy=-95),
            ky_hieu("trai_tim", f("ngủ khò") + 6, 70, dy=-115),
        ],
    )
    cues = [("cao.wav", x, -15) for x in (20, 44, scratch + 20, scratch + 52, scratch + 80, slip + 10, slip + 40)]
    cues += [("bup.wav", 14, -16), ("vut.wav", 1, -18), ("vut.wav", f("Đổi ngay sang") + 6, -13), ("bich.wav", f("Đổi ngay sang") + 34, -8),
             ("tom.wav", f("vùng vẫy") - 8, -8), ("cao.wav", f("bám mãi") + 14, -19), ("cao.wav", f("vách kính") + 8, -19),
             ("vut.wav", f("Thả vào một bãi") + 2, -15), ("tom.wav", f("Thả vào một bãi") + 15, -13), ("bich.wav", f("Thả vào một bãi") + 20, -12),
             ("bup.wav", f("co rụt") + 6, -17), ("bich.wav", f("Kẹp thêm") + 20, -13), ("ting.wav", f("chiếu thẳng") + 4, -15),
             *[("bup.wav", f("thả mấy viên") + 10 + i * 8, -19) for i in range(5)], ("bup.wav", f("ngoạm vào") + 4, -14),
             ("vut.wav", f("lắc đầu"), -20), ("bup.wav", f("trôi") - 2, -15), ("vut.wav", f("nhảy tùm") + 2, -14), ("tom.wav", f("nhảy tùm") + 14, -5),
             ("vut.wav", f("hai ngày sau") - 6, -16), ("bich.wav", f("Gắn ngay một") + 22, -11),
             *[(("tom.wav"), f("rải thêm") + 14 + i * 7, -21) for i in range(8)], ("ting.wav", f("trong vắt") + 4, -17),
             ("vut.wav", f("đu vọt qua"), -12), ("bich.wav", f("ra ngoài") - 4, -6), ("cao.wav", f("Rùa nhìn chậm") + 20, -21),
             ("vut.wav", f("Lắp thêm") + 14, -15), ("bich.wav", f("Lắp thêm") + 46, -11), ("ting.wav", f("ánh đèn vẫn") + 4, -18),
             *[("bich.wav", f("hết lối") - 11 + i * 9, -16) for i in range(3)], ("bup.wav", f("ngủ khò") + 6, -20)]
    data["sfx"] = [{"file": n, "frame": fr, "gain_db": g} for n, fr, g in sorted(cues, key=lambda c: c[1])]
    assert data["total_frames"] == TONG
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    gaps = [(a["id"], b["start_frame"] - a["end_frame"]) for a, b in zip(beats, beats[1:])]
    print(f"NHIP: {len(beats)} beats, {len(data['callouts'])} callouts, {len(data['sfx'])} sfx, gaps {gaps}")


def _co(phrase, n):
    try:
        moc(phrase, lan=n)
        return True
    except KeyError:
        return False


if __name__ == "__main__":
    main()
