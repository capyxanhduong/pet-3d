# pet-3d — engine hoạt hình toon của kênh Dương Zoo

Blender 5.3.1, 9:16, 30 fps. Luật làm việc: [CLAUDE.md](CLAUDE.md). Thông số hình ảnh: [docs/STYLE_BIBLE.md](docs/STYLE_BIBLE.md).

| Thư mục | Nội dung |
|---|---|
| `core/` | `scene_base`, `camera_rig`, `curve_utils`, `enclosure`, `room_stage`, `terrarium`, `toon_shader`, `outline`, `mesh` |
| `assets/` | `corn_snake`, `water_bowl` |
| `scenes/` | `test01_snake_escape` (240 khung) |
| `episodes/` | mỗi tập một thư mục; `test02_pipeline` là mẫu chạy trọn vòng |
| `remotion/` | phụ đề, callout, khung PiP, overlay tua lại |
| `audio/` | `sfx/` tự sinh, `bgm/` tùy chọn |
| `tools/` | `validate` (5 cổng), `smoke_test`, `render_video`, `render`, `contact_sheet`, `align_voice`, `render_remotion`, `audio_master` |

## Chạy (PowerShell, tại root repo)

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python-exit-code 1 --python scenes/test01_snake_escape.py   # cache/test01.blend + .meta.json
& $B -b cache/test01.blend --python-exit-code 1 --python tools/validate.py              # 0 lỗi mới render
python tools/render_video.py cache/test01.blend draft                                    # hoặc: final
& $B -b cache/test01.blend --python tools/render.py -- stills 540 960 8 out/_stills 15,105,225
python tools/contact_sheet.py out/_stills out/contact_sheet.jpg
```

Ghi chú: Blender 5.x gọi EEVEE Next là `BLENDER_EEVEE`.
