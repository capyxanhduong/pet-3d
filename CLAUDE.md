# Dương Zoo — luật cứng cho mọi phiên agent

Đọc file này và `docs/STYLE_BIBLE.md` trước khi làm bất cứ việc gì. Không cần xem video mẫu.

## Kênh
- **Dương Zoo**, tem dán bể: `@DuongZoo` (watermark trong cảnh, nằm trên thanh đáy, góc phải của bể).
- Shorts 9:16, `1080x1920`, **30.00 FPS**, `-15.1 LUFS`.
- Trả lời người dùng bằng tiếng Việt.

## Quy trình một tập (bất biến, đúng thứ tự)
1. `episodes/epXX/voice.wav` — bản thu có sẵn. **KHÔNG** tự gắn TTS, không lấy giọng dự án khác.
2. `python tools/align_voice.py episodes/epXX/voice.wav` → `words.json` + khung `beats.json`. Sau đó điền `emphasis`, `callouts`, `pips`, `rewinds`, `sfx`, `bgm`.
3. Blender 3D: `scene.py` (cảnh chính) và `pip_*.py` (mỗi PiP là một cảnh **Blender 3D riêng**, cùng shader Toon).
4. `tools/validate.py` — **0 lỗi** trên mọi `.blend`, kể cả PiP. Rồi contact sheet.
5. `tools/render_video.py` — draft, ghi thẳng vào `episodes/epXX/out/<tên>_draft.mp4`.
6. `tools/render_remotion.py episodes/epXX draft` — ghép sub, callout, PiP, overlay (chưa có tiếng).
7. `tools/audio_master.py` — mix và master, tự đo lại LUFS.
8. **Dừng, chờ người dùng duyệt** bản 360p. Duyệt rồi mới lặp lại bước 5–7 với `final`.

```
episodes/epXX/
  voice.wav    # passthrough, không gắn TTS
  words.json   # do align_voice.py ghi
  beats.json   # kịch bản đồ họa + SFX
  scene.py     # cảnh chính
  pip_*.py     # PiP: Blender 3D, cùng shader Toon
  out/         # không lên git: main_draft.mp4, pip_x_draft.mp4, bản ghép, bản thành phẩm
```
Mẫu chạy được trọn vòng: `episodes/test02_pipeline/` (`voice.wav` ở đó là **âm giả lập**, không phải giọng người).

### beats.json
Frame đếm từ **0**, `end_frame` không tính vào. **Frame Blender = frame beats + 1.**
```json
{"total_frames": 240, "main": "main", "emphasis": ["nước"],
 "callouts": [{"type": "metric|upgrade|alert", "text": "ĐÃ CÓ CHÉN NƯỚC", "start_frame": 162, "end_frame": 226}],
 "pips": [{"src": "pip_demo", "start_frame": 60, "end_frame": 128}],
 "rewinds": [{"start_frame": 0, "end_frame": 20}],
 "sfx": [{"file": "thud.wav", "frame": 157, "gain_db": -8}],
 "bgm": null}
```
`main` và `src` là tên gốc: tool tự tìm `out/<tên>_<draft|final>.mp4` và báo lỗi nếu thiếu, không lấy bản draft thay cho final.

### Cài một lần trên máy mới
- `cd remotion && npm ci`
- `python -m venv .venv-asr`, rồi `.venv-asr\Scripts\python -m pip install -r tools/requirements-asr.txt`. Whisper **phải** chạy trong venv này: bản cài chung trên máy bị crash.

## Render
- `view_transform = "Standard"`, `look = "None"`, `use_dof = False`, `media_type = "VIDEO"`, 30 FPS.
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Engine `BLENDER_EEVEE` (5.3 không còn tên `BLENDER_EEVEE_NEXT`).
- Tối đa **2 worker Blender song song**. **Cấm** tự hạ samples, độ phân giải hay chất lượng bản final.

## Đạo diễn camera
- **One-Take là mặc định**: lia mượt BEZIER (`CameraRig.move_to` / `move_smooth`), Hook push-in `0.6–0.8 s` đầu clip để vào thẳng tình huống.
- `cut_to()` chỉ khi có mục đích rõ: tua thời gian, cận cảnh mặt cắt, góc POV, chèn PiP.
- Không bao giờ teleport nhân vật trước ống kính.

## API Blender 5.3
- Sửa keyframe qua `bpy_extras.anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)`. **Không** dùng `action.fcurves`.
- Viền: inverted-hull `Solidify`, `use_backface_culling = True`, `use_backface_culling_shadow = True`.

## Cấm tuyệt đối
- Sửa file trong `core/` khi làm tập mới (chỉ khi người dùng yêu cầu nâng cấp engine).
- Dùng `AgX` (chỉ `Standard`).
- Viền mực `#000000`.
- Dùng `hide_viewport` / `hide_render` làm vật thể hiện ra hay biến mất giữa cảnh (teleport).
- Hard-code tọa độ quanh bể mà không lấy từ `TankBounds`.

## Viết cảnh mới
```python
scene = init_scene(frames, 30)                       # core.scene_base
sun, bg = build_room(scene)                          # core.room_stage
tank, bounds = build_terrarium((0, 0), TOP_Z)        # core.terrarium (water_level, substrate_depth)
climb = build_climb_over_rim_path(bounds, r, start_xy, exit_xy)   # core.enclosure
points, spans = fillet_path(before + climb.waypoints + after, climb.radius)  # core.curve_utils
add_prop(obj, at_frame, "drop_bounce" | "slide_in" | "pop_scale")   # vô hình tới at_frame - 1, tự ghi appear_frame
animate_lighting(sun, bg, f0, f1, "day" | "dusk" | "night")
cam = CameraRig(scene); cam.set(...); cam.move_to(frame, ...); cam.cut_to(frame, ...)
scene["establishing_frames"] = [first, last]         # khung phải thấy trọn bể + thú
save_blend(ROOT / "cache" / "epXX.blend")            # ghi kèm epXX.meta.json (validate và render_video đọc)
```
- Gắn role cho validate: `obj["role"]` = `pet` (kèm `radius` nếu bò theo curve, và `head_verts` hoặc `head_obj` = tên object đầu cho rig nhiều mảnh như rùa), `tank`, `prop`, `camera`. Asset và core tự gắn; asset mới phải tự gắn.
- PiP: `init_scene(frames, pip=True)` đặt `scene["is_pip"]`, khung ngang `1216×720`, không cần bể và tem; vẫn phải có `pet` hoặc `prop`.
- Mẫu chuẩn: `scenes/test01_snake_escape.py`, `assets/corn_snake.py`.

## Lệnh (PowerShell, tại root repo)
```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python-exit-code 1 --python scenes/test01_snake_escape.py
& $B -b cache/test01.blend --python-exit-code 1 --python tools/validate.py
python tools/render_video.py cache/test01.blend draft            # --out <tên> hoặc --out <đường dẫn>.mp4
$E = "episodes/test02_pipeline"
python tools/render_video.py cache/test02_main.blend draft --out $E/out/main_draft.mp4
python tools/render_video.py cache/test02_pip_demo.blend draft --out $E/out/pip_demo_draft.mp4
python tools/render_remotion.py $E draft                          # --frames 30,95 để xem nhanh ảnh tĩnh
python tools/audio_master.py $E $E/out/test02_pipeline_draft_silent.mp4 $E/out/test02_draft_360p.mp4
& $B -b --factory-startup --python-exit-code 1 --python tools/smoke_test.py   # sau khi nâng cấp core/
```
