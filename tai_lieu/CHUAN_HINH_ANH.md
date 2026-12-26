# Style Bible — Dương Zoo

Thông số do chủ kênh cung cấp. Mục ghi **(code)** đã được hiện thực trong `loi/`; mục khác là quy chuẩn chờ dựng.

## 1. Nét và shader (code: `loi/vien_muc.py`, `loi/vat_lieu_toon.py`)
- `BLENDER_EEVEE`, view transform `Standard`, `look None`, `use_dof=False`.
- **Nét:** Grease Pencil Line Art, mực đen ấm `#1C1917`, dày đều **2–3 px** trên khung 1080×1920 ở mọi khoảng cách. `bat_line_art(scene, do_day=2.5, goc_nep=130)` vẽ viền ngoài, cạnh gấp, đường giao nhau và ranh giới màu. Hai phòng gọi sẵn với `3.0`. Bản nháp nhỏ được giữ tối thiểu 1,3 px. Nét nhạt dần về phía tường sau và dịu theo phòng khi về đêm.
- `skip_outline(obj)`: không có nét riêng. Kính, nước, nhựa trong, bóng, hình dán phẳng bị loại hẳn khỏi Line Art; khối đục (cát, mắt) vẫn che nét phía sau. `net_giao(obj)`: tường, sàn, thảm.
- Viền Solidify (`add_outline`) chỉ còn cho cảnh không bật Line Art (Test #1, Test #2). Một cảnh không dùng lẫn hai kiểu.
- **Toon 2 bước:** tối `(0.82, 0.81, 0.85)` hơi mát, sáng giữ đúng 100% mã màu; rìa mềm nhẹ. Không thêm bậc tối.
- **Nắng:** `sun` rọi chéo từ phía cửa sổ sau bên trái, bóng mềm 10°, tối khoảng 18%. `den_truoc` không đổ bóng, giữ mặt hướng về máy quay luôn sáng. Thú và đồ đạc có bóng; tường, cửa, khung cửa sổ, kính thì không. `vet_nang` là vệt nắng trên sàn, tắt về đêm.
- Kính: trong suốt, vệt chéo trắng `alpha 0.18`. Nước: `toon_water()` (`#4FA3B5`, alpha 0.55).

| Vật liệu | Dùng cho |
|---|---|
| `toon_wood(base, grain, scale, strength, van=(dài, rộng))` | Gỗ vân sóng dọc trục X của vật; `van` thêm mạch ván sàn. Mặc định `#E4C69E` / `#C9A274` |
| `toon_gach(base, ron, co_gach=0.45)` | Sàn gạch vuông kem sáng, ron mảnh |
| `toon_luoi_chuong(mau, alpha, o_luoi, mat_phang="XZ")` | Lưới chuồng nhìn xuyên, đặt trên một mặt phẳng rồi `skip_outline` |

## 2. Bảng màu theo bối cảnh
| Bối cảnh | Tường / nền | Gỗ / phụ | Sàn / đất |
|---|---|---|---|
| Phòng ấm cũ (Test #1, #2) | `#E8D8B8` | `#7D5032` | `#C37542` |
| Phòng sáng | `#CBE2E1` | `#D1B5AC` | `#D8E2DC` |
| Ngoại cảnh | `#A6D6DA` | `#718943` | `#345565` |

> Phòng ấm cũ nằm trong `loi/boi_canh_phong_cu.py`, đóng băng.

**Phòng Sáng Pastel** (`loi/boi_canh_hai_phong.py`)

| Chỗ | Màu |
|---|---|
| Sàn | gỗ mật ong `#E4C69E` / `#C89E6F`, hoặc gạch `#EFEAE0` (`kieu_san="gach"`) |
| Tường phòng khách | xanh bạc hà `#C7DCCB`, mảng nhấn cam đất `#D4956E` sau sofa |
| Tường phòng ngủ | xanh dương khói `#B5CBE0` |
| Ốp chân tường, khung cửa | trắng `#F5F3EE` |
| Cửa, tay nắm | xanh cổ vịt `#226F7D`, vàng `#E8C77A` |
| Gối | `#E2BE5B`, `#F5F1E6`, `#6C9A6E` |
| Nẹp mặt cắt, nền ngoài nhà | xám ghi `#9B9994`, kem sáng `#EDE9E0` |
| Khung chắn | carton `#C99E67`, ô nhựa trong ở `z = 0.08..0.48 m` ngang mắt mèo |

Mực `#1C1917` (cấm `#000000`). Khung bể và khung sắt của kệ `#2A272E`.

**Phòng Nuôi Thú V2** (`loi/boi_canh_phong.py`), bố cục tối giản: kệ 2 tầng trên thảm `#D9A183`; cây lớn bên trái; tường sọc trơn `y = 2.10` có đồng hồ; cửa sổ 2 cánh lệch phải nhìn ra vườn. Kệ bể và bể cá ở hai bên, ngoài góc toàn cảnh. Nền nhạt dần theo chiều sâu (`SUONG_XA = 0.34`). Bể chính `1.20 × 0.52 × 0.48 m`.

| Buổi | Trời | Phòng |
|---|---|---|
| `day` | `#A6D6DA`, mây trắng | màu gốc |
| `dusk` | `#E89B72` | ngả ấm |
| `night` | `#1F2A44`, trăng, sao | tối xanh; bể cá giữ nguyên màu và hắt sáng |

## 3. Camera (code: `loi/may_quay.py`)
- Theo luật camera linh hoạt bên dưới. `move_to` / `move_smooth` để lia mượt, `cut_to` để cắt có chủ đích.
- Lens 45 mm, `shift_y -0.05`. Vùng an toàn: trừ 20% trên và 30% dưới.

### Luật đạo diễn (cứng)
- **Mute-Test (tắt tiếng vẫn hiểu):** mỗi beat 3–4 giây trong `nhip_phim.json` phải có diễn xuất nhân quả của thú (`hanh_dong_thu`) và một thay đổi thị giác cụ thể (`bien_co`), kèm `goc_may`. Cấm để thú nằm im quá **2 giây** (60 khung) rồi dùng phụ đề hay nhãn chữ kể hộ hình.
- **Camera linh hoạt:** chọn theo nội dung tập — One-Take lia mượt (kiểu Hamster / Hải ly) hoặc cắt có chủ đích sang cận mặt cắt / trên xuống / POV (kiểu Rắn / Thỏ). Hook đẩy vào `0.6–0.8 s`. Không teleport nhân vật trước ống kính. Luôn ưu tiên 6 preset.
- **PiP 3D là tùy chọn:** ưu tiên lia/cắt thẳng vào mặt cắt 3D trong bể chính (nền đất, mực nước, hang trú). Chỉ bật PiP khi cần giải thích thứ **ngoài bể** không quay trực tiếp được (môi trường tự nhiên, mặt cắt giải phẫu, sơ đồ cơ chế). **Cấm** dùng PiP quay lặp lại cảnh đang diễn ra trong bể bên dưới. Nền PiP: sơ đồ / giải phẫu dùng nền studio sáng phẳng, môi trường tự nhiên dựng đúng cảnh của nó; không dùng mặt tủ trong phòng.
- **Đồ họa 2D:** chỉ 3 dạng gọn `thoi_gian`, `chu_thich`, `bieu_tuong`. Tuyệt đối không dán thanh nút bấm web đỏ/xanh to giữa màn hình.

| Preset (`loi/may_quay.py`) | Dùng khi |
|---|---|
| `goc_toan_canh(bounds)` | Chính diện toàn bể và tường phía trên |
| `goc_cheo(bounds, ben="phai"/"trai", gan=False)` | Thú leo, cào, tương tác với thành bể |
| `goc_can_thu(vi_tri_thu, co_thu, azimuth, elevation, ty_le_ngang=0.40)` | Nhịp diễn xuất chính: thú chiếm **35–48%** bề ngang |
| `goc_can_mat_cat(bounds, x=0.0, z_le=0.0)` | Ăn, uống, đào nền, mặt cắt nước |
| `goc_tu_tren(bounds, x=0.0)` | Soi lưng/mai, nền lót, mực nước |
| `goc_nhin_thu(vi_tri_mat, nhin_ve, tu_frame, den_frame)` | POV từ mắt thú; chỉ dùng với `cut_to()`; mắt đặt ngay tại đầu thú |

## 4. Remotion 2D (code: `do_hoa_2d/`, khung 1080×1920)
Font **Be Vietnam Pro 800**, đóng gói sẵn trong dự án (không tải mạng khi render).

- **Sub (`SubOverlay`):** 1–2 chữ, tự gom từ `tu_ngu.json`; vùng `y = 1230–1415 px`, tâm `1320 px`; cỡ `66 px`; chữ `#FFFFFF`, viền `#18181B` `6.5 px` (nét ngoài, stroke `13 px`), đổ bóng `0 4px 0 rgba(24,24,27,0.35)`; từ nhấn `#FFB84D` (danh sách `emphasis`); pop-in 3 frame.
- **PiP (`PipFrame`):** `y = 180–760 px`, `x = 60–1020 px`, bo góc `28 px`, viền kép trắng `6 px` + `#18181B` `5 px`, đổ bóng nhẹ, pop-in/out. Clip là **3D Blender** cùng shader, dựng ngang `1216×720` (`init_scene(frames, pip=True)`).
- **Tua lại (`RewindOverlay`):** pill `◀◀ TUA LẠI` góc trên trái + chớp trắng nhẹ (tối đa 16%).
- **Đồ họa theo tọa độ (`CalloutPill`):** `x`, `y` là tâm, khung 1080×1920; nhiều mục được hiện cùng lúc.

| `type` | Hình | Vị trí mặc định | Tùy chọn |
|---|---|---|---|
| `thoi_gian` | Pill trắng `#FFFDF7`, viền `#18181B` `3.5 px`, chữ `36 px` | `x=540`, `y=260` | `huong`: `toi` (▶▶) / `lui` (◀◀); gõ `▶▶` đầu `text` cũng được; `dem: true` = nền tối trong suốt |
| `chu_thich`, `kieu: "the"` | Thẻ trắng, bo `14 px`, viền `4 px`, chữ `38 px` | `x=540`, `y=340` (có PiP: `830`) | `dem` |
| `chu_thich`, `kieu: "chu_noi"` | Chữ đậm `44 px` có viền, không nền | như trên | `dem` (chữ trắng viền đen), `mau` |
| `bieu_tuong` | SVG nét đậm viền tối, `56–84 px`, có chuyển động | **bắt buộc** `x`, `y` | `ky_hieu`: `cham_than`, `dau_x`, `trai_tim`, `song_mui`, `mui_ten` (`goc_do`), `vong_tron` (`co` lớn tùy ý), `dau_tich` (nút xanh ✔, chốt câu "Vậy là có..."), `vong_dut_net` (vòng đứt nét nhấp nháy khoanh chi tiết), `tia_hanh_dong` (3 vệt truyện tranh khi cào/gặm/giật mình, `goc_do`); `mau` |

Mặc định đồ họa đứng yên trên màn hình. Muốn bám vật khi máy bay, thêm `duong_di`: danh sách `[x, y]`, đúng một điểm cho mỗi khung hiển thị.
- Video nền và PiP dùng `OffthreadVideo`; `xuat_2d.py` render với `--concurrency=2`.

## 4b. Âm thanh (code: `cong_cu/tron_am_thanh.py`)
- `giong_doc.wav` giữ nguyên, ưu tiên tuyệt đối. SFX trong `am_thanh/hieu_ung/`, đặt mốc trong `nhip_phim.json`, thường `-8` đến `-16 dB`.
- BGM tùy chọn trong `am_thanh/nhac_nen/`, tự hạ khoảng 10 dB khi có giọng.
- Đích: `-15.1 LUFS`, True Peak tối đa `-1.2 dBTP`, `48 kHz` stereo AAC.

## 5. Công thức kịch bản (95–125 s)
- 6–8 vòng, mỗi vòng: **lỗi trực quan xảy ra trước hoặc song song thoại → giải thích / PiP 3D → đạo cụ nâng cấp bể → chốt nhãn 2D**.
- **Twist bản năng** ở mốc 70–80% thời lượng.
- Kết: kéo lùi khoe bể hoàn chỉnh, loop về `0:00`.

## 6. Cổng kiểm (`cong_cu/kiem_tra.py`)
1. **SAFE-ZONE:** đầu + cổ thú trong vùng an toàn mọi khung (ngang `0.08–0.92`, dọc `0.30–0.80`); trong `establishing_frames` cả bể, đạo cụ, thú phải lọt khung (ngang `0.02–0.98`). Cảnh cận thì không khai `establishing_frames`. Khung trong `pov_frames` được miễn.
2. **NO-TELEPORT:** không vật gắn role nào nhảy quá `0.30 m` một khung hoặc bật/tắt hiển thị, trừ `cut_frames`.
3. **NO-CLIPPING:** thú và đạo cụ không xuyên thành/viền bể hay sàn; thú không xuyên thú (trừ `cho_phep_chong`); thú không xuyên đạo cụ `solid`. Đang đứng trên đạo cụ nào thì chân, đuôi, móng được chạm đạo cụ đó, thân thì không. Gân chống trượt đánh dấu `go_nham` được cọ bụng.
4. **CURVE-PINCH:** đường bò không gập gắt hơn `2.5 × radius`.
5. **HYGIENE:** `BLENDER_EEVEE`, `Standard`, `look None`, không DOF, 30 fps, tem `@DuongZoo`, mọi mesh có material và đúng một kiểu nét (Line Art cho cả cảnh, hoặc Solidify đúng slot mực).
6. **GROUNDING:** `boi` = tâm thú từ đáy tới mặt nước + 3 cm; `dung` = cách mặt đỡ đã khai tối đa 10 mm; `roi` = tối đa 12 khung liền. Thú không khai `trang_thai` thì không được kiểm.
7. **LOOP-MATCH:** có `seamless_loop` thì thú chính và máy quay ở khung cuối lệch khung đầu tối đa 8 mm.
8. **CAMERA-VARIETY:** phim từ 600 khung không được để máy chính diện (`|azimuth| < 5°`) quá 540 khung liền.

Giới hạn: Gate không thấy vật che mặt thú, bố cục xấu, thú tự xuyên thân hay xuyên đạo cụ chưa gắn `solid`. Vì vậy bắt buộc theo thứ tự: `kiem_tra.py` 8/8 PASS → `xuat_duyet_canh.py` duyệt mắt → `xuat_video.py draft` → chờ người dùng duyệt → `final`.
