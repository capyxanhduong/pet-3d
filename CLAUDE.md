# Dương Zoo — luật cứng cho mọi phiên agent

Đọc file này và `docs/STYLE_BIBLE.md` trước khi làm bất cứ việc gì. Không cần xem video mẫu.

## Kênh
- **Dương Zoo**, tem dán bể: `@DuongZoo` (watermark trong cảnh, nằm trên thanh đáy, góc phải của bể).
- Shorts 9:16, `1080x1920`, **30.00 FPS**, `-15.1 LUFS`.
- Trả lời người dùng bằng tiếng Việt.

## Quy trình một tập (bất biến, đúng thứ tự)
1. `episodes/epXX/voice.wav` — audio có sẵn. **KHÔNG** tự thay bằng TTS của dự án khác.
2. `episodes/epXX/beats.json` — mốc thoại và hành động.
3. Blender 3D: cảnh chính + PiP là cảnh **Blender 3D riêng**, cùng phong cách Toon.
4. `tools/validate.py` — phải **0 lỗi** trên mọi `.blend`.
5. `tools/render_video.py` — draft 360p trước; **chờ người dùng duyệt** rồi mới render final 1080p, 32 samples.
6. Remotion (sub, callout, khung PiP, overlay).
7. `audio_master.py` (-15.1 LUFS).

> Hiện trạng: Remotion, `audio_master.py` và `episodes/` **chưa có trong repo**. Dựng khi làm tập đầu tiên, đừng giả định là đã có.

## Cấu trúc một tập
```
episodes/epXX/
  voice.wav    # passthrough, không gắn TTS
  beats.json
  scene.py     # cảnh chính
  pip_*.py     # PiP: Blender 3D, cùng shader Toon
  out/
```
Trước mỗi lần render video, đúng thứ tự: build `.blend` → `tools/validate.py` **0 lỗi** → contact sheet → draft 360p → người dùng duyệt → final 1080p.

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
add_prop(obj, at_frame, "drop_bounce" | "slide_in" | "pop_scale")
animate_lighting(sun, bg, f0, f1, "day" | "dusk" | "night")
cam = CameraRig(scene); cam.set(...); cam.move_to(frame, ...); cam.cut_to(frame, ...)
scene["establishing_frames"] = [first, last]         # khung phải thấy trọn bể + thú
save_blend(ROOT / "cache" / "epXX.blend")            # ghi kèm epXX.meta.json (validate và render_video đọc)
```
- Gắn role cho validate: `obj["role"]` = `pet` (mesh, kèm `radius`, `head_verts`), `tank`, `prop`, `camera`. Asset và core tự gắn; asset mới phải tự gắn.
- Mẫu chuẩn: `scenes/test01_snake_escape.py`, `assets/corn_snake.py`.

## Lệnh (PowerShell, tại root repo)
```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python-exit-code 1 --python scenes/test01_snake_escape.py
& $B -b cache/test01.blend --python-exit-code 1 --python tools/validate.py
python tools/render_video.py cache/test01.blend draft            # --out <name> để đổi tên
& $B -b --factory-startup --python-exit-code 1 --python tools/smoke_test.py   # sau khi nâng cấp core/
```
