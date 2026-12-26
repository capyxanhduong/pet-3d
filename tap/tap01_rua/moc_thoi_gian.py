"""Voice cues of this episode: moc("rùa lập tức") -> Blender frame where that phrase starts."""
import json
import math
import re
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS = json.loads((HERE / "tu_ngu.json").read_text(encoding="utf-8"))
with wave.open(str(HERE / "giong_doc.wav")) as _w:
    TONG = math.ceil(_w.getnframes() / _w.getframerate() * 30 - 1e-6)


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


M = {k: moc(v) for k, v in {
    "xa_nuoc": "xả nước ngập", "moi_dau": "Mới đầu nó", "nhung_chi": "Nhưng chỉ vài", "hai_sai": "bơi hai sải", "cung": "cụng đầu",
    "dung_thanh": "đụng thành sứ", "doi_be": "Bạn đổi ngay", "do_nuoc": "đổ nước sâu", "gap_doi": "gấp đôi chiều", "lat_ngua": "lật ngửa",
    "xoay_nguoi": "xoay người lại", "co_be_boi": "Vậy là có bể", "vua_phong": "Nhưng vừa phóng", "moi_nhu": "mỏi nhừ", "bam_mai": "bám mãi vào",
    "truot_tuot": "trượt tuột xuống", "rua_nuoc": "Rùa nước vẫn", "bang_phoi": "bằng phổi", "kiet_suc": "kiệt sức", "xay_dao": "Bạn xây vào",
    "co_doc_nham": "có dốc nhám", "kep_den": "kẹp thêm đèn", "den_uvb": "đèn UVB", "am_len": "Vừa ấm lên", "duoi_thang": "duỗi thẳng cả",
    "the_la_nghi": "Thế là có chỗ", "rua_an": "Nhưng rùa ăn", "thai_ban": "thải bẩn gấp", "hai_ngay": "Hai ngày sau", "nuoc_duc": "nước chuyển xanh",
    "boc_mui": "bốc mùi", "lap_loc": "Bạn lắp bộ lọc", "tao_dong": "tạo dòng", "rai_da": "rải thêm đá", "to_hon": "to hơn đầu", "nuoc_sach": "Vậy là có nước",
    "thay_no": "Thấy nó nằm", "mua_them": "bạn mua thêm", "tha_cai": "thả vào làm", "cham_mat": "Vừa chạm mặt", "chan_truoc": "bơi chặn trước",
    "duoi_tay": "duỗi hai chân trước", "rung_mong": "rung bộ móng", "trong_nhu": "Trông cứ như", "that_ra": "Thật ra đó", "tuong_hai": "Tưởng hai đứa",
    "len_dao": "lên đảo phơi nắng", "treo_tot": "trèo tót lên", "nam_de": "nằm đè lên", "sai_roi": "nhưng sai rồi", "con_duoi": "Còn bên dưới",
    "can_duoi": "cắn đuôi", "dung_dao2": "Bạn dựng thêm", "khuc_lua": "kèm khúc lũa", "goc_rieng": "mỗi đứa có", "hoa_binh": "Thế là hòa",
    "vai_tuan": "Vài tuần sau", "bo_an": "bỗng bỏ ăn", "dap_kinh": "bơi đập kính", "treo_dao": "rồi trèo lên", "cao_da": "dùng hai chân sau cào",
    "ban_tuong": "Bạn tưởng nó", "khong_phai": "Không phải đâu", "mang_trung": "mang trứng", "tim_dat": "tìm đất mềm", "neu_khong": "Nếu không có",
    "lap_khay": "Bạn lắp ngay", "sau_20": "sâu 20 phân", "che_nhe": "che nhẹ cho", "lui_ra": "rồi lui ra", "rua_cai_bo": "Rùa cái lập tức",
    "dao_ho": "dùng hai chân sau đào", "de_tung": "đẻ từng quả", "lap_cat": "rồi cẩn thận", "o_trung": "Vậy là có ổ", "anh_rua": "Còn anh rùa",
    "dinh_treu": "định trêu", "tha_vach": "thả vách ngăn", "tach_rieng": "tách riêng", "boi_bo": "và bồi bổ", "vai_hom": "Vài hôm sau",
    "duoi_cuoi": "duỗi chân phơi", "tu_mot": "Từ một cái", "vay_ma": "Vậy mà hồi"}.items()}

# the 18 shots of the shotlist, as (first, last) frames
_DAU = [1, M["moi_dau"], M["nhung_chi"], M["doi_be"], M["vua_phong"], M["xay_dao"], M["rua_an"], M["lap_loc"], M["thay_no"], M["cham_mat"],
        M["tuong_hai"], M["dung_dao2"], M["vai_tuan"], M["ban_tuong"], M["lap_khay"], M["rua_cai_bo"], M["anh_rua"], M["vai_hom"]]
CANH = [(a, z - 1) for a, z in zip(_DAU, [*_DAU[1:], TONG + 1])]
