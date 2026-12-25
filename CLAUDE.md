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
4. `cong_cu/kiem_tra.py` — **0 lỗi** trên mọi `.blend`, kể cả PiP. Rồi contact sheet.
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
 "callouts": [{"type": "metric|upgrade|alert", "text": "ĐÃ CÓ CHÉN NƯỚC", "start_frame": 162, "end_frame": 226}],
 "pips": [{"src": "pip_mau", "start_frame": 60, "end_frame": 128}],
 "rewinds": [{"start_frame": 0, "end_frame": 20}],
 "sfx": [{"file": "bich.wav", "frame": 157, "gain_db": -8}],
 "bgm": null}
```
`main` và `src` là tên gốc: tool tự tìm `xuat/<tên>_<draft|final>.mp4` và báo lỗi nếu thiếu, không lấy bản draft thay cho final.

### Cài một lần trên máy mới
- `cd do_hoa_2d && npm ci`
- `python -m venv .venv-asr`, rồi `.venv-asr\Scripts\python -m pip install -r cong_cu/yeu_cau_nhan_giong.txt`. Whisper **phải** chạy trong venv này: bản cài chung trên máy bị crash.

## Render
- `view_transform = "Standard"`, `look = "None"`, `use_dof = False`, `media_type = "VIDEO"`, 30 FPS.
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Engine `BLENDER_EEVEE` (5.3 không còn tên `BLENDER_EEVEE_NEXT`).
- Tối đa **2 worker Blender song song**. **Cấm** tự hạ samples, độ phân giải hay chất lượng bản final.

## Đạo diễn camera
- **One-Take là mặc định**: lia mượt BEZIER (`CameraRig.move_to` / `move_smooth`), Hook push-in `0.6–0.8 s` đầu clip để vào thẳng tình huống.
- `cut_to()` chỉ khi có mục đích rõ: tua thời gian, cận cảnh mặt cắt, góc POV, chèn PiP.
- Không bao giờ teleport nhân vật trước ống kính.

## Luật đạo diễn (cứng)
- **Nhịp hành động 3 giây:** trong cảnh chính, tuyệt đối không để thú cưng nằm im một chỗ quá **2 giây** (60 khung); cứ mỗi **2–3 giây** phải có thay đổi rõ: hành động của thú, đạo cụ hạ cánh, hoặc góc lia máy.
- **Bối cảnh PiP 3D (`pip_*.py`):** mỗi clip phải thuộc đúng một trong hai dạng:
  - (a) **Sơ đồ / giải thích cơ chế 3D:** nền studio sáng, phẳng, riêng biệt, không giống mặt tủ trong phòng.
  - (b) **Cận cảnh trong bể:** bắt buộc dựng lại đúng nền bể (đất / sỏi / nước) và vách kính phía sau, để không bị hiểu nhầm là thú nằm ngoài tủ.

## API Blender 5.3
- Sửa keyframe qua `bpy_extras.anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)`. **Không** dùng `action.fcurves`.
- Viền: inverted-hull `Solidify`, `use_backface_culling = True`, `use_backface_culling_shadow = True`.

## Cấm tuyệt đối
- Sửa file trong `loi/` khi làm tập mới (chỉ khi người dùng yêu cầu nâng cấp engine).
- Dùng `AgX` (chỉ `Standard`).
- Viền mực `#000000`.
- Dùng `hide_viewport` / `hide_render` làm vật thể hiện ra hay biến mất giữa cảnh (teleport).
- Hard-code tọa độ quanh bể mà không lấy từ `TankBounds`.

## Viết cảnh mới
```python
scene = init_scene(frames, 30)                       # loi.canh_co_ban
sun, bg = build_room(scene)                          # loi.boi_canh_phong
tank, bounds = build_terrarium((0, 0), TOP_Z)        # loi.be_kinh (water_level, substrate_depth)
climb = build_climb_over_rim_path(bounds, r, start_xy, exit_xy)   # loi.chuong_nuoi
points, spans = fillet_path(before + climb.waypoints + after, climb.radius)  # loi.duong_cong
add_prop(obj, at_frame, "drop_bounce" | "slide_in" | "pop_scale")   # vô hình tới at_frame - 1, tự ghi appear_frame
animate_lighting(sun, bg, f0, f1, "day" | "dusk" | "night")
cam = CameraRig(scene); cam.set(...); cam.move_to(frame, ...); cam.cut_to(frame, ...)
scene["establishing_frames"] = [first, last]         # khung phải thấy trọn bể + thú
save_blend(ROOT / "bo_nho_dem" / "tapXX.blend")            # ghi kèm tapXX.meta.json (kiem_tra và xuat_video đọc)
```
- Gắn role cho `kiem_tra.py`: `obj["role"]` = `pet` (kèm `radius` nếu bò theo curve, và `head_verts` hoặc `head_obj` = tên object đầu cho rig nhiều mảnh như rùa), `tank`, `prop`, `camera`. Asset và core tự gắn; asset mới phải tự gắn.
- PiP: `init_scene(frames, pip=True)` đặt `scene["is_pip"]`, khung ngang `1216×720`, không cần bể và tem; vẫn phải có `pet` hoặc `prop`.
- Mẫu chuẩn: `canh_test/test01_ran_vuot_be.py`, `vat_the/ran_ngo.py`.

## Lệnh (PowerShell, tại root repo)
```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python-exit-code 1 --python canh_test/test01_ran_vuot_be.py
& $B -b bo_nho_dem/test01.blend --python-exit-code 1 --python cong_cu/kiem_tra.py
python cong_cu/xuat_video.py bo_nho_dem/test01.blend draft            # --out <tên> hoặc --out <đường dẫn>.mp4
$E = "tap/test02_quy_trinh"
python cong_cu/xuat_video.py bo_nho_dem/test02_canh_chinh.blend draft --out $E/xuat/canh_chinh_draft.mp4
python cong_cu/xuat_video.py bo_nho_dem/test02_pip_mau.blend draft --out $E/xuat/pip_mau_draft.mp4
python cong_cu/xuat_2d.py $E draft                          # --frames 30,95 để xem nhanh ảnh tĩnh
python cong_cu/tron_am_thanh.py $E $E/xuat/test02_quy_trinh_draft_silent.mp4 $E/xuat/test02_draft_360p.mp4
& $B -b --factory-startup --python-exit-code 1 --python cong_cu/kiem_thu_nhanh.py   # sau khi nâng cấp loi/
```
