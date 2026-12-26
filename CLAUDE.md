# Dương Zoo — luật cứng cho mọi phiên agent

Đọc file này và `tai_lieu/CHUAN_HINH_ANH.md` trước khi làm bất cứ việc gì. Không cần xem video mẫu.

## Kênh
- **Dương Zoo**, tem dán bể: `@DuongZoo` (watermark trong cảnh, nằm trên thanh đáy, góc phải của bể).
- Shorts 9:16, `1080x1920`, **30.00 FPS**, `-15.1 LUFS`.
- Trả lời người dùng bằng tiếng Việt.

## Luật đặt tên (cứng, mọi phiên)
**Mọi thư mục và file mới tạo ra phải đặt tên tiếng Việt không dấu, `snake_case`.**

Ngoại lệ duy nhất là tên mà hệ thống hoặc công cụ bắt buộc: `CLAUDE.md`, `README.md`, `.gitignore`, `__init__.py`, và của npm/TypeScript là `package.json`, `package-lock.json`, `tsconfig.json`, `node_modules/`.

Tên chuẩn:
- `tap/tapXX/`: `giong_doc.wav`, `tu_ngu.json`, `nhip_phim.json`, `canh_chinh.py`, `pip_*.py`, `xuat/`
- `do_hoa_2d/` (đồ họa 2D), `am_thanh/` (`hieu_ung/`, `nhac_nen/`)
- `cong_cu/dong_bo_giong.py`, `cong_cu/xuat_2d.py`, `cong_cu/tron_am_thanh.py`
- `loi/` (lõi), `vat_the/` (thú và đạo cụ), `canh_test/`, `tai_lieu/`, `bo_nho_dem/`

## Quy trình một tập (bất biến, đúng thứ tự)
1. `tap/tapXX/giong_doc.wav` — bản thu có sẵn. **KHÔNG** tự gắn TTS, không lấy giọng dự án khác.
2. `python cong_cu/dong_bo_giong.py tap/tapXX/giong_doc.wav` → `tu_ngu.json` + khung `nhip_phim.json`. Sau đó điền `emphasis`, `callouts`, `pips`, `rewinds`, `sfx`, `bgm`.
3. Blender 3D: `canh_chinh.py` (cảnh chính) và `pip_*.py` (mỗi PiP là một cảnh **Blender 3D riêng**, cùng shader Toon).
4. `cong_cu/kiem_tra.py` — **8/8 Gate PASS** trên mọi `.blend`, kể cả PiP. Khi đang sửa có thể chạy từng nửa (`-- 1-2000`), nhưng chốt phải chạy cả phim.
   Rồi `cong_cu/xuat_duyet_canh.py` — **duyệt mắt 1 tấm ảnh** (2 khung mỗi cảnh, có nhãn khung và thời gian). Gate không thấy được vật che mặt thú hay bố cục xấu.
5. `cong_cu/xuat_video.py` — draft, ghi thẳng vào `tap/tapXX/xuat/<tên>_draft.mp4`.
6. `cong_cu/xuat_2d.py tap/tapXX draft` — ghép sub, callout, PiP, overlay (chưa có tiếng).
7. `cong_cu/tron_am_thanh.py` — mix và master, tự đo lại LUFS.
8. **Dừng, chờ người dùng duyệt** bản 360p. Duyệt rồi mới lặp lại bước 5–7 với `final`.

```
tap/tapXX/
  giong_doc.wav    # passthrough, không gắn TTS
  tu_ngu.json      # do dong_bo_giong.py ghi
  nhip_phim.json   # kịch bản đồ họa + SFX
  canh_chinh.py    # cảnh chính
  pip_*.py         # PiP: Blender 3D, cùng shader Toon
  xuat/            # không lên git: canh_chinh_draft.mp4, pip_x_draft.mp4, bản ghép, bản thành phẩm
```
Mẫu chạy được trọn vòng: `tap/test02_quy_trinh/` (`giong_doc.wav` ở đó là **âm giả lập**, không phải giọng người).

### nhip_phim.json
Frame đếm từ **0**, `end_frame` không tính vào. **Frame Blender = frame beats + 1.**
```json
{"total_frames": 240, "main": "canh_chinh", "emphasis": ["nước"],
 "callouts": [{"type": "thoi_gian", "text": "▶▶ Nửa đêm", "start_frame": 0, "end_frame": 56},
              {"type": "chu_thich", "text": "22°C", "x": 260, "start_frame": 70, "end_frame": 125},
              {"type": "bieu_tuong", "ky_hieu": "cham_than", "x": 655, "y": 1045, "start_frame": 12, "end_frame": 56}],
 "pips": [],
 "rewinds": [{"start_frame": 0, "end_frame": 20}],
 "sfx": [{"file": "bich.wav", "frame": 157, "gain_db": -8}],
 "bgm": null}
```
Mỗi phần tử `beats` có `text`, khung đầu/cuối và 3 trường **bắt buộc điền**: `goc_may`, `hanh_dong_thu`, `bien_co`.
`x`, `y` là tâm của đồ họa trong khung 1080×1920.

`main` và `src` là tên gốc: tool tự tìm `xuat/<tên>_<draft|final>.mp4` và báo lỗi nếu thiếu, không lấy bản draft thay cho final.

### Cài một lần trên máy mới
- `cd do_hoa_2d && npm ci`
- `python -m venv .venv-asr`, rồi `.venv-asr\Scripts\python -m pip install -r cong_cu/yeu_cau_nhan_giong.txt`. Whisper **phải** chạy trong venv này: bản cài chung trên máy bị crash.

## Render
- `view_transform = "Standard"`, `look = "None"`, `use_dof = False`, `media_type = "VIDEO"`, 30 FPS.
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Engine `BLENDER_EEVEE` (5.3 không còn tên `BLENDER_EEVEE_NEXT`).
- Sửa một đoạn thì **chỉ render lại đoạn đó**: `xuat_video.py ... --khung 1-403,3936-3970 --out <video cũ>.mp4` tự ghép vào video đã có. Không render lại cả tập.
- Tối đa **2 worker Blender song song**. **Cấm** tự hạ samples, độ phân giải hay chất lượng bản final.

## Luật đạo diễn (cứng)
- **Mute-Test (tắt tiếng vẫn hiểu):** mỗi beat 3–4 giây trong `nhip_phim.json` phải có diễn xuất nhân quả của thú (`hanh_dong_thu`) và một thay đổi thị giác cụ thể (`bien_co`), kèm `goc_may`. Cấm để thú nằm im quá **2 giây** (60 khung) rồi dùng phụ đề hay nhãn chữ kể hộ hình.
- **Camera linh hoạt:** chọn theo nội dung tập — One-Take lia mượt (kiểu Hamster / Hải ly) hoặc cắt có chủ đích sang cận mặt cắt / trên xuống / POV (kiểu Rắn / Thỏ). Hook đẩy vào `0.6–0.8 s`. Không teleport nhân vật trước ống kính. Luôn ưu tiên 6 preset.
- **PiP 3D là tùy chọn:** ưu tiên lia/cắt thẳng vào mặt cắt 3D trong bể chính (nền đất, mực nước, hang trú). Chỉ bật PiP khi cần giải thích thứ **ngoài bể** không quay trực tiếp được (môi trường tự nhiên, mặt cắt giải phẫu, sơ đồ cơ chế). **Cấm** dùng PiP quay lặp lại cảnh đang diễn ra trong bể bên dưới. Nền PiP: sơ đồ / giải phẫu dùng nền studio sáng phẳng, môi trường tự nhiên dựng đúng cảnh của nó; không dùng mặt tủ trong phòng.
- **Đồ họa 2D:** chỉ 3 dạng gọn `thoi_gian`, `chu_thich`, `bieu_tuong`. Tuyệt đối không dán thanh nút bấm web đỏ/xanh to giữa màn hình.

| Preset (`loi/may_quay.py`) | Dùng khi |
|---|---|
| `goc_toan_canh(bounds)` | Chính diện toàn bể và tường phía trên |
| `goc_cheo(bounds, ben="phai"/"trai", gan=False)` | Thú leo, cào, tương tác với thành bể |
| `goc_can_thu(vi_tri_thu, co_thu, azimuth, elevation, ty_le_ngang=0.40)` | Nhịp diễn xuất chính: thú chiếm **35–48%** bề ngang. `co_thu` tính cả chân đang xòe (rùa đực 0.19, rùa cái 0.186) |
| `goc_can_mat_cat(bounds, x=0.0, z_le=0.0)` | Ăn, uống, đào nền, mặt cắt nước |
| `goc_tu_tren(bounds, x=0.0)` | Soi lưng/mai, nền lót, mực nước |
| `goc_nhin_thu(vi_tri_mat, nhin_ve, tu_frame, den_frame)` | POV từ mắt thú; chỉ dùng với `cut_to()`; mắt đặt ngay tại đầu thú |

## API Blender 5.3
- Sửa keyframe qua `bpy_extras.anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)`. **Không** dùng `action.fcurves`.
- **Nét:** hai phòng tự gọi `bat_line_art(scene)` (Grease Pencil Line Art, `#1C1917`, 2–3 px). Đồ dựng sau đó tự có nét, cứ gọi `add_outline` / `skip_outline` như cũ. Vật ẩn bằng `scale = 0` phải render qua `cong_cu/xuat_hinh.py` (có `VatAn` tự chia đoạn), nếu không mỗi khung chậm hơn hàng chục lần.
- Viền Solidify chỉ cho cảnh không bật Line Art (Test #1, #2): `use_backface_culling = True`, `use_backface_culling_shadow = True`.
- Bevel từ `0.012` trở xuống tự thành cạnh sắc khi có Line Art, để nét bắt đúng cạnh.

## Cấm tuyệt đối
- Sửa file trong `loi/` khi làm tập mới (chỉ khi người dùng yêu cầu nâng cấp engine).
- Dùng `AgX` (chỉ `Standard`).
- Viền mực `#000000`.
- Dùng `hide_viewport` / `hide_render` làm vật thể hiện ra hay biến mất giữa cảnh (teleport).
- Hard-code tọa độ quanh bể mà không lấy từ `TankBounds`.

## Bối cảnh chung: Phòng Nuôi Thú V2
- `loi/boi_canh_phong.py` là phòng của **mọi tập dùng bể**: bố cục tối giản. Kệ 2 tầng (mặt `1.60 × 0.70 m`, `TOP_Z = 0.75`) trên thảm, cây lớn bên trái, cửa sổ lệch phải (`CUA_TAM = 0.66`), tường sau ở `y = 2.10`. Kệ bể xếp chồng (`x = -1.55`) và bể cá (`x = 1.55`) nằm ngay **ngoài góc toàn cảnh**: máy ở `azimuth` +30..35 thì thấy kệ bên trái, -30..-35 thì thấy bể cá bên phải.
- Shader 2 bước sáng sạch, nắng chéo từ cửa sổ, bóng mềm trên sàn; vật liệu `toon_wood` / `toon_gach` / `toon_luoi_chuong`: xem `tai_lieu/CHUAN_HINH_ANH.md`.
- Vật càng xa thì màu và viền càng nhạt (`dat_suong_xa`). Giữ nền thoáng: không thêm đồ vào khoảng tường sau bể chính.
- Bể mặc định **`1.20 × 0.52 × 0.48 m`**. Trên mặt kệ chỉ còn `0.20 m` mỗi bên bể: thú ra ngoài phải ở trong `|x| < 0.80`, `|y| < 0.35` (`kiem_tra.py` không bắt lỗi bò quá mép kệ).
- `loi/boi_canh_phong_cu.py` là phòng cũ, **đóng băng** cho Test #1 và Test #2 (kèm `size=(0.90, 0.45, 0.42)`). Không dùng cho cảnh mới.
- `animate_lighting(..., "day" | "dusk" | "night")` đổi cả phòng, bầu trời, trăng sao và quầng sáng bể cá. Vật phải sáng nguyên màu trong đêm thì dùng `toon(mau, theo_phong=False)`.

## Bối cảnh trong nhà: Nhà 2 Phòng Mặt Cắt (thú không ở bể)
- `loi/boi_canh_hai_phong.py`, đồ đạc ở `vat_the/noi_that_hai_phong.py`. Nhà búp bê bóc tường trước: `x -2.40..2.40`, `y -0.90..1.20`, sàn `z = 0`, tường `2.45 m`. Trái = phòng khách (mèo cũ), phải = phòng ngủ (mèo mới), vách và cửa ở `x = 0`.
```python
sun, bg, phong = build_hai_phong(scene)              # kieu_san="gach" nếu muốn sàn gạch; phong.bounds dùng như TankBounds; tem và role "tank" có sẵn
phong.cua.mo(40, 0); phong.cua.mo(60, 85)            # khóa góc cũ trước rồi mới mở; tối đa 88 độ
phong.lap(phong.khung_chan, 90)                      # khung chắn và khay_cat[2] vắng mặt tới khi lắp; phong.thao(...) để tháo
phong.luu(scene)                                     # gọi sau cùng: ghi mặt đỡ, vật cản (cửa đổi theo khung)
```
- Khung chắn: tấm carton kín khuôn cửa, có ô nhựa trong `0.44 × 0.40 m` ngang mắt mèo; hai con nhìn nhau qua ô này.
- Khe đã đo: sau sofa `0.28 m`, dưới cửa `0.025 m`, gầm giường `0.28 m`. Mặt đỡ: `san_khach`, `san_ngu`, `mat_sofa`, `mat_giuong`, `day_hop`, `cat_khay_1..3`.
- Cửa mở 85° che hộp carton khi nhìn chính diện: quay hộp lúc cửa đóng hoặc đặt máy trong phòng ngủ. Máy đặt trong phòng khách phải giữ `x < -0.05`, nếu không vách ngăn che khung.
- Toàn cảnh cả nhà trong khung 9:16 cần khoảng cách `11.4 m`, nhà chỉ cao khoảng 1/3 khung: dùng ngắn, còn lại quay từng phòng. `goc_toan_canh(bounds)` cho nhà này lùi quá xa.

## Viết cảnh mới
```python
scene = init_scene(frames, 30)                       # loi.canh_co_ban
sun, bg = build_room(scene)                          # loi.boi_canh_phong
tank, bounds = build_terrarium((0, 0), TOP_Z)        # loi.be_kinh (water_level, substrate_depth)
climb = build_climb_over_rim_path(bounds, r, start_xy, exit_xy)   # loi.chuong_nuoi
points, spans = fillet_path(before + climb.waypoints + after, climb.radius)  # loi.duong_cong
add_prop(obj, at_frame, "drop_bounce" | "truot_khop" | "thay_the" | "ban_tay_dat" | "slide_in" | "pop_scale")   # vô hình tới at_frame - 1, tự ghi appear_frame
animate_lighting(sun, bg, f0, f1, "day" | "dusk" | "night")
cam = CameraRig(scene); cam.set(...); cam.move_to(frame, ...); cam.cut_to(frame, ...)
scene["establishing_frames"] = [first, last]         # khung phải thấy trọn bể + thú
# preset: cam.set(1, *goc_toan_canh(bounds)); cam.cut_to(f, *goc_tu_tren(bounds))
save_blend(ROOT / "bo_nho_dem" / "tapXX.blend")            # ghi kèm tapXX.meta.json (kiem_tra và xuat_video đọc)
```
- Gắn role cho `kiem_tra.py`: `obj["role"]` = `pet` (kèm `radius` nếu bò theo curve, và `head_verts` hoặc `head_obj` = tên object đầu cho rig nhiều mảnh như rùa), `tank`, `prop`, `camera`. Asset và core tự gắn; asset mới phải tự gắn.
- **Vào đồ, chọn theo từng món:** `drop_bounce` = vật nặng (đá, lũa, đảo); `truot_khop` = thứ lắp khớp (khay, vách, nắp; `offset` = hướng trượt tới); `thay_the` = có sẵn sau khi cắt cảnh ▶▶; `ban_tay_dat` = tay hoạt hình đặt xuống. Thả thú: `CanhTay().dat(...)` trong `vat_the/canh_tay.py` trả về đường đi để gán cho thú.
- **Không gõ tay `Z` cạnh đạo cụ:** khai mọi mặt đỡ và vật cản bằng `KhongGianBe` (`loi/khong_gian_be.py`): `dang_ky_mat`, `dang_ky_vat_can(..., day="y-")`, `dat_len_mat` (đứng yên), `bam_mat` (cả đoạn đi), `day_ra` / `ne_vat_can` (né vật cản), `tach_truc_y` (2 con bơi cắt nhau), rồi `luu(scene)`. Thứ tự: đẩy ra và giữ trong kính lặp cùng nhau, `bam_mat` cuối cùng.
- **Biểu cảm:** `bieu_cam(thu, ten, f0, f1)` trong `loi/dien_xuat_thu.py`, 6 trạng thái: `binh_thuong`, `vui`, `hoang_lo` (mắt mở to, không bao giờ nhắm), `gian`, `met`, `ngu`. Phản ứng gắt dùng `giat_minh` (3–6 khung) và `nhay_bat`.
- **Xù lông** (thú có lông): `xu_long(thu, f0, f1)` điều khiển 3 kênh `xu_long`, `cong_lung`, `dung_duoi`; hình dùng `cong_song_lung`, `dung_duoi`, và `tao_gai_long(...)` (gai răng cưa dọc sống lưng, đuôi; shape key `xu`).
- **Khai cho Gate:** `prop["solid"] = True` cho đạo cụ rắn; `pet["trang_thai"]` = JSON `[[đầu, cuối, "boi"|"dung"|"roi"], ...]`; `scene["cho_phep_chong"]` chỉ đúng đoạn 2 con nằm chồng; `scene["seamless_loop"] = True` và `scene["thu_chinh"]` khi phim nối vòng.
- Nón đèn dùng `vat_lieu_non_den` (alpha tối đa 0.18). Nước chảy dùng `tia_nuoc`.
- Bể được hạ từ trên xuống: đặt `tank["nghi_z"] = TOP_Z` để `kiem_tra.py` không coi khoảng không dưới bể là sàn.
- Đồ họa phải bám vật khi máy bay: thêm `duong_di` (mỗi khung một cặp `[x, y]`) vào callout. Tập 1 tự tính từ quỹ đạo camera.
- Nhiều thú: `pet["khung_can"] = [đầu, cuối, ...]` là các đoạn mà đầu con đó phải nằm trong khung an toàn (mặc định: cả phim), `pet["appear_frame"]` là khung nó vào phim.
- Kho dùng lại trong `vat_the/`: `rua_nuoc` (`gioi_tinh="duc"/"cai"`, `ti_le`; diễn xuất + `giu_trong()` tự đẩy thú khỏi kính), `lavabo_rua`, `khuc_lua`, `vach_ngan_luoi` (kèm mai mực), `khay_cat_trung` (khay cát cắt mặt kính, hố và trứng), `chau_nhua_rua`, `bai_phoi_nang`, `den_suoi_uvb`, `vien_thuc_an` (kèm `gon_song`), `may_loc_nuoc` (vòi xả chữ U, `chay()` bật tia nước), `canh_tay`, `nap_luoi`, `chen_nuoc`, `ran_ngo`, `noi_that_hai_phong` (sofa, giường, bát, khay cát, hộp carton, khung chắn).
- Mẫu tập hoàn chỉnh: `tap/tap01_rua/` (V3: 18 cảnh, 2 rùa, phòng V2). Chạy `canh_chinh.py`, rồi `dien_nhip_phim.py`. Mọi mốc lấy bằng `moc("cụm từ trong lời đọc")`, không gõ số khung tay.
- Quay qua thành bể vào bãi cao: góc `elevation` dưới 15° hoặc trên 40°, nếu không thanh viền trước cắt ngang thú.
- PiP: `init_scene(frames, pip=True)` đặt `scene["is_pip"]`, khung ngang `1216×720`, không cần bể và tem; vẫn phải có `pet` hoặc `prop`.
- Mẫu chuẩn: `canh_test/test01_ran_vuot_be.py`, `vat_the/ran_ngo.py`.

## Lệnh (PowerShell, tại root repo)
```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python-exit-code 1 --python canh_test/test01_ran_vuot_be.py
& $B -b bo_nho_dem/test01.blend --python-exit-code 1 --python cong_cu/kiem_tra.py
python cong_cu/xuat_duyet_canh.py bo_nho_dem/tap01_rua.blend tap/tap01_rua/nhip_phim.json --out tap/tap01_rua/xuat/duyet_canh.jpg
python cong_cu/xuat_video.py bo_nho_dem/test01.blend draft            # --out <tên> hoặc --out <đường dẫn>.mp4
$E = "tap/test02_quy_trinh"
python cong_cu/xuat_video.py bo_nho_dem/test02_canh_chinh.blend draft --out $E/xuat/canh_chinh_draft.mp4
python cong_cu/xuat_video.py bo_nho_dem/test02_pip_mau.blend draft --out $E/xuat/pip_mau_draft.mp4
python cong_cu/xuat_2d.py $E draft                          # --frames 30,95 để xem nhanh ảnh tĩnh
python cong_cu/tron_am_thanh.py $E $E/xuat/test02_quy_trinh_draft_silent.mp4 $E/xuat/test02_draft_360p.mp4
& $B -b --factory-startup --python-exit-code 1 --python cong_cu/kiem_thu_nhanh.py   # sau khi nâng cấp loi/
```
