# Style Bible — Dương Zoo

Thông số do chủ kênh cung cấp. Mục ghi **(code)** đã được hiện thực trong `core/`; mục khác là quy chuẩn chờ dựng.

## 1. Shader (code)
- `BLENDER_EEVEE`, view transform `Standard`, `use_dof=False`.
- Toon 2–3 bước: `Diffuse (Roughness 1.0, không specular) → Shader to RGB → ColorRamp (constant)`.
- Viền Inverted Hull (`Solidify`, lật normal), màu mực ấm trong dải `#290700`–`#2E1A00` (đang dùng `#290700`), dày `0.004–0.008 m`.
- **Tắt outline** cho kính, nước, bóng, hoa văn tường.
- Kính: trong suốt, vệt chéo trắng `alpha 0.18`. Nước: `toon_water()` (`#4FA3B5`, alpha 0.55). Gỗ: `toon_wood()` vân 8–10%.

## 2. Bảng màu theo bối cảnh
| Bối cảnh | Tường / nền | Gỗ / phụ | Sàn / đất |
|---|---|---|---|
| Phòng ấm | `#DFC193` | `#804B29` | `#C88344` |
| Phòng sáng | `#CBE2E1` | `#D1B5AC` | `#D8E2DC` |
| Ngoại cảnh | `#A6D6DA` | `#718943` | `#345565` |

> `core/room_stage.py` đang dùng bảng phòng ấm của bản V1 đã duyệt (`#E8D8B8` / `#7D5032` / `#C37542`), **chưa** đổi sang cột "Phòng ấm" ở trên. Phòng sáng và ngoại cảnh chưa dựng. Đổi màu cần người dùng duyệt.

Màu đo thêm từ mẫu chuẩn: viền `#290700`; khung bể `#202125`–`#2A272E` (code: `#2A272E`); tủ gỗ `#804B29` / `#5C2F19`; sàn `#C88344` / `#C37542`; tường `#DFC193` / `#E8D8B8`.

## 3. Camera (code: `core/camera_rig.py`)
- **One-Take là mặc định.**
- Mặc định `move_smooth()` (nội suy mượt theo quỹ đạo). Hook đẩy nhanh trong `0.6–0.8 s`.
- `cut_to()` **chỉ** khi nhảy mốc thời gian, đổi POV hoặc mặt cắt.
- Lens 45 mm, `shift_y -0.05`. Vùng an toàn: trừ 20% trên và 30% dưới.

## 4. Remotion 2D (khung 1080×1920)
- **Sub:** 1–2 chữ, `y = 1230–1415 px` (tâm `1320 px`), cỡ `68–80 px`, chữ trắng, viền `#18181B` `8–10 px`, từ nhấn `#FFB84D`.
- **Callout Pill:** 3 loại (chủ kênh chưa mô tả chi tiết từng loại: hỏi trước khi dựng).
- **PiP:** nửa trên, `y = 180–760 px`, ghép clip **3D Blender** cùng phong cách Toon.
- **Overlay:** `◀◀ TUA LẠI`.

## 5. Công thức kịch bản (95–125 s)
- 6–8 vòng, mỗi vòng: **lỗi trực quan xảy ra trước hoặc song song thoại → giải thích / PiP 3D → đạo cụ nâng cấp bể → chốt nhãn 2D**.
- **Twist bản năng** ở mốc 70–80% thời lượng.
- Kết: kéo lùi khoe bể hoàn chỉnh, loop về `0:00`.

## 6. Cổng kiểm (`tools/validate.py`)
1. **Safe-zone:** đầu + cổ thú trong vùng an toàn mọi khung; cả bể, đạo cụ, thú trong `establishing_frames`.
2. **No-Teleport:** không vật gắn role nào nhảy quá `0.30 m` một khung hoặc bật/tắt hiển thị, trừ `cut_frames`.
3. **No-Clipping:** không đỉnh nào của thú hoặc đạo cụ nằm trong thành/viền bể hoặc chìm dưới sàn (theo `TankBounds`).
4. **Curve Pinch:** đường bò không gập gắt hơn `2.5 × radius`.
5. **Hygiene:** `BLENDER_EEVEE`, `Standard`, `look None`, không DOF, 30 fps, tem `@DuongZoo`, mọi mesh có material và viền đúng slot mực.

Giới hạn: chỉ kiểm thú và đạo cụ với bể và sàn; chưa kiểm thú xuyên đạo cụ, chậu cây hoặc tự xuyên thân.
