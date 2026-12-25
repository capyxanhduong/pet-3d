# pet-3d

Hoạt hình 3D toon (cel-shaded, viền mực) dựng bằng Blender 5.3.1, 9:16, 30fps.

| Thư mục | Nội dung |
|---|---|
| `core/` | `toon_shader`, `outline`, `mesh`, `room_stage`, `terrarium` (tái sử dụng) |
| `assets/` | `corn_snake` (trườn theo Bezier bằng một tham số `offset`) |
| `scenes/` | `test01_snake_escape` (240 frames) |
| `tools/` | kiểm khung, kiểm xuyên kính, render, ghép contact sheet |

Đổi chữ tem: `LABEL_TEXT` trong `core/terrarium.py`.

## Chạy (PowerShell, tại thư mục repo)

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python scenes/test01_snake_escape.py          # dựng cache/test01.blend
& $B -b cache/test01.blend --python tools/check_framing.py                # vùng an toàn 9:16
& $B -b cache/test01.blend --python tools/check_clearance.py              # rắn có xuyên kính không
& $B -b cache/test01.blend --python tools/render.py -- stills 540 960 8 out/_stills 15,55,105,165,225
python tools/contact_sheet.py out/_stills out/test01_contact_sheet.jpg
python tools/render_video.py draft                                        # 360p; "final" = 1080x1920, 32 samples
```

## Quyết định dàn dựng test01

- **f061: cut** sang cận góc phải bể (thay cho trượt camera), để đầu rắn to và rõ hơn quanh f105.
- Đổi lại, bể không nằm trọn trong khung cận. `check_framing.py` giữ cả bể + rắn ở f001–f024 và f034–f060, từ f061 chỉ giữ đầu và cổ rắn.

V2:
- Góc tổng chính diện, tủ tràn ngang khung; bể đặt sẵn giữa tủ, không đổ bóng.
- f001–f024 rắn nằm trước bể; f025 jump cut, rắn được thả từ trên miệng bể, nảy 3 frame.
- Viền mực `#290700`. Đường bò dùng twist `MINIMUM` + tự chỉnh tilt (`level_belly`).
- Đầu ra: `out/test01_v2_*`.

Ghi chú: Blender 5.x gọi EEVEE Next là `BLENDER_EEVEE`.
