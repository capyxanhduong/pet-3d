"""Fill nhip_phim.json (beats, graphics, sound cues) from the voice cues and the camera flight.

python tap/tap01_rua/dien_nhip_phim.py      run after canh_chinh.py, which writes the screen positions
"""
import json
from pathlib import Path

from moc_thoi_gian import CANH, TONG, moc

HERE = Path(__file__).resolve().parent
PIXEL = json.loads((HERE.parents[1] / "bo_nho_dem" / "tap01_toa_do.json").read_text(encoding="utf-8"))
f = lambda phrase, **k: moc(phrase, **k) - 1        # 0-based frames here


def bam_theo(vat, start, end, dx=0, dy=0):
    """Screen path that rides with an object, kept inside the picture."""
    return [[round(min(1010, max(70, PIXEL[vat][i][0] + dx)), 1), round(min(1190, max(230, PIXEL[vat][i][1] + dy)), 1)]
            for i in range(start, end)]


def ky_hieu(kind, start, length, vat="duc", dx=0, dy=-120, **k):
    return {"type": "bieu_tuong", "ky_hieu": kind, "start_frame": start, "end_frame": start + length,
            "duong_di": bam_theo(vat, start, start + length, dx, dy), **k}


def chu(text, start, end, vat, dx=0, dy=0, **k):
    return {"type": "chu_thich", "text": text, "start_frame": start, "end_frame": end,
            "duong_di": bam_theo(vat, start, end, dx, dy), **k}


BEATS = [  # (first words, last words, camera, acting, visible event)
    ("Bạn mua một", "cái lavabo", "Cận từ trên xuống, bật nhẹ ra", "Chạm nước ngay khung 1, mắt mở to, xoay bên nào cũng cụng thành", "Nước bắn tung, dấu chấm than, chậu chật ních"),
    ("xả nước ngập", "nó chơi", "Hạ dần, vòng theo cú xoay", "Bị nước xối trúng mai, quay tít một vòng rồi nổi lên bơi", "Vòi xả mạnh, nước dâng đầy chậu"),
    ("Mới đầu nó", "vui vẻ", "Vòng cung ngược chiều bơi", "Bơi ba vòng tung tăng", "Quay đủ ba vòng quanh chậu"),
    ("Nhưng chỉ vài", "chán ngắt", "Đẩy gần dần", "Bơi chậm, mắt lim dim", "Mí mắt sụp xuống"),
    ("bơi hai sải", "quá nhỏ", "Cận góc phải thành sứ", "Đạp hai sải, cụng đầu hai lần, đạp tại chỗ", "Đầu dội lại, dấu chấm than"),
    ("Bạn đổi ngay", "kính lớn 1m2", "Cắt sang goc_toan_canh, đẩy tới", "Được bàn tay đặt xuống, đạp chân, chạm đáy", "Bàn tay thả rùa vào bể 1,2 m, nước bắn"),
    ("đổ nước sâu", "chiều dài mai", "Hạ xuống ngang mực nước", "Bò rồi nổi dần theo nước", "Mực nước dâng gấp bốn lần"),
    ("để lỡ có", "lại được", "goc_can_mat_cat, bám sát thân", "Lật ngửa, quẫy chân, tự xoay lại", "Bụng vàng ngửa lên rồi úp xuống"),
    ("Vậy là có bể", "bể bơi", "Lùi mở rộng", "Bơi vòng thoải mái", "Khoảng nước rộng quanh rùa"),
    ("Nhưng vừa phóng", "mỏi nhừ", "goc_cheo gần, đuổi theo", "Phóng một vòng rồi đạp chậm hẳn", "Tốc độ bơi tụt, mắt lim dim"),
    ("bám mãi vào", "tuột xuống", "Áp sát mặt kính trước", "Áp bụng vào kính, trượt ba nấc", "Rùa tuột dọc mặt kính"),
    ("Rùa nước vẫn", "sức ngay", "Nâng lên mặt nước, vòng quanh đầu", "Ngoi đầu há miệng thở dốc", "Đầu nhô khỏi mặt nước, nhãn Thở bằng phổi, dấu x"),
    ("Bạn xây vào", "chống trượt", "Lùi ra 3/4 phải", "Bơi vòng ra rồi trèo dốc", "Đảo đá rơi vào góc phải"),
    ("kẹp thêm đèn", "đèn UVB", "Nâng theo hai chụp đèn", "Bò lên mặt đảo, ngước nhìn đèn", "Đèn đỏ rồi đèn trắng kẹp vào, bật sáng"),
    ("Vừa ấm lên", "khoan khoái", "Hạ sát ngang mặt đảo", "Duỗi thẳng hai chân sau, đung đưa cổ", "Tư thế siêu nhân giữa hai chùm sáng"),
    ("Thế là có chỗ", "chỗ nghỉ", "Lượn ngang thân rùa", "Nhịp chân sau, lắc cổ", "Mắt lim dim trong nắng"),
    ("Nhưng rùa ăn", "lần cá", "Chúi theo cú nhảy", "Nhảy xuống nước, đớp hai viên, thải phân", "Thức ăn và chất thải chìm xuống"),
    ("Hai ngày sau", "bốc mùi", "goc_can_mat_cat lùi rồi tiến", "Bơi uể oải, ngoi đầu lắc tránh mùi", "Ngày đêm chớp hai lần, nước chuyển xanh đục"),
    ("Bạn lắp bộ lọc", "tạo dòng", "goc_cheo trái, thấy kệ bể xếp chồng phía sau", "Bơi né ra xem", "Máy lọc gắn vào, tia nước chảy liên tục"),
    ("rải thêm đá", "nuốt nhầm", "Lướt thấp dọc hàng đá", "Quay nhìn đá rơi, chúi đầu hít thử", "Chín viên đá to rơi, đầu nhỏ hơn đá"),
    ("Vậy là có nước", "nước sạch", "Lùi mở rộng", "Bơi vòng khoan khoái", "Nước trong vắt trở lại"),
    ("Thấy nó nằm", "hơi buồn", "Nhìn chếch xuống đáy bể", "Lặn xuống đáy, gục đầu, lắc nhẹ", "Một mình giữa hàng đá"),
    ("bạn mua thêm", "làm bạn", "Lùi ra đón cú thả", "Bàn tay thả rùa cái, rùa đực giật mình quay lại", "Con thứ hai xuất hiện, nước bắn"),
    ("Vừa chạm mặt", "rùa cái", "Lao vào giữa hai cái đầu", "Rùa cái né sang, rùa đực bơi chặn", "Hai mũi đối nhau"),
    ("duỗi hai chân trước", "đối phương", "Siêu cận, vòng nhẹ", "Rùa đực duỗi thẳng tay, rung móng sát mặt", "Móng dài rung bần bật"),
    ("Trông cứ như", "tay chào", "Vòng sang bên kia", "Rùa cái rụt cổ, chớp mắt", "Rùa cái chớp mắt liên tục"),
    ("Thật ra đó", "rùa đực", "Vòng ngược lại, tiến gần", "Rung móng nhịp dồn, lắc lư", "Trái tim bay lên"),
    ("Tưởng hai đứa", "phơi nắng", "goc_cheo, bám theo dốc", "Rùa cái trèo trước, rùa đực bám đuôi", "Cả hai rời mặt nước"),
    ("một con cứ", "nằm đè lên", "Tiến sát mặt đảo", "Rùa đực trèo lên lưng rùa cái", "Hai cái mai chồng lên nhau"),
    ("Trông thì dễ", "đối thủ", "Vòng cung quanh cặp rùa", "Con trên vươn cổ, con dưới ngọ nguậy", "Nhãn Tranh nắng, dấu x"),
    ("Còn bên dưới", "cắn đuôi", "Ghé sát con bên dưới", "Con dưới rụt cổ, con trên cúi đớp", "Mai con dưới xỉn màu"),
    ("Bạn dựng thêm", "góc riêng", "Vút lên cao, nhìn chếch xuống", "Rùa đực nhảy xuống, bơi sang đảo trái", "Đảo thứ hai và khúc lũa rơi vào"),
    ("Thế là hòa", "hòa bình", "goc_tu_tren nghiêng, trôi nhẹ", "Mỗi con duỗi chân trên đảo riêng", "Hai đảo, hai chùm sáng"),
    ("Vài tuần sau", "bỏ ăn", "Cắt sang thấp, chiều tà", "Rùa cái bơi qua lại, quay mặt khỏi thức ăn", "Trời hoàng hôn, thức ăn còn nguyên"),
    ("bơi đập kính", "điên cuồng", "Lướt ngang theo mặt kính", "Lao dọc kính, húc liên tục", "Dấu chấm than"),
    ("rồi trèo lên", "cứng ngắt", "Bám theo lên đảo", "Trèo dốc, cào hai chân sau", "Trời sáng dần, chân cào trên đá"),
    ("Bạn tưởng nó", "đòi trốn", "Cận thấp sau chân", "Cào dồn, ngoái đầu lại", "Thân rung theo nhịp cào"),
    ("Không phải đâu", "hố đẻ", "Vòng ra mặt rồi trở lại chân", "Lắc đầu, há miệng rặn, cào tiếp", "Nhãn Tìm đất đẻ trứng"),
    ("Nếu không có", "nguy hiểm", "Tiến chậm lên mặt", "Hoảng loạn, mắt mở to, cào dồn dập", "Vòng đứt nét nhấp nháy trên mai, dấu chấm than"),
    ("Bạn lắp ngay", "mép đảo", "Lùi ra 3/4", "Quay lại ngó khay", "Khay cát trượt khớp khít cạnh đảo, nhãn Sâu 20 cm"),
    ("che nhẹ cho", "làm phiền", "Lùi dần ra xa", "Vươn cổ nhìn quanh", "Mái che hạ xuống"),
    ("Rùa cái lập", "tròn vo", "goc_can_mat_cat tại khay", "Lùi vào cát, hai chân sau đào", "Hố sâu dần qua mặt cắt, cát bắn"),
    ("đẻ từng quả", "trắng nhỏ", "Áp sát miệng hố", "Rặn từng nhịp", "Năm quả trứng rơi từng quả"),
    ("rồi cẩn thận", "phẳng lì", "Lùi nhẹ, vòng trái", "Gạt cát, vỗ phẳng", "Hố lấp đầy, mặt cát phẳng"),
    ("Vậy là có ổ", "ổ trứng", "Nâng nhẹ", "Vươn cổ ngoái nhìn", "Khay cát phẳng dưới mái che"),
    ("Còn anh rùa", "trêu tiếp", "Lùi ra cả bể", "Rùa đực nhảy xuống, bơi qua bơi lại dò xét", "Nước bắn bên trái"),
    ("nên bạn tạm", "riêng ra", "Lướt phải theo vách", "Rùa đực húc vào lưới, đạp tại chỗ", "Vách lưới trượt xuống chia đôi bể"),
    ("cho cô vợ", "thêm canxi", "Tiến vào đảo phải", "Rùa cái vươn cổ gặm mai mực", "Mai mực trắng rơi xuống cạnh rùa"),
    ("Vài hôm sau", "trong veo", "Cắt sang cận, vòng quanh rùa cái", "Ngẩng cổ, duỗi hai chân sau", "Trời sáng, nước trong"),
    ("Từ một cái", "trong phòng", "Bay lùi về goc_toan_canh", "Hai con duỗi chân phơi nắng", "Toàn cảnh khu nghỉ dưỡng hoàn chỉnh"),
    ("Vậy mà hồi", "hồi đầu", "Cắt về lavabo, bay vào đúng khung mở đầu", "Bàn tay thả rùa đực trở lại đúng chỗ ở khung 1", "Rùa chạm nước, nối thẳng vào cú bắn nước mở đầu"),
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
    data.update(
        canh=[[a - 1, z] for a, z in CANH], beats=beats, pips=[], rewinds=[], bgm=None,
        emphasis=["lavabo", "chán", "cụng", "1m2", "lật", "ngửa", "mỏi", "nhừ", "phổi", "kiệt", "sức", "32", "độ", "UVB", "duỗi", "đục", "ngầu",
                  "mùi", "lọc", "to", "đầu", "chặn", "rung", "móng", "múa", "tán", "tỉnh", "đè", "sai", "cắn", "lũa", "hòa", "bình", "đập", "cào",
                  "trứng", "20", "phân", "cát", "phẳng", "vách", "lưới", "canxi", "nghỉ", "dưỡng"],
        callouts=[
            ky_hieu("cham_than", 26, 34, dx=10, dy=-235),
            *[ky_hieu("dau_tich", f(p) + 6, 46, vat=v, dy=-250, co=84) for p, v in (
                ("Vậy là có bể", "duc"), ("Thế là có chỗ", "duc"), ("Vậy là có nước", "duc"), ("Vậy là có ổ", "cai"))],
            {"type": "bieu_tuong", "ky_hieu": "dau_tich", "x": 540, "y": 420, "co": 84, "start_frame": f("Thế là hòa") + 6, "end_frame": f("Vài tuần sau") - 2},
            *[ky_hieu("tia_hanh_dong", t, 16, vat="chan_cao", dx=-70, dy=-40, goc_do=-60) for t in range(f("dùng hai chân sau cào") + 14, f("Bạn tưởng nó") + 20, 24)],
            *[ky_hieu("tia_hanh_dong", t, 16, vat="chan_cao", dx=-70, dy=-40, goc_do=-60) for t in range(f("mang trứng"), f("Nếu không có") - 16, 26)],
            ky_hieu("vong_dut_net", f("Nếu không có") + 6, f("Bạn lắp ngay") - f("Nếu không có") - 10, vat="mai_cai", dy=0, co=330),
            ky_hieu("cham_than", f("Nếu không có") + 14, f("Bạn lắp ngay") - f("Nếu không có") - 20, vat="mai_cai", dx=0, dy=-215, mau="#EF4444"),
            ky_hieu("cham_than", f("cụng đầu"), 48, dx=10, dy=-235),
            chu("1,2 m", f("Bạn đổi ngay") + 16, f("đổ nước sâu") + 6, "canh_tren", dx=270, dy=-75),
            chu("Thở bằng phổi", f("bằng phổi") - 4, f("kiệt sức"), "duc", dy=-240, kieu="chu_noi"),
            ky_hieu("dau_x", f("kiệt sức"), 34, dx=120, dy=-120, co=60),
            chu("32°C", f("đèn sưởi") + 4, f("Vừa ấm lên") + 18, "den_nong", dx=-190, dy=10),
            chu("UVB", f("đèn UVB") + 10, f("Vừa ấm lên") + 18, "den_uvb", dx=190, dy=10, mau="#2F7FC4"),
            {"type": "thoi_gian", "text": "2 ngày sau", "huong": "toi", "start_frame": f("Hai ngày sau") - 8, "end_frame": f("nước chuyển xanh") + 26},
            ky_hieu("song_mui", f("bốc mùi") - 4, 34, vat="mat_nuoc", dx=60, dy=-80),
            ky_hieu("song_mui", f("bốc mùi"), 30, vat="mat_nuoc", dx=330, dy=-80),
            chu("To hơn đầu", f("to hơn đầu") - 4, f("Vậy là có nước") + 4, "da", dy=150),
            ky_hieu("trai_tim", f("điệu múa"), 66, dy=-190),
            chu("Tranh nắng", f("nhưng sai rồi"), f("Đó là cách") + 62, "bai", dx=-60, dy=-690),
            ky_hieu("dau_x", f("nhưng sai rồi") + 4, 54, vat="bai", dx=140, dy=-690, co=60),
            {"type": "thoi_gian", "text": "Vài tuần sau", "huong": "toi", "start_frame": f("Vài tuần sau"), "end_frame": f("bỗng bỏ ăn") - 4},
            ky_hieu("cham_than", f("điên cuồng") - 8, 36, vat="cai", dx=60, dy=-160),
            chu("Tìm đất đẻ trứng", f("mang trứng"), f("Nếu không có") + 10, "bai", dy=-440),
            ky_hieu("cham_than", f("Không phải đâu"), 40, vat="cai", dx=70, dy=-170),
            chu("Sâu 20 cm", f("sâu 20 phân") - 2, f("che nhẹ cho") + 12, "cat", dx=110, dy=-110),
            {"type": "thoi_gian", "text": "Vài hôm sau", "huong": "toi", "start_frame": f("Vài hôm sau"), "end_frame": f("lên đảo", lan=3) + 24},
            ky_hieu("trai_tim", f("duỗi chân phơi") + 10, 60, vat="cai", dy=-200),
        ],
    )
    drop = f("Bạn đổi ngay")
    eggs = [f("đẻ từng quả") + 3 + i * 8 for i in range(5)]
    cues = [("tom.wav", 0, -4), ("bich.wav", 25, -10), ("cao.wav", 32, -19), ("bich.wav", 57, -12),
            ("nuoc_xoi.wav", f("xả nước"), -13), ("tom.wav", f("xả nước") + 1, -13), ("bich.wav", f("cụng đầu"), -9), ("bich.wav", f("đụng thành sứ") + 17, -13),
            ("vut.wav", drop, -15), ("tom.wav", drop + 9, -11), ("tom.wav", f("đổ nước sâu") + 2, -13), ("vut.wav", f("lật ngửa") - 4, -16),
            ("cao.wav", f("bám mãi") + 14, -18), ("cao.wav", f("trượt tuột"), -18),
            ("vut.wav", f("Bạn xây vào") + 4, -15), ("bich.wav", f("Bạn xây vào") + 20, -11), ("bich.wav", f("kẹp thêm") + 6, -14),
            ("ting.wav", f("kẹp thêm") + 18, -17), ("bich.wav", f("đèn UVB"), -14), ("ting.wav", f("đèn UVB") + 12, -17),
            ("tom.wav", f("Nhưng rùa ăn") + 13, -9), ("bup.wav", f("Nhưng rùa ăn") + 26, -16), ("bup.wav", f("Nhưng rùa ăn") + 38, -16),
            ("vut.wav", f("Hai ngày sau") - 6, -16), ("bich.wav", f("Bạn lắp bộ lọc") + 22, -11),
            *[("tom.wav", f("rải thêm đá") + 14 + i * 5, -21) for i in range(0, 9, 2)], ("ting.wav", f("Vậy là có nước") + 4, -18),
            ("vut.wav", f("thả vào làm") - 6, -15), ("tom.wav", f("thả vào làm") + 3, -7), ("bup.wav", f("bơi chặn trước") + 8, -17),
            ("bup.wav", f("điệu múa"), -18), ("bup.wav", f("nằm đè lên") + 2, -14), ("bup.wav", f("nhưng sai rồi"), -17), ("bup.wav", f("cắn đuôi") + 1, -15),
            ("vut.wav", f("Bạn dựng thêm") + 8, -15), ("tom.wav", f("Bạn dựng thêm") + 20, -11), ("bich.wav", f("Bạn dựng thêm") + 25, -11),
            ("bich.wav", f("kèm khúc lũa") + 18, -11), ("vut.wav", f("Vài tuần sau"), -16),
            *[("bich.wav", f("bơi đập kính") + 4 + i * 13, -17) for i in range(3)],
            *[("cao.wav", f("dùng hai chân sau cào") + 8 + i * 20, -17) for i in range(4)], ("cao.wav", f("Không phải đâu") + 34, -19),
            ("cao.wav", f("Nếu không có") + 8, -20), ("cao.wav", f("Nếu không có") + 40, -20),
            ("vut.wav", f("Bạn lắp ngay") + 10, -15), ("bich.wav", f("Bạn lắp ngay") + 26, -9), ("bich.wav", f("che nhẹ") + 16, -14),
            *[("cao.wav", f("sau đào một") + 6 + i * 15, -18) for i in range(3)], *[("bup.wav", t, -16) for t in eggs],
            ("cao.wav", f("rồi cẩn thận") + 4, -19), ("ting.wav", f("Vậy là có ổ") + 4, -18), ("tom.wav", f("Còn anh rùa") + 4, -13),
            ("vut.wav", f("thả vách ngăn"), -14), ("bich.wav", f("thả vách ngăn") + 22, -12), ("bup.wav", f("và bồi bổ") + 12, -15),
            ("vut.wav", f("Vài hôm sau"), -16), ("ting.wav", f("duỗi chân phơi") + 10, -19), ("vut.wav", f("Từ một cái") + 10, -20),
            ("vut.wav", TONG - 12, -13)]
    data["sfx"] = [{"file": n, "frame": fr, "gain_db": g} for n, fr, g in sorted(cues, key=lambda c: c[1])]
    assert data["total_frames"] == TONG
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    gaps = [(a["id"], b["start_frame"] - a["end_frame"]) for a, b in zip(beats, beats[1:])]
    print(f"NHIP: {len(beats)} beats (longest {max(b["end_frame"] - b["start_frame"] for b in beats)} f), {len(data['callouts'])} callouts, {len(data['sfx'])} sfx, gaps {gaps}")


def _co(phrase, n):
    try:
        moc(phrase, lan=n)
        return True
    except KeyError:
        return False


if __name__ == "__main__":
    main()
